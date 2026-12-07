"""lib/offer_check.py — the month's offer lists vs Odoo, and the Supabase archive (user, 6 Dec 2026).

Compares every line of the monthly offer uploads (data/offers_monthly.csv: Kenya / Sinza / Uganda combos and
singles; data/deals_kenya.csv: Kenya Power Deals) with what Odoo will charge at the tills, so a missing combo,
a wrong price or a duplicate is caught on the next rebuild instead of at month end. Spec: docs/offer-check.md.

    run(day=None) → {"month", "checked", "ok", "rows": [...], "supabase": {...}}
                    and writes data/offer_exceptions.csv (only the lines that need a fix) + data/offer_check.json

Where Odoo keeps each list (checked 6 Dec 2026):
  combos      family_combo → product_template (the month's official combos are also made through
              pos_combo_request, so requested combos are NOT left out; the price picks the right one).
              Kenya price = list_price × 1.16 (VAT); Sinza / Uganda = that market's pricelist fixed price × 1.18.
  singles     pos_monthly_offer (state active), price_incl, currency = the market's.
  Power Deals any of: a KES pos_monthly_offer, a Kenya pricelist fixed price, a weekly deal labelled "power".
Matching is by bag names (Odoo has no link to the sheet): each "+" part of the sheet's Bags column must find one
of its "/" options in the Odoo name, and the Odoo name must have the same number of parts.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re

from lib import paths

VAT = {"Kenya": 1.16, "Sinza": 1.18, "Uganda": 1.18}
CURRENCY = {"Kenya": "KES", "Sinza": "TZS", "Uganda": "UGX"}
PRICELIST = {"Sinza": "TANZANIA", "Uganda": "UGANDA"}
TOL = 2                                   # price rounding slack (Odoo stores prices before VAT)

# sheet bag name → the word to look for in Odoo names (lower case); default = the first word
KEY = {"TRAVEL": "standard", "MAN BAG": "man", "BIG MAN BAG": "big man", "MINI ZURI": "zuri",
       "MINI SCHOOL": "mini school", "SCHOOL BAG": "school", "DOUBLE PRESS": "double",
       "HANDLED LAPTOP SLEEVE": "sleeve", "MOON BAG": "moon", "MINI UMBRA": "umbra", "MINI MAYA": "mini maya",
       "GYM BAG": "gym", "ZANE MAN": "zane", "LUNCHSET": "lunch"}


def _norm(s):
    s = str(s or "").lower().replace("manbag", "man bag").replace("minizuri", "mini zuri").replace("doublepress", "double press")
    return re.sub(r"\s+", " ", s).strip()


def _key(opt):
    opt = re.sub(r"\s+", " ", opt.strip().upper())
    return KEY.get(opt, opt.split(" ")[0].lower() if opt else "")


def _slots(bags):
    return [[_key(o) for o in part.split("/") if o.strip()] for part in str(bags).split("+") if part.strip()]


def _parts(name):
    return len([p for p in re.split(r"\+| x ", _norm(name)) if p.strip()])


def _matches(slots, name):
    n = _norm(name)
    return _parts(name) == len(slots) and all(any(k and k in n for k in opts) for opts in slots)


COLOURS = {"black", "brown", "grey", "gray", "green", "nude", "red", "spice", "beige", "choco", "chocolate", "maroon",
           "cracked", "mustard", "purple", "blue", "amber", "yellow", "dark", "tt", "lilac", "cream", "pink"}


def _shop_made(name):
    """A combo named with colours ("Safiri Travel Black + Man Bag Grey Combo") is one a shop made for one sale."""
    return bool(COLOURS & set(re.findall(r"[a-z]+", _norm(name))))


def _starts(col, names):
    """Bool mask: the column's name starts with one of `names` (safe on an empty frame)."""
    return col.fillna("").map(lambda o: any(_norm(o).startswith(n) for n in names)).astype(bool)


def _num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _sheet(month_name, year):
    from lib import offer_data
    offers = offer_data.month_rows("offers_monthly.csv", month_name, year)
    deals = offer_data.month_rows("deals_kenya.csv", month_name, year)
    out = []
    for r in offers:
        mkt, typ = r["Market"].strip().title(), r["Type"].strip().title()
        out.append({"market": mkt, "list": "Combos" if typ == "Combo" else "Singles", "offer": r["Name"].strip(),
                    "bags": r.get("Bags") or r["Name"], "price": _num(r.get("Now"))})
    for r in deals:
        if r["Type"].strip().lower().startswith("power"):
            out.append({"market": "Kenya", "list": "Power Deals", "offer": r["Product"].strip(),
                        "bags": r["Product"], "price": _num(r.get("Current"))})
    return out


def _odoo(day):
    from lib import db
    q = lambda s, p=None: db.run_query(s, p or {})          # noqa: E731
    d = {"day": day.isoformat()}
    # Combo products: family_combo, plus the products the combo request hub made (pos_combo_request). The
    # hub's December 2026 poster deals (Sinza, Uganda) were made there and are not all in family_combo.
    combos = q("""
        SELECT pt.id AS tmpl, COALESCE(MAX(fc.name), pt.name) AS name, pt.list_price,
               COALESCE(MIN(fc.create_date), pt.create_date)::date AS created
        FROM product_template pt
        LEFT JOIN family_combo fc ON fc.product_tmpl_id = pt.id AND fc.active
        WHERE pt.active AND (fc.id IS NOT NULL
              OR pt.id IN (SELECT combo_product_id FROM pos_combo_request
                           WHERE state = 'approved' AND combo_product_id IS NOT NULL))
        GROUP BY pt.id, pt.name, pt.list_price, pt.create_date""")
    # Kenya single bags' own price (list price): the Power Deals are set by lowering it for the month (Dec 2026).
    singles = q("""
        SELECT pt.name AS product, pt.list_price FROM product_template pt
        WHERE pt.active AND pt.available_in_pos AND pt.name NOT LIKE '%%+%%'""")
    rules = q("""
        SELECT pl.name AS pricelist, pl.currency_id, i.fixed_price, i.id AS item,
               COALESCE(i.product_tmpl_id, pp.product_tmpl_id) AS tmpl, COALESCE(pt.name, pt2.name) AS product,
               i.date_start::date AS ds, i.date_end::date AS de,
               EXISTS (SELECT 1 FROM pos_weekly_deal_request_product_pricelist_item_rel r
                       WHERE r.product_pricelist_item_id = i.id) AS weekly,
               EXISTS (SELECT 1 FROM pos_monthly_offer_item_rel m WHERE m.item_id = i.id) AS monthly
        FROM product_pricelist_item i JOIN product_pricelist pl ON pl.id = i.pricelist_id
        LEFT JOIN product_template pt ON pt.id = i.product_tmpl_id
        LEFT JOIN product_product pp ON pp.id = i.product_id
        LEFT JOIN product_template pt2 ON pt2.id = pp.product_tmpl_id
        WHERE i.compute_price = 'fixed' AND pl.active
          AND (i.date_start IS NULL OR i.date_start::date <= CAST(:day AS date))
          AND (i.date_end IS NULL OR i.date_end::date >= CAST(:day AS date))""", d)
    monthly = q("""
        SELECT m.id, split_part(m.name, ' @', 1) AS offer, m.price_incl, c.name AS currency, m.date_start, m.date_end
        FROM pos_monthly_offer m JOIN res_currency c ON c.id = m.currency_id
        WHERE m.state = 'active' AND m.date_start <= CAST(:day AS date) AND m.date_end >= CAST(:day AS date)""", d)
    power = q("""
        SELECT pt.name AS product, b.deal_incl, r.date_start, r.date_end
        FROM pos_weekly_deal_request r JOIN pos_weekly_deal_bag b ON b.request_id = r.id
        JOIN product_product pp ON pp.id = b.product_id JOIN product_template pt ON pt.id = pp.product_tmpl_id
        WHERE r.state = 'approved' AND r.label ILIKE '%%power%%'
          AND r.date_start <= CAST(:day AS date) AND r.date_end >= CAST(:day AS date)""", d)
    if combos is None or rules is None or monthly is None or power is None or singles is None:
        raise RuntimeError("Odoo could not be read")
    cur = {92: "KES", 133: "TZS", 43: "UGX"}
    rules["currency"] = rules["currency_id"].map(cur)
    for k in ("weekly", "monthly"):
        rules[k] = rules[k].astype(bool)
    return combos, rules, monthly, power, singles


def _day(v):
    """A date or None (Odoo dates come back as date, datetime, Timestamp or NaT)."""
    if v is None or str(v) in ("NaT", "None", "nan", ""):
        return None
    return v.date() if hasattr(v, "date") and callable(v.date) else v


def _fmt(v):
    return "" if v is None else f"{round(v):,}"


def _check_combo(row, combos, rules, month_start):
    mkt, slots = row["market"], _slots(row["bags"])
    cand = []
    for c in combos.itertuples():
        if not _matches(slots, c.name):
            continue
        ds = de = None
        if mkt == "Kenya":
            price = round(c.list_price * VAT[mkt])
        else:
            r = rules[(rules.tmpl == c.tmpl) & (rules.pricelist == PRICELIST[mkt])]
            rr = r.sort_values("item").iloc[-1] if len(r) else None
            price = round(rr.fixed_price * VAT[mkt]) if rr is not None else None
            if rr is not None:
                ds, de = _day(rr.ds), _day(rr.de)
        cand.append({"name": c.name, "price": price, "ds": ds, "de": de, "tmpl": int(c.tmpl),
                     "new": c.created >= month_start - dt.timedelta(days=7)})
    want = row["price"]
    exact = [c for c in cand if c["price"] is not None and want is not None and abs(c["price"] - want) <= TOL]
    if exact:
        # exact price first, then an official name (no colours: shop-made combos name their colours), then newest
        best = sorted(exact, key=lambda c: (abs(c["price"] - want), _shop_made(c["name"]), not c["new"]))[0]
        best["tmpls"] = [c["tmpl"] for c in exact]           # sales count every Odoo combo sold at this offer's price
        dup = [c for c in cand if _norm(c["name"]) == _norm(best["name"]) and c is not best]
        if dup:      # the list's price is the running one (user, 6 Dec 2026: Sinza Alpha 158,000, not 120,000)
            return best, "OK", ("the list price runs; also in Odoo with this name at "
                                + ", ".join(_fmt(c["price"]) if c["price"] else "no price" for c in dup)
                                + " (not counted; archive it if it is not wanted)")
        if _shop_made(best["name"]):
            return best, "Shop-made only", (f"only a shop-made combo has this price ('{best['name']}'); "
                                            "the official combo for all shops is missing")
        return best, "OK", ""
    priced = [c for c in cand if c["price"] is not None]
    if priced:
        best = sorted(priced, key=lambda c: (not c["new"], abs(c["price"] - (want or 0))))[0]
        return best, "Price differs", f"Odoo {_fmt(best['price'])}, sheet {_fmt(want)}"
    if cand:
        best = sorted(cand, key=lambda c: not c["new"])[0]
        where = f"no price on the {PRICELIST[mkt]} pricelist" if mkt in PRICELIST else "no price"
        return best, "No price", f"'{best['name']}' is in Odoo with {where}"
    return None, "Missing", "no active Odoo combo with these bags"


def _check_single(row, monthly, rules, power, singles=None):
    mkt, want = row["market"], row["price"]
    name = _norm(row["bags"])
    if row["list"] == "Power Deals":
        hits = []
        m = monthly[(monthly.currency == "KES") & _starts(monthly.offer, [name])]
        hits += [("Monthly offer", p, _day(a), _day(b)) for p, a, b in zip(m.price_incl, m.date_start, m.date_end)]
        long_ = rules.de.notna() & rules.ds.notna()
        long_ &= (rules.de.astype("datetime64[ns]") - rules.ds.astype("datetime64[ns]")).dt.days.fillna(0) >= 20
        r = rules[(rules.currency == "KES") & ~rules.weekly & _starts(rules["product"], [name]) & long_]
        hits += [(f"{x.pricelist} rule", round(x.fixed_price * VAT[mkt]), _day(x.ds), _day(x.de)) for x in r.itertuples()]
        w = power[_starts(power["product"], [name])] if len(power) else power
        hits += [("Power deal", p, _day(a), _day(b)) for p, a, b in
                 (zip(w["deal_incl"], w["date_start"], w["date_end"]) if len(w) else [])]
        if singles is not None and len(singles):                    # the bag's own (list) price, no dates
            sp = singles[_starts(singles["product"], [name])]
            for price, n in (sp.list_price * VAT[mkt]).round().value_counts().items():
                hits.append((f"list price ({n} colours)", float(price), None, None))
    else:
        m = monthly[(monthly.currency == CURRENCY[mkt]) & _starts(monthly.offer, [name])]
        hits = [("Monthly offer", p, _day(a), _day(b)) for p, a, b in zip(m.price_incl, m.date_start, m.date_end)]
    if not hits:
        return None, "Missing", "no Odoo offer price for this bag: the tills will not apply the offer price by themselves"
    right = [h for h in hits if want is not None and abs(h[1] - want) <= TOL]
    if right:
        ds = max((h[2] for h in right if h[2]), default=None)          # the narrowest window of the lines found
        de = min((h[3] for h in right if h[3]), default=None)
        nm = right[0][0] if right[0][0].startswith("list price") else f"{len(right)} {right[0][0].lower()} line(s)"
        return {"name": nm, "price": right[0][1], "ds": ds, "de": de}, "OK", (
            f"{len(hits) - len(right)} more Odoo prices for this name (other colours or sizes)" if len(right) < len(hits) else "")
    prices = sorted({round(h[1]) for h in hits})
    return ({"name": hits[0][0], "price": prices[0]}, "Price differs",
            "Odoo " + ", ".join(f"{p:,}" for p in prices[:4]) + f", sheet {_fmt(want)}")


def _botm(day):
    """Bag of the Month from Odoo (POS Requests > Deals, label 'Bag of the Month'): one row per bag, checked that every
    till on the request has a live price rule at the deal price (the request writes one rule per till's pricelist)."""
    from lib import db
    df = db.run_query("""
        SELECT pt.name AS bag, b.was_incl, b.deal_incl, r.date_start, r.date_end, pc.name AS till,
               bool_or(i.id IS NOT NULL AND abs(i.fixed_price * 1.16 - b.deal_incl) <= 2) AS live
        FROM pos_weekly_deal_request r
        JOIN pos_config pc ON pc.id = r.config_id
        JOIN pos_weekly_deal_bag b ON b.request_id = r.id AND b.removed_on IS NULL
        JOIN product_product pp ON pp.id = b.product_id JOIN product_template pt ON pt.id = pp.product_tmpl_id
        LEFT JOIN pos_weekly_deal_request_product_pricelist_item_rel x ON x.pos_weekly_deal_request_id = r.id
        LEFT JOIN product_pricelist_item i ON i.id = x.product_pricelist_item_id AND i.product_id = b.product_id
             AND (i.date_start IS NULL OR i.date_start::date <= CAST(:day AS date))
             AND (i.date_end IS NULL OR i.date_end::date >= CAST(:day AS date))
        WHERE r.label = 'Bag of the Month' AND r.state = 'approved'
          AND r.date_start <= CAST(:day AS date) AND r.date_end >= CAST(:day AS date)
        GROUP BY 1, 2, 3, 4, 5, 6""", {"day": day.isoformat()})
    if df is None:
        raise RuntimeError("Odoo Bag of the Month could not be read")
    rows = []
    for (bag, was, now, ds, de), g in df.groupby(["bag", "was_incl", "deal_incl", "date_start", "date_end"]):
        off = sorted(g[~g.live.astype(bool)].till)
        rows.append({"market": "Kenya", "list": "Bag of the Month", "offer": bag, "sheetPrice": float(now),
                     "was": float(was or 0), "dates": f"{ds} to {de}", "odoo": f"{len(g)} tills, was {_fmt(was)}",
                     "odooPrice": float(now), "ds": _day(ds), "de": _day(de),
                     "status": "OK" if not off else "Not live everywhere",
                     "note": "" if not off else "no live price rule at " + ", ".join(off)
                             + " (the till charges the normal price or another rule)"})
    return rows


def _sales(rows, day, month_start):
    """Each listed combo's till sales, month to date and the last 7 days, from its Odoo combo products (the combo's
    own line, not its bag lines). A combo with no Odoo product, or no sale, gets 0: the list shows every combo."""
    from lib import db
    ids = sorted({t for r in rows for t in r.get("tmpls") or []})
    got = {}
    if ids:
        df = db.run_query(f"""
            SELECT pp.product_tmpl_id AS tmpl,
                   SUM(l.qty) AS month,
                   SUM(CASE WHEN (o.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date
                                 > CAST(:day AS date) - 7 THEN l.qty ELSE 0 END) AS last7
            FROM pos_order_line l JOIN pos_order o ON o.id = l.order_id
            JOIN product_product pp ON pp.id = l.product_id
            WHERE pp.product_tmpl_id IN ({",".join(str(i) for i in ids)})
              AND NOT COALESCE(l.sub_product_line, false) AND o.state IN ('paid', 'done', 'invoiced')
              AND (o.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date
                  BETWEEN CAST(:ms AS date) AND CAST(:day AS date)
            GROUP BY 1""", {"ms": month_start.isoformat(), "day": day.isoformat()})
        if df is None:
            raise RuntimeError("Odoo combo sales could not be read")
        got = {int(r.tmpl): (float(r.month or 0), float(r.last7 or 0)) for r in df.itertuples()}
    # Sinza / Uganda tills ring a combo's bags as separate lines: count those combos from receipts, as the combos
    # pages do (lib/receipt_combos, keyed by the list's combo Name). Kenya: the combo products above.
    rec, rec_single = {}, {}
    for mkt, key in (("Sinza", "sinza"), ("Uganda", "uganda")):
        try:
            import sys
            sys.path.insert(0, paths.root("generators"))
            import self_made_combos as smc
            from lib import receipt_combos
            infer, _ = smc.bag_classifier(set())
            summ = receipt_combos.market_summary(key, month_start, day, infer) or {}
            since = day - dt.timedelta(days=6)
            cnt = lambda tab: {n.strip().upper(): (e.get("count", 0), sum(v for d_, v in (e.get("days") or {}).items()   # noqa: E731
                                                                         if dt.date.fromisoformat(d_) >= since))
                               for n, e in (summ.get(tab) or {}).items()}
            rec[mkt] = cnt("running")
            rec_single[mkt] = cnt("singlesOffer")
        except Exception as e:                               # noqa: BLE001
            print(f"  WARNING: {mkt} receipt combos unavailable ({e}); combo products used")
    # Kenya single bags sold this month (Power Deals: a Power Deal runs at every Kenya shop all month)
    ke = db.run_query("""
        SELECT UPPER(pt.name) AS product, SUM(l.qty) AS month,
               SUM(CASE WHEN (o.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date
                             > CAST(:day AS date) - 7 THEN l.qty ELSE 0 END) AS last7
        FROM pos_order_line l JOIN pos_order o ON o.id = l.order_id
        JOIN pos_session ps ON ps.id = o.session_id JOIN pos_config pc ON pc.id = ps.config_id
        JOIN product_product pp ON pp.id = l.product_id JOIN product_template pt ON pt.id = pp.product_tmpl_id
        WHERE lower(pc.name) NOT IN ('sinza', 'dar-es-alam', 'uganda') AND pt.name NOT LIKE '%%+%%'
          AND NOT COALESCE(l.sub_product_line, false) AND o.state IN ('paid', 'done', 'invoiced')
          AND (o.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date
              BETWEEN CAST(:ms AS date) AND CAST(:day AS date)
        GROUP BY 1""", {"ms": month_start.isoformat(), "day": day.isoformat()})
    for r in rows:
        if r["list"] == "Power Deals" and ke is not None:
            m = ke[_starts(ke["product"], [_norm(r["offer"])])]
            r["sold"], r["sold7"], r["soldFrom"] = round(m["month"].sum()), round(m["last7"].sum()), "Kenya single sales"
            continue
        if r["list"] == "Singles" and r["market"] in rec_single:
            r["sold"], r["sold7"] = rec_single[r["market"]].get(r["offer"].strip().upper(), (0, 0))
            r["soldFrom"] = "receipts"
            continue
        if r["list"] != "Combos":
            continue
        if r["market"] in rec:
            r["sold"], r["sold7"] = rec[r["market"]].get(r["offer"].strip().upper(), (0, 0))
            r["soldFrom"] = "receipts"
        else:
            r["sold"] = round(sum(got.get(t, (0, 0))[0] for t in r.get("tmpls") or []))
            r["sold7"] = round(sum(got.get(t, (0, 0))[1] for t in r.get("tmpls") or []))
            r["soldFrom"] = "combo products"


def _deal_sales(month_start, day):
    """Sales ON each Odoo deal this month (its tills, its dates; lib/odoo_deals, the Bags on Offer rule):
    {"botm": {product: [month, last7, price]}, "dow": [{campaign, start, end, bag, price, tills, sold, sold7}]}."""
    from lib import db, odoo_deals
    rows = odoo_deals.deals(month_start, day)
    camps = odoo_deals.campaigns(rows)
    df = db.run_query(f"""
        SELECT ps.config_id AS cfg, pl.product_id AS pid, {odoo_deals.ke_date("p")} AS d, SUM(pl.qty) AS q
        FROM pos_order p JOIN pos_order_line pl ON pl.order_id = p.id
        JOIN pos_session ps ON ps.id = p.session_id
        WHERE {odoo_deals.ke_date("p")} BETWEEN CAST(:s AS date) AND CAST(:e AS date)
          AND p.state IN ('paid', 'done', 'invoiced') AND pl.qty <> 0
          AND {odoo_deals.on_offer_sql(order="p", line="pl", config="ps.config_id")}
        GROUP BY 1, 2, 3""", {"s": month_start.isoformat(), "e": day.isoformat()})
    if df is None:
        raise RuntimeError("Odoo deal sales could not be read")
    idx = odoo_deals.index(rows)
    src_of = {}                                          # deal src → campaign key
    for c in camps:
        if c["name"] in ("Bag of the Month", "Deals of the Week"):
            for s_ in c["srcs"]:
                src_of[s_] = (c["name"], c["start"])
    info = {}                                            # (campaign, start, bag) → figures
    for c in camps:
        if (c["name"], c["start"]) not in set(src_of.values()):
            continue
        for r in c["rows"]:
            bag = r["product"] if c["name"] == "Bag of the Month" else r["family"]
            g = info.setdefault((c["name"], c["start"], bag), {"campaign": c["name"], "start": c["start"], "end": c["end"],
                                                               "bag": bag, "prices": set(), "tills": set(),
                                                               "pids": set(), "sold": 0, "sold7": 0})
            g["prices"].add(round(r["deal_incl"]))
            g["tills"].add(r["config_id"])
            g["pids"].add((r["src"], int(r["product_id"])))
    since = day - dt.timedelta(days=6)
    for r in df.itertuples():
        d = r.d if isinstance(r.d, dt.date) else dt.date.fromisoformat(str(r.d)[:10])
        for s_ in odoo_deals.deals_on(idx, r.cfg, r.pid, d):
            k = src_of.get(s_)
            if not k:
                continue
            for key, g in info.items():
                if key[:2] == k and (s_, int(r.pid)) in g["pids"]:
                    g["sold"] += float(r.q or 0)
                    g["sold7"] += float(r.q or 0) if d >= since else 0
                    break
            break                                        # one deal per line
    out = []
    for g in sorted(info.values(), key=lambda g: (g["campaign"], g["start"], g["bag"])):
        p = sorted(g["prices"])
        out.append({"campaign": g["campaign"], "start": g["start"], "end": g["end"], "bag": g["bag"],
                    "price": p[0] if len(p) == 1 else None, "priceText": " to ".join(f"{x:,}" for x in (p[0], p[-1])) if len(p) > 1 else "",
                    "tills": len(g["tills"]), "sold": round(g["sold"]), "sold7": round(g["sold7"])})
    return out


def _sales_list(rows, deals, month_start, day):
    """Every offer this month, sold or not, by offer type (user, 6 Dec 2026: "which combo has not sold, and in the
    other offer types too")."""
    names = {"Combos": "Combos", "Power Deals": "Power Deals", "Singles": "Singles"}
    out = [{"type": names[r["list"]], "market": r["market"], "offer": r["offer"], "price": r.get("sheetPrice"),
            "sold": r.get("sold", 0), "sold7": r.get("sold7", 0),
            "info": "In Odoo" if r["status"] == "OK" else r["status"], "ok": r["status"] == "OK"}
           for r in rows if r["list"] in names]
    for g in deals:
        lo = max(g["start"], month_start)
        when = f"{g['start']:%d %b} to {g['end']:%d %b}, {g['tills']} tills"
        out.append({"type": g["campaign"], "market": "Kenya", "offer": g["bag"], "price": g["price"],
                    "priceText": g["priceText"], "sold": g["sold"], "sold7": g["sold7"],
                    "info": when + (f" (sold from {lo:%d %b})" if lo > g["start"] else ""), "ok": True,
                    "upcoming": g["start"] > day})
    return out


def _dates(hit):
    if not hit or not (hit.get("ds") or hit.get("de")):
        return "no end date" if hit else ""
    return f"{hit.get('ds') or 'open'} to {hit.get('de') or 'open'}"


def _window(ds, de, month_start, month_end, status, note):
    """The shared lists run the whole month, 1st to last day (user, 6 Dec 2026): the Odoo price must too.
    No date in Odoo = always on (Kenya combos are priced by the product's own list price)."""
    short = []
    if ds and ds > month_start:
        short.append(f"starts {ds:%d %b}")
    if de and de < month_end:
        short.append(f"ends {de:%d %b}")
    if not short:
        return status, note
    return "Wrong dates", f"Odoo price {' and '.join(short)}; the offer runs {month_start:%d %b} to {month_end:%d %b}"


def supabase_status(month_start):
    """Is Supabase reachable, and is last month archived? {"state": ok|behind|down|no-config, "note"}."""
    want = (month_start - dt.timedelta(days=1)).strftime("%Y-%m")
    try:
        from dotenv import load_dotenv
        load_dotenv(paths.root(".env"))
    except Exception:                                        # noqa: BLE001
        pass
    url = os.environ.get("SUPABASE_DB_URL")
    if not url:
        return {"state": "no-config", "want": want, "note": "SUPABASE_DB_URL is not in .env"}
    try:
        import psycopg2
        with psycopg2.connect(url, connect_timeout=6) as c, c.cursor() as cur:
            cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'denri_mkt_monthly'")
            cols = [r[0] for r in cur.fetchall()]
            col = next((x for x in ("month_key", "month", "report_month") if x in cols), None)
            if not col:
                return {"state": "behind", "want": want, "note": "table denri_mkt_monthly not found"}
            cur.execute(f"SELECT max({col})::text FROM denri_mkt_monthly")
            last = (cur.fetchone()[0] or "")[:7]
    except Exception as e:                                   # noqa: BLE001
        msg = str(e).strip().splitlines()[0][:160]
        hint = " (the project is probably paused: restore it in the Supabase dashboard)" if \
            any(k in msg for k in ("not available", "CIRCUITBREAKER", "Tenant", "timeout")) else ""
        return {"state": "down", "want": want, "note": msg + hint}
    if last >= want:
        return {"state": "ok", "want": want, "last": last, "note": f"last archived month {last}"}
    return {"state": "behind", "want": want, "last": last,
            "note": f"last archived month {last or 'none'}; {want} missing: run scripts/month_end.py"}


def run(day=None, with_supabase=True):
    from lib import offer_data
    day = day or dt.date.today()
    month_start = day.replace(day=1)
    month_end = (month_start.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    month_name, year = f"{month_start:%B}", month_start.year
    sheet = _sheet(month_name, year)
    combos, rules, monthly, power, singles = _odoo(day)
    rows = []
    for s in sheet:
        if s["list"] == "Combos":
            hit, status, note = _check_combo(s, combos, rules, month_start)
        else:
            hit, status, note = _check_single(s, monthly, rules, power, singles)
        if status == "OK" and hit:
            status, note = _window(hit.get("ds"), hit.get("de"), month_start, month_end, status, note)
        rows.append({"market": s["market"], "list": s["list"], "offer": s["offer"], "sheetPrice": s["price"],
                     "tmpls": (hit or {}).get("tmpls") or ([hit["tmpl"]] if hit and hit.get("tmpl") else []),
                     "odoo": (hit or {}).get("name", ""), "odooPrice": (hit or {}).get("price"),
                     "odooDates": _dates(hit), "status": status, "note": note})
    _sales(rows, day, month_start)        # till sales of each listed combo, 0 included (user, 6 Dec 2026)
    try:
        deals = _deal_sales(month_start, day)
    except Exception as e:                               # noqa: BLE001
        print(f"  WARNING: deal sales unavailable ({e})")
        deals = []
    for b in _botm(day):                  # Bag of the Month: from Odoo itself (no list is shared for it)
        if b["status"] == "OK":
            b["status"], b["note"] = _window(b["ds"], b["de"], month_start, month_end, "OK", "")
        b["odooDates"] = _dates(b)
        rows.append(b)
    if not sheet:
        rows.append({"market": "All", "list": "Upload", "offer": f"{month_name} offer lists", "sheetPrice": None,
                     "odoo": "", "odooPrice": None, "status": "Missing",
                     "note": f"no {month_name} rows in data/offers_monthly.csv / deals_kenya.csv: upload the month's lists"})
    res = {"month": f"{month_name} {year}", "asOf": day.isoformat(), "built": dt.datetime.now().strftime("%d %b %Y %H:%M"),
           "checked": sum(r["list"] != "Upload" for r in rows), "ok": sum(r["status"] == "OK" for r in rows), "rows": rows,
           "sales": _sales_list(rows, deals, month_start, day),
           "supabase": supabase_status(month_start) if with_supabase else None}
    _write(res)
    return res


def _write(res):
    bad = [r for r in res["rows"] if r["status"] != "OK"]
    with open(paths.data("offer_exceptions.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Month", "Market", "List", "Offer", "Sheet price", "Odoo match", "Odoo price", "Status", "What to fix"])
        for r in bad:
            w.writerow([res["month"], r["market"], r["list"], r["offer"], _fmt(r["sheetPrice"]), r["odoo"],
                        _fmt(r["odooPrice"]), r["status"], r["note"]])
        sb = res.get("supabase") or {}
        if sb and sb.get("state") != "ok":
            w.writerow([res["month"], "All", "Supabase archive", sb.get("want", ""), "", "", "", sb.get("state"), sb.get("note")])
    with open(paths.data("offer_check.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1, default=str)


if __name__ == "__main__":
    r = run()
    print(f"Offer check, {r['month']}: {r['ok']} of {r['checked']} offer lines match Odoo.")
    for x in r["rows"]:
        if x["status"] != "OK":
            print(f"  {x['status']:<13} {x['market']:<6} {x['list']:<11} {x['offer']:<45} {x['note']}")
    print(f"  Supabase: {(r['supabase'] or {}).get('state')} - {(r['supabase'] or {}).get('note')}")
    print(f"  Wrote {paths.data('offer_exceptions.csv')}")
