"""new_products.py — the New Products page (spec: docs/new-products.md).

New products = data/new_products.txt (lib/new_products_list); targets = Odoo bag targets for the month
(lib/product_targets); sales, stock and colours from Odoo; runway bags = bag types first created in Odoo in
the last 30 days (lib/runway_bags). Google Sheets is read only for posts (the MONTHLY_ / WEEKLY_MARKETING_POST
tabs). One month everywhere: report_month.live_month_window() (today's month), the month the targets are for.

  monthly_combined: colour rows of the new products (this month's sales + posts + stock)
  weekly_combined:  the same colours with this week / last week / custom-range sales + posts + stock

If Odoo can't be read for the month's sales the run stops and the last good page stays.
"""

import re, webbrowser, os, pathlib, json, sys
from datetime import date, timedelta

# ── SPREADSHEET ───────────────────────────────────────────────

SPREADSHEET_ID = "1Zb8Ly6vGrEHbxiYz0Dwd3aS8suUe86G66IDAWRdBKt0"


# ── GOOGLE SHEETS AUTH ────────────────────────────────────────

# Shared auth: service account (permanent) or self-healing OAuth — see google_auth.py
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # project root → lib/
from lib import paths
from lib import marketing_posts
from lib.google_auth import get_gspread_client
from lib import odoo_tabs   # catalogue labels, Odoo name matching
odoo_tabs.no_offer_flags()    # posts rows carry ✅/x cells this page never reads: MONTHLY_TARGET stays closed
from lib import new_products_list
from lib import oos_callbacks   # WhatsApp "Out of stock — call back" demand per shop


# ── HELPERS ───────────────────────────────────────────────────

def safe_int(val):
    try:
        return int(float(str(val).replace(",", "")))
    except (ValueError, TypeError):
        return 0

def fmt_int(n):
    return f"{n:,}"

def fmt_pct(p):
    return f"{p:.2f}%"


# ── ODOO SALES (source of truth for new-product sold) ─────────
NP_WARNINGS = []      # shown in a banner on the page (NP.warning): what couldn't be read this run


def warn(msg):
    print(f"  WARNING: {msg}")
    NP_WARNINGS.append(msg)


def odoo_product_bags(start, end):
    """[(product name, bags)] sold in [start, end]: single bags (queries.WEEKLY_BAGS_SOLD) plus the bags
    INSIDE combos (sub_product_line), which that query leaves out but this page counts. None if either
    query can't be read — never a partial list."""
    from lib import db, queries
    combo_sql = queries.WEEKLY_BAGS_SOLD.replace("COALESCE(l.sub_product_line, false)   = false",
                                                 "COALESCE(l.sub_product_line, false)   = true")
    assert combo_sql != queries.WEEKLY_BAGS_SOLD, "queries.WEEKLY_BAGS_SOLD changed: combo bags can't be split out"
    p = {"start_date": str(start), "end_date": str(end)}
    out = []
    for sql in (queries.WEEKLY_BAGS_SOLD, combo_sql):
        df = db.run_query(sql, p)
        if df is None:
            print(f"  Odoo bags-sold query failed for {start} – {end}" + (f": {db.DRIVER_ERROR}" if db.DRIVER_ERROR else ""))
            return None
        out += [(str(r["product"]), int(round(float(r["bags"] or 0)))) for _, r in df.iterrows()]
    return out


# One matching key for sheet/catalogue names and Odoo names alike: odoo_tabs.base_name folds
# Odoo renames back to the catalogue spelling (product_aliases.csv — Odoo's "Lamora Sky Blue" →
# "LAMORA SKYE BLUE", "Lafemme Pink (Éclat)" → "LAFEMME PINK (E'CLAT)") and drops "[REJECT]";
# then everything but letters/digits is ignored.
def _key(name):
    return re.sub(r"[^A-Z0-9]", "", odoo_tabs.base_name(name))


def _keyed(d, merge):
    """Re-key an Odoo {name: value} dict by _key(), merging values of names that collapse together."""
    out = {}
    for k, v in (d or {}).items():
        kk = _key(k)
        out[kk] = merge(out[kk], v) if kk in out else v
    return out


def _odoo_colour(product_name, bag_type, fallback=""):
    """The colour as the product itself is named — the product name minus its bag type,
    e.g. LAFEMME RED (GARNET) → "Red (Garnet)", LOOP BP CN BLACK → "CN Black". The sheet's
    COLOUR column is only a family (Garnet and Mulberry are both "Red"), which merged
    distinct colours on the page. Uses Odoo's spelling (LAMORA SKYE BLUE → "Sky Blue")."""
    n, b = odoo_tabs.odoo_name(product_name), odoo_tabs.norm(bag_type)
    rest = n[len(b):].strip() if b and n.startswith(b + " ") else ""
    if not rest:
        return fallback
    return " ".join(t if t in _COLOUR_QUALIFIER_TOKENS or t.isdigit() else t.title() for t in rest.split())


_COLOUR_QUALIFIER_TOKENS = {"CN", "TT", "CROC"}   # edition/texture prefixes, kept upper case in a colour name


def match_odoo_bags(bag_type, odoo_list):
    """Sum Odoo bags whose product name is the new product's — matched by name
    prefix so 'AMORA' picks up 'AMORA …' variants without catching 'LAMORA'.
    Returns (bags, [matched Odoo names])."""
    b = str(bag_type).upper().strip()
    total, hits = 0, []
    for name, bags in odoo_list:
        p = str(name).upper().strip()
        # Odoo prepends an internal-reference code to full_product_name for some
        # variants, e.g. "[S_0] Lamora Sky Blue" — drop it before prefix-matching
        # so the variant isn't silently missed.
        p = re.sub(r"^\[[^\]]*\]\s*", "", p)
        if p == b or p.startswith(b + " ") or p.startswith(b + "-"):
            total += bags
            hits.append(name)
    return total, hits


def odoo_sales_window(start, end):
    """{UPPER(product name): {'kenya': units, 'outside': units}} for a date window,
    live from Odoo. Kenya = Kenya POS tills; outside = Sinza / Dar-es-Salaam /
    Uganda. None if Postgres is unreachable — so callers fall back to the sheet."""
    if start is None or end is None:
        return None
    try:
        from lib import db
    except Exception:
        return None
    ok, _ = db.check_connection()
    if not ok:
        return None
    sql = """
    SELECT UPPER(pt."name") AS pname,
           COALESCE(SUM(pl.qty) FILTER (WHERE lower(COALESCE(pc."name", '')) NOT IN ('sinza','dar-es-alam','uganda')), 0)::int AS kenya,
           COALESCE(SUM(pl.qty) FILTER (WHERE lower(COALESCE(pc."name", '')) IN ('sinza','dar-es-alam','uganda')), 0)::int AS outside
    FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    WHERE (p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date BETWEEN :s AND :e
      AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
      AND NOT COALESCE(pl.is_combo_line, false)   -- the combo line itself; the bags inside it
                                                  -- (sub_product_line) ARE counted as sales
    GROUP BY UPPER(pt."name")
    """
    df = db.run_query(sql, {"s": start.isoformat(), "e": end.isoformat()})
    if df is None:
        return None
    return {str(r["pname"]): {"kenya": int(r["kenya"] or 0), "outside": int(r["outside"] or 0)}
            for _, r in df.iterrows()}


def odoo_stock_kenya_outside():
    """({UPPER name: kenya on-hand}, {UPPER name: outside on-hand}) — live Odoo stock.
    Kenya = Kenya shop locations; outside = Sinza (Dar) + Uganda. ({}, {}) when
    Postgres is unreachable — callers then show 0 (the sheet is not read for stock)."""
    try:
        from lib import stock as _stock
    except Exception:                                        # noqa: BLE001
        return {}, {}
    return (_stock.odoo_stock_by_product("kenya"),
            _stock.odoo_stock_by_product("outside"))


# ── CUSTOM RANGE (docs/new-products.md › Custom range) ───────
# `python new_products.py 2026-09-01 2026-09-30` sets it, `python new_products.py clear` drops it;
# the Streamlit page's Custom-range picker writes the same np_custom_range.json.
from lib import custom_range as _custom_range
_custom_range.from_argv("new_products")
NP_CUSTOM = _custom_range.load("new_products")              # (from, to) or None
NP_CUSTOM_BLOCK = _custom_range.block("new_products")

# One month for every monthly figure on the page: today's month (lib/report_month), the month the targets are for.
from lib import report_month as _report_month
M_START, M_END = _report_month.live_month_window()


# ── FETCH ─────────────────────────────────────────────────────

def fetch_new_products_data():
    gc = get_gspread_client()
    sh = gc.open_by_key(SPREADSHEET_ID)

    # ── THE NEW PRODUCTS + THEIR TARGETS (no MONTHLY_TARGET sheet — docs/new-products.md) ──
    # The list = data/new_products.txt, in file order (lib/new_products_list) — the only source.
    # Target = the month's bag target from Odoo (lib/product_targets — docs/product-targets.md).
    # Sold is filled from Odoo just below (0 if Postgres is down).
    from lib import new_products_list, product_targets as _pt
    listed = new_products_list.names()
    if not listed:
        print("  WARNING: data/new_products.txt lists no bags — the New Products page will be empty.")
    targets = _pt.load_targets(M_START)
    if not targets:
        print("  WARNING: bag targets unavailable (product_targets CSV missing and Odoo down) — targets show 0.")
    missing = [n for n in listed if n not in targets]
    if targets and missing:
        print(f"  WARNING: no Odoo target for {', '.join(missing)} (no sales in the base period) — target 0.")
    print(f"  New products from new_products.txt: {', '.join(listed)}")

    # Category per bag type = its usual category in product_catalog.csv (was MONTHLY_TARGET col B).
    _cat_votes = {}
    for c in odoo_tabs.load_catalog():
        if c["bag"] and c["category"]:
            v = _cat_votes.setdefault(c["bag"].strip().upper(), {})
            v[c["category"]] = v.get(c["category"], 0) + 1
    category_lookup = {b: max(v, key=v.get) for b, v in _cat_votes.items()}   # bag_upper -> CATEGORY

    new_product_names = list(listed)
    product_targets   = [{"name": n, "target": targets.get(n, 0), "sold": 0, "remaining": targets.get(n, 0)}
                         for n in listed]                    # per-product {name, target, sold, remaining}
    total_target      = sum(p["target"] for p in product_targets)
    total_sales       = 0
    total_deficit     = total_target

    names_upper = {n.upper() for n in new_product_names}

    # ── SALES from Odoo (source of truth): this month's bags per product — the targets' month ──
    odoo_list = odoo_product_bags(M_START, M_END)
    if odoo_list is None:
        raise SystemExit("  ERROR: Odoo month sales couldn't be read — New Products not rebuilt, the last good page stays.")
    print(f"  Sales source          : Odoo ({M_START:%d %b} – {M_END:%d %b})")
    for p in product_targets:
        sold, hits = match_odoo_bags(p["name"], odoo_list)
        p["sold"]      = sold
        p["remaining"] = max(p["target"] - sold, 0)
        total_sales   += sold
        tag = ("← " + ", ".join(hits)) if hits else "(no Odoo match)"
        print(f"    - {p['name']:<16} {sold:>5} sold  {tag}")
    total_deficit = sum(p["remaining"] for p in product_targets)

    # ── LIFETIME sales (all-time, per product) ────────────────
    odoo_life = odoo_product_bags("2000-01-01", date.today().isoformat())
    for p in product_targets:
        p["lifetime"] = match_odoo_bags(p["name"], odoo_life)[0] if odoo_life is not None else None
    if odoo_life is None:
        warn("Lifetime sales couldn't be read from Odoo — Lifetime shows no figures this run.")
    else:
        print(f"  Lifetime sales source : Odoo (all-time) — total {sum(p['lifetime'] for p in product_targets):,}")

    print(f"  New products found    : {len(new_product_names)}")
    for name in new_product_names:
        print(f"    - {name}")

    # ── COLOUR ROWS: the catalogue's colours of the new products (lib/odoo_tabs.catalog_rows — labels only,
    # no sheet); sales / stock are filled from Odoo below and Odoo colours the catalogue lacks are added.
    cat_rows = [r for r in odoo_tabs.catalog_rows()[1:] if str(r[3]).strip().upper() in names_upper]

    ms_base = []   # colour-level rows; posts + stock merged in later
    for colour, _cat, product_name, bag_type in cat_rows:
        bag_type = str(bag_type).strip()
        ms_base.append({
            "colour":       _odoo_colour(product_name, bag_type, str(colour).strip()),
            "category":     category_lookup.get(bag_type.upper(), ''),
            "productName":  str(product_name).strip(),
            "bagType":      bag_type,
            "kenyaSales":   0,
            "outsideKenya": 0,
            "mpostKenya":   0,
            "mpostOutside": 0,
            "sKenya":       0,
            "sOutside":     0,
            "sRestock":     0
        })

    # ── MONTHLY_MARKETING_POST ────────────────────────────────
    # product-level lookup to merge into monthly rows
    # col C (idx 2) = PRODUCT NAME, col D (idx 3) = BAG TYPE
    # col E (idx 4) = KENYA posts, col H (idx 7) = OUTSIDE KENYA posts
    # Keyed by PRODUCT NAME: the old (bag type, colour family) key handed every product in a
    # family the family's combined posts (Lafemme Garnet + Mulberry each showed both).

    mmp_rows = marketing_posts.read(sh, "MONTHLY_MARKETING_POST")

    def _post_lookup(rows):
        out = {}   # _key(product name) -> {kenya, outsideKenya}
        for row in rows[1:]:
            if len(row) < 4:
                continue
            bag_type, name = str(row[3]).strip(), str(row[2]).strip()
            if not bag_type or not name or bag_type.upper() in ("SUM TOTAL", "TOTAL", "GRAND TOTAL"):
                continue
            p = out.setdefault(_key(name), {"kenya": 0, "outsideKenya": 0})
            p["kenya"]        += safe_int(row[4]) if len(row) > 4 else 0
            p["outsideKenya"] += safe_int(row[7]) if len(row) > 7 else 0
        return out

    mpost_lookup = _post_lookup(mmp_rows)

    # ── STOCK: LIVE Odoo on-hand ONLY (the STOCK_LEVELS sheet is not read) ──
    # sKenya / sOutside are set from live Odoo stock further below (odoo_stock_kenya_outside).
    # sRestock = live Odoo on-hand at CBD/Stock (the store that restocks the shops).

    # Merge posts into each monthly colour-level row (stock is applied later, from Odoo)
    for r in ms_base:
        post = mpost_lookup.get(_key(r["productName"]), {"kenya": 0, "outsideKenya": 0})
        r["mpostKenya"]   = post["kenya"]
        r["mpostOutside"] = post["outsideKenya"]

    # Posts with no colour (marketing logs only the bag type's TOTAL from Sep 2026 — lib/marketing_posts):
    # one "<BAG> (all colours)" row per bag with those posts and no sales, so bag and page totals are right
    # and no colour is credited with posts it didn't get (user, 16 Oct 2026).
    def _bag_post_rows(rows, kind):
        out = []
        for row in rows[1:]:
            if not marketing_posts.is_bag_level(row):
                continue
            ke, ot = safe_int(row[4]) if len(row) > 4 else 0, safe_int(row[7]) if len(row) > 7 else 0
            if not (ke or ot):
                continue
            bt = str(row[3]).strip()
            r = {"colour": "All colours", "category": category_lookup.get(bt.upper(), "") or str(row[1]).strip(),
                 "productName": f"{bt} (all colours)", "bagType": bt, "sKenya": 0, "sOutside": 0, "sRestock": 0}
            if kind == "m":
                r.update({"kenyaSales": 0, "outsideKenya": 0, "mpostKenya": ke, "mpostOutside": ot})
            else:
                r.update({"weeklySales": 0, "wpostKenya": ke, "wpostOutside": ot})
            out.append(r)
        return out

    ms_base += _bag_post_rows(mmp_rows, "m")
    monthly_combined = ms_base

    # ── WEEKLY_MARKETING_POST ─────────────────────────────────
    # col C (idx 2) = PRODUCT NAME, col D (idx 3) = BAG TYPE
    # col E (idx 4) = KENYA posts, col H (idx 7) = OUTSIDE KENYA posts — keyed by product name

    wmp_rows = marketing_posts.read(sh, "WEEKLY_MARKETING_POST")

    wpost_lookup = _post_lookup(wmp_rows)

    weekly_combined = []
    for colour, category, product_name, bag_type in cat_rows:
        post = wpost_lookup.get(_key(product_name), {"kenya": 0, "outsideKenya": 0})
        weekly_combined.append({
            "colour":       _odoo_colour(product_name, bag_type, str(colour).strip()),
            "category":     str(category).strip(),
            "productName":  str(product_name).strip(),
            "bagType":      str(bag_type).strip(),
            "weeklySales":  0,    # set from Odoo below
            "wpostKenya":   post["kenya"],
            "wpostOutside": post["outsideKenya"],
            "sKenya":       0,    # set from live Odoo stock below
            "sOutside":     0,    # set from live Odoo stock below
            "sRestock":     0     # set from live Odoo CBD/Stock below
        })

    weekly_combined += _bag_post_rows(wmp_rows, "w")

    # ── Sales from Odoo — the single source of truth for EVERY sales figure ──
    # Replace the sheet's colour-level sales with live Odoo POS sales, split
    # Kenya tills (Kenya) vs Sinza / Dar-es-Salaam / Uganda (outside). Matched to
    # each row by _key(product name) — aliases applied, Odoo names that fold together
    # summed. Falls back to the sheet only if Postgres is unreachable.
    _add_units = lambda a, b: {"kenya": a["kenya"] + b["kenya"], "outside": a["outside"] + b["outside"]}
    _add_qty   = lambda a, b: a + b

    # ── STOCK from Odoo — LIVE on-hand ONLY (the STOCK_LEVELS sheet is not read) ──
    # sKenya = Kenya shop on-hand, sOutside = Sinza(Dar)+Uganda on-hand, matched to each
    # colour-level row by product name (exact upper, then alphanumeric-normalised — the
    # same matching the sales merge uses). A row Odoo has no on-hand for — or an
    # unreachable DB — shows 0; the sheet is never a fallback. sRestock = on-hand at the
    # CBD/Stock location (lib/stock.RESTOCK_LOCATION).
    _sk_odoo, _so_odoo = odoo_stock_kenya_outside()
    _skn = _keyed(_sk_odoo, _add_qty)
    _son = _keyed(_so_odoo, _add_qty)
    try:
        from lib import stock as _stock
        _sr_odoo = _stock.odoo_stock_at_location()
    except Exception:                                        # noqa: BLE001
        _sr_odoo = {}
    _srn = _keyed(_sr_odoo, _add_qty)

    def _apply_stock(rows):
        for r in rows:
            k = _key(r["productName"])
            r["sKenya"]   = int(_skn.get(k, 0))
            r["sOutside"] = int(_son.get(k, 0))
            r["sRestock"] = int(_srn.get(k, 0))
    _apply_stock(ms_base)
    _apply_stock(weekly_combined)
    if _sk_odoo or _so_odoo:
        print("  Stock source          : Odoo (live on-hand; restock = CBD/Stock, no sheet)")
    else:
        warn("Stock couldn't be read from Odoo — stock shows 0.")

    _odoo_m = odoo_sales_window(M_START, M_END)
    if _odoo_m is None:
        raise SystemExit("  ERROR: Odoo colour sales couldn't be read — New Products not rebuilt, the last good page stays.")
    _mn = _keyed(_odoo_m, _add_units)
    for r in ms_base:
        s = _mn.get(_key(r["productName"]))
        r["kenyaSales"]   = s["kenya"]   if s else 0
        r["outsideKenya"] = s["outside"] if s else 0
    print("  Monthly sales source  : Odoo (Kenya tills vs outside)")

    # Weekly = the current Sun-Sat week, to date
    _today   = date.today()
    _wk_start = _today - timedelta(days=(_today.weekday() + 1) % 7)
    _odoo_w  = odoo_sales_window(_wk_start, _today)
    if _odoo_w is None:
        warn("This week's colour sales couldn't be read from Odoo — they show 0.")
    else:
        _wn = _keyed(_odoo_w, _add_units)
        for r in weekly_combined:
            s = _wn.get(_key(r["productName"]))
            r["weeklySales"] = (s["kenya"] + s["outside"]) if s else 0   # Kenya + outside, like last week
        print("  Weekly sales source   : Odoo (Kenya + outside, this week to date)")

    # Last COMPLETE Sun-Sat week — for the "last week's performance" hover, useful in
    # early-week (Mon-Wed) presentations when this week's numbers are still thin.
    _lw_end   = _wk_start - timedelta(days=1)          # Saturday before this week
    _lw_start = _lw_end - timedelta(days=6)            # that week's Sunday
    _odoo_lw  = odoo_sales_window(_lw_start, _lw_end)
    if _odoo_lw is None:
        warn("Last week's colour sales couldn't be read from Odoo — they show 0.")
    else:
        _lwn = _keyed(_odoo_lw, _add_units)
        for r in weekly_combined:
            s = _lwn.get(_key(r["productName"]))
            r["lastWeekKenya"]   = (s["kenya"] if s else 0)
            r["lastWeekOutside"] = (s["outside"] if s else 0)
        print("  Last-week sales source: Odoo (previous Sun-Sat week)")

    # Custom range (when one is set) — same per-colour rules, any From – To window.
    _odoo_c = odoo_sales_window(*NP_CUSTOM) if NP_CUSTOM else None
    if _odoo_c is not None:
        _cn = _keyed(_odoo_c, _add_units)
        for r in weekly_combined:
            s = _cn.get(_key(r["productName"]))
            r["customKenya"]   = (s["kenya"] if s else 0)
            r["customOutside"] = (s["outside"] if s else 0)
        print(f"  Custom-range sales    : Odoo ({NP_CUSTOM_BLOCK['label']})")

    # ── Capture EVERY Odoo colour variant of the new products ────────────────────────────
    # The catalogue only lists the colours someone typed; Odoo is the source of truth for what
    # actually sold. Any Odoo variant of a tracked new product that has NO matching sheet row
    # (e.g. "Zula Black 018") is added here as its own colour row with its live Odoo sales /
    # last-week / stock, so no colour is missed. Combos ("+") and rejects ("[REJECT]") are not
    # colour variants and are skipped. (The bag-type totals already include these via prefix
    # match; this only completes the per-colour breakdown.)
    _bts = sorted(names_upper, key=len, reverse=True)          # new-product bag types
    _sib = {}                                                  # bagType_upper -> (display, category)
    for r in ms_base + weekly_combined:
        _btk = str(r["bagType"]).upper().strip()
        _sib.setdefault(_btk, (str(r["bagType"]).strip(), r.get("category", "")))
    _have = {_key(r["productName"]) for r in ms_base}
    _have |= {_key(r["productName"]) for r in weekly_combined}
    _names = set()
    for _src in ((_odoo_m or {}), (_odoo_w or {}), (_odoo_lw or {}), (_odoo_c or {}), _sk_odoo, _so_odoo):
        _names |= set(_src.keys())
    # …plus every ACTIVE sellable Odoo colour, even with no sale or shop stock yet (a colour
    # sitting only in the warehouse — e.g. Amora Orange — is still one of its colours).
    try:
        from lib import db as _db
        _cat_df = _db.run_query_cached(
            """SELECT DISTINCT UPPER(pt."name") AS n FROM product_template pt
               WHERE pt.active AND pt.sale_ok AND pt.available_in_pos AND pt."name" NOT LIKE '%+%'""",
            {}, ttl_min=60)
        if _cat_df is not None:
            _names |= set(_cat_df["n"])
    except Exception as _e:                              # noqa: BLE001 — sold/stocked colours still show
        print(f"  Odoo colour list unavailable ({_e}) — only sold / stocked colours listed")
    _mn_  = _keyed(_odoo_m,  _add_units)
    _wn_  = _keyed(_odoo_w,  _add_units)
    _lwn_ = _keyed(_odoo_lw, _add_units)
    _cn_  = _keyed(_odoo_c,  _add_units) if _odoo_c is not None else {}
    def _bt_of(u):
        for _bt in _bts:
            if u == _bt or u.startswith(_bt + " "):
                return _bt
        return None
    _added = 0
    for _nm in sorted(_names):
        _u = str(_nm).upper().strip()
        if "+" in _u or "[REJECT]" in _u:
            continue
        _bt = _bt_of(_u)
        _k = _key(_u)
        if not _bt or _k in _have:
            continue
        _btd, _cat = _sib.get(_bt, (_bt.title(), ""))
        _colour = _odoo_colour(_u, _bt, "—")
        _m  = _mn_.get(_k) or {}
        _w  = _wn_.get(_k) or {}
        _lw = _lwn_.get(_k) or {}
        _c  = _cn_.get(_k) or {}
        _sk = int(_skn.get(_k, 0))
        _so = int(_son.get(_k, 0))
        _sr = int(_srn.get(_k, 0))
        ms_base.append({"colour": _colour, "category": _cat, "productName": str(_nm).title(),
                        "bagType": _btd, "kenyaSales": _m.get("kenya", 0), "outsideKenya": _m.get("outside", 0),
                        "mpostKenya": 0, "mpostOutside": 0, "sKenya": _sk, "sOutside": _so, "sRestock": _sr})
        weekly_combined.append({"colour": _colour, "category": _cat, "productName": str(_nm).title(),
                        "bagType": _btd, "weeklySales": _w.get("kenya", 0) + _w.get("outside", 0), "wpostKenya": 0, "wpostOutside": 0,
                        "sKenya": _sk, "sOutside": _so, "sRestock": _sr,
                        "lastWeekKenya": _lw.get("kenya", 0), "lastWeekOutside": _lw.get("outside", 0),
                        **({"customKenya": _c.get("kenya", 0), "customOutside": _c.get("outside", 0)}
                           if _odoo_c is not None else {})})
        _have.add(_k)
        _added += 1
    if _added:
        print("  Colour variants added : %d Odoo colour(s) missing from the catalogue" % _added)

    monthly_combined = [r for r in ms_base         if r["bagType"].upper() in names_upper]
    weekly_combined  = [r for r in weekly_combined if r["bagType"].upper() in names_upper]

    return (new_product_names, total_target, total_sales, total_deficit,
            monthly_combined, weekly_combined, product_targets)


# ── RUN ───────────────────────────────────────────────────────

print("Fetching data from Google Sheets...")
(new_product_names, total_target, total_sales, total_deficit,
 monthly_combined, weekly_combined, product_targets) = fetch_new_products_data()

product_count    = len(new_product_names)
sales_pct        = (total_sales / total_target * 100) if total_target else 0
monthly_kenya    = sum(r["kenyaSales"]   for r in monthly_combined)
monthly_outside  = sum(r["outsideKenya"] for r in monthly_combined)
mpost_kenya      = sum(r["mpostKenya"]   for r in monthly_combined)
mpost_outside    = sum(r["mpostOutside"] for r in monthly_combined)
weekly_total     = sum(r["weeklySales"]  for r in weekly_combined)
wpost_kenya      = sum(r["wpostKenya"]   for r in weekly_combined)
wpost_outside    = sum(r["wpostOutside"] for r in weekly_combined)
last_week_kenya   = sum(r.get("lastWeekKenya", 0)   for r in weekly_combined)
last_week_outside = sum(r.get("lastWeekOutside", 0) for r in weekly_combined)
last_week_total   = last_week_kenya + last_week_outside
w_skenya         = sum(r["sKenya"]       for r in weekly_combined)
w_soutside       = sum(r["sOutside"]     for r in weekly_combined)
w_srestock       = sum(r["sRestock"]     for r in weekly_combined)


# ── WEEKLY POSTS SNAPSHOT ─────────────────────────────────────
# Record each Sun–Sat week's Weekly Sales Total / Kenya Posts / Outside
# Posts so the dashboard can track Week 1 → the latest week.
WEEKLY_POSTS_HISTORY = paths.data("new_products_weekly_history.json")

def _np_week_start(d):
    return d - timedelta(days=(d.weekday() + 1) % 7)

def _np_perfect_week_index(d):
    """Ordinal among the month's perfect weeks (>=5 days in month), so the first
    FULL week is Week 1 (the opening partial week is not counted here — posts
    tracking only begins on the first full week).
    (e.g. Jul 5–11 = Wk 1, Jul 12–18 = Wk 2, Jul 19–25 = Wk 3, ...)"""
    year, month = d.year, d.month
    ms = date(year, month, 1)
    me = (date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)) - timedelta(days=1)
    ws = ms - timedelta(days=(ms.weekday() + 1) % 7)
    target = _np_week_start(d)
    idx = 0
    while ws <= me:
        days_in = sum(1 for i in range(7)
                      if (ws + timedelta(days=i)).year == year
                      and (ws + timedelta(days=i)).month == month)
        if days_in >= 5:
            idx += 1
        if ws == target:
            return idx if days_in >= 5 else 0
        ws += timedelta(days=7)
    return idx

def _np_week_bags(ws, we):
    """New-product bags sold (Kenya + outside) in [ws, we] — the same counting as the
    last-week figure, so a week reads the same in the table, chart and popups. None if
    Odoo is unreachable."""
    odoo = odoo_sales_window(ws, we)
    if odoo is None:
        return None
    n = _keyed(odoo, lambda a, b: {"kenya": a["kenya"] + b["kenya"], "outside": a["outside"] + b["outside"]})
    tot = 0
    for r in weekly_combined:                        # new-product colour rows only
        v = n.get(_key(r["productName"]))
        tot += (v["kenya"] + v["outside"]) if v else 0
    return tot


def update_np_weekly_history():
    """Snapshot each Sun–Sat week (sales, Kenya/Outside posts) into new_products_weekly_history.json.

    This month's weeks are RECALCULATED from Odoo on every run (Kenya + outside), so a week's
    bags/% always match the live last-week figure — nothing frozen mid-week. Posts follow the
    posting rule: WEEKLY_MARKETING_POST (read now) is the LAST COMPLETE week's posting work, so
    it is written to that week; the current week carries 0 posts. The month is the page's (M_START,
    the targets' month): on the 1st the new month's weeks start and last month's stay as stored."""
    today = date.today()
    cur_ws = _np_week_start(today)
    last_ws = cur_ws - timedelta(days=7)
    ref = min(today, M_END)
    weeks = []
    if os.path.exists(WEEKLY_POSTS_HISTORY):
        try:
            with open(WEEKLY_POSTS_HISTORY, encoding="utf-8") as f:
                weeks = json.load(f).get("weeks", [])
        except (ValueError, OSError) as e:
            warn(f"Weekly history unreadable ({e}) — started again.")
            weeks = []
    by_ws = {w.get("weekStart"): w for w in weeks}

    def _row(ws):
        return by_ws.setdefault(ws.isoformat(), {"weekStart": ws.isoformat(), "month": ws.strftime("%b"),
                                                 "weeklyTotal": 0, "kenyaPosts": 0, "outsidePosts": 0})

    # The week the run belongs to (ref = today) and the week the posting sheet describes.
    _row(_np_week_start(ref))["month"] = ref.strftime("%b")
    lw = _row(last_ws)
    lw["kenyaPosts"], lw["outsidePosts"] = wpost_kenya, wpost_outside
    if cur_ws.isoformat() in by_ws:
        by_ws[cur_ws.isoformat()]["kenyaPosts"] = by_ws[cur_ws.isoformat()]["outsidePosts"] = 0

    weeks = sorted(by_ws.values(), key=lambda w: w.get("weekStart", ""))[-16:]
    cur_month = ref.strftime("%b")
    for w in weeks:
        try:
            _wd = date.fromisoformat(w["weekStart"])
            # A week that starts in the previous month but belongs to this one (Aug 30 → Sep) is
            # numbered within the month it's attributed to, via its last day.
            _idx_day = _wd if _wd.strftime("%b") == w.get("month") else _wd + timedelta(days=6)
            wi = _np_perfect_week_index(_idx_day)
            w["label"] = ("Wk " + str(wi)) if wi else "Partial"
            live = w.get("month") == cur_month and _wd >= today - timedelta(days=45)
            if live:                                   # this month: recompute from Odoo
                bags = _np_week_bags(_wd, min(_wd + timedelta(days=6), today))
                if bags is not None:
                    w["weeklyTotal"] = bags
            if live or w.get("pct") is None:
                _wcw = new_products_list.complete_weeks(_idx_day)
                _wtgt = round(total_target / _wcw) if _wcw else 0
                w["pct"] = round(safe_int(w.get("weeklyTotal")) / _wtgt * 100, 2) if _wtgt else 0
        except Exception as e:                         # noqa: BLE001 — keep the stored figures for that week
            warn(f"Week of {w.get('weekStart')} not recalculated ({e}) — its stored figures are shown.")
    paths.write_atomic(WEEKLY_POSTS_HISTORY, json.dumps({"weeks": weeks}, indent=2, ensure_ascii=False))
    return weeks

np_weekly_history = update_np_weekly_history()

# Weekly target = new-product monthly target ÷ perfect weeks in the month
np_complete_weeks   = new_products_list.complete_weeks(M_START)
weekly_target       = round(total_target / np_complete_weeks) if np_complete_weeks else 0
weekly_sales_pct    = (weekly_total / weekly_target * 100) if weekly_target else 0

# ── OUT OF STOCK — CALL BACK (WhatsApp Monitoring) ────────────
# Distinct people who asked for each new product while it was out of stock, per shop. Same
# prefix rule as match_odoo_bags (shades stay under their product; "[S_0]" codes dropped);
# longest product name wins so "LOOP BP" never steals a longer sibling's requests.
_np_names = sorted({str(p["name"]).upper().strip() for p in product_targets}, key=len, reverse=True)


def _np_oos_key(name):
    n = re.sub(r"^\[[^\]]*\]\s*", "", str(name).upper().strip())
    for b in _np_names:
        if n == b or n.startswith(b + " ") or n.startswith(b + "-"):
            return b
    return None


_np_oos_colour = lambda n: _odoo_colour(n, _np_oos_key(n) or "")      # exact colour, shades kept
_np_oos_rows = oos_callbacks.load_rows()
np_oos = oos_callbacks.aggregate(_np_oos_rows, key_fn=_np_oos_key, colour_fn=_np_oos_colour, custom=NP_CUSTOM)
# each shop's live on-hand + "call now" (still waiting, bag / colour in stock where they asked)
oos_callbacks.attach_stock(np_oos, _np_oos_key, _np_oos_colour, rows=_np_oos_rows, custom=NP_CUSTOM)
print(f"  OOS call-backs        : {sum(v['total'] for v in np_oos.get('lifetime', {}).values())} people asked (lifetime) "
      f"for {len(np_oos.get('lifetime', {}))} of {len(_np_names)} new products")


# ── SALES BY SHOP (new product × shop table — docs/new-products.md › Sales by Shop) ──
SHOP_CODES, _TILL_CODE = new_products_list.SHOP_CODES, new_products_list.TILL_CODE
SHOP_SALES_SQL = """
SELECT pt."name" AS product, lower(COALESCE(pc."name", '')) AS till, SUM(pl.qty) AS q
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id LEFT JOIN pos_config pc ON ps.config_id = pc.id
JOIN product_product pp ON pp.id = pl.product_id JOIN product_template pt ON pt.id = pp.product_tmpl_id
LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
WHERE p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
  AND (p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date BETWEEN :s AND :e
  AND pt."name" NOT LIKE '%+%' AND COALESCE(pcat."name", '') NOT ILIKE '%Pos%'
  AND lower(COALESCE(pc."name", '')) <> 'staff pos'
GROUP BY 1, 2
"""
# Corporate sells through the Corporate app, a channel like a till (not a bulk order): its bags paid in the period
# by product (sql/corporate_bag_lines.sql — the Sales card's rule, money received on the payment date) are CORP.
def shop_sales(names, start, end):
    """({PRODUCT: {SHOP CODE: units}}, {PRODUCT: {SHOP CODE: [[colour, units], …]}}) for the new
    products over [start, end] — every till but Staff POS, plus the Corporate app as CORP. The
    colour list (high → low, exact colour as named — no family fold) feeds the cell hover."""
    from lib import db, queries
    order = sorted(names, key=len, reverse=True)
    out = {n: {} for n in names}
    cols = {n: {} for n in names}
    params = {"s": start.isoformat(), "e": end.isoformat()}
    rows = []                                             # (product, shop code, units)
    df = db.run_query(SHOP_SALES_SQL, params)
    if df is None:
        raise RuntimeError("Odoo till sales by shop couldn't be read")
    for r in df.itertuples():
        rows.append((r.product, _TILL_CODE.get(str(r.till), "OTH"), float(r.q)))
    df = db.run_query(queries.CORPORATE_BAG_LINES, {"start_date": params["s"], "end_date": params["e"]})
    if df is None:
        warn(f"Corporate app sales couldn't be read for {start:%d %b} – {end:%d %b} — CORP shows 0.")
    for r in (df.itertuples() if df is not None else []):
        if float(r.bags or 0):
            rows.append((r.product, "CORP", float(r.bags)))
    for product, code, q in rows:
        u = re.sub(r"^\[[^\]]*\]\s*", "", str(product).upper().strip())
        n = next((x for x in order if u == x or u.startswith(x + " ") or u.startswith(x + "-")), None)
        if not n:
            continue
        q = int(round(q))
        out[n][code] = out[n].get(code, 0) + q
        c = _odoo_colour(u, n, "No colour") or "No colour"
        cc = cols[n].setdefault(code, {})
        cc[c] = cc.get(c, 0) + q
    colours = {n: {code: sorted(([c, q] for c, q in cc.items() if q), key=lambda x: (-x[1], x[0]))
                   for code, cc in by.items()} for n, by in cols.items()}
    return out, colours


try:
    _np_shop_names = [str(p["name"]).upper().strip() for p in product_targets]
    _today = date.today()
    _win = oos_callbacks.windows(_today)
    shop_sales_data = {}
    for _per, (_s, _e) in (("weekly", _win["weekly"]), ("lastweek", _win["lastweek"]), ("monthly", _win["monthly"]),
                           ("lifetime", (date(2000, 1, 1), _today))) + ((("custom", NP_CUSTOM),) if NP_CUSTOM else ()):
        _e = min(_e, _today)
        shop_sales_data[_per] = {"shops": [c for c, _ in SHOP_CODES] + ["CORP"],
                                 "window": ("All time" if _per == "lifetime"
                                            else NP_CUSTOM_BLOCK["label"] if _per == "custom"
                                            else f"{_s.strftime('%d %b')} – {_e.strftime('%d %b')}"),
                                 }
        shop_sales_data[_per]["rows"], shop_sales_data[_per]["colours"] = shop_sales(_np_shop_names, _s, _e)
    _lw = shop_sales_data["lastweek"]["rows"]
    print(f"  Sales by shop (last week): {sum(sum(v.values()) for v in _lw.values())} bags across {len(_lw)} new products")
except Exception as _err:                                     # noqa: BLE001 — the table just hides
    warn(f"Sales by shop unavailable ({_err}).")
    shop_sales_data = {}


# ── WHY DID WE MOVE? (new products only — docs/new-products.md › Why did we move?) ──
# Current Performance's waterfall (lib/why_moved.py) counting only the new-product bags: same weeks,
# regions, Corporate app and bulk rule. A product counts when its name is a listed bag or starts with
# one ("LAFEMME PINK (E'CLAT)" → LAFEMME), the Sales by Shop rule.
try:
    from lib import why_moved as _wm
    _np_match_order = sorted({str(p["name"]).upper().strip() for p in product_targets}, key=len, reverse=True)

    def _is_np(u):
        return any(u == x or u.startswith(x + " ") or u.startswith(x + "-") for x in _np_match_order)

    np_why_moved = _wm.build(_is_np) if _np_match_order else None
    if np_why_moved and np_why_moved.get("weeks"):
        _w = np_why_moved["weeks"]
        print(f"  Why did we move (NP) : {len(_w)} weeks, latest {_w[-1]['label']} "
              f"{sum(r[2] for r in _w[-1]['rows'])} bags")
except Exception as _err:                                     # noqa: BLE001 — the waterfall just hides
    print(f"  Why did we move (NP) unavailable ({_err})")
    np_why_moved = None


# ── RUNWAY BAGS (bag types first created in Odoo in the last 30 days — docs/new-products.md › Runway bags) ──
try:
    from lib import runway_bags
    np_runway = runway_bags.build(oos_callbacks.windows(date.today(), custom=NP_CUSTOM))
    print(f"  Runway bags           : {len(np_runway['bags'])} types — "
          f"{sum(np_runway['sold'].get('monthly', {}).values())} sold this month "
          f"({', '.join(b['name'] for b in np_runway['bags'])})")
except Exception as _err:                                     # noqa: BLE001 — the section just hides
    print(f"  Runway bags unavailable ({_err})")
    np_runway = {"days": 30, "bags": [], "sold": {}}


# ── INJECT INTO HTML ──────────────────────────────────────────

inline_script = (
    "<!-- NEW_PROD_DATA_START -->\n"
    "<script>\n"
    "const NP = {\n"
    f'  productCount:    {product_count},\n'
    f'  totalTarget:     "{fmt_int(total_target)}",\n'
    f'  totalSales:      "{fmt_int(total_sales)}",\n'
    f'  totalDeficit:    "{fmt_int(total_deficit)}",\n'
    f'  salesPct:        "{fmt_pct(sales_pct)}",\n'
    f'  monthlyKenya:    "{fmt_int(monthly_kenya)}",\n'
    f'  monthlyOutside:  "{fmt_int(monthly_outside)}",\n'
    f'  mpostKenya:      "{fmt_int(mpost_kenya)}",\n'
    f'  mpostOutside:    "{fmt_int(mpost_outside)}",\n'
    f'  productTargets:  {json.dumps(product_targets, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  weeklyTotal:     "{fmt_int(weekly_total)}",\n'
    f'  weeklyTarget:    "{fmt_int(weekly_target)}",\n'
    f'  weeklySalesPct:  "{fmt_pct(weekly_sales_pct)}",\n'
    f'  lastWeekTotal:   "{fmt_int(last_week_total)}",\n'
    f'  lastWeekKenya:   "{fmt_int(last_week_kenya)}",\n'
    f'  lastWeekOutside: "{fmt_int(last_week_outside)}",\n'
    f'  lastWeekPct:     "{fmt_pct((last_week_total / weekly_target * 100) if weekly_target else 0)}",\n'
    f'  perfectWeeks:    {np_complete_weeks},\n'
    f'  wpostKenya:      "{fmt_int(wpost_kenya)}",\n'
    f'  wpostOutside:    "{fmt_int(wpost_outside)}",\n'
    f'  wSKenya:         "{fmt_int(w_skenya)}",\n'
    f'  wSOutside:       "{fmt_int(w_soutside)}",\n'
    f'  wSRestock:       "{fmt_int(w_srestock)}",\n'
    f'  productNames:    {json.dumps(new_product_names, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  monthlyCombined: {json.dumps(monthly_combined, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  weeklyCombined:  {json.dumps(weekly_combined, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  weeklyPostsHistory: {json.dumps(np_weekly_history, separators=(",", ":"))},\n'
    f'  oos:          {json.dumps(np_oos, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  shopSales:    {json.dumps(shop_sales_data, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  runway:       {json.dumps(np_runway, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  whyMoved:     {json.dumps(np_why_moved, ensure_ascii=False, separators=(",", ":"))},\n'
    f'  month:        {json.dumps(M_START.strftime("%Y-%m"))},\n'
    f'  warning:      {json.dumps(" ".join(NP_WARNINGS), ensure_ascii=False)},\n'
    f'  custom:       {json.dumps(NP_CUSTOM_BLOCK, ensure_ascii=False)}\n'
    "};\n"
    "</script>\n"
    "<!-- NEW_PROD_DATA_END -->"
)
# A "</" inside the JSON (e.g. a product name) would close the <script> early — escape it in the data part only.
_np_head, _np_tail = "<!-- NEW_PROD_DATA_START -->\n<script>\n", "</script>\n<!-- NEW_PROD_DATA_END -->"
inline_script = _np_head + inline_script[len(_np_head):-len(_np_tail)].replace("</", "<\\/") + _np_tail

html_path = paths.html("new_products.html")

with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

html = re.sub(
    r"<!-- NEW_PROD_DATA_START -->.*?<!-- NEW_PROD_DATA_END -->",
    lambda _m: inline_script,   # a function, so backslashes in the JSON (\n, \u00e9) are not re-processed
    html,
    flags=re.DOTALL
)

paths.write_atomic(html_path, html)

if not os.environ.get("DENRI_LAUNCHER"):
    webbrowser.open_new_tab(pathlib.Path(html_path).as_uri())

print("new_products.html updated.")
print(f"  Total Target           : {fmt_int(total_target)}")
print(f"  Total Sales            : {fmt_int(total_sales)}")
print(f"  Total Deficit          : {fmt_int(total_deficit)}")
print(f"  Sales % Achieved       : {fmt_pct(sales_pct)}")
print(f"  Monthly combined rows  : {len(monthly_combined)}")
print(f"  Monthly Kenya sales    : {fmt_int(monthly_kenya)}")
print(f"  Monthly Outside Kenya  : {fmt_int(monthly_outside)}")
print(f"  Monthly posts (Kenya)  : {fmt_int(mpost_kenya)}")
print(f"  Monthly posts (Out)    : {fmt_int(mpost_outside)}")
print(f"  Weekly combined rows   : {len(weekly_combined)}")
print(f"  Weekly sales total     : {fmt_int(weekly_total)}")
print(f"  Weekly posts (Kenya)   : {fmt_int(wpost_kenya)}")
print(f"  Weekly posts (Out)     : {fmt_int(wpost_outside)}")
