"""
timed_offers.py
─────────────────────────────────────────────────────────────────
Timed-offer campaign report (Kenya).

  • Offers : from Nov 2026 the deals recorded in Odoo (POS Requests → Deals, lib/odoo_deals), grouped into
             campaigns (odoo_deals.campaigns). Older months: timed_offers_config.json (market, startDate,
             endDate, bags[]), kept only as that fallback and as the history of October's offers.
  • Sales  : LIVE from Odoo POS, net of returns, Kenya-time days. An Odoo campaign counts exactly the lines
             on its deals (till × product × Kenya day — odoo_deals.deals_on, the rule Bags on Offer uses too);
             its "before" figures are the same products at the same tills on days they were on no deal.
             A config offer counts its bags (name prefix) at its tills over startDate..endDate.
             Combo wrappers / delivery / customisation / straps / samples /
             POS-category lines are excluded (same rules as Total Sales).
  • Posting: Kenya posts per bag type from marketing's daily posting sheets, over the
             offer day(s) plus the 3 days before (POST_LEAD_DAYS).

Injects the campaign payload (const TO) into timed_offers.html between the
<!-- TIMED_DATA_START --> / <!-- TIMED_DATA_END --> markers.
─────────────────────────────────────────────────────────────────
"""

import re, os, json, webbrowser, pathlib, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # project root → lib/
from lib import paths
from lib import marketing_posts
from lib import colours as _colours      # colour families (bag_names.csv)
from lib import db, odoo_deals, pos_lines
from datetime import date, timedelta

# TTL disk-cache windows (minutes) for the slow Odoo lookups — a manual Refresh sets
# DENRI_FORCE_FRESH=1 to bypass and repopulate. Sales move intraday (short TTL); list/
# pricelist prices are near-static metadata (long TTL) and were the per-bag round-trip cost.
ODOO_CACHE_MIN = 30      # POS sales scans (window, daily, per-bag value, price averages)
META_CACHE_MIN = 720     # list_price / pricelist per-bag lookups (rarely change)
# A single POS line of this many units or more is a bulk / corporate order (walk-ins buy 1–2) — lib/pos_lines.
# It still counts in Sold, but it's flagged and taken out of the lift — one 440-unit Fabela
# order on 5 Oct 2026 made Fabela's lift read −61% when walk-in pace actually rose ~+71%.
BULK_LINE_QTY = pos_lines.BULK_UNITS
_KD = odoo_deals.ke_date("p")            # the order's Kenya-time day (date_order is UTC)


def _q(sql, params, ttl=None, what="sales"):
    """A required Odoo read: stop the build (page left as it was) rather than publish zeros."""
    df = db.run_query_snap(sql, params, ttl_min=ttl or ODOO_CACHE_MIN)
    if df is None:
        raise SystemExit(f"timed_offers: Odoo {what} could not be read — timed_offers.html left unchanged.")
    return df


# ── HELPERS ───────────────────────────────────────────────────

def safe_int(val):
    try:
        return int(float(str(val).replace(",", "")))
    except (ValueError, TypeError):
        return 0

def fmt_int(n):
    return f"{n:,}"


# ── CONFIG ────────────────────────────────────────────────────

CONFIG_FILE = paths.data("timed_offers_config.json")

def _bags_from_file(fname):
    """Bag list from a repo CSV's 'BAG TYPE' column — unique, order-preserving. Lets an offer
    set "bagsFrom" (e.g. the Kitengela Rejects tracker → reject_stock.csv) so it stays in sync
    with that list instead of hand-listing bags."""
    path = paths.data(str(fname).strip())
    try:
        import csv as _csv
        seen, out = set(), []
        with open(path, encoding="utf-8-sig") as f:
            for row in _csv.DictReader(f):
                b = (row.get("BAG TYPE") or row.get("Bag Type") or row.get("bag") or "").strip()
                if b and b.upper() not in seen:
                    seen.add(b.upper()); out.append(b)
        return out
    except OSError as ex:
        print(f"  bagsFrom {fname}: {ex}")
        return []


def _norm_offer(raw):
    """Normalise one offer dict into the canonical shape."""
    o = {"name": "", "market": "Kenya", "startDate": "", "endDate": "",
         "bags": [], "prices": {}, "shops": [], "bagsFrom": ""}
    o["name"]      = str(raw.get("name", "") or "").strip()
    o["market"]    = str(raw.get("market", "Kenya") or "Kenya").strip()
    o["startDate"] = str(raw.get("startDate", "") or "").strip()
    o["endDate"]   = str(raw.get("endDate", "") or "").strip()
    # Optional: the day a clearance actually began, when it's partway through the window (the
    # window may span the whole month for counting). Splits the lift "before vs during" here.
    o["clearanceStart"] = str(raw.get("clearanceStart", "") or "").strip()
    # Optional: limit the offer to a time-of-day window (Nairobi wall time, HH:MM),
    # e.g. an evening 16:00–19:00 flash. Empty = the whole day.
    o["startTime"] = str(raw.get("startTime", "") or "").strip()
    o["endTime"]   = str(raw.get("endTime", "") or "").strip()
    # Optional: limit sales to specific POS tills (e.g. Nairobi CBD shops only).
    if isinstance(raw.get("shops"), list):
        o["shops"] = [str(s).strip() for s in raw["shops"] if str(s).strip()]
    if isinstance(raw.get("bags"), list) and raw["bags"]:
        o["bags"] = [str(b).strip() for b in raw["bags"] if str(b).strip()]
    # Optional: pull the bag list from a repo CSV (e.g. reject_stock.csv) so a tracker stays
    # in sync with that list. A non-empty bagsFrom overrides the inline bags[].
    o["bagsFrom"] = str(raw.get("bagsFrom", "") or "").strip()
    if o["bagsFrom"]:
        o["bags"] = _bags_from_file(o["bagsFrom"])
    if not o["bags"]:
        o["error"] = (f"{o['name'] or 'An offer'}: no bags — "
                      + (f"{o['bagsFrom']} is missing or has no BAG TYPE column" if o["bagsFrom"] else "its bags list is empty"))
    # Optional unit-price band (isolates a clearance sold at set tiers from full-price sales
    # of the same bags at the same till). e.g. Kitengela rejects: maxPrice 1600.
    o["minPrice"] = safe_int(raw.get("minPrice")) if raw.get("minPrice") else 0
    o["maxPrice"] = safe_int(raw.get("maxPrice")) if raw.get("maxPrice") else 0
    # Optional product-name filter — the exact way to isolate a tagged range, e.g. the
    # Kitengela rejects are Odoo products with "[REJECT]" in the name.
    o["nameLike"] = str(raw.get("nameLike", "") or "").strip()
    # Optional: source the In-stock figure from a repo CSV's UNITS column (physical stock)
    # instead of live Odoo on-hand — e.g. Kitengela rejects → reject_stock.csv.
    o["stockFrom"] = str(raw.get("stockFrom", "") or "").strip()
    # Actual offer pricing per bag {was, now} — the authoritative discount.
    if isinstance(raw.get("prices"), dict):
        for k, v in raw["prices"].items():
            if isinstance(v, dict):
                o["prices"][str(k).strip().upper()] = {
                    "was": safe_int(v.get("was")), "now": safe_int(v.get("now"))}
    return o

def _derive_month(offers):
    for o in offers:
        s = o.get("startDate") or ""
        if len(s) >= 7:
            return s[:7]
    return date.today().strftime("%Y-%m")

def load_config():
    """Multi-offer config: {"month": "YYYY-MM", "offers": [offer, ...]}.
    Back-compat: an old single-offer dict (top-level name/bags/startDate) is
    wrapped into a one-item offers list."""
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            raw = json.load(f)
    except OSError:
        raw = {}                                        # no file = no config offers
    except ValueError as ex:                            # a broken file must not read as "no offers"
        raise SystemExit(f"timed_offers: {CONFIG_FILE} is not valid JSON ({ex}) — fix it; page left unchanged.")
    if isinstance(raw, dict) and isinstance(raw.get("offers"), list):
        offers = [_norm_offer(o) for o in raw["offers"] if isinstance(o, dict)]
        month = str(raw.get("month", "") or "").strip() or _derive_month(offers)
    elif isinstance(raw, dict) and (raw.get("name") or raw.get("bags") or raw.get("startDate")):
        offers = [_norm_offer(raw)]                     # legacy single-offer file
        month = _derive_month(offers)
    else:
        offers, month = [], date.today().strftime("%Y-%m")
    # Odoo offers left off the page (user, 11 Dec 2026: December Flashsale): [{"name", "startDate"}], matched on both.
    hide = raw.get("hide") if isinstance(raw, dict) and isinstance(raw.get("hide"), list) else []
    return {"month": month, "offers": offers,
            "hide": {(str(h.get("name", "")).strip().upper(), str(h.get("startDate", "")).strip())
                     for h in hide if isinstance(h, dict)}}

# Optional shop scoping: when an offer's "shops" is set, campaign sales are limited
# to those tills (e.g. Nairobi CBD = Hazina/Hilton/Starmall/KTDA Shop). Empty = whole market.
def _shop_sql(shops):
    shops = shops or []
    if not shops:
        return ""
    inlist = ", ".join("'" + s.strip().lower().replace("'", "''") + "'" for s in shops)
    return '  AND lower(COALESCE(pc."name",\'\')) IN (' + inlist + ') '

# Optional time-of-day scoping. Odoo stores date_order as UTC; convert to Nairobi wall
# time so an evening "4pm–7pm" window counts the right sales. Applied to both the offer
# window AND the pre-offer baseline, so the daily/lift comparison is like-for-like.
_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")
def _time_sql(start_time, end_time):
    if not (_TIME_RE.match(start_time or "") and _TIME_RE.match(end_time or "")):
        return ""
    local = "(p.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::time"
    return f"  AND {local} >= TIME '{start_time}' AND {local} < TIME '{end_time}' "

# Optional unit-price band. Used to isolate the Kitengela reject clearance (sold at the
# 1,000/1,500 tiers) from the same shop's full-price sales of the same bag types: a
# maxPrice ≈ 1,600 keeps the clearance lines and drops normal-price ones (which start ~1,724).
def _price_sql(min_price, max_price):
    parts = []
    if isinstance(min_price, (int, float)) and min_price > 0:
        parts.append("pl.price_unit >= %g" % float(min_price))
    if isinstance(max_price, (int, float)) and max_price > 0:
        parts.append("pl.price_unit <= %g" % float(max_price))
    return ("  AND " + " AND ".join(parts) + " ") if parts else ""


# Optional product-name filter — the precise way to isolate a tagged range. The Kitengela
# rejects are distinct Odoo products with "[REJECT]" in the name, so nameLike "[REJECT]" counts
# exactly those (Postgres LIKE only treats % and _ as special, so [ ] are literal).
def _name_sql(pattern):
    pattern = (pattern or "").strip()
    if not pattern:
        return ""
    return "  AND COALESCE(pt.\"name\",'') ILIKE '%" + pattern.replace("'", "''") + "%' "

# Per-offer globals — the SQL helpers below read _BAGS_UP / _SHOP_SQL / _TIME_SQL / _PRICE_SQL,
# and the build block reads CFG / BAGS; build_offer() rebinds all of them before each offer.
CFG = {"name": "", "market": "Kenya", "startDate": "", "endDate": "",
       "bags": [], "prices": {}, "shops": []}
BAGS = CFG["bags"]
_BAGS_UP = [b.upper() for b in BAGS]
_SHOP_SQL = ""
_TIME_SQL = ""
_PRICE_SQL = ""
_NAME_SQL = ""
_SRCS = None              # an Odoo campaign's deal ids (odoo_deals.campaigns), None for a config offer
_PAIRS = set()            # an Odoo campaign's (till, product) pairs
_IDX = {}                 # odoo_deals.index(DEALS): every Odoo deal, for the on-offer rule
_FAMILY_OF = {}           # an Odoo campaign: PRODUCT NAME → its family (the bag the page lists)


def _deal_flags(r, srcs=None):
    """(deal, pair, anydeal) for a query row with cfg / pid / d: on one of `srcs` that day, a till × product of
    `srcs`, on any Odoo deal that day. srcs None = a config offer (every row counts, no deals)."""
    if srcs is None:
        return True, True, False
    d = _day(r["d"])
    on = odoo_deals.deals_on(_IDX, r["cfg"], r["pid"], d)
    # deal: the line's ONE deal (odoo_deals.deal_on — overlapping deals: the shortest wins) is one of srcs, so a
    # sale on two deals is counted on one card only, as Odoo's "By label" report counts it.
    return odoo_deals.deal_on(_IDX, r["cfg"], r["pid"], d) in set(srcs), (r["cfg"], r["pid"]) in _PAIRS, bool(on)


def _ok(r, strict=False):
    """Does this row count for the current offer? An Odoo campaign: its own till × product pairs; on its deal
    days only its deal lines; any other day only normal-price sales (no deal at all). strict = its deal lines only."""
    deal, pair, anydeal = _deal_flags(r, _SRCS)
    return deal if strict else (pair and (deal or not anydeal))


def _day(v):
    return v if isinstance(v, date) else date.fromisoformat(str(v)[:10])
# Net of returns (qty <> 0), like Bags on Offer (docs/timed-offers.md › Counting).
_QTY_SQL = " AND pl.qty <> 0 "
# Kenya = every till except the non-Kenya markets. A config offer is Kenya-wide, so it keeps this filter; an Odoo
# campaign is already scoped to its own tills by _SHOP_SQL, and those tills may be Uganda / Sinza / Dar — with this
# filter on too, such a campaign always read 0 sold (11 Dec 2026). build_offer() sets _MARKET_SQL per offer.
_KENYA_SQL = " AND lower(COALESCE(pc.\"name\",'')) NOT IN ('sinza','dar-es-alam','uganda') "
_MARKET_SQL = _KENYA_SQL
# Lines that are not a bag sale of their own (same rules as Total Sales): combo wrappers, delivery,
# customisation, straps, samples, POS-category lines. Shared by the window and daily queries so they agree.
_NOT_BAG_SQL = """
      AND COALESCE(pt."name",'') NOT LIKE '%+%'
      AND COALESCE(pt."name",'') NOT ILIKE '%delivery%'
      AND COALESCE(pt."name",'') NOT ILIKE '%customization%'
      AND COALESCE(pt."name",'') NOT ILIKE '%strap%'
      AND COALESCE(pt."name",'') NOT ILIKE '%sample%'
      AND COALESCE(pcat."name",'') NOT ILIKE '%Pos%'
"""
# An Odoo campaign's market, from its tills (every other till is Kenya).
_MARKET_OF_TILL = {"UGANDA": "Uganda", "SINZA": "Tanzania", "DAR-ES-ALAM": "Tanzania"}

# Catch-all bucket for name-filtered (e.g. [REJECT]) offers: units that match the name
# filter but whose product name doesn't map to a configured bag — colour/condition or
# plural/variant spellings (e.g. "Moon Bag …" vs the sheet's "Moon Bags", "Mega …" vs
# "Mega Bagpack", "Standard Travel …" vs "Travel"). Without this they were silently
# dropped, so the per-bag table under-counted the true reject total.
_OTHER_REJECTS = "Other rejects"


def _bucket(name):
    """Which configured bag (if any) an Odoo/​sheet product name belongs to,
    by longest-prefix match so 'Double Press' wins over a shorter overlap."""
    n = str(name).strip().upper()
    if n in _FAMILY_OF:
        return _FAMILY_OF[n]
    best = None
    for b in sorted(_BAGS_UP, key=len, reverse=True):
        if n == b or n.startswith(b):
            best = b
            break
    return best


# ── SALES: live from Odoo POS, exact window, Kenya market ─────

def odoo_window_sales(bags, start, end, market):
    """({BAG_UPPER: bags_sold}, True) for the window: a config offer over Kenya (no Sinza/Dar/Uganda tills), an Odoo
    campaign only the lines on its deals at its own tills. Stops the build if Odoo can't be read."""
    out = {b: 0 for b in _BAGS_UP}

    # Fetch every bag product's sales in scope and bucket in Python (via _bucket) — far cheaper
    # than OR-ing 60-70+ ILIKE patterns in SQL (measured ~3× faster on a month of Kenya sales).
    params = {"s": start, "e": end}
    q = f"""
    SELECT pt."name" AS product, ps.config_id AS cfg, pl.product_id AS pid, {_KD} AS d, SUM(pl.qty)::int AS bags
    FROM pos_order p
    JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
    WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
      AND p.state IN ('done', 'invoiced', 'paid'){_QTY_SQL}{_MARKET_SQL}
    {_SHOP_SQL}{_TIME_SQL}{_PRICE_SQL}{_NAME_SQL}{_NOT_BAG_SQL}
    GROUP BY 1, 2, 3, 4
    """
    df = _q(q, params)
    for _, r in df.iterrows():
        if not _ok(r, strict=True):
            continue
        b = _bucket(r["product"])
        if b:
            out[b] += int(r["bags"] or 0)
        elif _NAME_SQL:
            # Name-filtered offer (e.g. [REJECT]): keep unbucketed matches so the total is
            # honest — collect them under the catch-all bag instead of dropping them.
            k = _OTHER_REJECTS.upper()
            out[k] = out.get(k, 0) + int(r["bags"] or 0)
    return out, True


def odoo_daily_kenya(bags, start, end, name_sql=None):
    """{date_iso: bags} — daily Kenya bags for the offer bags across [start,end],
    used to measure the before-vs-during-offer lift. `name_sql` overrides the offer's name
    filter (e.g. pass a "NOT ILIKE '%[REJECT]%'" clause to get the NORMAL, full-price series of
    the same bags to compare against the reject clearance). An Odoo campaign's scope (_SHOP_SQL) already
    holds only its products, so the name test is left out."""
    out = {}
    like_clauses = "true" if _SRCS is not None else " OR ".join([f'pt."name" ILIKE :bag{i}' for i in range(len(bags))])
    params = {"s": start, "e": end}
    for i, b in enumerate(bags):
        params[f"bag{i}"] = b + "%"
    _nm = _NAME_SQL if name_sql is None else name_sql
    q = f"""
    SELECT {_KD} AS d, ps.config_id AS cfg, pl.product_id AS pid, SUM(pl.qty)::int AS bags
    FROM pos_order p
    JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
    WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
      AND p.state IN ('done', 'invoiced', 'paid'){_QTY_SQL}{_MARKET_SQL}
    {_SHOP_SQL}{_TIME_SQL}{_PRICE_SQL}{_nm}{_NOT_BAG_SQL}
      AND ({like_clauses})
    GROUP BY 1, 2, 3
    """
    for _, r in _q(q, params).iterrows():
        if _ok(r):
            out[str(r["d"])] = out.get(str(r["d"]), 0) + int(r["bags"] or 0)
    return out


def odoo_bag_prices(bags, start, end):
    """{BAG_UP: {qty, val}} — per-bag units and incl-tax KES (Kenya, window), for the avg selling price."""
    prices = {b.upper(): {"qty": 0, "val": 0.0} for b in bags}
    params = {"s": start, "e": end}
    base = f"""
    FROM pos_order p
    JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
    WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
      AND p.state IN ('done', 'invoiced', 'paid')
      {_MARKET_SQL}
      AND COALESCE(pt."name",'') NOT LIKE '%+%'
      AND COALESCE(pt."name",'') NOT ILIKE '%delivery%'
      AND COALESCE(pt."name",'') NOT ILIKE '%customization%'
      AND COALESCE(pt."name",'') NOT ILIKE '%strap%'
      AND COALESCE(pt."name",'') NOT ILIKE '%sample%'
      AND COALESCE(pt."name",'') NOT ILIKE '%KES discount%'
      AND COALESCE(pcat."name",'') NOT ILIKE '%Pos%'
    """ + _QTY_SQL + _SHOP_SQL + _TIME_SQL + _PRICE_SQL + _NAME_SQL
    # per offer-bag — fetch all products, bucket in Python (only configured bags kept)
    df = _q(f'SELECT pt."name" AS product, ps.config_id AS cfg, pl.product_id AS pid, {_KD} AS d, '
            f'SUM(pl.qty)::int AS qty, SUM(pl.price_subtotal_incl)::numeric AS val {base} GROUP BY 1, 2, 3, 4', params)
    for _, r in df.iterrows():
        if not _ok(r):
            continue
        b = _bucket(r["product"])
        if b and b in prices:
            prices[b]["qty"] += int(r["qty"] or 0)
            prices[b]["val"] += float(r["val"] or 0)
    return prices


def odoo_bulk_lines(start, end):
    """Bulk / corporate POS lines (qty >= BULK_LINE_QTY) for the offer bags in [start,end],
    same scope filters as the sales queries. [{bag, date, order, till, product, qty, value}],
    bucketed to the configured bag."""
    out = []
    q = f"""
    SELECT {_KD} AS d, p."name" AS ord, COALESCE(pc."name",'') AS till, ps.config_id AS cfg, pl.product_id AS pid,
           pt."name" AS product, SUM(pl.qty)::int AS qty, SUM(pl.price_subtotal_incl)::numeric AS val
    FROM pos_order p
    JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
    WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
      AND p.state IN ('done', 'invoiced', 'paid'){_QTY_SQL}
      AND pl.qty >= :bulk
      {_MARKET_SQL}
    {_SHOP_SQL}{_TIME_SQL}{_PRICE_SQL}{_NAME_SQL}
      AND COALESCE(pt."name",'') NOT LIKE '%+%'
      AND COALESCE(pcat."name",'') NOT ILIKE '%Pos%'
    GROUP BY 1, 2, 3, 4, 5, 6 ORDER BY 1, 2, 6
    """
    df = _q(q, {"s": start, "e": end, "bulk": BULK_LINE_QTY})
    for _, r in df.iterrows():
        b = _bucket(r["product"]) if _ok(r) else None
        if b:
            out.append({"bag": b, "date": str(r["d"]), "order": r["ord"], "till": r["till"],
                        "product": r["product"], "qty": int(r["qty"] or 0),
                        "value": round(float(r["val"] or 0))})
    return out


def _sheet_category_by_bag(bags):
    """{BAG_UPPER: category} — the bag's category label only, from the product catalogue
    (product_catalog.csv, the old STOCK_LEVELS col B/D labels; lib/odoo_tabs). STOCK is
    never read from the sheet (see kenya_stock_by_bag)."""
    from lib import odoo_tabs
    out = {}
    rows = odoo_tabs.catalog_rows()
    for row in rows[1:]:
        if len(row) < 4:
            continue
        b = _bucket(row[3])
        if not b or b in out:
            continue
        out[b] = str(row[1]).strip() if len(row) > 1 else ""
    return out


def _stock_from_file(fname):
    """{BAG_UPPER: units} — physical stock summed per BAG TYPE from a repo CSV's UNITS column.
    Lets an offer set "stockFrom" (e.g. Kitengela Rejects → reject_stock.csv) so the In-stock
    figure is the actual reject stock on the ground, not Odoo's live Kenya on-hand."""
    path = paths.data(str(fname).strip())
    out = {}
    try:
        import csv as _csv
        with open(path, encoding="utf-8-sig") as f:
            for row in _csv.DictReader(f):
                b = (row.get("BAG TYPE") or row.get("Bag Type") or row.get("bag") or "").strip().upper()
                try:
                    u = int(float(row.get("UNITS") or row.get("Units") or 0))
                except (ValueError, TypeError):
                    u = 0
                if b:
                    out[b] = out.get(b, 0) + u
    except OSError as ex:
        print(f"  stockFrom {fname}: {ex} — In-stock shows 0")
        return {}
    return out


# ── Per-variant reject rows (Colour / Category / Product / Bag Type filterable) ──────
# Primary colour tokens used to reduce both Odoo product names ("Moon Bag Black [REJECT]")
# and reject_stock.csv COLOR values ("BLACK TT", "WOOVEN BLACK") to one comparable colour,
# so a sold variant and its stock line up. Multi-word first (longest-match wins).
_PRIMARY_COLOURS = ["DARK BROWN", "CHOCOLATE", "MUSTARD", "MAROON", "PURPLE", "CRACKED",
                    "BROWN", "BLACK", "GREEN", "BEIGE", "SPICE", "WOVEN", "WOOVEN",
                    "GREY", "GRAY", "NUDE", "CHOCO", "NAVY", "BLUE", "PINK", "RED"]

def _parse_colour(name):
    """First primary colour token found in a name (longest-first), Title-cased; '' if none."""
    up = " " + re.sub(r"[^A-Z0-9 ]+", " ", str(name).upper()) + " "
    for c in _PRIMARY_COLOURS:
        if (" " + c + " ") in up:
            # CHOCO is the reject list's short spelling of CHOCOLATE — one colour, so the
            # sold "Cathy Handbag Chocolate" picks up the list's "CATHY HANDBAG, CHOCO" stock.
            return "Chocolate" if c == "CHOCO" else c.title()
    return ""

def _singular_tokens(s):
    """Word tokens, plural 's' trimmed, so 'MOON BAGS' and 'Moon Bag Black' share tokens."""
    toks = [w for w in re.split(r"[^A-Z0-9]+", str(s).upper()) if w]
    return [w[:-1] if (len(w) > 3 and w.endswith("S")) else w for w in toks]

def reject_variants(start, end):
    """Per-[REJECT]-product variant rows for a name-filtered offer, for the filterable table:
    {product, colour, bagType, category, sold, stock, priceWas, priceNow, discountKes,
    discountPct}. Sold/price come live from Odoo; stock is merged from the reject_stock.csv
    file per (bag, colour). Colour/bag matching is best-effort, but totals still sum to the
    true reject sold and stock. Returns [] when no nameLike filter or the DB is unreachable."""
    if not _NAME_SQL:
        return []
    cats = _sheet_category_by_bag(BAGS)

    # Stock variants from the CSV: (BAG_UP, COLOUR_UP) -> units, plus a bag-token index.
    stock_var, csv_bags, seen = {}, [], set()
    try:
        import csv as _csv
        src = paths.data(str(CFG.get("stockFrom") or "reject_stock.csv").strip())
        with open(src, encoding="utf-8-sig") as f:
            for row in _csv.DictReader(f):
                bt = (row.get("BAG TYPE") or "").strip().upper()
                if not bt:
                    continue
                _raw = (row.get("COLOR") or row.get("COLOUR") or "").strip()
                # colour FAMILY (bag_names.csv): CHOCO / SPICE / DARK BROWN → Brown, CN BLACK → Black …
                col = _colours.family(bt + " " + _raw, _parse_colour(_raw) or _raw.title())
                stock_var[(bt, col.upper())] = stock_var.get((bt, col.upper()), 0) + safe_int(row.get("UNITS"))
                if bt not in seen:
                    seen.add(bt); csv_bags.append((bt, _singular_tokens(bt)))
    except OSError as ex:
        print(f"  Reject stock file unreadable ({ex}) — variant stock shows 0")
    csv_bags.sort(key=lambda x: -len(x[1]))     # match the most-specific bag first

    def _match_bag(clean_up):
        toks = set(_singular_tokens(clean_up))
        for bt, bt_toks in csv_bags:            # longest first
            if bt_toks and all(t in toks for t in bt_toks):
                return bt
        return None

    q = f"""
    SELECT pt."name" AS product, SUM(pl.qty)::int AS qty,
           SUM(pl.price_subtotal_incl)::numeric AS val, MAX(pt.list_price)::numeric AS lp
    FROM pos_order p
    JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
    WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
      AND p.state IN ('done', 'invoiced', 'paid'){_QTY_SQL}
      {_MARKET_SQL}
    {_SHOP_SQL}{_TIME_SQL}{_PRICE_SQL}{_NAME_SQL}
      AND COALESCE(pt."name",'') NOT LIKE '%+%'
      AND COALESCE(pt."name",'') NOT ILIKE '%delivery%'
      AND COALESCE(pt."name",'') NOT ILIKE '%customization%'
      AND COALESCE(pt."name",'') NOT ILIKE '%strap%'
      AND COALESCE(pt."name",'') NOT ILIKE '%sample%'
      AND COALESCE(pcat."name",'') NOT ILIKE '%Pos%'
    GROUP BY pt."name"
    """
    df = db.run_query_snap(q, {"s": start, "e": end}, ttl_min=ODOO_CACHE_MIN)
    rows = []
    if df is not None and not df.empty:
        for _, r in df.iterrows():
            raw = str(r["product"])
            clean = re.sub(r"\s+", " ", re.sub(r"\[?REJECT\]?", "", raw, flags=re.I)).strip()
            bag = _match_bag(clean.upper()) or _bucket(clean) or _OTHER_REJECTS.upper()
            colour = _colours.family(clean, _parse_colour(clean))      # colour family, not the shade
            qty = int(r["qty"] or 0)
            now = round(float(r["val"] or 0) / qty) if qty else None
            was = round(float(r["lp"]) * TAX_INCL) if r["lp"] else None
            if was and now and now > was:
                now = was
            # consume the matching stock line so it isn't double-listed below
            stk = stock_var.pop((bag, colour.upper()), 0)
            disc = (was - now) if (was and now) else None
            rows.append({
                "product": clean or raw, "colour": colour,
                "bagType": (_OTHER_REJECTS if bag == _OTHER_REJECTS.upper() else bag.title()),
                "category": ("Other / variant names" if bag == _OTHER_REJECTS.upper() else cats.get(bag, "")),
                "sold": qty, "stock": int(stk), "priceWas": was, "priceNow": now,
                "rev": round(float(r["val"] or 0)),   # actual realised revenue (incl-tax) for this variant
                "discountKes": (disc if (disc and disc > 0) else None),
                "discountPct": (round((now - was) / was * 100) if (was and now and was > 0) else None),
            })
    # Stock-only variants (in the reject pile but nothing sold in the window).
    for (bt, col), units in stock_var.items():
        if units <= 0:
            continue
        rows.append({
            "product": (bt.title() + ((" " + col.title()) if col else "")).strip(),
            "colour": col.title(), "bagType": bt.title(), "category": cats.get(bt, ""),
            "sold": 0, "stock": int(units), "priceWas": None, "priceNow": None,
            "rev": 0, "discountKes": None, "discountPct": None,
        })
    # One row per bag + colour FAMILY: shades of a family (Chocolate, Spice, Dark Brown → Brown)
    # are summed, and the family's reject stock sits on that one row.
    merged, order = {}, []
    for r in rows:
        k = (r["bagType"], r["colour"])
        if k not in merged:
            merged[k] = dict(r, product=(r["bagType"] + " " + r["colour"]).strip())
            order.append(k)
            continue
        m = merged[k]
        m["sold"] += r["sold"]
        m["stock"] += r["stock"]
        m["rev"] += r["rev"]
        m["priceWas"] = max([x for x in (m["priceWas"], r["priceWas"]) if x] or [0]) or None
    rows = []
    for k in order:
        m = merged[k]
        if m["sold"]:
            m["priceNow"] = round(m["rev"] / m["sold"])
            if m["priceWas"] and m["priceNow"] > m["priceWas"]:
                m["priceNow"] = m["priceWas"]
        was, now = m.get("priceWas"), m.get("priceNow")
        disc = (was - now) if (was and now) else None
        m["discountKes"] = disc if (disc and disc > 0) else None
        m["discountPct"] = round((now - was) / was * 100) if (was and now and was > 0) else None
        rows.append(m)
    rows.sort(key=lambda x: (-x["sold"], -x["stock"]))
    return rows


def kenya_stock_by_bag(bags):
    """{BAG_UPPER: {stock, category}} for the configured bags.

    STOCK is LIVE Kenya Odoo on-hand ONLY (internal shop locations), bucketed to
    each configured bag via _bucket(); the sheet is never used for stock, so a bag
    Odoo has no on-hand for — or an unreachable DB — shows 0. CATEGORY is a
    non-stock label and still comes from STOCK_LEVELS col B.

    Exception: if the current offer sets "stockFrom" (a repo CSV), In-stock is that file's
    physical UNITS per bag — used by the Kitengela reject tracker so stock = the reject pile."""
    cats = _sheet_category_by_bag(bags)
    _src = CFG.get("stockFrom") if isinstance(CFG, dict) else ""
    if _src:
        fs = _stock_from_file(_src)
        print("  Stock source     : %s (physical reject stock units)" % _src)
        return {b: {"stock": fs.get(b, 0), "category": cats.get(b, "")} for b in _BAGS_UP}
    try:
        from lib import stock as _stock
        odoo = _stock.odoo_stock_by_product("kenya")
    except Exception as ex:                                  # noqa: BLE001
        print(f"  Stock            : Odoo on-hand unreadable ({type(ex).__name__}: {ex})")
        odoo = {}
    agg = {}
    for name, qty in odoo.items():
        b = _bucket(name)
        if b:
            agg[b] = agg.get(b, 0) + int(qty or 0)
    out = {}
    for b in _BAGS_UP:
        out[b] = {"stock": agg.get(b, 0), "category": cats.get(b, "")}
    print("  Stock source     : Odoo (live Kenya shop on-hand)" if odoo
          else "  Stock source     : Odoo unreachable — stock shown as 0 (no sheet fallback)")
    return out


# ── OFFER PRICING: pulled from Odoo, tax-INCLUSIVE (matches the "Incl. Taxes"
#    figure on the product) — NOT the ex-tax Sales Price, and NOT an average. ──
TAX_INCL = 1.16   # Kenya VAT: list_price / fixed_price are ex-tax; ×1.16 = incl-tax.

def odoo_list_price(bags):
    """{BAG_UP: incl-tax Sales Price} — the product's normal price ("was"),
    the dominant list_price among each bag's plain (non-combo) variants, grossed
    up to tax-inclusive. {} if the DB isn't reachable."""
    out = {}
    for b in bags:
        df = db.run_query_cached(
            'SELECT ROUND(pt.list_price * :tax) AS incl, COUNT(*) AS n '
            'FROM product_template pt '
            'WHERE pt."name" ILIKE :pat AND pt."name" NOT LIKE \'%+%\' '
            '  AND COALESCE(pt.active, true) = true AND pt.list_price > 0 '
            'GROUP BY 1 ORDER BY n DESC, incl ASC LIMIT 1',
            {"tax": TAX_INCL, "pat": b + "%"}, ttl_min=META_CACHE_MIN)
        if df is not None and not df.empty:
            out[b.upper()] = int(df.iloc[0]["incl"])
    return out

def odoo_offer_price(bags, start, end):
    """{BAG_UP: incl-tax offer price} — the offer's "now" price, the dominant
    fixed price from pricelist items overlapping the offer window, grossed up to
    incl-tax. {} if none (bag not on a dated pricelist)."""
    out = {}
    for b in bags:
        df = db.run_query_cached(
            'SELECT ROUND(i.fixed_price * :tax) AS incl, COUNT(*) AS n '
            'FROM product_pricelist_item i JOIN product_template pt ON pt.id = i.product_tmpl_id '
            'WHERE pt."name" ILIKE :pat AND pt."name" NOT LIKE \'%+%\' '
            "  AND i.compute_price = 'fixed' AND i.fixed_price > 0 "
            # pricelist dates are UTC timestamps (22 Nov Nairobi is stored 21 Nov 21:00)
            "  AND (i.date_start IS NULL OR (i.date_start AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date <= CAST(:e AS date)) "
            "  AND (i.date_end   IS NULL OR (i.date_end   AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date >= CAST(:s AS date)) "
            'GROUP BY 1 ORDER BY n DESC, incl ASC LIMIT 1',
            {"tax": TAX_INCL, "pat": b + "%", "s": start, "e": end}, ttl_min=META_CACHE_MIN)
        if df is not None and not df.empty:
            out[b.upper()] = int(df.iloc[0]["incl"])
    return out

def odoo_bag_daily_value(bags, start, end):
    """{(BAG_UP, 'YYYY-MM-DD'): {'qty', 'val'}} — per-bag daily units and incl-tax
    value (Kenya), so we can build the realised price per bag per week."""
    out = {}
    like = "true" if _SRCS is not None else " OR ".join([f'pt."name" ILIKE :bag{i}' for i in range(len(bags))])
    params = {"s": start, "e": end}
    for i, b in enumerate(bags):
        params[f"bag{i}"] = b + "%"
    q = (f'SELECT {_KD} AS d, pt."name" AS product, ps.config_id AS cfg, pl.product_id AS pid, '
         'SUM(pl.qty)::int AS qty, SUM(pl.price_subtotal_incl)::numeric AS val '
         'FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id '
         'LEFT JOIN pos_session ps ON p.session_id = ps.id '
         'LEFT JOIN pos_config pc ON ps.config_id = pc.id '
         'LEFT JOIN product_product pp ON pl.product_id = pp.id '
         'LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id '
         'LEFT JOIN product_category pcat ON pcat.id = pt.categ_id '
         f'WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date) '
         "  AND p.state IN ('done', 'invoiced', 'paid') "
         '  AND lower(COALESCE(pc."name",\'\')) NOT IN (\'sinza\',\'dar-es-alam\',\'uganda\') '
         + _QTY_SQL + _SHOP_SQL + _TIME_SQL + _PRICE_SQL + _NAME_SQL +
         '  AND COALESCE(pt."name",\'\') NOT LIKE \'%+%\' '
         '  AND COALESCE(pt."name",\'\') NOT ILIKE \'%delivery%\' '
         '  AND COALESCE(pt."name",\'\') NOT ILIKE \'%sample%\' '
         '  AND COALESCE(pcat."name",\'\') NOT ILIKE \'%Pos%\' '
         f'  AND ({like}) GROUP BY 1, 2, 3, 4')
    for _, r in _q(q, params).iterrows():
        b = _bucket(r["product"]) if _ok(r) else None
        if not b:
            continue
        e = out.setdefault((b.upper(), str(r["d"])), {"qty": 0, "val": 0.0})
        e["qty"] += int(r["qty"] or 0)
        e["val"] += float(r["val"] or 0)
    return out


# ── POSTING: the offer's own Kenya posts (offer days + POST_LEAD_DAYS before) ─
# User, 16 Nov 2026: count the posts made for the offer — the offer day(s) plus the 3 days before it,
# when marketing builds up to it — not "last week" (which gave a 6 Nov offer the 8–14 Nov posts).
POST_LEAD_DAYS = 3


def post_window(start, end):
    """(first, last) date of an offer's posting window: POST_LEAD_DAYS before startDate → endDate."""
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    return s - timedelta(days=POST_LEAD_DAYS), e


def offer_kenya_posts(bags, start, end):
    """{BAG_UPPER: kenya_posts} over the offer's posting window, from marketing's daily posting
    sheets (lib/marketing_posts; col D = bag type, col E = Kenya posts). All zeros if unreadable."""
    out = {b: 0 for b in _BAGS_UP}
    ps, pe = post_window(start, end)
    try:
        rows = marketing_posts.tab_rows("WEEKLY_MARKETING_POST", ps, pe)
    except Exception as ex:                                  # noqa: BLE001
        print(f"  Posting sheets unreadable ({type(ex).__name__}: {ex}) — posts showing 0.")
        return out
    print(f"  Posts: Kenya, {ps} → {pe} (offer day(s) + {POST_LEAD_DAYS} days before)")
    for row in rows[1:]:
        if len(row) < 5:
            continue
        b = _bucket(row[3])          # col D = BAG TYPE
        if not b and _SRCS is not None:  # an Odoo family name ("SIERRA HANDBAG") vs the sheet's "Sierra"
            n = str(row[3]).strip().upper()
            b = next((x for x in _BAGS_UP if n and x.startswith(n + " ")), None)
        if b:
            out[b] += safe_int(row[4])   # col E = KENYA posts
    return out


def posts_gap(offers, today=None):
    """[warning] when the Kenya posting sheet stops before an offer's posting window starts — its Marketing Posts
    would read 0 as if nobody posted (11 Dec 2026: no Kenya posts entered after 14 Nov, every December offer read 0)."""
    try:
        last = marketing_posts.last_day("KENYA")
    except Exception:                                        # noqa: BLE001 — unreadable sheets already warn
        return []
    today = today or date.today()
    hit = [o.get("name") or "an offer" for o in offers
           if post_window(o["startDate"], o["endDate"])[0] <= today
           and (last is None or last < post_window(o["startDate"], o["endDate"])[0])]
    if not hit:
        return []
    upto = f"only up to {last:%d %b %Y}" if last else "not at all"
    return [f"Kenya marketing posts are entered {upto} in marketing's posting sheet, so Marketing Posts reads 0 "
            f"for {len(hit)} offer(s): {', '.join(dict.fromkeys(hit))}. Ask marketing to fill in the missing days."]


# ── OFFERS COMPARED (docs/timed-offers.md › Offers compared) ──
# Every offer judged against a clean baseline: the same bags over the CMP_BASE_DAYS before it, other offers'
# days left out, walk-in only (POS lines of BULK_LINE_QTY+ units out of both windows).
ALL_WINDOWS = []          # [(start, end)] of the config's timed price offers — baseline days skip these
DEALS = []                # Odoo deal rows around the month (odoo_deals.deals) — each bag's deal days skip too
CMP_BASE_DAYS = 28
CMP_POST_DAYS = 7
CMP_MIN_BASE = 0.5        # a bag selling under this many a day before has no lift ("too little before")


def _days(a, b):
    out, d = [], a
    while d <= b:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _cmp_lines(start, end, srcs=None):
    """[(iso day, product, in combo, bulk line, units, KES, deal, pair, anydeal)] for every Kenya bag over
    [start, end], scoped to the current offer's hours, net of returns like the offer's own figures.
    srcs = an Odoo campaign's deal ids: deal = the line is on one of them, pair = its till sells that product on
    one of them, anydeal = the line is on any Odoo deal. srcs None (a config offer): every line counts."""
    sql = f"""
    SELECT {_KD} AS d, pt."name" AS product,
           COALESCE(pl.sub_product_line, false) AS sub, (pl.qty >= :bulk) AS bulk, ps.config_id AS cfg, pl.product_id AS pid,
           SUM(pl.qty)::float AS q, SUM(pl.price_subtotal_incl)::float AS v
    FROM pos_order p
    JOIN POS_LINES(p) pl ON pl.order_id = p.id
    LEFT JOIN pos_session ps ON p.session_id = ps.id
    LEFT JOIN pos_config pc ON ps.config_id = pc.id
    LEFT JOIN product_product pp ON pl.product_id = pp.id
    LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
    LEFT JOIN product_category pcat ON pcat.id = pt.categ_id
    WHERE {_KD} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
      AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
      {_MARKET_SQL}
    {_SHOP_SQL if srcs is None else ""}{_TIME_SQL}
      AND COALESCE(pt."name",'') NOT LIKE '%+%'
      AND COALESCE(pt."name",'') NOT ILIKE '%delivery%'
      AND COALESCE(pt."name",'') NOT ILIKE '%customization%'
      AND COALESCE(pt."name",'') NOT ILIKE '%strap%'
      AND COALESCE(pt."name",'') NOT ILIKE '%sample%'
      AND COALESCE(pt."name",'') NOT ILIKE '%KES discount%'
      AND COALESCE(pcat."name",'') NOT ILIKE '%Pos%'
    GROUP BY 1, 2, 3, 4, 5, 6
    """
    df = _q(sql, {"s": start.isoformat(), "e": end.isoformat(), "bulk": BULK_LINE_QTY})
    return [(str(r["d"])[:10], str(r["product"] or ""), bool(r["sub"]), bool(r["bulk"]),
             float(r["q"] or 0), float(r["v"] or 0),
             *((False, False, False) if r["sub"] and srcs is not None else _deal_flags(r, srcs)))
            for _, r in df.iterrows()]


def _kenya_net_moves_since(since):
    """{BAG_UPPER: net units moved INTO the Kenya shops on/after `since`} (done stock moves: deliveries in, sales
    and transfers out; shop ↔ shop nets to 0), bucketed to the current offer's bags — rolls today's shop stock
    back to the offer start."""
    from lib.stock import KENYA_SHOP_CODES
    inl = ", ".join("'" + c + "'" for c in KENYA_SHOP_CODES)
    sql = f"""
    SELECT pt."name" AS name,
           SUM(CASE WHEN ld.usage = 'internal' AND split_part(ld.complete_name, '/', 1) IN ({inl})
                     AND NOT (ls.usage = 'internal' AND split_part(ls.complete_name, '/', 1) IN ({inl}))
                    THEN m.product_qty
                    WHEN ls.usage = 'internal' AND split_part(ls.complete_name, '/', 1) IN ({inl})
                     AND NOT (ld.usage = 'internal' AND split_part(ld.complete_name, '/', 1) IN ({inl}))
                    THEN -m.product_qty ELSE 0 END)::float AS net
    FROM stock_move m
    JOIN stock_location ls ON ls.id = m.location_id
    JOIN stock_location ld ON ld.id = m.location_dest_id
    JOIN product_product pp ON pp.id = m.product_id
    JOIN product_template pt ON pt.id = pp.product_tmpl_id
    WHERE m.state = 'done' AND pt."name" NOT LIKE '%+%'
      AND (m.date AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date >= CAST(:since AS date)
    GROUP BY pt."name"
    """
    out = {}
    for _, r in _q(sql, {"since": since.isoformat()}, what="stock moves").iterrows():
        b = _bucket(r["name"])
        if b:
            out[b] = out.get(b, 0.0) + float(r["net"] or 0)
    return out


def _deal_days(lo, hi, configs=None, skip=()):
    """{BAG_UP: {iso day}} — the days each current bag was on an Odoo deal over [lo, hi] (at the `configs`
    tills when given; the deals in `skip` left out) — those days are no "normal day" for that bag."""
    out = {}
    for r in DEALS:
        if r["src"] in skip or (configs is not None and r["config_id"] not in configs)                 or r["date_end"] < lo or r["date_start"] > hi:
            continue
        b = _bucket(r["product"])
        if b in _BAGS_UP:
            out.setdefault(b, set()).update(_days(max(r["date_start"], lo), min(r["date_end"], hi)))
    return out


def _acc():
    return {"q": 0.0, "qx": 0.0, "qp": 0.0, "v": 0.0, "qpx": 0.0, "vx": 0.0}


def _offer_compare(why_bags):
    """This offer's row of the Offers compared table and its per-bag figures (clean baseline, walk-in).
    The baseline / after days leave out the config offers' days (ALL_WINDOWS) and, per bag, every day that bag
    was on an Odoo deal at the campaign's tills; an Odoo campaign's offer days count only its deal lines.
    None for a clearance tracker."""
    if CFG.get("nameLike") or CFG.get("clearanceStart"):
        return None
    try:
        os_, oe = date.fromisoformat(CFG["startDate"]), date.fromisoformat(CFG["endDate"])
    except (ValueError, TypeError):
        return None
    today = date.today()
    if os_ > today:
        return None
    oe_eff = min(oe, today)
    bs = os_ - timedelta(days=CMP_BASE_DAYS)
    post_end = min(oe + timedelta(days=CMP_POST_DAYS), today - timedelta(days=1))   # full days only
    srcs = CFG.get("srcs")
    hi = max(oe_eff, post_end)
    lines = _cmp_lines(bs, hi, srcs)
    dd = _deal_days(bs, hi, set(CFG.get("configIds") or ()), set(srcs)) if srcs is not None else {}
    others = [(s, e) for s, e in ALL_WINDOWS if not (s == os_ and e == oe)]
    base = {d for d in _days(bs, os_ - timedelta(days=1))
            if not any(s.isoformat() <= d <= e.isoformat() for s, e in others)}
    off = set(_days(os_, oe_eff))
    post = {d for d in (_days(oe + timedelta(days=1), post_end) if post_end > oe else [])     # other offers' days out
            if not any(s.isoformat() <= d <= e.isoformat() for s, e in others)}
    nb, no, np_ = len(base), len(off), len(post)
    nb_b = {b: len(base - dd.get(b, set())) for b in _BAGS_UP}       # each bag's normal days
    np_b = {b: len(post - dd.get(b, set())) for b in _BAGS_UP}
    acc = {b: {"base": _acc(), "off": _acc(), "post": _acc()} for b in _BAGS_UP}
    ken = {"base": 0.0, "off": 0.0, "post": 0.0}
    for d, prod, sub, bulk, q, v, deal, pair, anydeal in lines:
        win = "off" if d in off else "base" if d in base else "post" if d in post else None
        if not win:
            continue
        ken[win] += q
        b = _bucket(prod)
        if not b or b not in acc:
            continue
        if (not deal) if win == "off" else (not pair or anydeal or d in dd.get(b, ())):
            continue
        a = acc[b][win]
        a["q"] += q
        if not bulk:
            a["qx"] += q
        if not sub:                                   # combo contents carry KES 0 — no price from them
            a["qp"] += q
            a["v"] += v
            if not bulk:
                a["qpx"] += q
                a["vx"] += v
    net = _kenya_net_moves_since(os_)
    why = {w["name"].upper(): w for w in why_bags}

    def pd(x, n):
        return x / n if n else None

    def lift(o, b):
        return round((o / b - 1) * 100) if (o is not None and b is not None and b >= CMP_MIN_BASE) else None

    bags, tot = [], {k: _acc() for k in ("base", "off", "post")}
    priced_was = priced_v = disc_kes = 0.0
    stock_start_tot = 0.0
    for b in _BAGS_UP:
        A = acc[b]
        for k in tot:
            for f in tot[k]:
                tot[k][f] += A[k][f]
        w = why.get(b, {})
        was = w.get("priceWas")
        stock_now = float(w.get("stock") or 0)
        stock_start = max(stock_now - net.get(b, 0.0), 0.0)
        stock_start_tot += stock_start
        o_pd, b_pd = pd(A["off"]["qx"], no), pd(A["base"]["qx"], nb_b[b])
        price = round(A["off"]["v"] / A["off"]["qp"]) if A["off"]["qp"] else None
        if was and A["off"]["qp"]:
            priced_was += was * A["off"]["qp"]
            priced_v += A["off"]["v"]
            disc_kes += was * A["off"]["qp"] - A["off"]["v"]
        bags.append({
            "name": w.get("name") or b.title(), "category": w.get("category") or "",
            "units": round(A["off"]["q"]), "unitsWalkIn": round(A["off"]["qx"]),
            "perDay": round(o_pd, 1) if o_pd is not None else None,
            "basePerDay": round(b_pd, 1) if b_pd is not None else None,
            "lift": lift(o_pd, b_pd),
            "price": price, "was": was,
            "discPct": round((1 - price / was) * 100) if (price and was) else None,
            "basePrice": round(A["base"]["vx"] / A["base"]["qpx"]) if A["base"]["qpx"] else None,
            "stockStart": round(stock_start), "stockNow": round(stock_now),
            "sellThrough": round(A["off"]["q"] / stock_start * 100, 1) if stock_start else None,
        })
    def per_day(win, f, days):                       # Σ over bags of units (or KES) per that bag's normal day
        r = [acc[b][win][f] / days[b] for b in _BAGS_UP if days[b]]
        return sum(r) if r else None
    o_pd, b_pd = pd(tot["off"]["qx"], no), per_day("base", "qx", nb_b)
    p_pd = per_day("post", "qx", np_b)
    rev_pd_base = per_day("base", "vx", nb_b)
    bags.sort(key=lambda r: -r["units"])
    return {
        "days": no, "baseDays": nb, "postDays": np_, "bags": len(_BAGS_UP),
        "baseFrom": bs.isoformat(), "baseTo": (os_ - timedelta(days=1)).isoformat(),
        "units": round(tot["off"]["q"]), "unitsWalkIn": round(tot["off"]["qx"]),
        "perDay": round(o_pd, 1) if o_pd is not None else None,
        "basePerDay": round(b_pd, 1) if b_pd is not None else None,
        "lift": lift(o_pd, b_pd),
        "revenue": round(tot["off"]["v"]), "revenuePerDay": round(tot["off"]["v"] / no) if no else None,
        "avgPrice": round(tot["off"]["v"] / tot["off"]["qp"]) if tot["off"]["qp"] else None,
        "avgWas": round(priced_was / sum(acc[b]["off"]["qp"] for b in _BAGS_UP if why.get(b, {}).get("priceWas")))
                  if priced_was else None,
        "realDiscPct": round((1 - priced_v / priced_was) * 100, 1) if priced_was else None,
        "discountKes": round(disc_kes),
        "extraUnits": round(tot["off"]["qx"] - b_pd * no) if b_pd is not None else None,
        "extraRevenue": round(tot["off"]["vx"] - rev_pd_base * no) if rev_pd_base is not None else None,
        "stockStart": round(stock_start_tot),
        "sellThrough": round(tot["off"]["q"] / stock_start_tot * 100, 1) if stock_start_tot else None,
        "postPerDay": round(p_pd, 1) if p_pd is not None else None,
        "postVsBase": lift(p_pd, b_pd) if np_ else None,
        "share": round(tot["off"]["q"] / ken["off"] * 100, 1) if ken["off"] else None,
        "baseShare": round(tot["base"]["q"] / ken["base"] * 100, 1) if ken["base"] else None,
        "bagRows": bags,
    }


def build_compare(to_list):
    """TO_DATA.compare: the offers side by side, every offer bag across them, the lift-per-discount fit and each
    bag's current walk-in rate for the Next offer check (docs/timed-offers.md › Offers compared)."""
    global _BAGS_UP, _SHOP_SQL, _TIME_SQL, _FAMILY_OF, _MARKET_SQL
    offs = [(i, t) for i, t in enumerate(to_list) if t.get("cmp")]
    if not offs:
        return None
    # Lift per discount point across the offers (least squares, never below 0 — 3 points are indicative only)
    pts = [(t["cmp"]["realDiscPct"], t["cmp"]["lift"]) for _, t in offs
           if t["cmp"].get("realDiscPct") is not None and t["cmp"].get("lift") is not None]
    slope = 0.0
    if len(pts) >= 2:
        mx = sum(x for x, _ in pts) / len(pts)
        my = sum(y for _, y in pts) / len(pts)
        vx = sum((x - mx) ** 2 for x, _ in pts)
        if vx > 0:
            slope = max(sum((x - mx) * (y - my) for x, y in pts) / vx, 0.0)
    avg_lift = round(sum(y for _, y in pts) / len(pts), 1) if pts else None
    avg_disc = round(sum(x for x, _ in pts) / len(pts), 1) if pts else None
    # Every bag across the offers
    bags = {}
    for i, t in offs:
        for r in t["cmp"]["bagRows"]:
            e = bags.setdefault(r["name"].upper(), {"name": r["name"], "category": r["category"], "offers": []})
            e["category"] = e["category"] or r["category"]
            e["offers"].append(dict(r, offer=i, offerDisc=t["cmp"].get("realDiscPct")))
    # Each bag's walk-in rate now: the last CMP_BASE_DAYS full days, offer days left out, whole of Kenya
    today = date.today()
    s, e = today - timedelta(days=CMP_BASE_DAYS), today - timedelta(days=1)
    keep = (_BAGS_UP, _SHOP_SQL, _TIME_SQL, _FAMILY_OF, _MARKET_SQL)
    _BAGS_UP, _SHOP_SQL, _TIME_SQL, _MARKET_SQL = list(bags), "", "", _KENYA_SQL
    _FAMILY_OF = {str(r["product"]).upper(): str(r["family"]).upper() for r in DEALS}
    try:
        lines = _cmp_lines(s, e, () if DEALS else None)
        days = {d for d in _days(s, e) if not any(a.isoformat() <= d <= b.isoformat() for a, b in ALL_WINDOWS)}
        dd = _deal_days(s, e)
        ndays = {b: len(days - dd.get(b, set())) for b in bags}
        now = {b: _acc() for b in bags}
        for d, prod, sub, bulk, q, v, _deal, _pair, anydeal in lines:
            b = _bucket(prod)
            if not b or b not in now or d not in days or bulk or anydeal or d in dd.get(b, ()):
                continue
            now[b]["qx"] += q
            if not sub:
                now[b]["qpx"] += q
                now[b]["vx"] += v
    finally:
        _BAGS_UP, _SHOP_SQL, _TIME_SQL, _FAMILY_OF, _MARKET_SQL = keep
    for b, x in bags.items():
        n = now[b]
        x["nowPerDay"] = round(n["qx"] / ndays[b], 2) if ndays[b] else None
        was = next((o["was"] for o in reversed(x["offers"]) if o.get("was")), None)
        x["was"] = was
        x["normalPrice"] = round(n["vx"] / n["qpx"]) if n["qpx"] else was
        lifts = [o["lift"] for o in x["offers"] if o.get("lift") is not None]
        x["avgLift"] = round(sum(lifts) / len(lifts)) if lifts else None
        x["units"] = sum(o["units"] for o in x["offers"])
        st = [o for o in x["offers"] if o.get("stockStart")]
        x["sellThrough"] = round(sum(o["units"] for o in st) / sum(o["stockStart"] for o in st) * 100, 1) if st else None
        pr = [o for o in x["offers"] if o.get("price")]
        x["avgPrice"] = round(sum(o["price"] * o["units"] for o in pr) / sum(o["units"] for o in pr)) \
            if pr and sum(o["units"] for o in pr) else None
    return {"offers": [{"index": i, "name": t["name"], "window": t["windowLabel"], **{k: v for k, v in t["cmp"].items()
                                                                                    if k != "bagRows"}}
                       for i, t in offs],
            "bags": sorted(bags.values(), key=lambda x: -x["units"]),
            "fit": {"slope": round(slope, 2), "points": len(pts), "avgLift": avg_lift, "avgDisc": avg_disc},
            "rules": {"baseDays": CMP_BASE_DAYS, "postDays": CMP_POST_DAYS, "bulkQty": BULK_LINE_QTY,
                      "minBase": CMP_MIN_BASE, "nowFrom": s.isoformat(), "nowTo": e.isoformat(),
                      "nowDays": len(days)}}


# ── BUILD ─────────────────────────────────────────────────────

def _win_label(s, e):
    """Window label: "6 Nov 2026", "17–21 Aug 2026", "25 Oct – 07 Nov 2026"."""
    try:
        ds, de = date.fromisoformat(s), date.fromisoformat(e)
    except ValueError:
        return f"{s} – {e}"
    if ds == de:
        return f"{ds.day} {ds:%b %Y}"
    if ds.month == de.month and ds.year == de.year:
        return f"{ds.day}–{de.day} {de:%b %Y}"
    return f"{ds:%d %b} – {de:%d %b %Y}"


def build_offer(offer):
    """Compute the full TO payload for a single offer dict. Rebinds the
    per-offer module globals the SQL helpers and build logic read."""
    global BAGS, _BAGS_UP, _SHOP_SQL, _TIME_SQL, _PRICE_SQL, _NAME_SQL, _SRCS, _PAIRS, _FAMILY_OF, CFG, _MARKET_SQL
    CFG = offer
    BAGS = offer["bags"]
    _BAGS_UP = [b.upper() for b in BAGS]
    _SRCS = offer.get("srcs")
    _MARKET_SQL = "" if _SRCS is not None else _KENYA_SQL      # a campaign: its own tills only (_SHOP_SQL)
    if _SRCS is not None:
        # An Odoo campaign: its till × product pairs only; on a deal day only its own deal lines count, any other
        # day only normal-price sales (no deal at all) — the "before" pace (docs/timed-offers.md › Source).
        # (_ok filters the rows; the SQL only narrows to its tills / products, combo bag lines out.)
        _PAIRS = {(int(r["config_id"]), int(r["product_id"])) for r in offer["rows"]}
        _SHOP_SQL = (f" AND ps.config_id IN ({', '.join(str(c) for c in sorted({c for c, _ in _PAIRS}))})"
                     f" AND pl.product_id IN ({', '.join(str(p) for p in sorted({p for _, p in _PAIRS}))})"
                     " AND NOT COALESCE(pl.sub_product_line, false) ")
        _FAMILY_OF = {str(r["product"]).upper(): str(r["family"]).upper() for r in offer["rows"]}
    else:
        _SHOP_SQL, _PAIRS, _FAMILY_OF = _shop_sql(offer.get("shops")), set(), {}
    _TIME_SQL = _time_sql(offer.get("startTime"), offer.get("endTime"))
    _PRICE_SQL = _price_sql(offer.get("minPrice"), offer.get("maxPrice"))
    _NAME_SQL = _name_sql(offer.get("nameLike"))

    print(f"Fetching timed-offer data: {CFG['name']} ({CFG['startDate']} → {CFG['endDate']})")
    sales_map, sales_live = odoo_window_sales(BAGS, CFG["startDate"], CFG["endDate"], CFG["market"])
    posts_map = offer_kenya_posts(BAGS, CFG["startDate"], CFG["endDate"])

    # ── LIFT: offer-window bags/day vs the pre-offer month-to-date bags/day ──
    # Baseline = 1st of the offer's month → the day before the offer started
    # ("first week … up to when the offer ran"). Daily series feeds the trend chart.
    lift = None
    # Bulk / corporate lines from the 1st of the offer month → offer end (covers the lift's
    # before + during windows). Flagged per bag and excluded from the "ex-bulk" lifts.
    try:
        _bulk = odoo_bulk_lines(date.fromisoformat(CFG["startDate"]).replace(day=1).isoformat(),
                                CFG["endDate"])
    except (ValueError, TypeError):
        _bulk = []

    def _bulk_qty(a, b, bag=None):
        return sum(x["qty"] for x in _bulk if a <= x["date"] <= b and (bag is None or x["bag"] == bag))
    try:
        _os = date.fromisoformat(CFG["startDate"])
        _oe = date.fromisoformat(CFG["endDate"])
        _mstart = _os.replace(day=1)
        # A clearance can begin partway through the offer window — e.g. the Kitengela rejects: the
        # window is the whole month (for counting every reject), but the clearance itself only
        # started on the 18th. `clearanceStart` splits "before" vs "during" at that day (comparing
        # the pre-clearance days from the 1st to the clearance days), so the weekly makes sense and
        # you can judge whether the Kitengela clearance was a good idea. Empty = split at the offer
        # start as usual.
        _split = _os
        if CFG.get("clearanceStart"):
            try:
                _split = date.fromisoformat(CFG["clearanceStart"])
            except (ValueError, TypeError):
                _split = _os
        # Only count clearance days that have actually ELAPSED — dividing a still-running window's
        # sales by its full length (e.g. 13 days to the 30th when only a few have passed) would
        # understate the daily pace. For a finished offer this is just its end date.
        _oe_eff = min(_oe, date.today())
        _dend = _oe_eff
        _daily = odoo_daily_kenya(BAGS, _mstart.isoformat(), _dend.isoformat())
        # For a name-filtered clearance (rejects), also pull the NORMAL (non-[REJECT]) daily for the
        # SAME bags/shops — so the panel can compare normal full-price sales vs the clearance sales.
        _normal_daily = odoo_daily_kenya(BAGS, _mstart.isoformat(), _dend.isoformat(),
                                         name_sql=" AND COALESCE(pt.\"name\",'') NOT ILIKE '%[REJECT]%' ") \
            if _NAME_SQL else {}
        if _daily:
            # An offer that hasn't started yet (start after today) has no offer days and no lift (n/a on the
            # page, like _offer_compare's None) — it showed -100%. Base days stop at today (20 Nov 2026).
            offer_days = max((_oe_eff - _split).days + 1, 0)
            base_days  = (min(_split, date.today()) - _mstart).days   # days before the clearance/offer
            def _sum(a, b):
                return sum(v for k, v in _daily.items() if a <= k <= b)
            base_total  = _sum(_mstart.isoformat(), (_split - timedelta(days=1)).isoformat())
            offer_total = _sum(_split.isoformat(), _oe_eff.isoformat())
            base_per_day  = round(base_total / base_days, 1) if base_days else 0.0
            offer_per_day = round(offer_total / offer_days, 1) if offer_days else 0.0
            lift_pct = round((offer_per_day - base_per_day) / base_per_day * 100) if base_per_day and offer_days else None
            # daily series for the chart (month start → elapsed end; clearance/offer days flagged)
            _series = []
            _d = _mstart
            while _d <= _oe_eff:
                k = _d.isoformat()
                _series.append({"date": k, "bags": _daily.get(k, 0),
                                "normal": _normal_daily.get(k, 0),
                                "off": _split.isoformat() <= k <= _oe_eff.isoformat()})
                _d += timedelta(days=1)
            # weekly buckets (Sun–Sat) across the whole month-to-date — the "week 1,
            # week 2, week 3, offer week" view; the week holding the offer is flagged.
            def _wk_start(d):
                return d - timedelta(days=(d.weekday() + 1) % 7)
            _wk = {}
            _d = _mstart
            while _d <= _dend:
                k = _d.isoformat()
                ws = _wk_start(_d)
                e = _wk.setdefault(ws, {"total": 0, "days": 0, "off": False})
                e["total"] += _daily.get(k, 0)
                e["days"] += 1
                if _split <= _d <= _oe_eff:
                    e["off"] = True
                _d += timedelta(days=1)
            weekly = []
            for _n, ws in enumerate(sorted(_wk), start=1):
                e = _wk[ws]
                # Clamp the week's shown range to within the month (Aug only) — the
                # opening Sun–Sat week starts in July, but we only count/label August.
                _ws_show = max(ws, _mstart)
                _we_show = min(ws + timedelta(days=6), _dend)
                weekly.append({
                    "label": "Wk " + str(_n),
                    "start": _ws_show.isoformat(), "end": _we_show.isoformat(),
                    "total": e["total"], "days": e["days"],
                    "perDay": round(e["total"] / e["days"], 1) if e["days"] else 0.0,
                    "off": e["off"],
                })
            lift = {
                "baseStart": _mstart.isoformat(), "baseEnd": (_split - timedelta(days=1)).isoformat(),
                "baseDays": base_days, "baseTotal": base_total, "basePerDay": base_per_day,
                "offerDays": offer_days, "offerTotal": offer_total, "offerPerDay": offer_per_day,
                "liftPct": lift_pct, "daily": _series, "weekly": weekly,
                "clearanceStart": (_split.isoformat() if CFG.get("clearanceStart") else ""),
            }
            # Same lift with bulk / corporate lines taken out of both windows.
            _bb = _bulk_qty(_mstart.isoformat(), (_split - timedelta(days=1)).isoformat())
            _bo = _bulk_qty(_split.isoformat(), _oe_eff.isoformat())
            if _bb or _bo:
                _bpd = round((base_total - _bb) / base_days, 1) if base_days else 0.0
                _opd = round((offer_total - _bo) / offer_days, 1) if offer_days else 0.0
                lift.update({"bulkBase": _bb, "bulkOffer": _bo,
                             "basePerDayExBulk": _bpd, "offerPerDayExBulk": _opd,
                             "liftPctExBulk": round((_opd - _bpd) / _bpd * 100) if _bpd and offer_days else None})
            # Normal (full-price) vs clearance (reject) over the whole month-to-date window
            # (e.g. 1st→21st), per day — the comparison the reject panel shows.
            if _NAME_SQL:
                _win_days = (_oe_eff - _mstart).days + 1
                _clr_total = _sum(_mstart.isoformat(), _oe_eff.isoformat())      # reject total
                _nrm_total = sum(v for k, v in _normal_daily.items()
                                 if _mstart.isoformat() <= k <= _oe_eff.isoformat())
                lift["cmpNormal"] = True
                lift["winStart"] = _mstart.isoformat(); lift["winEnd"] = _oe_eff.isoformat()
                lift["winDays"] = _win_days
                lift["normalTotal"] = _nrm_total
                lift["normalPerDay"] = round(_nrm_total / _win_days, 1) if _win_days else 0.0
                lift["clearanceTotal"] = _clr_total
                lift["clearancePerDay"] = round(_clr_total / _win_days, 1) if _win_days else 0.0
    except (ValueError, TypeError):
        lift = None

    bag_rows = []
    for b in BAGS:
        bu = b.upper()
        sold  = int(sales_map.get(bu, 0))
        posts = int(posts_map.get(bu, 0))
        bag_rows.append({
            "name":  b,
            "sold":  sold,
            "posts": posts,
            "perPost": round(sold / posts, 1) if posts else None,   # bags sold per post
        })

    bag_rows.sort(key=lambda r: -r["sold"])
    # Catch-all row for name-filtered offers (units that matched [REJECT] but no configured
    # bag) so the table's total equals the real reject total, not the bucketed subset.
    _other_sold = int(sales_map.get(_OTHER_REJECTS.upper(), 0))
    if _other_sold:
        bag_rows.append({"name": _OTHER_REJECTS, "sold": _other_sold, "posts": 0,
                         "perPost": None, "isOther": True})
    total_sold  = sum(r["sold"]  for r in bag_rows)
    total_posts = sum(r["posts"] for r in bag_rows)

    # "16:00" -> "4pm", "16:30" -> "4:30pm"
    def _fmt_time(hm):
        try:
            h, m = (int(x) for x in hm.split(":"))
            ap = "am" if h < 12 else "pm"
            h12 = h % 12 or 12
            return f"{h12}:{m:02d}{ap}" if m else f"{h12}{ap}"
        except (ValueError, AttributeError):
            return hm or ""

    _time_label = (_fmt_time(CFG.get("startTime")) + "–" + _fmt_time(CFG.get("endTime"))) \
        if (CFG.get("startTime") and CFG.get("endTime")) else ""

    best  = max(bag_rows, key=lambda r: r["sold"]) if bag_rows else None
    mostp = max(bag_rows, key=lambda r: r["posts"]) if bag_rows else None

    # ── WHY these bags? stock (clearance) · price · season — a repeatable read ──
    # Discount attribution: avg selling price BEFORE vs DURING the offer per bag.
    # A real markdown shows the price dropping; a flat/higher price means the bag
    # was effectively already at that price, so its sales aren't down to the discount.
    try:
        _os_d = date.fromisoformat(CFG["startDate"])
        _oe_d = date.fromisoformat(CFG["endDate"])
        _ms_d = _os_d.replace(day=1)
        _pre_prices = odoo_bag_prices(BAGS, _ms_d.isoformat(), (_os_d - timedelta(days=1)).isoformat())
        _off_prices = odoo_bag_prices(BAGS, _os_d.isoformat(), _oe_d.isoformat())
    except ValueError:
        _pre_prices, _off_prices = {}, {}
    _stock_map = kenya_stock_by_bag(BAGS)

    def _avg(m, bu):
        e = m.get(bu, {"qty": 0, "val": 0})
        return round(e["val"] / e["qty"]) if e["qty"] else None

    # Days in each window, so we can compare each bag's DAILY pace before vs during.
    _bd = lift.get("baseDays") if lift else None
    _od = lift.get("offerDays") if lift else None

    _cfg_prices  = CFG.get("prices", {})
    # "was" — Odoo Sales Price incl-tax, "now" — offer pricelist incl-tax: only for bags with no deal / config price
    _list_prices = odoo_list_price([b for b in BAGS if not (_cfg_prices.get(b.upper()) or {}).get("was")])
    _offer_prices = odoo_offer_price([b for b in BAGS if not (_cfg_prices.get(b.upper()) or {}).get("now")],
                                     CFG["startDate"], CFG["endDate"])

    why_bags = []
    for r in bag_rows:
        bu = r["name"].upper()
        off_p = _avg(_off_prices, bu)
        pre_p = _avg(_pre_prices, bu)
        sold_at = off_p or pre_p                     # realised avg (what it actually left at)
        # AUTHORITATIVE prices come from ODOO, tax-INCLUSIVE:
        #   was = product Sales Price (list_price ×1.16); now = offer pricelist (fixed ×1.16).
        # Manual config is only a fallback if Odoo has no price; averages are a last resort.
        pr = _cfg_prices.get(bu) or {}
        # Config prices win when present (a manual offer like "300 off" isn't in Odoo's
        # pricelist). Otherwise "now" = the REALISED avg sale price in the window (what the bag
        # actually left at — e.g. the reject clearance price), then the Odoo offer pricelist as a
        # last resort. A clearance "now" can't exceed the "was", so a stray pricelist value
        # (some products carry a wrong fixed_price) is clamped down instead of showing garbage.
        was = (pr.get("was") or None) or _list_prices.get(bu)
        now = (pr.get("now") or None) or off_p or _offer_prices.get(bu)
        if was and now and now > was:
            now = round(off_p) if (off_p and off_p <= was) else was
        if was and now and was > 0:
            disc_kes = was - now
            disc_pct = round((now - was) / was * 100)          # negative = a cut
            discounted = disc_kes > 0
        else:
            was = now = disc_kes = None
            disc_pct = round((off_p - pre_p) / pre_p * 100) if (pre_p and off_p) else None
            discounted = bool(disc_pct is not None and disc_pct <= -3)
        # each bag's own sales pace: units/day before vs during the offer
        pre_q = int(_pre_prices.get(bu, {}).get("qty", 0))
        off_q = int(_off_prices.get(bu, {}).get("qty", 0))
        pre_pd = round(pre_q / _bd, 1) if _bd else None
        off_pd = round(off_q / _od, 1) if _od else None
        bag_lift = round((off_pd - pre_pd) / pre_pd * 100) if (pre_pd and off_pd is not None) else None
        # Bulk / corporate orders behind this bag's lift — shown as the reason, plus the
        # walk-in lift with them removed (same windows as pre_q / off_q above).
        _bag_bulk, bag_lift_ex = [], None
        if _bd is not None and _od is not None and _pre_prices:
            _pre_s, _pre_e = _ms_d.isoformat(), (_os_d - timedelta(days=1)).isoformat()
            _off_s, _off_e = _os_d.isoformat(), _oe_d.isoformat()
            _bag_bulk = [dict(x, window=("before" if x["date"] <= _pre_e else "during"))
                         for x in _bulk if x["bag"] == bu and _pre_s <= x["date"] <= _off_e]
            if _bag_bulk:
                _pq = pre_q - _bulk_qty(_pre_s, _pre_e, bu)
                _oq = off_q - _bulk_qty(_off_s, _off_e, bu)
                _ppd = round(_pq / _bd, 1) if _bd else None
                _opd = round(_oq / _od, 1) if _od else None
                bag_lift_ex = round((_opd - _ppd) / _ppd * 100) if (_ppd and _opd is not None) else None
        sm = _stock_map.get(bu, {"stock": 0, "category": ""})
        _is_other = bool(r.get("isOther"))
        why_bags.append({
            "name": r["name"], "sold": r["sold"], "posts": r["posts"], "stock": sm["stock"],
            "priceWas": was, "priceNow": now, "discountKes": disc_kes,
            "discountPct": disc_pct, "discounted": discounted, "soldAt": sold_at,
            "prePerDay": pre_pd, "offerPerDay": off_pd, "bagLift": bag_lift,
            "bulk": _bag_bulk, "bagLiftExBulk": bag_lift_ex,
            "category": ("Other / variant names" if _is_other else sm["category"]),
            "isOther": _is_other,
        })

    _total_stock = sum(w["stock"] for w in why_bags)
    _cats = sorted({w["category"] for w in why_bags if w["category"]})
    _topstock = max(why_bags, key=lambda w: w["stock"]) if why_bags else None
    _zero_post = [w["name"] for w in why_bags if not w["posts"] and w["sold"] > 0]
    _lift_txt = (f"+{lift['liftPct']}%" if lift and lift.get("liftPct") is not None else "higher")

    # Discount reality — from the real offer pricelist (config), not inferred averages.
    _priced = [w for w in why_bags if w.get("discountKes") is not None]
    _disc   = [w for w in why_bags if w["discounted"]]
    _all_cut = bool(_priced) and all(w["discounted"] for w in _priced)
    _kes  = [w["discountKes"] for w in _priced if w["discountKes"]]
    _pcts = [abs(w["discountPct"]) for w in _priced if w["discountPct"] is not None]
    _deepest = min(_priced, key=lambda w: w["discountPct"]) if _priced else None    # most negative
    _bestseller  = bag_rows[0]  if bag_rows else None
    _best_disc = next((w["discountPct"] for w in why_bags
                       if _bestseller and w["name"] == _bestseller["name"]), None)

    _insights = []
    _n = len(_priced)
    _nw = {2: "Both", 3: "All three", 4: "All four", 5: "All five", 6: "All six"}.get(_n, f"All {_n}")
    _school = "school" in str(CFG.get("name", "")).lower()        # back-to-school wording only for a school campaign
    _least = min(why_bags, key=lambda w: w["sold"]) if why_bags else None
    # 1) On offer? — the real cuts
    if _all_cut:
        _list = ", ".join(f"{w['name']} −{w['discountKes']:,} ({w['discountPct']}%)" for w in _priced)
        _insights.append({"tag": "On offer?", "text":
            f"<b>{_nw} were genuinely on offer</b> — real list-price cuts of KES {min(_kes):,}–{max(_kes):,} "
            f"({min(_pcts)}–{max(_pcts)}% off): {_list}."})
    elif _disc:
        _insights.append({"tag": "On offer?", "text":
            "On offer (real cut): " + ", ".join(f"{w['name']} ({w['discountPct']}%)" for w in _disc) + "."})
    else:
        _insights.append({"tag": "On offer?", "text":
            "No configured offer prices — showing realised averages only."})

    # 2) Did the discount drive it? — depth vs sales
    if _all_cut and _deepest and _bestseller:
        _insights.append({"tag": "Discount vs demand", "text":
            f"Because <b>every bag was cut</b>, the discount and {'back-to-school ' if _school else 'the '}timing can't be fully separated — both applied at once. "
            f"But <b>discount depth didn't decide the winners</b>: the deepest cut, {_deepest['name']} ({_deepest['discountPct']}%), sold only {_deepest['sold']:,}, "
            f"while {_bestseller['name']} led with {_bestseller['sold']:,} on a shallower {_best_disc}% cut. "
            f"The cut opened the door, but <b>demand — which bags people wanted{' for school' if _school else ''} — chose what actually moved</b>."})

    # 3) Stock
    if _topstock and _total_stock:
        _insights.append({"tag": "Stock", "text":
            f"Real inventory behind them — <b>{_total_stock:,} still in stock</b> "
            f"(led by {_topstock['name']} at {_topstock['stock']:,}). The offer draws down a genuine stock position, not a token one."})

    # 4) Season — the school framing only for a back-to-school campaign; otherwise just the categories + zero-post sellers.
    if _all_cut and _cats:
        _zp = _zero_post[:3]
        _season_bag = ((", ".join(_zp[:-1]) + " and " + _zp[-1] if len(_zp) > 1 else _zp[0])
                       + " even sold on zero marketing posts (pure demand). ") if _zp else ""
        _insights.append({"tag": "Season", "text":
            (f"{_nw} sit in <b>{', '.join(c.title() for c in _cats)}</b> — school categories — and the step-up landed in the offer week as schools opened. "
             f"{_season_bag}The timing fits the sales pattern as much as the price cut does.") if _school else
            (f"The {_n} bags span <b>{', '.join(c.title() for c in _cats)}</b>. {_season_bag}".strip())})

    # 5) Corporate / bulk orders — why a bag's lift looks odd, and how it did without them.
    for w in why_bags:
        if not w["bulk"]:
            continue
        _orders = "; ".join(
            f"<b>{x['qty']:,} × {x['product']}</b> ({x['order']}, {x['till']}, {x['date']}, KES {x['value']:,}) "
            f"{'before' if x['window'] == 'before' else 'during'} the offer" for x in w["bulk"])
        _raw = "n/a" if w["bagLift"] is None else f"{w['bagLift']:+d}%"
        _ex = "n/a" if w["bagLiftExBulk"] is None else f"{w['bagLiftExBulk']:+d}%"
        _why = ("it inflated the before-offer pace, so the offer looks worse than it was"
                if all(x["window"] == "before" for x in w["bulk"]) else
                "it inflated the offer pace, so the offer looks better than it was"
                if all(x["window"] == "during" for x in w["bulk"]) else
                "it sits in both windows and distorts the comparison")
        _insights.append({"tag": "Corporate order", "text":
            f"<b>{w['name']}</b> shows <b>{_raw}</b> because of a bulk / corporate order: {_orders} — {_why}. "
            f"<b>Without it, {w['name']} did {_ex}</b> (walk-in pace only)."})

    if _all_cut and _deepest:
        _least_txt = ("sold least" if _least and _least["name"] == _deepest["name"]
                      else f"sold only {_deepest['sold']:,}")
        _verdict = (f"<b>Good move.</b> {_nw} ran a real <b>{min(_pcts)}–{max(_pcts)}% cut</b> and daily sales rose <b>{_lift_txt}</b>"
                    f"{' during back-to-school' if _school else ' in the offer window'}. "
                    f"The catch: <b>discount depth didn't pick the winners</b> — the deepest cut ({_deepest['name']}, {_deepest['discountPct']}%) {_least_txt}, "
                    f"while the {'popular school lines' if _school else 'favourites'} led. "
                    f"Repeat the timing; you can likely <b>trim the deepest cuts</b> on the slow movers without losing volume.")
    else:
        _verdict = ("<b>Tracking live.</b> Per-bag sales over the window for the scoped tills — "
                    "use it to see which lines are clearing and which are stalling, and where to push or restock.")

    why = {"totalStock": _total_stock, "categories": _cats, "allCut": _all_cut,
           "bags": why_bags, "insights": _insights, "verdict": _verdict,
           # Per-variant rows (Colour/Category/Product/Bag Type filterable). Only populated
           # for a name-filtered offer (e.g. the Kitengela [REJECT] tracker); [] otherwise.
           "variants": reject_variants(CFG["startDate"], CFG["endDate"])}

    # ── Price week-by-week: realised avg price per bag per week vs list/offer ──
    # Shows whether each bag was ALREADY selling at/below the offer price before the
    # window (→ timing drove it) or only got cut in the offer week (→ the discount did).
    if lift and lift.get("weekly"):
        _dv = odoo_bag_daily_value(BAGS, lift["baseStart"], date.today().isoformat())
        _pw_bags = []
        for w in why_bags:
            bu = w["name"].upper()
            cells = []
            for wk in lift["weekly"]:
                q = v = 0.0
                dd, de = date.fromisoformat(wk["start"]), date.fromisoformat(wk["end"])
                while dd <= de:
                    c = _dv.get((bu, dd.isoformat()))
                    if c:
                        q += c["qty"]; v += c["val"]
                    dd += timedelta(days=1)
                cells.append({"avg": (round(v / q) if q else None), "qty": int(q)})
            _pw_bags.append({"name": w["name"], "was": w["priceWas"], "now": w["priceNow"], "cells": cells})
        why["priceWeeks"] = {
            "weeks": [{"label": wk["label"], "start": wk["start"], "end": wk["end"], "off": wk["off"]}
                      for wk in lift["weekly"]],
            "bags": _pw_bags,
        }

    cmp = _offer_compare(why_bags)        # Offers compared row (clean baseline, walk-in)

    TO = {
        "name":       CFG["name"],
        "market":     CFG["market"],
        "shops":      CFG.get("shops") or [],
        "scopeLabel": (
            ("Nairobi CBD &middot; " + ", ".join(CFG["shops"]))
            if set(s.lower() for s in (CFG.get("shops") or [])) == {"hazina", "hilton", "starmall", "ktda shop"}
            else f'{CFG["market"]}, {len(CFG["shops"])} shops' if len(CFG.get("shops") or []) > 4
            else (CFG["market"] + " &middot; " + ", ".join(CFG["shops"]))
                if [x for x in (CFG.get("shops") or []) if x.lower() != CFG["market"].lower()]
            else CFG["market"]),
        "kind":       CFG.get("kind") or "config",
        "startDate":  CFG["startDate"],
        "endDate":    CFG["endDate"],
        "timeLabel":  _time_label,
        "windowLabel": _win_label(CFG["startDate"], CFG["endDate"])
                       + (" &middot; " + _time_label + " daily" if _time_label else ""),
        "postWindowLabel": _win_label(*(d.isoformat() for d in post_window(CFG["startDate"], CFG["endDate"]))),
        "lift":       lift,
        "bulkLineQty": BULK_LINE_QTY,
        "why":        why,
        "salesLive":  sales_live,
        "bags":       bag_rows,
        "totalSold":  total_sold,
        "totalPosts": total_posts,
        "perPost":    round(total_sold / total_posts, 1) if total_posts else None,
        "bestName":   best["name"]  if best  else "",
        "bestSold":   best["sold"]  if best  else 0,
        "mostPName":  mostp["name"] if mostp else "",
        "mostPosts":  mostp["posts"] if mostp else 0,
        "cmp":        cmp,
    }

    return TO


# ── DRIVER: build all of the month's offers, stacked on one page ──
# The month-rollover archive + config-clear is handled by month_end.py (it pins
# the closing month, archives its offers to Supabase via monthly_report.py →
# push_to_supabase.py, then clears this config), NOT here — this generator runs
# on every refresh/snapshot and must never race the archive or wipe live data.

def _campaign_offer(c):
    """An Odoo campaign (odoo_deals.campaigns) as a page offer: its families are the bags, each family's
    most common was / deal price its prices, its tills the shops."""
    import collections
    bags, seen, price = [], set(), {}
    for r in c["rows"]:
        f = str(r["family"]).strip()
        if f.upper() not in seen:
            seen.add(f.upper())
            bags.append(f)
        price.setdefault(f.upper(), collections.Counter())[(r["was_incl"] or 0, r["deal_incl"] or 0)] += 1
    s, e = c["start"], c["end"]
    market = " + ".join(sorted({_MARKET_OF_TILL.get(str(t).upper(), "Kenya") for t in c["shops"]})) or "Kenya"
    o = _norm_offer({"name": (f"{s.day} {s:%b} " if s == e else "") + c["name"], "market": market,
                     "startDate": s.isoformat(), "endDate": e.isoformat(), "bags": sorted(bags, key=str.upper),
                     "shops": [t.title() for t in c["shops"]],
                     "prices": {f: {"was": round(w), "now": round(n)}
                                for f, cnt in price.items() for (w, n) in [cnt.most_common(1)[0][0]]}})
    o.update(srcs=c["srcs"], rows=c["rows"], kind=c["kind"], configIds=sorted({r["config_id"] for r in c["rows"]}))
    return o


def month_offers(cfg, m_start, m_end):
    """The month's offers: Odoo's deals from odoo_deals.FROM (Nov 2026), else the config's offers in the month.
    Also fills ALL_WINDOWS (the config offers before Odoo — October's days stay out of every baseline) and DEALS."""
    for o in cfg["offers"]:
        if o.get("nameLike") or o.get("clearanceStart") or o.get("error"):
            continue
        try:
            s, e = date.fromisoformat(o["startDate"]), date.fromisoformat(o["endDate"])
        except (ValueError, TypeError, KeyError):
            continue
        if s < odoo_deals.FROM or m_start < odoo_deals.FROM:
            ALL_WINDOWS.append((s, e))
    in_month = lambda s, e: s <= m_end.isoformat() and e >= m_start.isoformat()     # noqa: E731
    if m_start < odoo_deals.FROM:
        return [o for o in cfg["offers"] if not o.get("error") and in_month(o["startDate"], o["endDate"])]
    DEALS[:] = odoo_deals.deals(m_start - timedelta(days=2 * CMP_BASE_DAYS + 7), m_end)
    _IDX.update(odoo_deals.index(DEALS))
    rows = [r for r in DEALS if in_month(r["date_start"].isoformat(), r["date_end"].isoformat())]
    hide = cfg.get("hide") or set()
    return [_campaign_offer(c) for c in odoo_deals.campaigns(rows)
            if (str(c["name"]).strip().upper(), c["start"].isoformat()) not in hide]


if __name__ == "__main__":
    from lib import report_month
    cfg = load_config()
    m_start, m_end = report_month.live_month_window()
    offers = month_offers(cfg, m_start, m_end)
    errors = [o["error"] for o in cfg["offers"] if o.get("error")]
    for err in errors:
        print("  OFFER ERROR      : " + err)
    # Build every offer of the month (stacked on the page).
    TO_LIST = [build_offer(off) for off in offers]
    errors += posts_gap(offers)
    payload = {"month": f"{m_start:%Y-%m}", "offers": TO_LIST, "compare": build_compare(TO_LIST),
               "source": "odoo" if m_start >= odoo_deals.FROM else "config", "errors": errors}

    # ── INJECT ────────────────────────────────────────────────
    inline_script = (
        "<!-- TIMED_DATA_START -->\n"
        "<script>\n"
        "const TO_DATA = " + json.dumps(payload, ensure_ascii=False).replace("</", "<\\/") + ";\n"
        "const TO_LIST = TO_DATA.offers;\n"
        "const TO = TO_LIST[0] || null;\n"      # back-compat: first offer
        "</script>\n"
        "<!-- TIMED_DATA_END -->"
    )

    html_path = paths.html("timed_offers.html")
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()
    html = re.sub(r"<!-- TIMED_DATA_START -->.*?<!-- TIMED_DATA_END -->",
                  lambda _m: inline_script, html, flags=re.DOTALL)
    paths.write_atomic(html_path, html)

    if not os.environ.get("DENRI_LAUNCHER"):
        webbrowser.open_new_tab(pathlib.Path(html_path).as_uri())

    print(f"timed_offers.html updated  ({payload['month']}, {len(TO_LIST)} offer(s), from {payload['source']}).")
    for TO in TO_LIST:
        lift = TO.get("lift")
        print(f'  "{TO["name"] or "Timed Offer"}"  ({TO["windowLabel"]}, {TO["scopeLabel"]})')
        if lift:
            _lp = lift.get('liftPct')
            _lpx = (('n/a (no pre-offer days)' if not lift.get('baseDays') else 'n/a (0 sold before)')
                    if _lp is None else (('+' if _lp >= 0 else '') + str(_lp) + '%'))
            print(f"    LIFT: offer {lift['offerPerDay']}/day vs pre-offer {lift['basePerDay']}/day -> {_lpx}")
        print(f"    TOTAL sold       : {fmt_int(TO['totalSold'])}   posts: {fmt_int(TO['totalPosts'])}")
    if not TO_LIST:
        print("  (no offers this month.)")
