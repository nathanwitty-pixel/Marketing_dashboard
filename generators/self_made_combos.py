"""
self_made_combos.py
─────────────────────────────────────────────────────────────────
Self-Made Combos vs Running Combos — for the current month (live).

Staff create ad-hoc combos on the POS via a Combo Request (Odoo model
pos.combo.request → the CBR/2026/NNNN references). Each request carries a
`combo_product_id` that points at the product_template created for that combo,
so when it sells it lands in POS sales (pos_order_line) linked back to the CBR.

We now read the real request table (SELECT access granted), so every combo sold
this month is split by the *actual* CBR link, not a name heuristic:
  • Self-made  — the sold product's template IS a CBR combo_product_id
  • Running    — everything else (the official offer-sheet combos)

We also surface the request log itself — CBR ref · combo · shop · requested by ·
approved-by-Lloyd · state · date — including rejected/pending requests that never
reached the tills.

Scoped to the Kenya tills (the combos run there). Injects `SMC` into
self_made_combos.html between the SMC_DATA markers.
─────────────────────────────────────────────────────────────────
"""

import re, os, sys, json, webbrowser, pathlib, datetime, difflib, itertools

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # project root → lib/
from lib import paths
from lib import marketing_posts
from lib import db, report_month, oos_callbacks, colours

HTML = paths.html("self_made_combos.html")


def fmt(n):
    return f"{int(round(n)):,}"


# Combos sold this month, split by the real CBR link (combo_product_id).
COMBO_SQL = """
WITH cbr AS (
    SELECT DISTINCT combo_product_id
    FROM pos_combo_request
    WHERE combo_product_id IS NOT NULL
      AND COALESCE(reason, '') NOT ILIKE '%%poster deal%%'   -- head-office monthly combos are running, not self-made
)
SELECT pt."name" AS product,
       pt.id      AS tmpl_id,
       SUM(pl.qty)::int AS qty,
       ROUND(SUM(pl.price_subtotal_incl))::numeric AS value,
       (pt.id IN (SELECT combo_product_id FROM cbr)) AS is_cbr,
       -- include_all = the POS combo picker offers the FULL range of a category
       -- (e.g. "Select any 2" across every Lola/Mini Zuri/Trecento colour). That
       -- is the defining mark of an official running combo; a self-made CBR combo
       -- is a fixed, specific pairing (include_all is false).
       COALESCE((SELECT BOOL_OR(pcx.include_all) FROM product_combo pcx
                 WHERE pcx.product_template_id = pt.id), FALSE) AS include_all,
       -- Colour range: total picker options across the combo's categories. A
       -- running/official combo offers a wide range (the shop attendant chooses
       -- the colour); a self-made CBR combo is locked to one specific pairing.
       (SELECT COUNT(*) FROM product_combo pcx
          JOIN product_combo_product_product_rel r ON r.product_combo_id = pcx.id
        WHERE pcx.product_template_id = pt.id) AS colour_options
FROM pos_order p
JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid')
  AND pl.qty <> 0
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  -- A combo follows the naming convention "A + B" — every real running and
  -- self-made combo does. We do NOT treat "has a product_combo definition" as
  -- sufficient: single bags occasionally carry a stray combo/include_all flag
  -- (e.g. "Big Man Bag Grey", a KES 1,810 single bag), which must not be counted.
  AND pt."name" LIKE '%+%'
  AND pt."name" NOT ILIKE '%delivery%'
  AND pt."name" NOT ILIKE '%customization%'
GROUP BY pt."name", pt.id
ORDER BY qty DESC, value DESC
"""

# Combo units / revenue per SHOP (till) — the same rows as COMBO_SQL (same filters), split by till,
# for "Self-made combos by shop" (which shop leads with self-made combos).
SM_BY_SHOP_SQL = """
SELECT pt."name" AS product, COALESCE(pc."name", '(no till)') AS till, __WK__ AS wk,
       SUM(pl.qty)::int AS qty, ROUND(SUM(pl.price_subtotal_incl))::numeric AS value,
       (pt.id IN (SELECT DISTINCT combo_product_id FROM pos_combo_request WHERE combo_product_id IS NOT NULL
                  AND COALESCE(reason, '') NOT ILIKE '%%poster deal%%')) AS is_cbr
FROM pos_order p
JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid')
  AND pl.qty <> 0
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" LIKE '%+%'
  AND pt."name" NOT ILIKE '%delivery%'
  AND pt."name" NOT ILIKE '%customization%'
GROUP BY pt."name", COALESCE(pc."name", '(no till)'), pt.id, wk
"""   # __WK__ is swapped for _WK_EXPR (defined further down) when the query runs
# Combo requests (CBR) raised per till in the month — "did this shop ask for any self-made combos?".
CBR_REQUESTS_BY_SHOP_SQL = """
SELECT COALESCE(pc."name", '(no till)') AS till, COUNT(*) AS requests,
       SUM(CASE WHEN r.state = 'approved' THEN 1 ELSE 0 END) AS approved
FROM pos_combo_request r LEFT JOIN pos_config pc ON pc.id = r.config_id
WHERE r.create_date::date BETWEEN :start_date AND :end_date
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
GROUP BY 1
"""
_TILL_LABEL = {"ktda shop": "KTDA", "ktda": "KTDA", "website sales": "Website", "website": "Website", "staff pos": "Staff POS"}

# Units per combo per DAY — the same rows as COMBO_SQL (same filters), split by date, so the
# running-combo cross-sell hover can say WHEN each self-made combo sold ("03 Oct ×1 · 05 Oct ×2").
COMBO_DATES_SQL = """
SELECT pt."name" AS product, p.date_order::date AS d, SUM(pl.qty)::int AS qty
FROM pos_order p
JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid')
  AND pl.qty <> 0
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" LIKE '%+%'
  AND pt."name" NOT ILIKE '%delivery%'
  AND pt."name" NOT ILIKE '%customization%'
GROUP BY pt."name", p.date_order::date
HAVING SUM(pl.qty) <> 0
"""

# Per combo SALE, the bags actually printed — Odoo stores the chosen components in
# pos_order_line.combo_product_attribute_values (e.g. "Mini Umbra Grey", "Mega Black").
# This lets us attribute a combo like "Mega + Man Bag or Mini Umbra or Neo Man Bag"
# to the specific bag the customer picked, instead of the bundle as a whole.
# A refund line's own list is "[]", so `orig_attrs` carries the refunded sale line's list (_line_attrs).
COMBO_COMPONENTS_SQL = """
SELECT pt.id AS tmpl_id, pl.qty::int AS qty,
       COALESCE(pl.combo_product_attribute_values, '') AS attrs,
       COALESCE(orig.combo_product_attribute_values, '') AS orig_attrs
FROM pos_order p
JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_order_line orig ON orig.id = pl.refunded_orderline_id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" LIKE '%+%'
"""

# Odoo location codes for live-stock fallback (excludes the WIP/production
# placeholder locations that hold a bogus ~44k/variant).
_KENYA_SHOP_CODES = ('STAR', 'MSA', 'NAKS', 'ELD', 'KSM', 'MERU', 'THK', 'HAZ',
                     'KITE', 'NAN', 'KAK', 'HTN', 'KSI', 'KTDA', 'BUSIA', 'RONG', 'NYERI')
_SINZA_CODES  = ('DAR',)   # Dar-es-Salaam warehouse serves the Sinza region
_UGANDA_CODES = ('UG',)

# Deal sheet location label ← Odoo POS-config (till) name. Used to break each Deal
# of the Week's Odoo sales down by the shop that actually ran it, so a per-shop card
# shows that shop's own sales — not the bag's Kenya-wide total.
_SHOP_TO_LOC = {
    "STARMALL": "Starmall", "MOMBASA": "Mombasa", "NAKURU": "Nakuru",
    "ELDORET": "Eldoret", "KISUMU": "Kisumu", "MERU": "Meru", "THIKA": "Thika",
    "HAZINA": "Hazina", "KITENGELA": "Kitengela", "NANYUKI": "Nanyuki",
    "KAKAMEGA": "Kakamega", "HILTON": "Hilton", "KISII": "Kisii",
    "KTDA SHOP": "KTDA", "BUSIA": "Busia", "RONGAI": "Rongai", "NYERI": "Nyeri",
    "WEBSITE SALES": "Website",
}
# Shop → sales region, for the per-shop combo-button chips: a shop is flagged red when
# it rings less than half of the best-performing shop in its own region. The mapping is
# maintained in docs/shop-regions.md (edit the table there — no code change needed); this
# dict is the fallback if that file is missing or unparseable.
_SHOP_REGION_DEFAULT = {
    "HAZINA": "Nairobi CBD", "HILTON": "Nairobi CBD", "STARMALL": "Nairobi CBD",
    "KTDA": "Nairobi CBD",
    "KITENGELA": "Nairobi Metropolitan", "RONGAI": "Nairobi Metropolitan",
    "MOMBASA": "Coastal Region",
    "KAKAMEGA": "Western & Nyanza", "KISUMU": "Western & Nyanza",
    "KISII": "Western & Nyanza", "BUSIA": "Western & Nyanza",
    "MERU": "Central Region", "NANYUKI": "Central Region", "THIKA": "Central Region",
    "NYERI": "Central Region",
    "ELDORET": "Rift Valley", "NAKURU": "Rift Valley",
    "WEBSITE": "Online",
}


def _load_shop_regions():
    """Shop → Region from docs/shop-regions.md (lib/shop_regions); the built-in default if unreadable."""
    from lib import shop_regions
    return shop_regions.load(_SHOP_REGION_DEFAULT)


_SHOP_REGION = _load_shop_regions()

# Deal sheet location label ← Odoo stock-location code (for per-shop live stock).
# Website is online-only (no physical shelf), so it has no stock code here.
_STOCK_CODE_TO_LOC = {
    "STAR": "Starmall", "MSA": "Mombasa", "NAKS": "Nakuru", "ELD": "Eldoret",
    "KSM": "Kisumu", "MERU": "Meru", "THK": "Thika", "HAZ": "Hazina",
    "KITE": "Kitengela", "NAN": "Nanyuki", "KAK": "Kakamega", "HTN": "Hilton",
    "KSI": "Kisii", "KTDA": "KTDA", "BUSIA": "Busia", "RONG": "Rongai",
    "NYERI": "Nyeri",
}


def _odoo_stock_for(codes):
    """{UPPER(product name): on-hand units} for standalone bags in the given Odoo
    shop-location codes. Live fallback for stock the offer sheet reports as 0."""
    if not codes:
        return {}
    inlist = ", ".join("'" + c + "'" for c in codes)
    sql = f"""
    SELECT UPPER(pt."name") AS name, SUM(q.quantity)::int AS qty
    FROM stock_quant q
    JOIN stock_location l ON l.id = q.location_id AND l.usage = 'internal'
    JOIN product_product pp ON pp.id = q.product_id
    JOIN product_template pt ON pt.id = pp.product_tmpl_id
    WHERE split_part(l.complete_name, '/', 1) IN ({inlist})
      AND pt."name" NOT LIKE '%+%'
    GROUP BY UPPER(pt."name")
    HAVING SUM(q.quantity) > 0
    """
    try:
        df = db.run_query(sql, {})
    except Exception:
        return {}
    if df is None or df.empty:
        return {}
    return {str(r["name"]).upper(): int(r["qty"] or 0) for _, r in df.iterrows()}


def _odoo_stock_by_shop(code_to_loc):
    """{sheet-loc label: {UPPER(product name): on-hand units}} — live per-shop stock,
    one shop at a time, so a Deal of the Week card can show that shop's own stock."""
    codes = list(code_to_loc.keys())
    if not codes:
        return {}
    inlist = ", ".join("'" + c + "'" for c in codes)
    sql = f"""
    SELECT split_part(l.complete_name, '/', 1) AS code,
           UPPER(pt."name") AS name, SUM(q.quantity)::int AS qty
    FROM stock_quant q
    JOIN stock_location l ON l.id = q.location_id AND l.usage = 'internal'
    JOIN product_product pp ON pp.id = q.product_id
    JOIN product_template pt ON pt.id = pp.product_tmpl_id
    WHERE split_part(l.complete_name, '/', 1) IN ({inlist})
      AND pt."name" NOT LIKE '%+%'
    GROUP BY code, UPPER(pt."name")
    HAVING SUM(q.quantity) > 0
    """
    out = {}
    try:
        df = db.run_query(sql, {})
    except Exception:
        return {}
    if df is None or df.empty:
        return {}
    for _, r in df.iterrows():
        loc = code_to_loc.get(str(r["code"]).strip().upper())
        if loc:
            out.setdefault(loc, {})[str(r["name"]).upper()] = int(r["qty"] or 0)
    return out


_AUGMENTED_STOCK = {}   # Kenya bag stock (sheet + Odoo fallback), shared with _enrich_deals
_SZ_STOCK = {}          # Sinza bag stock (live Odoo on-hand), for the not-on-offer stock column
_UG_STOCK = {}          # Uganda bag stock (live Odoo on-hand)

# The combo-request log for the month (all states).
REQUEST_SQL = """
SELECT r.name        AS cbr,
       r.combo_name  AS combo,
       r.state       AS state,
       r.approved_by_lloyd AS lloyd,
       COALESCE(r.price_incl, 0)::numeric AS price,
       pc."name"     AS shop,
       rp."name"     AS requested_by,
       r.create_date AS requested_on,
       r.decision_date AS decided_on,
       r.reject_reason AS reject_reason,
       r.combo_product_id AS tmpl_id
FROM pos_combo_request r
LEFT JOIN pos_config  pc ON pc.id = r.config_id
LEFT JOIN res_users   ru ON ru.id = r.user_id
LEFT JOIN res_partner rp ON rp.id = ru.partner_id
WHERE r.create_date::date BETWEEN :start_date AND :end_date
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
ORDER BY r.create_date DESC, r.id DESC
"""

# Per-combo units sold per Sun-Sat week. WK index = weeks since the Sunday on/before
# the month's first day (:anchor, precomputed in Python), so WK1 = the week
# containing day 1, then each Sunday starts a new week — the offer sheet's structure.
_WK_EXPR = ("(((p.date_order::date - (EXTRACT(DOW FROM p.date_order::date)::int)) "
            "- :anchor) / 7 + 1)")
_COMBO_WHERE = """
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" LIKE '%+%'
  AND pt."name" NOT ILIKE '%delivery%'
  AND pt."name" NOT ILIKE '%customization%'
"""
COMBO_WEEKLY_SQL = f"""
SELECT pt.id AS tmpl_id, pt."name" AS product, {_WK_EXPR} AS wk, SUM(pl.qty)::int AS units
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
{_COMBO_WHERE}
GROUP BY pt.id, pt."name", wk
"""
# A whole month's combo sales (all combos) per Sun-Sat week — used for the August
# baseline and the September-so-far tally.
MONTH_WEEKLY_SQL = f"""
SELECT {_WK_EXPR} AS wk, SUM(pl.qty)::int AS units
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
{_COMBO_WHERE}
GROUP BY wk ORDER BY wk
"""


def _dstr(v):
    if v is None:
        return ""
    try:
        return v.strftime("%d %b")
    except Exception:
        s = str(v)
        return s[:10] if s and s.lower() != "nat" else ""


def _read_offer_analysis(month_name=None):
    """Pull the Kenya offer-sheet combos + bag targets + Kenya stock from the
    Offer Type Analysis page, so the Running combos can be rendered as the same
    target cards (price · weekly sold · stock ★ · monthly/weekly target · verdict).
    We aggregate stock to a {bagType: kenyaStock} map to keep the payload small.
    month_name picks that month's offer lists (default: the live month)."""
    try:
        from lib import offer_data
        oa = offer_data.build(month_name)[0]
    except Exception as e:                                   # noqa: BLE001
        print(f"  WARNING: offer lists unavailable ({e}) — combos split by the old include_all rule")
        return None
    stock_map = {}
    for s in oa.get("stockData", []):
        k = str(s.get("bagType") or "").strip().upper()
        if k:
            stock_map[k] = stock_map.get(k, 0) + (s.get("kenyaStock") or 0)

    def _region_stock(rows, key):
        m = {}
        for s in rows or []:
            k = str(s.get("bagType") or "").strip().upper()
            if k:
                m[k] = m.get(k, 0) + (s.get(key) or 0)
        return m

    return {
        "combos":          oa.get("juneCombos", []),
        "comboHeaders":    oa.get("juneComboHeaders", []),
        "bagTargets":      oa.get("bagTargets", {}),
        "stockMap":        stock_map,
        "weeksRemaining":  oa.get("weeksRemaining", 1),
        "monthName":       oa.get("monthName", ""),
        "comboCount":      oa.get("comboCount"),
        "powerDealCount":  oa.get("powerDealCount"),
        "powerDeals":      oa.get("powerDeals", []),   # the COMBOS sheet's POWER DEALS list (fallback)
        "totalKenyaStock": oa.get("totalKenyaStock"),
        # Sinza & Uganda combos (from the COMBOS sheet) + their regional stock,
        # for the region-selector guidance cards on this page.
        "sinzaCombos":        oa.get("sinzaCombos", []),
        "sinzaComboHeaders":  oa.get("sinzaComboHeaders", []),
        "sinzaSingles":       oa.get("sinzaSingles", []),
        "sinzaSinglesHeaders":oa.get("sinzaSinglesHeaders", []),
        "ugCombos":           oa.get("ugCombos", []),
        "ugComboHeaders":     oa.get("ugComboHeaders", []),
        "ugSingles":          oa.get("ugSingles", []),
        "ugSinglesHeaders":   oa.get("ugSinglesHeaders", []),
        "sinzaStock":         _region_stock(oa.get("sinzaStockData"), "sinzaStock"),
        "ugStock":            _region_stock(oa.get("ugStockData"), "ugandaStock"),
        "totalSinzaStock":    oa.get("totalSinzaStock"),
        "totalUgandaStock":   oa.get("totalUgandaStock"),
        "ugComboTitle":       oa.get("ugComboTitle", ""),
        "sinzaComboTitle":    oa.get("sinzaComboTitle", ""),
    }


# All Kenya bag sales this month by product template — to attach real sold/revenue
# to each deal product (matched by name prefix, like the new-products page).
DEAL_SALES_SQL = """
SELECT UPPER(pt."name") AS name, SUM(pl.qty)::int AS units,
       ROUND(SUM(pl.price_subtotal_incl))::int AS val
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" NOT LIKE '%+%'   -- combo products belong to the combos view, not deals
GROUP BY UPPER(pt."name")
"""

# Same, split by Sun-Sat week — for the per-deal weekly line (like the combo cards).
DEAL_WEEKLY_SQL = f"""
SELECT UPPER(pt."name") AS name, {_WK_EXPR} AS wk, SUM(pl.qty)::int AS units
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" NOT LIKE '%+%'   -- combo products belong to the combos view, not deals
GROUP BY UPPER(pt."name"), wk
"""

# Same deal sales, but broken down by the POS till (shop) — so each Deal of the Week
# can carry its per-shop sold figure, not just the Kenya-wide total.
DEAL_SALES_BY_SHOP_SQL = """
SELECT UPPER(pc."name") AS shop, UPPER(pt."name") AS name, SUM(pl.qty)::int AS units
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" NOT LIKE '%+%'   -- combo products belong to the combos view, not deals
GROUP BY UPPER(pc."name"), UPPER(pt."name")
"""


# Deal sales by till × Sun-Sat week (units + revenue) — a Deal of the Week only runs at its
# locations during its tier's weeks, so its sold/revenue are summed over exactly those cells.
DEAL_SALES_SHOP_WEEK_SQL = f"""
SELECT UPPER(pc."name") AS shop, UPPER(pt."name") AS name, {_WK_EXPR} AS wk,
       SUM(pl.qty)::int AS units, ROUND(SUM(pl.price_subtotal_incl))::int AS val
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id = ps.id
LEFT JOIN pos_config pc ON ps.config_id = pc.id
LEFT JOIN product_product pp ON pl.product_id = pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id = pt.id
WHERE p.date_order::date BETWEEN :start_date AND :end_date
  AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  AND lower(COALESCE(pc."name", '')) NOT IN ('sinza', 'dar-es-alam', 'uganda')
  AND pt."name" NOT LIKE '%+%'   -- combo products belong to the combos view, not deals
GROUP BY 1, 2, 3
"""


def _as_day(v):
    """'2026-10-25' / date / None → date or None."""
    if not v:
        return None
    if isinstance(v, datetime.date):
        return v
    try:
        return datetime.date.fromisoformat(str(v).strip()[:10])
    except ValueError:
        return None


def dow_tier_weeks(tier, max_wk, start=None, end=None, month_start=None):
    """Sun-Sat week numbers a Deal-of-the-Week runs in. With a Start / End date (deals_kenya.csv
    cols K / L, e.g. the regional deals from 25 Oct 2026) and the month's first day: every week
    of the month that overlaps [Start, End] (no End = to the month end). Otherwise by tier:
    Tier 1 = Wk 1–2, Tier 2 = Wk 3 onward (to the month's last week). Unknown tier → every week."""
    m = re.search(r"\d", str(tier or ""))
    t = m.group() if m else ""
    last = max(max_wk, 5)
    start, end, ms = _as_day(start), _as_day(end), _as_day(month_start)
    if ms and (start or end):
        anchor = ms - datetime.timedelta(days=(ms.weekday() + 1) % 7)       # Sunday on/before the 1st
        nxt = (ms.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        m_end = nxt - datetime.timedelta(days=1)
        last = (m_end - anchor).days // 7 + 1
        lo, hi = max(start or ms, ms), min(end or m_end, m_end)
        hits = [k for k in range(1, last + 1)
                if anchor + datetime.timedelta(days=7 * (k - 1)) <= hi
                and anchor + datetime.timedelta(days=7 * (k - 1) + 6) >= lo]
        if start:
            return hits
        # End only (e.g. Tier 2 stopped on 24 Oct): the tier's own weeks, cut at the End date
        tier_wks = [1, 2] if t == "1" else list(range(3, last + 1)) if t == "2" else list(range(1, last + 1))
        return [k for k in tier_wks if k in hits]
    if t == "1":
        return [1, 2]
    if t == "2":
        return list(range(3, last + 1))
    return list(range(1, last + 1))


def _enrich_deals(deals, m_start, m_end, stock_map, combo_bags=None):
    """Attach real Odoo sales (units + revenue), per-week sales, and Kenya stock to
    each deal product, matched by product-name prefix."""
    sales = []
    df = db.run_query(DEAL_SALES_SQL, {"start_date": m_start.isoformat(),
                                       "end_date": m_end.isoformat()})
    if df is not None and not df.empty:
        sales = [(str(r["name"]), int(r["units"] or 0), int(r["val"] or 0)) for _, r in df.iterrows()]

    # weekly: name -> {wk: units}
    name_wk, max_wk = {}, 1
    _anchor = m_start - datetime.timedelta(days=(m_start.weekday() + 1) % 7)   # Sunday on/before month start
    wf = db.run_query(DEAL_WEEKLY_SQL, {"start_date": m_start.isoformat(),
                                        "end_date": m_end.isoformat(), "anchor": _anchor})
    if wf is not None and not wf.empty:
        for _, r in wf.iterrows():
            nm, w, u = str(r["name"]), int(r["wk"]), int(r["units"] or 0)
            name_wk.setdefault(nm, {})[w] = u
            max_wk = max(max_wk, w)
    deals["curWeek"] = max_wk
    deals["monthStart"] = m_start.isoformat()
    stock_items = list(stock_map.items())

    # Per-shop sold (this month) and per-shop live stock, so a Deal of the Week card
    # shows the SELLING shop's own numbers rather than the bag's Kenya-wide total.
    sales_by_loc = {}   # sheet-loc label -> {UPPER(name): units}           (whole month)
    loc_wk = {}         # sheet-loc label -> {UPPER(name): {wk: [units, val]}}
    sf = db.run_query(DEAL_SALES_SHOP_WEEK_SQL, {"start_date": m_start.isoformat(),
                                                 "end_date": m_end.isoformat(), "anchor": _anchor})
    if sf is not None and not sf.empty:
        for _, r in sf.iterrows():
            loc = _SHOP_TO_LOC.get(str(r["shop"]).strip().upper())
            if not loc:
                continue
            nm, w = str(r["name"]).upper(), int(r["wk"])
            u, v = int(r["units"] or 0), int(r["val"] or 0)
            sales_by_loc.setdefault(loc, {})[nm] = sales_by_loc.get(loc, {}).get(nm, 0) + u
            cell = loc_wk.setdefault(loc, {}).setdefault(nm, {}).setdefault(w, [0, 0])
            cell[0] += u
            cell[1] += v
    stock_by_loc = _odoo_stock_by_shop(_STOCK_CODE_TO_LOC)   # sheet-loc label -> {UPPER(name): qty}

    # Deal label → bag-type key, where the promo wording differs from the catalogue
    # (e.g. "Standard Travel" is the TRAVEL bag, "Cairo Backpack" is CAIRO BP).
    DEAL_ALIASES = {
        "STANDARD TRAVEL": "TRAVEL", "STANDARD": "TRAVEL",
        "CAIRO BACKPACK": "CAIRO BP", "LAPTOP BACKPACK": "CODE 3",
        "NEO MAN BAG": "NEO MAN",
        "BRIEFCASE": "BRIEF CASE",   # sheet writes it one word; Odoo stores "BRIEF CASE …"
    }

    # Odoo product names are colour-only for many bags ("JAMELA BLACK", "KAI BLACK",
    # "LIAM BLACK") while the deal label carries a category word ("Jamela handbag",
    # "Kai backpack", "Liam travel"). So if the full label matches nothing, retry on
    # the label with its trailing category word stripped ("JAMELA", "KAI", "LIAM").
    _CATEGORY_WORDS = {"HANDBAG", "BACKPACK", "TRAVEL", "SLING", "SLINGBAG",
                       "MESSENGER", "BAG", "LUNCHBAG", "LUNCHSET", "HB", "BP"}

    def _match(prod):
        p = str(prod).strip().upper()
        pa = DEAL_ALIASES.get(p, p)          # aliased bag-type key
        _parts = p.split(" ")
        root = " ".join(_parts[:-1]) if (len(_parts) >= 2 and _parts[-1] in _CATEGORY_WORDS) else None
        # Full-label match against the sheet label AND its alias, so a spelling
        # variant is caught too (sheet "Briefcase" vs Odoo "BRIEF CASE …",
        # "Laptop Backpack" vs "CODE 3 …").
        def _full_of(key, nm): return nm == key or nm.startswith(key + " ") or key.startswith(nm + " ")
        def _full(nm):   return _full_of(p, nm) or (pa != p and _full_of(pa, nm))
        def _rooted(nm): return root is not None and (nm == root or nm.startswith(root + " "))
        def _stock_match(bt):
            return (bt == p or bt == pa or bt.startswith(p + " ") or bt.startswith(pa + " ")
                    or p.startswith(bt + " ") or bt == p.split(" ")[0])
        # Choose ONE selector for this deal — full label (incl. alias) if anything
        # matches, else the category-stripped root — and use it for the total,
        # the weekly series and the per-shop split so they always agree.
        _has_full = (any(_full(nm) for nm, _u, _v in sales)
                     or any(_full(nm) for nm in name_wk))
        _sel = _full if (_has_full or root is None) else _rooted

        u = v = st = 0
        wk = {}
        for nm, un, val in sales:
            if _sel(nm):
                u += un
                v += val
        for nm, wm in name_wk.items():
            if _sel(nm):
                for w, un in wm.items():
                    wk[w] = wk.get(w, 0) + un
        for bt, s in stock_items:
            if _sel(bt) or _stock_match(bt):
                st += s
        weeks = [{"label": "Wk %d" % i, "sold": wk.get(i, 0)} for i in range(1, max_wk + 1)]

        # Per-shop sold — same selector, so a shop's figure is a true subset of the total.
        sold_by_loc = {}
        for loc, names in sales_by_loc.items():
            tot = sum(un for nm, un in names.items() if _sel(nm))
            if tot:
                sold_by_loc[loc] = tot
        # Per-shop live stock. The per-shop map holds colour-level Odoo names
        # ("KAI BLACK", "BRIEF CASE GREY"), so match them the same way plus the
        # bag-type/alias stock rule.
        stock_by_loc_out = {}
        for loc, smap in stock_by_loc.items():
            tot = sum(s for nm, s in smap.items() if _sel(nm) or _stock_match(nm))
            if tot:
                stock_by_loc_out[loc] = tot
        return u, v, st, weeks, sold_by_loc, stock_by_loc_out, _sel

    for grp in ("powerDeals", "dealOfWeek"):
        for it in deals.get(grp, []):
            (it["sold"], it["revenue"], it["stock"], it["weeks"],
             it["soldByLoc"], it["stockByLoc"], _sel) = _match(it["product"])
            if grp != "dealOfWeek":
                continue
            # A Deal of the Week runs only at its locations, in its tier's weeks — count
            # exactly those sales (the Kenya-wide month is kept for reference).
            it["kenyaSold"], it["kenyaRevenue"] = it["sold"], it["revenue"]
            win = set(dow_tier_weeks(it.get("tier"), max_wk, it.get("start"), it.get("end"), m_start))
            it["windowWeeks"] = sorted(w for w in win if w <= max(max_wk, 1))
            locs = it.get("locations") or []
            u = v = 0
            wk_series, by_loc = {}, {}
            for loc in locs:
                for nm, wm in loc_wk.get(loc, {}).items():
                    if not _sel(nm):
                        continue
                    for w, (wu, wv) in wm.items():
                        wk_series[w] = wk_series.get(w, 0) + wu
                        if w in win:
                            u += wu
                            v += wv
                            by_loc[loc] = by_loc.get(loc, 0) + wu
            it["sold"], it["revenue"] = u, v
            it["soldByLoc"] = {k: n for k, n in by_loc.items() if n}
            it["weeks"] = [{"label": "Wk %d" % i, "sold": wk_series.get(i, 0)} for i in range(1, max_wk + 1)]
    deals["powerSold"] = sum(x["sold"] for x in deals.get("powerDeals", []))
    deals["powerRevenue"] = sum(x["revenue"] for x in deals.get("powerDeals", []))
    deals["dowSold"] = sum(x["sold"] for x in deals.get("dealOfWeek", []))
    deals["dowRevenue"] = sum(x["revenue"] for x in deals.get("dealOfWeek", []))

    # Deduped totals — a bag that runs as BOTH a Power Deal and a Deal of the Week
    # (same Odoo product) is one bag's sales, so count it once for the combined
    # "Deal units sold" / revenue headline instead of on both sides.
    def _dn(s):
        return re.sub(r"\s+", " ", str(s).strip().upper())
    # A bag that is a Power Deal: its Power figure already covers every shop and day, so it
    # wins. Otherwise a bag's DoW rows (one per tier — disjoint windows) are summed.
    _seen = {}
    for _x in deals.get("powerDeals", []):
        _seen.setdefault(_dn(_x["product"]), dict(_x))
    _power_keys, _dow_done = set(_seen), set()
    for _x in deals.get("dealOfWeek", []):
        k = _dn(_x["product"])
        _dk = (k, str(_x.get("tier")), _x.get("start"), _x.get("end"))
        if k in _power_keys or _dk in _dow_done:
            continue
        _dow_done.add(_dk)
        e = _seen.setdefault(k, dict(_x, sold=0, revenue=0))
        e["sold"] = e.get("sold", 0) + _x.get("sold", 0)
        e["revenue"] = e.get("revenue", 0) + _x.get("revenue", 0)
    deals["dedupSold"] = sum(v.get("sold", 0) for v in _seen.values())
    deals["dedupRevenue"] = sum(v.get("revenue", 0) for v in _seen.values())
    deals["dedupProducts"] = len(_seen)
    deals["overlapProducts"] = (len(deals.get("powerDeals", [])) + len(deals.get("dealOfWeek", []))) - len(_seen)

    # "Deal units sold" headline excluding deal bags that are ALSO running-combo
    # components (they're already represented under the combos), so the cumulative
    # total doesn't mix deal bags with combo bags. Standalone deal cards still render.
    _cbags = {re.sub(r"\s+", " ", str(b).strip().upper()) for b in (combo_bags or set())}

    def _is_combo_bag(prod):
        p = re.sub(r"\s+", " ", str(prod).strip().upper())
        return any(b == p or b.startswith(p + " ") or p.startswith(b) for b in _cbags)

    _ex = [v for v in _seen.values() if not _is_combo_bag(v["product"])]
    deals["dedupSoldExCombo"] = sum(v.get("sold", 0) for v in _ex)
    deals["dedupRevenueExCombo"] = sum(v.get("revenue", 0) for v in _ex)
    deals["dedupProductsExCombo"] = len(_ex)
    deals["comboBagDeals"] = len(_seen) - len(_ex)   # deal bags excluded (in the combos)
    # Same combo-bag exclusion applied to each side's own "· N sold" sub-total.
    deals["powerSoldExCombo"] = sum(x.get("sold", 0) for x in deals.get("powerDeals", []) if not _is_combo_bag(x["product"]))
    deals["dowSoldExCombo"] = sum(x.get("sold", 0) for x in deals.get("dealOfWeek", []) if not _is_combo_bag(x["product"]))

    # ── Tier 1 vs Tier 2 gauge (Deal of the Week) ──────────────────────────────
    # Tier 1 deals run the first two weeks (Wk 1–2); Tier 2 runs the remaining weeks
    # (Wk 3 onward). Each tier is scored on its OWN window: units, deal-price revenue,
    # the KES discount it gives away, and a per-week run-rate (units ÷ weeks elapsed in
    # its window) so a still-running Tier 2 is judged fairly against a finished Tier 1.
    _maxwk = deals.get("curWeek", 1) or 1

    def _tdigit(t):
        m = re.search(r"\d", str(t or ""))
        return m.group() if m else ""

    def _tier_agg(tier_key, weeks_in_window):
        items = [d for d in deals.get("dealOfWeek", []) if _tdigit(d.get("tier")) == tier_key]
        units = revenue = discount = 0
        for d in items:
            wk = d.get("weeks", [])
            # a dated deal (Start / End) counts only its own weeks
            own = d.get("windowWeeks") if (d.get("start") or d.get("end")) else None
            wu = sum(wk[i - 1]["sold"] for i in (own if own is not None else weeks_in_window) if 0 < i <= len(wk))
            price = d.get("now") or ((d["revenue"] / d["sold"]) if d.get("sold") else 0)
            units += wu
            revenue += round(wu * price)
            discount += round(wu * (d.get("disc", 0) or 0))
        elapsed = len([i for i in weeks_in_window if i <= _maxwk])
        return {"tier": tier_key, "products": len(items), "units": units,
                "revenue": revenue, "discount": discount, "weeksElapsed": elapsed,
                "inProgress": _maxwk in weeks_in_window,   # window includes the live (partial) week
                "runRate": round(units / elapsed, 1) if elapsed else 0.0}

    def _tier_window(tier_key, default):
        """A tier's weeks: from its deals' Start / End dates when they have them, else the default."""
        it = next((d for d in deals.get("dealOfWeek", []) if _tdigit(d.get("tier")) == tier_key), None)
        if it and (it.get("start") or it.get("end")):
            return dow_tier_weeks(it.get("tier"), _maxwk, it.get("start"), it.get("end"), m_start)
        return default

    def _wlabel(ws):
        return ("Wk %d" % ws[0]) if len(ws) == 1 else ("Wk %d–%d" % (ws[0], ws[-1])) if ws else "—"

    _w1 = _tier_window("1", [1, 2])
    _t1 = _tier_agg("1", _w1); _t1["label"] = "Tier 1"; _t1["window"] = _wlabel(_w1)
    _w2 = _tier_window("2", list(range(3, max(_maxwk, 4) + 1)))   # Wk 3 onward, or to its End date
    _t2 = _tier_agg("2", _w2); _t2["label"] = "Tier 2"; _t2["window"] = _wlabel(_w2)
    _tiers = [_t1, _t2]
    # Tier 3, 4, … = the regional Deals of the Week, one wave per set of posters (Tier 3 from 25 Oct 2026,
    # Tier 4 from 8 Nov 2026). Each wave is its own phase, named by its dates.
    _dd = lambda s: _as_day(s).strftime("%d %b").lstrip("0")   # noqa: E731
    for _tk in sorted({_tdigit(d.get("tier")) for d in deals.get("dealOfWeek", [])} - {"", "1", "2"}):
        _its = [d for d in deals["dealOfWeek"] if _tdigit(d.get("tier")) == _tk]
        _wv = sorted({w for d in _its for w in (d.get("windowWeeks") or [])}) or _tier_window(_tk, [])
        _tv = _tier_agg(_tk, _wv)
        _st = min((d["start"] for d in _its if d.get("start")), default=None)
        _ens = sorted({d["end"] for d in _its if d.get("end")})
        _open = sorted({d.get("region") or "" for d in _its if not d.get("end")} - {""})
        _tv["label"] = ("Regional " + _dd(_st)) if _st else "Regional"
        if _st and _ens:
            _tv["window"] = _dd(_st) + " to " + _dd(_ens[-1]) + ((", " + " and ".join(r.replace(" Region", "") for r in _open) + " still on") if _open else "")
        else:
            _tv["window"] = ("From " + _dd(_st)) if _st else _wlabel(_wv)
        _tiers.append(_tv)
    deals["tierCompare"] = {"maxWk": _maxwk, "tiers": _tiers}

    # Cross-sell: which Power Deals are ALSO run as a Deal of the Week (same bag).
    # Matched by product name, so each card can show the same bag's rival pricing —
    # all-month Power price vs the Tier-1 weekly deal — like the running↔self-made hover.
    def _norm(s):
        return re.sub(r"\s+", " ", str(s).strip().upper())
    dow_by_name = {}
    for d in deals.get("dealOfWeek", []):
        dow_by_name.setdefault(_norm(d["product"]), []).append(d)
    for p in deals.get("powerDeals", []):
        conns = dow_by_name.get(_norm(p["product"]), [])
        p["dowConns"] = [{"product": m["product"], "tier": m["tier"],
                          "orig": m["orig"], "now": m["now"], "disc": m["disc"],
                          "sold": m["sold"], "revenue": m["revenue"], "stock": m["stock"],
                          "locations": m.get("locations", [])}
                         for m in conns]
        p["dowConnCount"] = len(conns)


DEALS_CSV = paths.data("deals_kenya.csv")


def _local_deal_rows(month_name):
    """Sheet-shaped rows ([header] + [Tier, Month, Product, Location, Type, Original, Current,
    Discount]) from deals_kenya.csv for this month, or None when the CSV has none for it."""
    try:
        import csv
        with open(DEALS_CSV, encoding="utf-8", newline="") as f:
            rows = [(r + [""] * 12)[:12] for r in csv.reader(f)]
    except OSError:
        return None
    # A row with a Start date (col K) runs in every month its [Start, End] overlaps (no End = until
    # replaced, e.g. the regional Deals of the Week from 25 Oct 2026), whatever its Month says.
    import calendar as _cal
    _mi = {n.lower(): i for i, n in enumerate(_cal.month_name) if n}.get(month_name.lower())

    def _in_month(r):
        st, en = _as_day(r[10]), _as_day(r[11])
        if not st or not _mi:
            return r[1].strip().lower() == month_name.lower()
        # the month's year: the start's year, unless the month is well before the start month (then next year),
        # so a row starting 8 Nov 2026 is not "in October 2027"
        y = st.year if (_mi >= st.month or st.month - _mi <= 6) else st.year + 1
        ms = datetime.date(y, _mi, 1)
        me = datetime.date(y, _mi, _cal.monthrange(y, _mi)[1])
        return st <= me and (en is None or en >= ms)
    body = [r for r in rows[1:] if r[2].strip() and _in_month(r)]
    if not body:
        return None
    print(f"  Deals for {month_name}: deals_kenya.csv (from the posters) — {len(body)} rows")
    return [rows[0]] + body


def _odoo_dow(month_name):
    """The month's Deals of the Week from Odoo (lib/odoo_deals; label 'Deals of the Week <region>'), in
    _read_deals' shape: ({key: {product, tier, orig, now, disc, locations, start, end, region}}, rows), or None
    before Nov 2026 / when Odoo has none or can't be read. Each round (start date) is a wave: Tier 3, 4, … in
    date order, so tierCompare names it "Regional <start>"."""
    import calendar as _cal
    from lib import odoo_deals
    try:
        mi = {n.lower(): i for i, n in enumerate(_cal.month_name) if n}[month_name.lower()]
        today = datetime.date.today()
        y = today.year if mi <= today.month + 1 else today.year - 1
        ms = datetime.date(y, mi, 1)
        me = datetime.date(y, mi, _cal.monthrange(y, mi)[1])
        if me < odoo_deals.FROM:
            return None
        rows = odoo_deals.deals(ms, me)
        camps = [c for c in odoo_deals.campaigns(rows) if c["kind"] == "dow"]
    except Exception as e:                                   # noqa: BLE001
        print(f"  Odoo Deals of the Week unavailable ({e}) — deals_kenya.csv used")
        return None
    if not camps:
        return None
    starts = sorted({c["start"] for c in camps})
    out, n = {}, 0
    for c in camps:
        tier = f"Tier {3 + starts.index(c['start'])}"
        for r in c["rows"]:
            n += 1
            prod = str(r.get("family") or r.get("product") or "").strip()
            loc = _SHOP_TO_LOC.get(str(r.get("shop") or "").strip().upper())
            reg = re.sub(r"(?i)^deals? of the week\s*", "", str(r.get("label") or "")).strip() or None
            k = (prod.upper(), tier, c["start"], c["end"])
            e = out.setdefault(k, {"product": prod, "tier": tier, "orig": int(round(r["was_incl"] or 0)),
                                   "now": int(round(r["deal_incl"] or 0)), "disc": 0, "locations": [],
                                   "start": c["start"].isoformat(), "end": c["end"].isoformat(), "region": reg,
                                   "source": "Odoo"})
            e.setdefault("_was", []).append(int(round(r["was_incl"] or 0)))
            e.setdefault("_now", []).append(int(round(r["deal_incl"] or 0)))
            if loc and loc not in e["locations"]:
                e["locations"].append(loc)
    import collections as _co
    for e in out.values():                                   # the most common till price (one odd colour can't skew it)
        e["orig"] = _co.Counter(e.pop("_was")).most_common(1)[0][0]
        e["now"] = _co.Counter(e.pop("_now")).most_common(1)[0][0]
        e["disc"] = max(e["orig"] - e["now"], 0)
    print(f"  Deals of the Week for {month_name}: Odoo (POS Requests > Deals) — {len(camps)} rounds, "
          f"{len(out)} bag deals, {n} till rows")
    return out, n


def _read_deals(month_name):
    """Power Deals & Deal of the Week for the given month (Kenya sheet). Columns:
    A Tier · B Month · C Product · D Location · E Type · F Original · G Current · H Discount.
    Type = 'Power Deals' (Tier 'All', run all month) or 'Deal of the Week' (Tier 1/2, per
    location, phased). Deal-of-week rows are deduped by product across locations."""
    # From Oct 2026 the deals come from the poster images, transcribed into deals_kenya.csv
    # (docs/self-made-combos.md › Deals from the posters) — its rows for the month win over the sheet.
    rows = _local_deal_rows(month_name)
    if rows is None:
        print(f"  No {month_name} rows in deals_kenya.csv — send the month's posters (no deals sheet any more).")
        return None

    def _pn(v):
        try:
            return int(round(float(str(v).replace(",", "").strip() or 0)))
        except (ValueError, TypeError):
            return 0

    # Sheet location labels → the shop name we use elsewhere.
    LOC_ALIASES = {"nairobi town": "Starmall"}
    # Sheet product wording → the name Odoo uses (Odoo: "JADE BLACK" …, not "JADE BRIEFCASE").
    PRODUCT_RENAME = {"jade briefcase": "Jade", "doublepress backpack": "Double Press",
                      "luna man bag": "Luna", "sky handbag": "Skye HB"}

    # Shops that run the SAME Deal of the Week as another shop but aren't listed
    # separately in the sheet. Each mirror shop inherits every DoW product its
    # parent runs, and still gets its own per-shop card (its own sold + stock).
    DOW_MIRROR = {"Starmall": ["Hazina", "Hilton", "KTDA"]}

    power, dow = [], {}
    dow_rows = 0
    for r in rows[1:]:
        if len(r) < 8:
            continue
        tier, mon, prod, loc, typ = (str(r[0]).strip(), str(r[1]).strip(), str(r[2]).strip(),
                                     str(r[3]).strip(), str(r[4]).strip())
        loc = LOC_ALIASES.get(loc.lower(), loc)
        prod = PRODUCT_RENAME.get(re.sub(r"\s+", " ", prod.lower()), prod)
        if not prod:
            continue
        item = {"tier": tier, "product": prod, "location": loc,
                "orig": _pn(r[5]), "now": _pn(r[6]), "disc": _pn(r[7])}
        st, en = (_as_day(r[10]) if len(r) > 10 else None), (_as_day(r[11]) if len(r) > 11 else None)
        if typ.lower().startswith("power"):
            power.append(item)
        elif typ.lower().startswith("deal"):
            dow_rows += 1
            # one deal per bag per wave AND per date range (a region that kept its list, e.g. Coastal after
            # 8 Nov 2026, stays a separate deal from the regions whose rows ended)
            k = (prod.upper(), tier.upper(), st, en)
            e = dow.setdefault(k, {"product": prod, "tier": tier, "orig": item["orig"],
                                   "now": item["now"], "disc": item["disc"], "locations": [],
                                   "start": st.isoformat() if st else None,
                                   "end": en.isoformat() if en else None,
                                   "region": str(r[9]).strip() if st and len(r) > 9 else None})
            if loc and loc not in e["locations"]:
                e["locations"].append(loc)

    # From Nov 2026 the Deals of the Week come from Odoo (POS Requests > Deals, by each round's dates; user,
    # 6 Dec 2026): they replace the poster rows, so a finished round never shows as still running.
    odoo_dow = _odoo_dow(month_name)
    if odoo_dow is not None:
        dow, dow_rows = odoo_dow
        DOW_MIRROR = {}                                      # Odoo lists every till itself

    # A mirror shop inherits every DoW product its parent runs.
    for parent, shops in DOW_MIRROR.items():
        for e in dow.values():
            if parent in e["locations"]:
                for s in shops:
                    if s not in e["locations"]:
                        e["locations"].append(s)

    dow_list = sorted(dow.values(), key=lambda x: (-x["disc"], x["product"]))
    locs = sorted({l for d in dow_list for l in d["locations"]})
    return {
        "month": month_name,
        "powerDeals": sorted(power, key=lambda x: (-x["disc"], x["product"])),
        "dealOfWeek": dow_list,
        "powerCount": len(power),
        "dowProducts": len(dow_list),
        "dowRows": dow_rows,
        "dowLocations": len(locs),
        "locations": locs,
        "powerDisc": sum(p["disc"] for p in power),
        "dowDisc": sum(d["disc"] for d in dow_list),
    }


# ── Running-combo classification against the authoritative monthly sheet ──
# The offer sheet's monthly combos list (oa["combos"], e.g. OCTOBER COMBOS) is the source of truth for which
# combos are "running" this month. We match each Odoo combo product to that list
# slot-by-slot; a combo that matches AND is not a CBR is a running combo, everything
# else (a CBR, or an Odoo combo not on the sheet) is self-made. This replaces the old
# include_all flag heuristic, which wrongly promoted stray include_all combos (e.g.
# "Amaya + Avana", not on the sheet) into the running set.
_COMBO_CATEGORY = {"HANDBAG", "TRAVEL", "BACKPACK", "BAG", "SLING", "SLINGBAG",
                   "MESSENGER", "LUNCH", "LUNCHSET", "LUNCHBAG", "CHEST", "BP", "HB", "COMBO"}
_COMBO_COLOURS = {"BLACK", "GREY", "GREEN", "BROWN", "NUDE", "RED", "BLUE", "MAROON",
                  "SPICE", "BEIGE", "CHOCOLATE", "YELLOW", "DOTTED", "CRACKED", "DARK",
                  "TT", "PURPLE", "PINK", "ORANGE", "WHITE", "GOLD", "SILVER", "NAVY"}
# Promo wording on the sheet ↔ catalogue wording in Odoo.
_COMBO_PHRASE_ALIAS = {"LAPTOP BACKPACK": "CODE 3", "STANDARD TRAVEL": "STANDARD",
                       "NEO MAN BAG": "NEO MAN", "CAIRO BACKPACK": "CAIRO BP",
                       # Jade first, so "JADE BRIEFCASE" → JADE before BRIEFCASE is rewritten
                       "JADE BRIEFCASE": "JADE", "BRIEFCASE": "BRIEF CASE"}


_HUB_NAMES = None


def hub_names():
    """UPPER names of the combo products shops made in the request hub (pos_combo_request; head-office
    '<Month> <year> poster deal' combos left out) — the Kenya self-made rule (user, 6 Dec 2026). None if offline."""
    global _HUB_NAMES
    if _HUB_NAMES is None:
        df = db.run_query("""
            SELECT DISTINCT UPPER(TRIM(pt."name")) AS n FROM pos_combo_request r
            JOIN product_template pt ON pt.id = r.combo_product_id
            WHERE COALESCE(r.reason, '') NOT ILIKE '%%poster deal%%'""")
        if df is None:
            return None
        _HUB_NAMES = set(df["n"])
    return _HUB_NAMES


def _combo_norm_option(opt):
    """One combo slot-option → its distinctive bag token(s), colours/category words
    and promo aliases stripped so the sheet and Odoo names line up."""
    s = " " + str(opt).upper().strip() + " "
    for a, b in _COMBO_PHRASE_ALIAS.items():
        s = s.replace(" " + a + " ", " " + b + " ")
    words = [w for w in re.split(r"[^A-Z0-9]+", s) if w]
    kept = [w for w in words if w not in _COMBO_CATEGORY and w not in _COMBO_COLOURS]
    # A bare "Travel" on the sheet is the Standard Travel bag (catalogue TRAVEL = Standard).
    if not kept and "TRAVEL" in words:
        return "STANDARD"
    return " ".join(kept).strip()


def _combo_sheet_slots(label):
    """Sheet label "AMAYA/ELYSE+MOON/NIZANA" → [ {AMAYA,ELYSE}, {MOON,NIZANA} ]."""
    return [set(filter(None, (_combo_norm_option(o) for o in slot.split("/"))))
            for slot in str(label).split("+")]


def _combo_odoo_slots(name):
    """Odoo name "Amaya Handbag or Elyse Handbag + Moon Bag or Nizana" → the same shape."""
    return [set(filter(None, (_combo_norm_option(o) for o in re.split(r"\bor\b", slot, flags=re.I))))
            for slot in str(name).split("+")]


def _build_sheet_slots(offer):
    """[(label, slots)] for each running combo on the offer sheet (skips the TOTAL row)."""
    out = []
    for row in (offer or {}).get("combos", []):
        label = str(row[0]).strip() if isinstance(row, (list, tuple)) else str(row).strip()
        if not label or label.upper() == "TOTAL" or re.fullmatch(r"[A-Z]+ COMBOS", label.upper()):
            continue
        out.append((label, _combo_sheet_slots(label)))
    return out


def _month_slots(month_name):
    """[(label, slots)] for that month's Kenya running combos (offers_monthly.csv, no sheet read) —
    so a week or month is classified against its OWN month's list, not the live one."""
    from lib import offer_data
    return _build_sheet_slots({"combos": offer_data._offer_tables(month_name)["kenya"][1]})


_OPT_TOO_VAGUE = {"MINI", "BIG", "SMALL", "BABY", "NEO", "SAMPLE"}


def _opt_close(a, b):
    """Two normalised slot options name the same bag, loosely: equal ignoring spaces
    ("ANTI THEFT" = "ANTITHEFT"), one a word-prefix of the other ("CODE" = "CODE 3"), or
    ≥ 85 % similar spelling."""
    if a == b:
        return True
    ca, cb = a.replace(" ", ""), b.replace(" ", "")
    if ca == cb:
        return True
    # Word-prefix only when the short name is a bag of its own — a bare "MINI" could be Mini
    # Umbra, Mini Maya or Mini Manbag, so it never stands in for one of them.
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    if long_.startswith(short + " ") and short not in _OPT_TOO_VAGUE:
        return True
    return len(ca) >= 4 and len(cb) >= 4 and difflib.SequenceMatcher(None, ca, cb).ratio() >= 0.85


def _slots_fit(o, s, close=False):
    """Same slot count and every slot overlaps under SOME pairing (any order: the sheet's
    "Code 3+Travel" is rung "Standard Travel + Code 3"). close=True compares options loosely."""
    if len(o) != len(s):
        return False
    hit = (lambda x, y: any(_opt_close(a, b) for a in x for b in y)) if close else (lambda x, y: bool(x & y))
    return any(all(hit(o[i], s[j]) for i, j in enumerate(perm)) for perm in itertools.permutations(range(len(s))))


def _matches_sheet(name, sheet_slots):
    """The sheet label this Odoo combo maps to, or None if it isn't on the sheet. Exact slot
    overlap first (sheet order, then any order); failing that, the CLOSEST sheet combo by
    name (_opt_close per slot) — so short or misspelt Odoo names ("Standard + Code Combo")
    still find their running combo."""
    o = _combo_odoo_slots(name)
    for label, s in sheet_slots:
        if len(s) == len(o) and all((o[i] & s[i]) for i in range(len(s))):
            return label
    for close in (False, True):
        for label, s in sheet_slots:
            if _slots_fit(o, s, close):
                return label
    return None


_BAG_PRICES = None
_ODOO_PRICES = {}   # every Odoo bag family with a price, {FAMILY_UPPER: price}; filled by _load_bag_prices


def _load_bag_prices():
    """{BAG_UPPER: original full price} for the catalogue bags (bag_original_prices.json keys — also
    bag_classifier's bag list) — the baseline the combo monetary-implication measures the bundling
    discount against. Price = Odoo's product_family.original_price (the bag family, e.g. "Jumbo");
    the JSON's price only for bags Odoo has no price for (printed)."""
    global _BAG_PRICES, _ODOO_PRICES
    if _BAG_PRICES is not None:
        return _BAG_PRICES
    out = {}
    try:
        for k, v in json.load(open(paths.data("bag_original_prices.json"), encoding="utf-8")).items():
            if str(k).startswith("_"):
                continue
            try:
                out[str(k).strip().upper()] = int(v)
            except (ValueError, TypeError):
                pass
    except Exception as e:                                   # noqa: BLE001
        print(f"  bag_original_prices.json unreadable ({e})")
    df = db.run_query("""SELECT DISTINCT ON (UPPER(TRIM(name))) UPPER(TRIM(name)) AS name, original_price
                         FROM product_family WHERE original_price > 0 AND name NOT ILIKE '%[REJECT]%'
                         ORDER BY UPPER(TRIM(name)), active DESC, id DESC""")
    odoo = {} if df is None else {str(n): int(round(p)) for n, p in zip(df["name"], df["original_price"])}
    fell_back = sorted(k for k in out if k not in odoo)
    if not odoo:
        print("  Bag prices: Odoo product_family unreadable — all from bag_original_prices.json")
    elif fell_back:
        print(f"  Bag prices: Odoo product_family; JSON fallback for {len(fell_back)}: {', '.join(fell_back)}")
    out.update({k: v for k, v in odoo.items() if k in out})
    _BAG_PRICES, _ODOO_PRICES = out, odoo
    return out


# Standalone bag sales this month (any single bag, not a combo) — to find which bags
# are NOT on any offer (running combo, Deal of the Week, or Power Deal).
def _bag_sales_sql(market_sql):
    """Standalone bag sales (units + revenue) for a market, given the POS-till WHERE
    clause. Same product filters as Total Sales; returns netted (`qty <> 0`)."""
    return f"""
SELECT UPPER(pt."name") AS name, SUM(pl.qty)::int AS units,
       ROUND(SUM(pl.price_subtotal_incl))::int AS revenue
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id=ps.id
LEFT JOIN pos_config pc ON ps.config_id=pc.id
LEFT JOIN product_product pp ON pl.product_id=pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id=pt.id
WHERE p.date_order::date BETWEEN :s AND :e AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  {market_sql}
  AND pt."name" NOT LIKE '%+%'
  AND pt."name" NOT ILIKE '%delivery%' AND pt."name" NOT ILIKE '%customization%'
  AND pt."name" NOT ILIKE '%strap%' AND pt."name" NOT ILIKE 'gift bag%'
GROUP BY UPPER(pt."name")
"""

# Kenya = every till except the non-Kenya markets. Sinza is served by the Sinza and
# Dar-es-Salaam tills; Uganda by the Uganda till.
BAG_SALES_SQL        = _bag_sales_sql("AND lower(COALESCE(pc.\"name\",'')) NOT IN ('sinza','dar-es-alam','uganda')")
BAG_SALES_SINZA_SQL  = _bag_sales_sql("AND lower(COALESCE(pc.\"name\",'')) IN ('sinza','dar-es-alam')")
BAG_SALES_UGANDA_SQL = _bag_sales_sql("AND lower(COALESCE(pc.\"name\",'')) = 'uganda'")


def _bag_sales_daily_sql(market_sql):
    """Per-day bag sales (units only) for a market — same product filters as _bag_sales_sql,
    plus a date column, so the "not on offer" cover-days metric can use the number of days a
    bag ACTUALLY sold instead of calendar days elapsed."""
    return f"""
SELECT p.date_order::date AS d, UPPER(pt."name") AS name, SUM(pl.qty)::int AS units
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id=ps.id
LEFT JOIN pos_config pc ON ps.config_id=pc.id
LEFT JOIN product_product pp ON pl.product_id=pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id=pt.id
WHERE p.date_order::date BETWEEN :s AND :e AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  {market_sql}
  AND pt."name" NOT LIKE '%+%'
  AND pt."name" NOT ILIKE '%delivery%' AND pt."name" NOT ILIKE '%customization%'
  AND pt."name" NOT ILIKE '%strap%' AND pt."name" NOT ILIKE 'gift bag%'
GROUP BY 1, 2
"""

BAG_SALES_DAILY_SQL        = _bag_sales_daily_sql("AND lower(COALESCE(pc.\"name\",'')) NOT IN ('sinza','dar-es-alam','uganda')")
BAG_SALES_DAILY_SINZA_SQL  = _bag_sales_daily_sql("AND lower(COALESCE(pc.\"name\",'')) IN ('sinza','dar-es-alam')")
BAG_SALES_DAILY_UGANDA_SQL = _bag_sales_daily_sql("AND lower(COALESCE(pc.\"name\",'')) = 'uganda'")


def bag_classifier(on_offer_raw):
    """(infer, is_on_offer) for a market's on-offer bag names — shared by the "Bags not on
    offer" panels here and the Bags on vs not on offer menu (bags_on_offer.py), so both
    resolve and classify a sold product identically.

    `infer(name)` resolves an Odoo product to its catalogue bag type (bag_original_prices.json
    keys, longest-prefix, promo aliases applied) or None. `is_on_offer(bag)` is True when the
    bag equals, or is a word-prefix either way of, any on-offer name (so an "AVANA" deal
    covers "AVANA HB")."""
    keys = sorted(_load_bag_prices().keys(), key=len, reverse=True)
    # Promo wording ↔ catalogue bag (e.g. a "Cairo backpack" deal is the CAIRO BP bag).
    _ALIAS = {"CAIRO BACKPACK": "CAIRO BP", "LAPTOP BACKPACK": "CODE 3",
              "STANDARD TRAVEL": "TRAVEL", "STANDARD": "TRAVEL", "NEO MAN BAG": "NEO MAN",
              "BRIEFCASE": "BRIEF CASE"}

    def _norm(name):
        p = re.sub(r"\s+", " ", str(name).strip().upper())
        for a, b in _ALIAS.items():
            if p == a or p.startswith(a + " "):
                return (b + p[len(a):]).strip()
        return p

    def infer(name):
        p = _norm(name)
        for k in keys:
            if p == k or p.startswith(k + " "):
                return k
        return None

    on_offer_names = {_norm(b) for b in (on_offer_raw or set()) if str(b).strip()}

    def is_on_offer(bt):
        return any(d == bt or bt.startswith(d + " ") or d.startswith(bt + " ")
                   for d in on_offer_names)

    return infer, is_on_offer


def _bags_not_on_offer(m_start, m_end, on_offer_raw, sql=BAG_SALES_SQL, currency="KES",
                       stock_map=None, daily_sql=None):
    """Bags with sales this month (in the market `sql` scopes to) that are on NO offer.

    `on_offer_raw` = the raw product/bag names that ARE on offer for that market:
      • Kenya  — running-combo components + Deal-of-Week + Power-Deal products.
      • Sinza / Uganda — the component bags of that region's sheet combos/singles.
    Each Odoo product is resolved to its bag type via the price-list catalogue
    (longest-prefix match); the catalogue bag NAMES are shared across markets, so the
    same keys resolve Sinza/Uganda products too (revenue stays in the local `currency`)."""
    _infer, _is_on_offer = bag_classifier(on_offer_raw)

    sold = {}
    df = db.run_query(sql, {"s": m_start.isoformat(), "e": m_end.isoformat()})
    if df is not None and not df.empty:
        for _, r in df.iterrows():
            bt = _infer(r["name"])
            if not bt:
                continue                                      # not in the catalogue — skip
            e = sold.setdefault(bt, {"units": 0, "revenue": 0})
            e["units"] += int(r["units"] or 0)
            e["revenue"] += int(r["revenue"] or 0)

    # Stock on hand per bag type + a stock-runway ("days of cover"): at the pace this bag actually
    # sells (units sold ÷ the number of DISTINCT DAYS it recorded a sale this month — not calendar
    # days elapsed), how long the current stock will last. A bag that sold 30 units over just 3
    # active days gets a faster, more honest pace of 10/day, not diluted across ~21 elapsed days —
    # so we see which not-on-offer bag is pushing and whether stock is healthy (short cover = about
    # to run out; very long = overstocked/slow). Keys matched case-insensitively.
    import datetime as _dt
    _elapsed = max(1, (min(m_end, _dt.date.today()) - m_start).days + 1)
    _days_sold = {}
    if daily_sql:
        _ddf = db.run_query(daily_sql, {"s": m_start.isoformat(), "e": m_end.isoformat()})
        if _ddf is not None and not _ddf.empty:
            for _, r in _ddf.iterrows():
                bt = _infer(r["name"])
                if not bt or int(r["units"] or 0) <= 0:
                    continue                                 # only days that bag actually sold
                _days_sold.setdefault(bt, set()).add(r["d"])
    _stk = {str(k).strip().upper(): int(v or 0) for k, v in (stock_map or {}).items()}
    not_on = []
    for bt, v in sold.items():
        if _is_on_offer(bt) or v["units"] <= 0:
            continue
        _stock = _stk.get(bt, 0)
        # Active-day count for this bag; falls back to calendar days elapsed only if no daily_sql
        # was supplied at all (caller omitted it) — never silently assumes "sold in 1 day".
        _active_days = len(_days_sold.get(bt, ())) if daily_sql else _elapsed
        _active_days = _active_days or _elapsed
        _avg = v["units"] / _active_days                     # avg units/day, days it actually sold
        _cover = int(round(_stock / _avg)) if _avg > 0 else None   # days the stock will last
        not_on.append({"bag": bt, "units": v["units"], "revenue": v["revenue"], "stock": _stock,
                       "avgPerDay": round(_avg, 1), "daysCover": _cover})
    not_on.sort(key=lambda x: -x["units"])
    on_sold = [bt for bt in sold if _is_on_offer(bt) and sold[bt]["units"] > 0]
    return {
        "currency": currency,
        "notOnOffer": not_on,
        "notOnOfferCount": len(not_on),
        "notOnOfferUnits": sum(x["units"] for x in not_on),
        "notOnOfferRevenue": sum(x["revenue"] for x in not_on),
        "onOfferCount": len(on_sold),
        "onOfferUnits": sum(sold[bt]["units"] for bt in on_sold),
    }


def _region_on_offer_bags(payload, region_key):
    """The component bag names across a region's sheet combos/singles cards
    (already catalogue names) — the 'on offer' set for that region."""
    names = set()
    reg = (payload.get("regions") or {}).get(region_key) or {}
    for g in reg.get("groups", []):
        for c in g.get("cards", []):
            for b in c.get("bags", []):
                if b.get("name"):
                    names.add(b["name"])
    return names


# Per-shop combo-button usage: how many of each running combo were actually rung
# THROUGH the combo button (Odoo combo product), vs the component bags sold as
# singles at that shop — surfaces tills that sell a combo as separate bags (the
# Jumbo+Jumbo problem) instead of using the combo button.
COMBO_BY_SHOP_SQL = f"""
SELECT UPPER(COALESCE(pc."name",'?')) AS shop, pt."name" AS combo, {_WK_EXPR} AS wk, SUM(pl.qty)::int AS qty
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id=ps.id
LEFT JOIN pos_config pc ON ps.config_id=pc.id
LEFT JOIN product_product pp ON pl.product_id=pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id=pt.id
WHERE p.date_order::date BETWEEN :s AND :e AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0
  AND lower(COALESCE(pc."name",'')) NOT IN ('sinza','dar-es-alam','uganda')
  AND pt."name" LIKE '%+%' AND pt."name" NOT ILIKE '%delivery%' AND pt."name" NOT ILIKE '%customization%'
GROUP BY shop, pt."name", wk
"""
SINGLES_BY_SHOP_SQL = """
SELECT UPPER(COALESCE(pc."name",'?')) AS shop, UPPER(pt."name") AS name, SUM(pl.qty)::int AS qty
FROM pos_order p JOIN POS_LINES(p) pl ON pl.order_id = p.id
LEFT JOIN pos_session ps ON p.session_id=ps.id
LEFT JOIN pos_config pc ON ps.config_id=pc.id
LEFT JOIN product_product pp ON pl.product_id=pp.id
LEFT JOIN product_template pt ON pp.product_tmpl_id=pt.id
WHERE p.date_order::date BETWEEN :s AND :e AND p.state IN ('done', 'invoiced', 'paid') AND pl.qty <> 0 AND NOT COALESCE(pl.sub_product_line, false)
  AND lower(COALESCE(pc."name",'')) NOT IN ('sinza','dar-es-alam','uganda')
  AND pt."name" NOT LIKE '%+%'
GROUP BY shop, UPPER(pt."name")
"""

_LAST_SHOP_TOK = {}   # shop -> {token: units}; set by _combo_button_usage, read by combos_by_shop()


def _combo_button_usage(m_start, m_end, offer, sheet_slots, running, week_totals=None):
    """Per running combo: units rung through the combo button (Odoo) vs the sheet's
    expected figure, with a per-shop breakdown of combos rung and the combo's
    component bags sold as singles at that shop."""
    if not sheet_slots:
        return []
    # Expected = every combo sold this month whose bags match the list label, however it was rung
    # (Odoo, week_totals) — the figure the button rings are measured against. No sheet column.
    expected = dict(week_totals or {})
    # Each combo's slots as token-sets, with how many times an identical slot repeats
    # (Jumbo+Jumbo = the {JUMBO} slot twice → a pair needs 2 Jumbos).
    slot_sets = {}   # lbl -> list of (frozenset(tokens), multiplicity)
    for lbl, slots in sheet_slots:
        counts = {}
        for s in slots:
            fs = frozenset(s)
            counts[fs] = counts.get(fs, 0) + 1
        slot_sets[lbl] = list(counts.items())
    name_to_label = {r["name"]: _matches_sheet(r["name"], sheet_slots) for r in running}
    name_to_label = {n: l for n, l in name_to_label.items() if l}

    def _shop(s):
        s = str(s).strip().upper()
        return _SHOP_TO_LOC.get(s, s.title())

    rung = {lbl: {} for lbl, _ in sheet_slots}
    rung_wk = {lbl: {} for lbl, _ in sheet_slots}   # lbl -> shop -> {week no.: combos rung}
    _anchor = m_start - datetime.timedelta(days=(m_start.weekday() + 1) % 7)   # Sunday on/before month start (same Sun–Sat weeks as the cards)
    cf = db.run_query(COMBO_BY_SHOP_SQL, {"s": m_start.isoformat(), "e": m_end.isoformat(), "anchor": _anchor})
    if cf is not None and not cf.empty:
        for _, r in cf.iterrows():
            lbl = name_to_label.get(str(r["combo"]).strip())
            if lbl:
                sh = _shop(r["shop"])
                q = int(r["qty"] or 0)
                rung[lbl][sh] = rung[lbl].get(sh, 0) + q
                wks = rung_wk[lbl].setdefault(sh, {})
                wk = int(r["wk"])
                wks[wk] = wks.get(wk, 0) + q

    # Single-bag sales by shop & token, to estimate combos the singles could have formed.
    shop_tok = {}    # shop -> {token: units}
    sf = db.run_query(SINGLES_BY_SHOP_SQL, {"s": m_start.isoformat(), "e": m_end.isoformat()})
    if sf is not None and not sf.empty:
        for _, r in sf.iterrows():
            tok = _combo_norm_option(r["name"])
            if not tok:
                continue
            sh = _shop(r["shop"])
            shop_tok.setdefault(sh, {})[tok] = shop_tok.setdefault(sh, {}).get(tok, 0) + int(r["qty"] or 0)

    def _implied(lbl, sh):
        # Combos the shop's single-bag sales could have made = the tightest slot:
        # min over distinct slots of (component singles in that slot ÷ how many that
        # slot needs). This is the honest "could-have-been-combos" figure — it does
        # NOT over-count popular bags the way a raw component-singles sum does.
        toks = shop_tok.get(sh, {})
        best = None
        for fs, k in slot_sets[lbl]:
            pool = sum(toks.get(t, 0) for t in fs)
            limited = pool // k
            best = limited if best is None else min(best, limited)
        return best or 0

    out = []
    for lbl, _ in sheet_slots:
        # This combo's component tokens (for the per-shop solo-sales lookup below).
        combo_toks = set()
        for fs, _k in slot_sets[lbl]:
            combo_toks |= set(fs)
        shops = sorted(set(list(rung[lbl]) + list(shop_tok)))
        shoprows = []
        for s in shops:
            rn = rung[lbl].get(s, 0)
            im = _implied(lbl, s)
            if rn or im:
                # Per-shop solo sales of THIS combo's component bags, keyed by token, so the
                # red-chip Deal-of-the-Week overlap hover reads shop-specific (e.g. Starmall)
                # numbers rather than the combo's all-shops total.
                _toks = shop_tok.get(s, {})
                solo = {t: _toks.get(t, 0) for t in combo_toks if _toks.get(t, 0)}
                shoprows.append({"shop": s, "rung": rn, "implied": im, "soloTok": solo,
                                 "weeks": rung_wk[lbl].get(s, {})})
        # Red flag: a shop ringing less than half the best-performing shop in its region.
        region_best = {}
        for x in shoprows:
            reg = _SHOP_REGION.get(x["shop"].upper(), x["shop"])
            region_best[reg] = max(region_best.get(reg, 0), x["rung"])
        for x in shoprows:
            reg = _SHOP_REGION.get(x["shop"].upper(), x["shop"])
            best = region_best.get(reg, 0)
            x["region"] = reg
            x["red"] = best > 0 and x["rung"] < 0.5 * best
        # Arrange from the highest green (rung) number down.
        shoprows.sort(key=lambda x: (-x["rung"], -x["implied"], x["shop"]))
        out.append({"combo": lbl, "expected": expected.get(lbl, 0),
                    "rung": sum(rung[lbl].values()),
                    "implied": sum(r["implied"] for r in shoprows), "shops": shoprows})
    # Worst combo-button adherence first (rung ÷ sheet-expected); combos with no
    # sheet target fall to the end.
    out.sort(key=lambda x: (x["rung"] / x["expected"]) if x["expected"] else 9e9)
    # Expose the per-shop single-bag sales (shop -> {token: units}) so a per-shop view
    # (Shops Efficiency) can read power-deal / Deal-of-the-Week sales at each shop.
    global _LAST_SHOP_TOK
    _LAST_SHOP_TOK = shop_tok
    return out


def _combo_full_price(name, match_bag, price):
    """(full price of one combo, [parts with no price]) — each '+' group is one bag: its first option
    that is a known bag. A group with no known bag ("School Combo") or a bag with no price goes to the
    missing list instead of being valued at 0."""
    full, miss = 0, []
    for g in re.split(r"\s*\+\s*|\s+[x×]\s+", str(name), flags=re.I):
        g = re.sub(r"\s+combo$", "", g.strip(), flags=re.I)
        if not g:
            continue
        b = next((m for m in (match_bag(a) for a in re.split(r"\s+or\s+|/", g, flags=re.I)) if m), None)
        if b is None or not price(b):
            miss.append(b or g)
        else:
            full += price(b)
    return full, miss


def _line_attrs(qty, own, original):
    """A combo line's bag list (combo_product_attribute_values). A refund line's own list is "[]", so a
    refund (qty < 0) takes the refunded sale line's list — the refund then takes its bags off too."""
    own = str(own or "").strip()
    if qty < 0 and own in ("", "[]"):
        return str(original or "").strip()
    return own


def _attr_bag_names(raw):
    """Bag names printed in a combo_product_attribute_values string ([{…: {"full_name_product": …}}])."""
    import ast
    try:
        parsed = ast.literal_eval(raw) if raw else []
    except (ValueError, SyntaxError):
        return []
    return [str(v["full_name_product"]) for d in (parsed if isinstance(parsed, list) else [parsed])
            if isinstance(d, dict) for v in d.values() if isinstance(v, dict) and v.get("full_name_product")]


def _cur_tier(deals):
    """The Deal-of-the-Week tier running now — same rule as smcCurTier on the page: the latest tierCompare
    tier in progress that has deals (Tier 2's default window stays "in progress" with no deals once the
    regional waves run), else the first in progress, else the last with weeks elapsed, else "2"."""
    tiers = ((deals or {}).get("tierCompare") or {}).get("tiers") or []
    t = next((x for x in reversed(tiers) if x.get("inProgress") and x.get("products")), None) or \
        next((x for x in tiers if x.get("inProgress")), None) or \
        next((x for x in reversed(tiers) if (x.get("weeksElapsed") or 0) > 0), None)
    return str(t["tier"]) if t else "2"


def combos_by_shop(running_cards, deals):
    """Per-shop view for Shops Efficiency, keyed by shop-location label (e.g. 'Hilton'):
      - combos : each running combo rung at that shop — rung vs 'could-have' (pot), whether it
                 RED under-rings (below half its region's best shop), and its Deal-of-the-Week
                 overlap bags with that shop's own solo-sale counts.
      - best   : the highest-rung combo at the shop.
      - powerDeals / dow : how the shop's Power Deals / Deal-of-the-Week are selling (soldByLoc).
    Built from data already computed for the combos page (usage.shops + deals.soldByLoc), so it
    needs no extra queries."""
    cur = _cur_tier(deals)
    dow   = (deals or {}).get("dealOfWeek", [])
    power = (deals or {}).get("powerDeals", [])

    def _norm(s): return str(s or "").strip().upper()
    def _tdig(t):
        m = re.search(r"\d", str(t or ""))
        return m.group(0) if m else ""
    def _tokmatch(product, tok):
        a, b = _norm(_combo_norm_option(product)), _norm(tok)
        return bool(a and b and (a == b or a.startswith(b) or b.startswith(a)))

    shops = set()
    for rc in running_cards:
        for s in (rc.get("usage") or {}).get("shops", []):
            shops.add(s["shop"])
    for d in list(dow) + list(power):
        for loc in (d.get("soldByLoc") or {}):
            shops.add(loc)

    out = {}
    for shop in sorted(shops):
        combos = []
        for rc in running_cards:
            row = next((s for s in (rc.get("usage") or {}).get("shops", []) if s["shop"] == shop), None)
            if not row:
                continue
            solo = row.get("soloTok") or {}
            dow_bags = []
            for b in rc.get("bags", []):
                tok = b.get("tok") or _combo_norm_option(b.get("name", ""))
                is_dow = any(_tdig(d.get("tier")) == cur and _tokmatch(d.get("product"), tok) for d in dow)
                if is_dow and solo.get(tok, 0) > 0:
                    dow_bags.append({"name": b.get("name"), "sold": int(solo.get(tok, 0))})
            dow_bags.sort(key=lambda x: -x["sold"])
            combos.append({
                "label": rc.get("sheetLabel") or rc.get("name"),
                "name": rc.get("name"),
                "rung": int(row.get("rung", 0)), "pot": int(row.get("implied", 0)),
                "red": bool(row.get("red")), "region": row.get("region", ""),
                "dow": dow_bags,
            })
        combos.sort(key=lambda c: -c["rung"])
        pd = sorted(
            [{"bag": d.get("product"), "tier": d.get("tier"),
              "sold": int((d.get("soldByLoc") or {}).get(shop, 0)),
              "orig": d.get("orig"), "now": d.get("now")}
             for d in power if int((d.get("soldByLoc") or {}).get(shop, 0)) > 0],
            key=lambda x: -x["sold"])
        # Only the Deal-of-the-Week deals ASSIGNED to this shop (its own DoW lineup, per each
        # deal's `locations` incl. DOW_MIRROR) — not every deal that happened to sell here.
        dw = sorted(
            [{"bag": d.get("product"), "tier": d.get("tier"),
              "sold": int((d.get("soldByLoc") or {}).get(shop, 0))}
             for d in dow if shop in (d.get("locations") or [])],
            key=lambda x: -x["sold"])
        out[shop] = {"combos": combos, "best": (combos[0] if combos else None),
                     "powerDeals": pd, "dow": dw, "curTier": cur,   # the tier running now (_cur_tier)
                     "region": (combos[0]["region"] if combos else "")}
    return out


def _fx_per_ksh():
    """{"TSh": TZS per KES, "USh": UGX per KES} — Odoo's rates (lib/fx); Sinza / Uganda show KSh in brackets."""
    from lib import fx
    r = fx.rates()
    return {"TSh": r["TZ"], "USh": r["UG"]}


def _region_goal(summ, prev, m_start, m_end, last_wk):
    """Kenya's combosGoal for a Sinza / Uganda market, from receipts: last month's combos (running +
    self-made, `prev`) as the target to beat, this month so far, weekly pace needed, week-by-week detail."""
    prev_end = m_start - datetime.timedelta(days=1)
    prev_start = prev_end.replace(day=1)

    def weekly(sm, n_weeks=None):
        w = {}
        for t in ("running", "selfMade"):
            for v in (sm.get(t) or {}).values():
                for wk, n in v["weeks"].items():
                    w[wk] = w.get(wk, 0) + n
        top = max(w) if w else 0
        return [w.get(i, 0) for i in range(1, (n_weeks or top) + 1)]
    prev_w, cur_w = weekly(prev), weekly(summ, last_wk)
    prev_total, cur_total = sum(prev_w), sum(cur_w)
    days_left = (m_end - datetime.date.today()).days + 1
    weeks_left = max(1, -(-days_left // 7)) if days_left > 0 else 0
    remaining = max(prev_total - cur_total, 0)
    cur_lbl = {}
    for t in ("running", "selfMade"):
        for name, v in (summ.get(t) or {}).items():
            for wk, n in v["weeks"].items():
                cur_lbl.setdefault(wk, {})[name] = cur_lbl.setdefault(wk, {}).get(name, 0) + n
    span = max(len(prev_w), last_wk)
    return {"augLabel": prev_start.strftime("%B"), "septLabel": m_start.strftime("%B"),
            "augTotal": prev_total, "augWeekly": prev_w, "augAvg": round(prev_total / max(len(prev_w), 1)),
            "septSoFar": cur_total, "weeksLeft": weeks_left,
            "weeklyToBeat": -(-remaining // weeks_left) if weeks_left else remaining,
            "beaten": cur_total > prev_total, "curWeek": last_wk,
            "weeklyDetail": [{"wk": i, "cur": (cur_w[i - 1] if i <= last_wk else None),
                              "prev": (prev_w[i - 1] if i - 1 < len(prev_w) else 0),
                              "combos": [{"name": n, "units": u} for n, u in
                                         sorted(cur_lbl.get(i, {}).items(), key=lambda kv: -kv[1])[:8]]}
                             for i in range(1, span + 1)],
            "prevBags": prev.get("bags", 0), "prevRevenue": prev.get("revenue", 0)}


_TILL_OF = {"sinza": "DAR-ES-ALAM", "uganda": "UGANDA"}


def _till_targets(key, m_start, m_end, summ, prev, currency):
    """{prev, cur}: the till's Odoo monthly target (KES + bags) vs what it sold (bags; revenue in
    KSh at Odoo's rate) — last month (`prev`) and this month to date. None for a month with no target."""
    prev_end = m_start - datetime.timedelta(days=1)
    prev_start = prev_end.replace(day=1)
    # lib/product_targets.till_targets: a month with only a KES target in Odoo gets its bags estimated
    # (KES ÷ last month's KES per bag) and flagged, instead of "252 of 0 bags".
    from lib import product_targets
    tg, est = {}, {}
    for ms in (prev_start, m_start):
        t = product_targets.till_targets(ms).get(_TILL_OF[key])
        if t:
            tg[ms.isoformat()] = (t["amt"], t["qty"])
            est[ms.isoformat()] = t["estimated"]
    rate = _fx_per_ksh().get(currency) or 1
    today = min(datetime.date.today(), m_end)
    out = {}
    for k, start, end, sm in (("prev", prev_start, prev_end, prev), ("cur", m_start, m_end, summ)):
        amt, qty = tg.get(start.isoformat(), (0, 0))
        if not amt and not qty:
            out[k] = None
            continue
        bags, rev_ksh = sm.get("bags", 0), round((sm.get("revenue", 0) or 0) / rate)
        e = {"label": start.strftime("%B"), "targetKes": round(amt), "targetBags": round(qty),
             "bags": bags, "revenueKsh": rev_ksh, "bagsEstimated": est.get(start.isoformat(), False),
             "pctBags": round(bags / qty * 100, 1) if qty else None,
             "pctKes": round(rev_ksh / amt * 100, 1) if amt else None}
        if k == "cur":
            days_left = (end - today).days + 1
            e["daysLeft"] = days_left
            e["bagsPerDay"] = round(max(qty - bags, 0) / days_left, 1) if days_left > 0 else None
        out[k] = e
    return out


def _apply_receipt_offers(regions, m_start, m_end, stocks):
    """Sinza & Uganda: when offers_monthly.csv lists the month's offers, the region cards come from
    that list with sales counted from POS receipts (lib/receipt_combos — bags sharing one unit price
    on a receipt = a combo; listed = running, else self-made). Adds regions[r]["receipts"] (self-made
    list, bulk). Leaves the sheet's cards alone for a month the CSV doesn't cover or when offline."""
    from lib import receipt_combos
    infer, _ = bag_classifier(set())
    anchor = m_start - datetime.timedelta(days=(m_start.weekday() + 1) % 7)
    last_wk = (min(datetime.date.today(), m_end) - anchor).days // 7 + 1
    labels = ["Wk %d" % w for w in range(1, last_wk + 1)]
    for key, reg in regions.items():
        summ = receipt_combos.market_summary(key, m_start, m_end, infer)
        if not summ or not summ.get("offers"):
            continue
        stock = stocks.get(key, {})

        def cards(offers, table, connections=True):
            out = []
            for o in offers:
                hit = table.get(o["name"], {})
                weeks = [{"label": l, "sold": hit.get("weeks", {}).get(i + 1, 0)} for i, l in enumerate(labels)]
                total = sum(w["sold"] for w in weeks)
                bags = [{"name": b.lstrip("*"), "stock": int(stock.get(b, 0)), "star": len(slot) == 1}
                        for slot in o["slots"] for b in sorted(slot)]
                last = weeks[-1]["sold"] if weeks else 0
                prev = weeks[-2]["sold"] if len(weeks) > 1 else last
                # What people chose instead: per bag of this offer, the self-made combos that held it.
                conns, seen = [], {}
                for b in (sorted({x for slot in o["slots"] for x in slot}) if connections else []):   # combos only
                    sm_b = sorted(({"name": k, "qty": v["count"], "value": v["revenue"],
                                    "dates": sorted(v.get("days", {}).items())}
                                   for k, v in summ["selfMade"].items() if b in (v.get("bags") or [])),
                                  key=lambda x: (-x["qty"], -x["value"], x["name"]))
                    if sm_b:
                        conns.append({"bag": b.lstrip("*"), "selfMade": sm_b,
                                      "smUnits": sum(x["qty"] for x in sm_b), "smValue": sum(x["value"] for x in sm_b)})
                        seen.update({x["name"]: x for x in sm_b})
                out.append({"name": o["name"], "price": o["now"], "was": o["was"], "disc": o["disc"],
                            "weeks": weeks, "total": total, "avg": round(total / len(weeks)) if weeks else 0,
                            "bags": bags, "stock": int(sum(x["stock"] for x in bags)), "diff": last - prev,
                            "lastLabel": labels[-1] if labels else "Wk 1", "revenue": hit.get("revenue", 0),
                            "connections": conns, "connCombos": len(seen),
                            "connUnits": sum(x["qty"] for x in seen.values()),
                            "connValue": sum(x["value"] for x in seen.values())})
            return out
        reg["groups"] = [g for g in (
            {"key": "combos", "label": "Combos", "cards": cards(summ["offers"]["combos"], summ["running"])},
            {"key": "singles", "label": "Singles", "cards": cards(summ["offers"]["singles"], summ["singlesOffer"], connections=False)},
        ) if g["cards"]]
        sm = sorted(({"name": k, "count": v["count"], "revenue": v["revenue"], "dates": sorted(v.get("days", {}).items())}
                     for k, v in summ["selfMade"].items()),
                    key=lambda x: (-x["count"], -x["revenue"], x["name"]))
        # Kenya-style split (combos sold, distinct pairings, revenue) + the bags clients keep pairing.
        tot = lambda t: {"count": len(t), "units": sum(v["count"] for v in t.values()),
                         "value": sum(v["revenue"] for v in t.values())}
        listed = {b for o in summ["offers"]["combos"] for slot in o["slots"] for b in slot}
        freq, inn = {}, {}
        for k, v in summ["selfMade"].items():
            for b in set(v.get("bags") or []):
                freq[b] = freq.get(b, 0) + v["count"]
                inn[b] = inn.get(b, 0) + 1
        top = sorted(freq, key=lambda b: (-freq[b], b))[:6]
        top_bags = [{"bag": b.lstrip("*"), "times": freq[b], "combos": inn[b], "inOfficial": b in listed,
                     "stock": int(stock.get(b, 0))} for b in top]
        # Per bag: bags inside self-made combos vs bags sold singly (docs › self-made combos vs singles, per bag).
        split = {}
        for v in summ["selfMade"].values():
            for b in v.get("bags") or []:
                e = split.setdefault(b.lstrip("*"), {"selfMade": 0, "singles": 0, "singlesValue": 0})
                e["selfMade"] += v["count"]
        for b, v in summ["singles"].items():
            e = split.setdefault(b.lstrip("*"), {"selfMade": 0, "singles": 0, "singlesValue": 0})
            e["singles"] += v["count"]
            e["singlesValue"] += v["revenue"]
        listed_plain = {b.lstrip("*") for b in listed}
        bag_split = sorted(({"bag": b, **e, "inOfficial": b in listed_plain, "stock": int(stock.get(b, 0))}
                            for b, e in split.items()),
                           key=lambda x: (-(x["selfMade"] + x["singles"]), x["bag"]))
        reg["receipts"] = {"source": "POS receipts", "selfMade": sm, "bagSplit": bag_split,
                           "smTotals": tot(summ["selfMade"]), "runTotals": tot(summ["running"]), "topBags": top_bags,
                           "selfMadeCount": sum(x["count"] for x in sm),
                           "runningCount": sum(v["count"] for v in summ["running"].values()),
                           "bulk": summ["bulk"], "receipts": summ["receipts"]}
        prev_end = m_start - datetime.timedelta(days=1)
        prev = receipt_combos.market_summary(key, prev_end.replace(day=1), prev_end, infer,
                                             month_name=m_start.strftime("%B")) or {}
        reg["goal"] = _region_goal(summ, prev, m_start, m_end, last_wk)
        reg["tillTarget"] = _till_targets(key, m_start, m_end, summ, prev, reg.get("currency", ""))
        print(f"  {reg['label']}: combos from the request hub poster deals (else offers_monthly.csv) — running {reg['receipts']['runningCount']}, "
              f"self-made {reg['receipts']['selfMadeCount']}, bulk receipts {summ['bulk']['receipts']}")


def build_payload(m_start, m_end):
    """Query + shape the self-made/running split and the combo-request log for the
    given month window (Kenya tills). Assumes the DB connection is already up — the
    caller checks. Shared by fetch() (live month) and monthly_report.py (report
    month, possibly pinned to a past month), so both stay in sync."""
    month = m_start.strftime("%B %Y")
    # The authoritative running-combo list for the month comes from the offer sheet.
    offer = _read_offer_analysis(m_start.strftime("%B")) or {}
    sheet_slots = _build_sheet_slots(offer)
    df = db.run_query(COMBO_SQL, {"start_date": m_start.isoformat(),
                                  "end_date": m_end.isoformat()})
    self_made, running = [], []
    sold_units = {}          # tmpl_id -> units sold this month (self-made only)
    if df is not None and not df.empty:
        for _, r in df.iterrows():
            row = {"name": str(r["product"]).strip(),
                   "qty": int(r["qty"] or 0),
                   "value": int(r["value"] or 0),
                   "colourOptions": int(r["colour_options"] or 0)}
            is_cbr = bool(r["is_cbr"])
            # Running = the combo's BAG COMPOSITION matches an offer-sheet combo,
            # however it was rung. A combo is JUMBO+JUMBO if both bags are Jumbo (any
            # colours) — the official "Jumbo + Jumbo" AND the CBR pairings like "Jumbo
            # Grey + Jumbo Black Combo" all count. A Jumbo + a *different* bag matches no
            # sheet combo, so it stays self-made. Fall back to the old heuristic only if
            # the sheet is missing.
            # Kenya rule (user, 6 Dec 2026): a combo made in the request hub (a CBR, not a head-office
            # poster deal) and sold = SELF-MADE; every other combo sold = RUNNING. The month's list only
            # names the running cards (_matches_sheet below).
            is_running = not is_cbr
            if is_running:
                row["tmpl"] = int(r["tmpl_id"]) if pd.notna(r["tmpl_id"]) else None
                running.append(row)
            else:
                self_made.append(row)
                if pd.notna(r["tmpl_id"]):
                    tid = int(r["tmpl_id"])
                    sold_units[tid] = sold_units.get(tid, 0) + row["qty"]

    # Keep the per-product running list (for the combo-button usage, which needs every
    # Odoo product name), then collapse products that map to the same sheet combo into
    # one card — so JUMBO+JUMBO (the official "Jumbo + Jumbo" plus the older "Jumbo green
    # + Jumbo black") shows as a single running combo, not two.
    running_products = list(running)
    if sheet_slots and running:
        _merged = {}
        for _row in running:
            _lbl = _matches_sheet(_row["name"], sheet_slots) or _row["name"]
            _g = _merged.get(_lbl)
            if _g is None:
                _g = {"name": _row["name"], "qty": 0, "value": 0, "colourOptions": 0,
                      "tmpls": [], "_topqty": -1}
                _merged[_lbl] = _g
            if _row["qty"] > _g["_topqty"]:            # representative name = top seller
                _g["name"], _g["_topqty"] = _row["name"], _row["qty"]
            _g["qty"] += _row["qty"]
            _g["value"] += _row["value"]
            _g["colourOptions"] = max(_g["colourOptions"], _row.get("colourOptions", 0))
            if _row.get("tmpl") is not None:
                _g["tmpls"].append(_row["tmpl"])
        for _g in _merged.values():
            _g.pop("_topqty", None)
            _g["tmpl"] = _g["tmpls"][0] if _g["tmpls"] else None
        running = list(_merged.values())

    # Combo-request log
    rq = db.run_query(REQUEST_SQL, {"start_date": m_start.isoformat(),
                                    "end_date": m_end.isoformat()})
    requests = []
    st_counts = {"approved": 0, "rejected": 0, "pending": 0, "other": 0}
    if rq is not None and not rq.empty:
        for _, r in rq.iterrows():
            state = str(r["state"] or "").strip().lower()
            tid = int(r["tmpl_id"]) if pd.notna(r["tmpl_id"]) else None
            requests.append({
                "cbr": str(r["cbr"] or "").strip(),
                "combo": str(r["combo"] or "").strip(),
                "shop": str(r["shop"] or "—").strip(),
                "by": str(r["requested_by"] or "—").strip(),
                "state": state,
                "lloyd": bool(r["lloyd"]),
                "price": int(round(float(r["price"] or 0))),
                "on": _dstr(r["requested_on"]),
                "decided": _dstr(r["decided_on"]),
                "reject": str(r["reject_reason"] or "").strip(),
                "soldUnits": sold_units.get(tid, 0) if tid is not None else 0,
            })
            if state in ("approved",):
                st_counts["approved"] += 1
            elif state in ("rejected", "reject"):
                st_counts["rejected"] += 1
            elif state in ("draft", "pending", "requested", "to approve", "submitted"):
                st_counts["pending"] += 1
            else:
                st_counts["other"] += 1

    def agg(rows):
        _co = [x["colourOptions"] for x in rows]
        return {"count": len(rows),
                "units": sum(x["qty"] for x in rows),
                "value": sum(x["value"] for x in rows),
                "avgColours": round(sum(_co) / len(_co), 1) if _co else 0}

    # ── Weekly sales (Sun-Sat) + beat-August goal + running-combo cards ──
    stock_map = offer.get("stockMap", {})
    bag_targets = offer.get("bagTargets", {})
    # Recognise any bag that has stock OR a target, so 0-stock bags (e.g. NEO MAN,
    # GYM BAG — which live in targets, not the stock sheet) still resolve.
    known = set(stock_map.keys()) | set(bag_targets.keys())
    # Stocked bags first, then target-only bags (NEO MAN, GYM BAG, SAFIRI BP…), so a
    # fuzzy prefix like "SAFIRI" resolves to the stocked SAFIRI TRAVEL, not SAFIRI BP.
    bag_types = list(stock_map.keys()) + [k for k in bag_targets if k not in stock_map]
    # Combo-sheet wording → actual bag type (the attendant's names differ from the
    # catalogue): Laptop Backpack = CODE 3, Neo Man Bag = NEO MAN, Standard Travel
    # = TRAVEL (also bare "Standard"), Gym Bag = GYM BAG.
    BAG_ALIASES = {
        "STANDARD": "TRAVEL", "STANDARD TRAVEL": "TRAVEL",
        "LAPTOP BACKPACK": "CODE 3", "NEO MAN BAG": "NEO MAN", "NEO MAN": "NEO MAN",
        "GYM BAG": "GYM BAG",
    }

    def _match_bag(tok):
        tok = tok.strip().upper()
        if len(tok) < 2:
            return None
        if tok == "SAFIRI":            # bare "Safiri" is the Safiri Travel (not Safiri Bp, which is stocked first)
            tok = "SAFIRI TRAVEL"
        if tok in BAG_ALIASES:
            tok = BAG_ALIASES[tok]
        else:
            # An alias may be keyed on the leading word(s) with a colour/suffix
            # after it — e.g. "STANDARD TRAVEL BLACK" → "STANDARD"/"STANDARD TRAVEL"
            # → TRAVEL. Without this the printed component (with colour) is orphaned
            # under "STANDARD" while the card shows the bag as TRAVEL, so the per-bag
            # "sold" chips don't sum to the combo total.
            _p = tok.split(" ")
            for _n in (min(3, len(_p)), 2, 1):
                _k = " ".join(_p[:_n])
                if _k in BAG_ALIASES:
                    tok = BAG_ALIASES[_k]
                    break
        if tok in known:
            return tok
        ns = tok.replace(" ", "")
        for bt in bag_types:
            if (bt == tok or bt.replace(" ", "") == ns or tok in bt.split(" ")
                    or bt.startswith(tok + " ") or tok.startswith(bt)):
                return bt
        return None

    def _combo_bags(name):
        """Component bags of a POS combo name → (all bags, picks). Groups split on
        '+' (Kenya) or ' x '/'×' (Sinza & Uganda write combos as 'A x B'),
        alternatives on '/' or ' or '; the pick is the highest-Kenya-stock
        alternative in each group (the ★)."""
        all_b, picks = [], []
        for g in re.split(r"\s*\+\s*|\s+[x×]\s+", str(name), flags=re.I):
            best, best_s = None, -1
            for a in re.split(r"\s+or\s+|/", g, flags=re.I):
                b = _match_bag(a)
                if b:
                    if b not in all_b:
                        all_b.append(b)
                    s = stock_map.get(b, 0)
                    if s > best_s:
                        best, best_s = b, s
            if best and best not in picks:
                picks.append(best)
        return all_b, picks

    # ── Stock is LIVE Odoo on-hand ONLY (the sheet is never used for stock) ──
    # Every bag's stock value is replaced with its live Odoo on-hand for that
    # region's shop locations; the sheet-derived value is discarded. A bag Odoo has
    # no on-hand for (or an unreachable DB) shows 0 — the sheet is not a fallback.
    # The bag KEYS are kept (they are bag identity, used for matching), only the
    # VALUES are re-sourced. Each Odoo product variant → its bag type.
    def _fill_from_odoo(bag_stock, codes, label):
        agg = {}
        for _n, _q in _odoo_stock_for(codes).items():
            _b = _match_bag(_n)
            if _b:
                agg[_b] = agg.get(_b, 0) + _q
        for _b in list(bag_stock.keys()):
            bag_stock[_b] = agg.get(_b, 0)   # Odoo-only; sheet stock discarded (0 if Odoo silent)
        for _b, _q in agg.items():
            bag_stock[_b] = _q               # Odoo bags not already keyed
        if agg:
            print(f"  Stock ({label}): Odoo live on-hand only — {len(agg)} bag(s) with stock")
        else:
            print(f"  Stock ({label}): Odoo unreachable/empty — stock shown as 0 (no sheet fallback)")
        return bag_stock

    _fill_from_odoo(stock_map, _KENYA_SHOP_CODES, "Kenya shops")
    global _AUGMENTED_STOCK
    _AUGMENTED_STOCK = stock_map           # Power Deals / DoW read this (via _enrich_deals)

    def _anchor_sunday(d):
        # Sunday on/before d (Postgres DOW: Sunday=0). Python weekday(): Mon=0..Sun=6.
        return d - datetime.timedelta(days=(d.weekday() + 1) % 7)

    def _month_weekly(s, e):
        d = db.run_query(MONTH_WEEKLY_SQL, {"start_date": s.isoformat(),
                                            "end_date": e.isoformat(), "anchor": _anchor_sunday(s)})
        wk = {}
        if d is not None and not d.empty:
            for _, x in d.iterrows():
                wk[int(x["wk"])] = int(x["units"] or 0)
        return wk

    # Per-combo weekly (this month) → {tmpl: {wk: units}}
    pw = db.run_query(COMBO_WEEKLY_SQL, {"start_date": m_start.isoformat(),
                                         "end_date": m_end.isoformat(), "anchor": _anchor_sunday(m_start)})
    per_combo, max_wk = {}, 1
    week_combos = {}   # wk -> {combo name: units} (all combos, for the weekly breakdown)
    if pw is not None and not pw.empty:
        for _, x in pw.iterrows():
            t, w, u = int(x["tmpl_id"]), int(x["wk"]), int(x["units"] or 0)
            per_combo.setdefault(t, {})[w] = u
            max_wk = max(max_wk, w)
            _nm = str(x["product"]).strip()
            # Collapse every running-combo VARIANT to its offer-sheet label so the weekly
            # breakdown tracks one line per official combo. All Jumbo+Jumbo pairings — the
            # early self-made-style CBRs (Jumbo Grey + Jumbo Black, …) that ran before the
            # official product existed AND the official "Jumbo + Jumbo" — roll up into a
            # single JUMBO+JUMBO row each week (so week 1 carries them all, and it keeps
            # tracking as JUMBO+JUMBO from week 2 on). Self-made combos keep their own name.
            _lbl = _matches_sheet(_nm, sheet_slots) or _nm
            _wc = week_combos.setdefault(w, {})
            _wc[_lbl] = _wc.get(_lbl, 0) + u

    # September-so-far combos (all combos) + August baseline
    sept_wk = _month_weekly(m_start, m_end)
    max_wk = max([max_wk] + list(sept_wk.keys()))
    sept_total = sum(sept_wk.values())

    prev_end = m_start - datetime.timedelta(days=1)
    prev_start = prev_end.replace(day=1)
    aug_wk = _month_weekly(prev_start, prev_end)
    aug_span = max(list(aug_wk.keys()) + [1])
    aug_weekly = [aug_wk.get(i, 0) for i in range(1, aug_span + 1)]
    aug_total = sum(aug_weekly)
    aug_active = len([w for w in aug_weekly if w > 0]) or 1

    weeks_left = int(offer.get("weeksRemaining") or 4) or 4
    remaining = max(aug_total + 1 - sept_total, 0)
    weekly_to_beat = -(-remaining // weeks_left) if weeks_left else remaining
    # Weekly detail: this-month vs last-month per Sun-Sat week, with each week's
    # target = last month's same week, and the combos that sold that week — so a
    # week that misses its target shows which combos did (and didn't) carry it.
    _span = max(max_wk, len(aug_weekly))
    weekly_detail = []
    for _i in range(1, _span + 1):
        _cs = sorted(week_combos.get(_i, {}).items(), key=lambda kv: -kv[1])
        weekly_detail.append({
            "wk": _i,
            "cur": (sept_wk.get(_i, 0) if _i <= max_wk else None),   # None = week not reached yet
            "prev": (aug_weekly[_i - 1] if _i - 1 < len(aug_weekly) else 0),
            "combos": [{"name": _n, "units": _u} for _n, _u in _cs[:8]],
        })

    combos_goal = {
        "augLabel": prev_start.strftime("%B"), "septLabel": m_start.strftime("%B"),
        "augTotal": aug_total, "augWeekly": aug_weekly, "augAvg": round(aug_total / aug_active),
        "septSoFar": sept_total, "weeksLeft": weeks_left, "weeklyToBeat": weekly_to_beat,
        "beaten": sept_total > aug_total, "curWeek": max_wk, "weeklyDetail": weekly_detail,
    }

    # ── Offer Sales vs Stock Guidance (borrowed from Offer Type Analysis) ──
    # Per offer-sheet combo: stock, weekly gain, remaining-to-target (highest-stock
    # bag per group ★, halved) + a verdict — the data behind the guidance chart.
    def _num2(v):
        try:
            return float(str(v).replace(",", "").replace("%", "").strip() or 0)
        except (ValueError, TypeError):
            return 0.0

    def _offer_trend():
        # Weekly sales are Odoo's: every combo whose bags match this list label, however it
        # was rung (week_combos) — no hand-typed sheet columns (docs/self-made-combos.md).
        combos = offer.get("combos", [])
        price_i = 1
        _wks = sorted(week_combos) or [1]
        out = []
        for r in combos:
            name = str(r[0]).strip()
            if not name or "TOTAL" in name.upper():
                continue
            wk_vals = [float(week_combos.get(w, {}).get(name, 0)) for w in range(1, max(_wks) + 1)]
            sales = int(sum(wk_vals))                       # total sales across the weekly columns
            gain = int(wk_vals[-1] - wk_vals[-2]) if len(wk_vals) > 1 else 0
            all_b, picks = _combo_bags(name)
            stock = int(sum(stock_map.get(b, 0) for b in all_b))
            is_single = len(all_b) == 1 and all_b[0] == name.upper()
            raw_t = sum(bag_targets.get(b, {}).get("target", 0) for b in picks)
            raw_r = sum(bag_targets.get(b, {}).get("remaining", 0) for b in picks)
            tgt = int(raw_t if is_single else round(raw_t / 2))
            rem = int(raw_r if is_single else round(raw_r / 2))
            wk_tgt = int(-(-rem // weeks_left)) if weeks_left else rem
            price = int(_num2(r[price_i])) if price_i < len(r) else 0
            _lead = "%d sold so far. " % sales
            if stock == 0:
                advice = _lead + "Out of stock — pause the push until restocked."
            elif gain > 0:
                advice = _lead + "Sales rising — keep the momentum, %d/wk is the goal." % wk_tgt
            elif gain < 0:
                advice = _lead + "Sales slowing — push harder to hit %d/wk with %d in stock." % (wk_tgt, stock)
            else:
                advice = _lead + "Sales steady — hold the effort to keep %d/wk." % wk_tgt
            out.append({"name": name, "stock": stock, "gain": gain, "rem": rem, "sales": sales,
                        "target": tgt, "weekTgt": wk_tgt, "price": price, "advice": advice})
        return out

    offer_trend = _offer_trend()
    # Total Kenya on-hand = live Odoo on-hand across ALL standalone bags in the Kenya
    # shops (not just offer products, and never the sheet). kenyaStock is the offer
    # products' share of that total.
    _kenya_all_total = sum(_odoo_stock_for(_KENYA_SHOP_CODES).values())
    offer_kpis = {
        "combos": offer.get("comboCount"), "powerDeals": offer.get("powerDealCount"),
        # The sheet's own month ("OCTOBER COMBOS" → "October"), else the live month — the card label.
        "comboMonth": offer.get("monthName") or m_start.strftime("%B"),
        "kenyaStock": sum(stock_map.values()),
        "kenyaTotal": _kenya_all_total,   # live Odoo on-hand total (all Kenya-shop bags)
    }

    # ── Top bags clients keep pairing in self-made combos ─────────
    # Which bag types recur most across the CBR combos (weighted by units sold),
    # and whether each is already offered in an official/running combo — a bag that
    # clients keep self-combining but that we never put in an official combo is a
    # gap worth closing. Stock shown so a low-stock favourite is flagged.
    sm_freq, sm_in = {}, {}
    for _r in self_made:
        _bags, _ = _combo_bags(_r["name"])
        for _b in _bags:
            sm_freq[_b] = sm_freq.get(_b, 0) + _r["qty"]
            sm_in.setdefault(_b, set()).add(_r["name"])
    official_bags = set()
    for _oc in offer.get("combos", []):
        _nm = str(_oc[0]).strip()
        if _nm and "TOTAL" not in _nm.upper():
            _ob, _ = _combo_bags(_nm)
            official_bags.update(_ob)
    running_bags = set()
    for _r in running:
        _rb, _ = _combo_bags(_r["name"])
        running_bags.update(_rb)
    top_bags = []
    for _b, _freq in sorted(sm_freq.items(), key=lambda kv: (-kv[1], kv[0]))[:6]:
        top_bags.append({
            "bag": _b, "times": _freq, "combos": len(sm_in.get(_b, [])),
            "inOfficial": _b in official_bags, "inRunning": _b in running_bags,
            "stock": int(stock_map.get(_b, 0)),
        })
    top6_set = {tb["bag"] for tb in top_bags}
    # bag → the self-made combos built on it (for the running-combo cross-sell hover)
    # Each self-made combo carries its sale dates: [[YYYY-MM-DD, units], …] oldest → newest.
    sm_dates = {}
    try:
        _dd = db.run_query(COMBO_DATES_SQL, {"start_date": m_start.isoformat(), "end_date": m_end.isoformat()})
        for _, _x in (_dd.iterrows() if _dd is not None else []):
            sm_dates.setdefault(str(_x["product"]).strip(), []).append([str(_x["d"])[:10], int(_x["qty"] or 0)])
        for _v in sm_dates.values():
            _v.sort()
    except Exception as _e:                                  # noqa: BLE001 — the hover just shows no dates
        print(f"  Self-made combo dates unavailable ({_e})")
    sm_by_bag = {}
    for _r in self_made:
        _bags, _ = _combo_bags(_r["name"])
        for _b in set(_bags):
            sm_by_bag.setdefault(_b, []).append(
                {"name": _r["name"], "qty": _r["qty"], "value": _r["value"],
                 "dates": sm_dates.get(_r["name"], [])})

    # Actual bags PRINTED inside each combo sale (per template) — Odoo records the
    # chosen components in combo_product_attribute_values, so a bundle like
    # "Mega + Man Bag or Mini Umbra or Neo Man Bag" is attributed to the exact bag
    # the customer picked, not just the bundle.
    comp_by_tmpl, comp_by_bag = {}, {}
    _cc = db.run_query(COMBO_COMPONENTS_SQL, {"start_date": m_start.isoformat(),
                                              "end_date": m_end.isoformat()})
    if _cc is not None and not _cc.empty:
        for _, _cr in _cc.iterrows():
            _tid = int(_cr["tmpl_id"]) if pd.notna(_cr["tmpl_id"]) else None
            _q = int(_cr["qty"] or 0)
            for _nm in _attr_bag_names(_line_attrs(_q, _cr["attrs"], _cr["orig_attrs"])):
                _bag = _match_bag(_nm) or _nm.strip().upper().split(" ")[0]
                _d = comp_by_tmpl.setdefault(_tid, {})
                _d[_bag] = _d.get(_bag, 0) + _q
                comp_by_bag[_bag] = comp_by_bag.get(_bag, 0) + _q

    # Combo-button usage per combo (rung vs sheet-expected + per-shop split), attached
    # to each running card so it renders inside the card rather than a separate panel.
    _wk_totals = {}
    for _wc in week_combos.values():
        for _lbl, _u in _wc.items():
            _wk_totals[_lbl] = _wk_totals.get(_lbl, 0) + _u
    combo_usage = _combo_button_usage(m_start, m_end, offer, sheet_slots, running_products, _wk_totals)
    usage_by_label = {u["combo"]: u for u in combo_usage}

    running_cards = []
    for row in running:
        tmpls = row.get("tmpls") or ([row["tmpl"]] if row.get("tmpl") is not None else [])
        pcw = {}
        for _t in tmpls:
            for _w, _q in per_combo.get(_t, {}).items():
                pcw[_w] = pcw.get(_w, 0) + _q
        weeks = [{"label": "Wk %d" % i, "sold": pcw.get(i, 0)} for i in range(1, max_wk + 1)]
        total = row["qty"]
        all_b, picks = _combo_bags(row["name"])
        _comp = {}
        for _t in tmpls:
            for _b, _q in comp_by_tmpl.get(_t, {}).items():
                _comp[_b] = _comp.get(_b, 0) + _q
        bags = [{"name": b, "stock": stock_map.get(b, 0), "star": b in picks, "sold": _comp.get(b, 0),
                 "tok": _combo_norm_option(b)} for b in all_b]
        last = weeks[-1]["sold"] if weeks else 0
        prev = weeks[-2]["sold"] if len(weeks) > 1 else last
        # Guidance (same rule as Offer Sales vs Stock Guidance): remaining-to-target
        # from the highest-stock bag per group (★), halved, and a weekly target.
        is_single = len(all_b) == 1 and all_b[0] == row["name"].strip().upper()
        raw_t = sum(bag_targets.get(b, {}).get("target", 0) for b in picks)
        raw_r = sum(bag_targets.get(b, {}).get("remaining", 0) for b in picks)
        target = int(raw_t if is_single else round(raw_t / 2))
        remaining = int(raw_r if is_single else round(raw_r / 2))
        week_tgt = int(-(-remaining // weeks_left)) if weeks_left else remaining
        # Cross-sell: which top-6 bag(s) this running combo shares, and the self-made
        # (CBR) combos built on the same bag — so the money the official combo made
        # can be read against the money "shifted" into self-made combos.
        conns, seen_sm = [], {}
        for b in all_b:
            if b in top6_set:
                sm = sm_by_bag.get(b, [])
                conns.append({"bag": b, "selfMade": sm,
                              "smUnits": sum(x["qty"] for x in sm),
                              "smValue": sum(x["value"] for x in sm)})
                for x in sm:
                    seen_sm[x["name"]] = x          # dedup a combo shared across bags
        _sheet_lbl = _matches_sheet(row["name"], sheet_slots)   # the sheet's combo name
        running_cards.append({
            "name": row["name"], "price": round(row["value"] / row["qty"]) if row["qty"] else 0,
            "value": row["value"], "colourOptions": row.get("colourOptions", 0),
            "weeks": weeks, "total": total, "avg": round(total / max_wk) if max_wk else 0,
            "bags": bags, "totalStock": sum(b["stock"] for b in bags),
            "target": target, "remaining": remaining, "weekTgt": week_tgt,
            "diff": last - prev,
            "connections": conns,
            "connUnits": sum(x["qty"] for x in seen_sm.values()),
            "connValue": sum(x["value"] for x in seen_sm.values()),
            "connCombos": len(seen_sm),
            "lastLabel": weeks[-1]["label"] if weeks else "Wk 1",
            "prevLabel": weeks[-2]["label"] if len(weeks) > 1 else (weeks[-1]["label"] if weeks else "Wk 1"),
            "usage": usage_by_label.get(_sheet_lbl),
            "sheetLabel": _sheet_lbl,
        })

    # Every combo on the month's list gets a card, sold or not (user, 6 Dec 2026): a listed combo with no sale yet
    # gets a 0 card with its bags' stock and its combo-button row, flagged notSold.
    try:
        from lib import offer_data
        _have = {rc["sheetLabel"] for rc in running_cards if rc.get("sheetLabel")}
        for _o in offer_data.month_rows("offers_monthly.csv", m_start.strftime("%B"), m_start.year):
            if _o["Market"].strip().lower() != "kenya" or _o["Type"].strip().lower() != "combo":
                continue
            _lbl = _matches_sheet(_o["Name"], sheet_slots) or _o["Name"].strip()
            if _lbl in _have:
                continue
            _have.add(_lbl)
            all_b, picks = _combo_bags(_o.get("Bags") or _o["Name"])
            bags = [{"name": b, "stock": stock_map.get(b, 0), "star": b in picks, "sold": 0,
                     "tok": _combo_norm_option(b)} for b in all_b]
            raw_r = sum(bag_targets.get(b, {}).get("remaining", 0) for b in picks)
            remaining = int(round(raw_r / 2))
            try:
                _price = int(float(str(_o.get("Now") or 0).replace(",", "")))
            except ValueError:
                _price = 0
            weeks = [{"label": "Wk %d" % i, "sold": 0} for i in range(1, max_wk + 1)]
            running_cards.append({
                "name": _lbl, "price": _price, "value": 0, "colourOptions": 0, "weeks": weeks, "total": 0, "avg": 0,
                "bags": bags, "totalStock": sum(b["stock"] for b in bags),
                "target": int(round(sum(bag_targets.get(b, {}).get("target", 0) for b in picks) / 2)),
                "remaining": remaining, "weekTgt": int(-(-remaining // weeks_left)) if weeks_left else remaining,
                "diff": 0, "connections": [], "connUnits": 0, "connValue": 0, "connCombos": 0,
                "lastLabel": weeks[-1]["label"] if weeks else "Wk 1",
                "prevLabel": weeks[-2]["label"] if len(weeks) > 1 else (weeks[-1]["label"] if weeks else "Wk 1"),
                "usage": usage_by_label.get(_lbl), "sheetLabel": _lbl, "notSold": True,
            })
    except Exception as _e:                                  # noqa: BLE001
        print(f"  WARNING: unsold list combos not added ({_e})")

    for row in running:            # tmpl(s) were only needed to build the cards
        row.pop("tmpl", None)
        row.pop("tmpls", None)

    # ── Sinza & Uganda region guidance cards (combos from the COMBOS sheet) ──
    # Each combo → price (col B), per-week sales, total, component-bag stock in that
    # region, and a sales-vs-stock verdict — rendered like the Kenya running cards.
    def _rnum(x):
        try:
            return int(round(float(str(x).replace(",", "").strip() or 0)))
        except (ValueError, TypeError):
            return 0

    def _region_cards(combos, headers, region_stock):
        norm = [str(h).upper().replace(" ", "") for h in (headers or [])]
        price_i, wk_i, wk_l = 1, [], []
        for i, h in enumerate(norm):
            if h == "PRICE" and price_i == 1:
                price_i = i
            mo = re.match(r"^WK(\d+)$", h)
            if mo:
                wk_i.append(i)
                wk_l.append("Wk " + mo.group(1))
        cards = []
        for row in combos or []:
            name = str(row[0]).strip() if row else ""
            if not name or name.upper().startswith("TOTAL"):
                continue
            price = _rnum(row[price_i]) if price_i < len(row) else 0
            weeks = [{"label": wk_l[j], "sold": _rnum(row[wk_i[j]]) if wk_i[j] < len(row) else 0}
                     for j in range(len(wk_i))]
            total = sum(w["sold"] for w in weeks)
            all_b, picks = _combo_bags(name)
            bags = [{"name": b, "stock": int(region_stock.get(b, 0)), "star": b in picks} for b in all_b]
            stock = int(sum(region_stock.get(b, 0) for b in (picks or all_b)))
            last = weeks[-1]["sold"] if weeks else 0
            prev = weeks[-2]["sold"] if len(weeks) > 1 else last
            cards.append({
                "name": name, "price": price, "weeks": weeks, "total": total,
                "avg": round(total / len(weeks)) if weeks else 0,
                "bags": bags, "stock": stock, "diff": last - prev,
                "lastLabel": weeks[-1]["label"] if weeks else "Wk 1",
            })
        return cards

    def _groups(specs, stock):
        out = []
        for key, label, cards_k, hdr_k in specs:
            cards = _region_cards(offer.get(cards_k), offer.get(hdr_k), stock)
            if cards:
                out.append({"key": key, "label": label, "cards": cards})
        return out

    _sz_stock, _ug_stock = offer.get("sinzaStock", {}), offer.get("ugStock", {})
    _fill_from_odoo(_sz_stock, _SINZA_CODES, "Sinza/Dar")
    _fill_from_odoo(_ug_stock, _UGANDA_CODES, "Uganda")
    global _SZ_STOCK, _UG_STOCK
    _SZ_STOCK, _UG_STOCK = _sz_stock, _ug_stock       # for the not-on-offer stock column
    regions = {
        "sinza": {
            "label": "Sinza", "currency": "TSh",
            "totalStock": sum(_sz_stock.values()),   # live Odoo on-hand total
            "groups": _groups([
                ("combos",   "Combos",   "sinzaCombos",   "sinzaComboHeaders"),
                ("singles",  "Singles",  "sinzaSingles",  "sinzaSinglesHeaders"),
            ], _sz_stock),
        },
        "uganda": {
            "label": "Uganda", "currency": "USh",
            "totalStock": sum(_ug_stock.values()),   # live Odoo on-hand total
            "groups": _groups([
                ("combos",  "Combos",  "ugCombos",  "ugComboHeaders"),
                ("singles", "Singles", "ugSingles", "ugSinglesHeaders"),
            ], _ug_stock),
        },
    }

    _apply_receipt_offers(regions, m_start, m_end, {"sinza": _sz_stock, "uganda": _ug_stock})

    # ── Monetary implication: the full-price value of the bags a combo contains vs the
    #    combo's actual revenue = the money given away by bundling. Split self-made vs
    #    running. Baseline prices from bag_original_prices.json. ──
    _prices = {**_load_bag_prices(), **_ODOO_PRICES}   # catalogue + any other Odoo-priced family

    def _bag_price(b):
        return _prices.get(str(b).strip().upper(), 0)

    def _mi_row(name, units, actual, expected, missing):
        impl = expected - actual
        return {"combo": name, "units": int(units), "expected": int(round(expected)),
                "actual": int(round(actual)), "implication": int(round(impl)),
                "original": int(round(expected / units)) if units else 0,
                "discPct": round(impl / expected * 100, 1) if expected else 0.0,
                "missingPrice": missing}

    mi_running = []
    for rc in running_cards:
        exp = sum((b.get("sold", 0) or 0) * _bag_price(b["name"]) for b in rc.get("bags", []))
        miss = [b["name"] for b in rc.get("bags", []) if _bag_price(b["name"]) == 0]
        mi_running.append(_mi_row(rc.get("sheetLabel") or rc["name"], rc["total"], rc["value"], exp, miss))
    mi_self = []
    for r in self_made:
        unit_full, miss = _combo_full_price(r["name"], _match_bag, _bag_price)
        mi_self.append(_mi_row(r["name"], r["qty"], r["value"], unit_full * r["qty"], miss))

    def _mi_tot(rows):
        # A combo with a bag we can't price (missingPrice) would show a made-up "given away" (even negative),
        # so it stays in the table but out of the totals; `unpriced` = how many were left out.
        ok = [x for x in rows if not x["missingPrice"]]
        e = sum(x["expected"] for x in ok)
        a = sum(x["actual"] for x in ok)
        return {"expected": e, "actual": a, "implication": e - a,
                "discPct": round((e - a) / e * 100, 1) if e else 0.0,
                "units": sum(x["units"] for x in ok), "combos": len(ok), "unpriced": len(rows) - len(ok)}

    monetary_implication = {
        "running": sorted(mi_running, key=lambda x: -x["implication"]),
        "selfMade": sorted(mi_self, key=lambda x: -x["implication"]),
        "runTotals": _mi_tot(mi_running), "smTotals": _mi_tot(mi_self),
    }

    # ── Self-made combos by shop: which till leads with self-made (CBR) combos ──
    # Same combo rows as the tables (SM_BY_SHOP_SQL), split by till; a combo is self-made or running
    # exactly as above (by its bags — a CBR-rung combo whose bags match an offer-sheet combo is RUNNING).
    # smShare = self-made units ÷ all combo units at that shop. Per shop also: every self-made combo
    # (for the hover), the combo requests raised this month, and CBR-rung combos counted as running.
    sm_by_shop = None
    try:
        _sm_names = {r["name"] for r in self_made}
        # every Odoo product behind a running card (cards merge several products under the sheet's label,
        # so matching on card names alone dropped e.g. 28 Amaya/Elyse combos from the shops, 9 Nov 2026)
        _run_names = {r["name"] for r in running} | {r["name"] for r in running_products}
        _sm_anchor = m_start - datetime.timedelta(days=(m_start.weekday() + 1) % 7)   # Sunday on/before month start
        _sdf = db.run_query(SM_BY_SHOP_SQL.replace("__WK__", _WK_EXPR),
                            {"start_date": m_start.isoformat(), "end_date": m_end.isoformat(), "anchor": _sm_anchor})
        _rq = db.run_query(CBR_REQUESTS_BY_SHOP_SQL, {"start_date": m_start.isoformat(), "end_date": m_end.isoformat()})
        _label = lambda t: _TILL_LABEL.get(str(t).strip().lower(), str(t).strip().title())
        _shops = {}

        def _shop(lbl):
            return _shops.setdefault(lbl, {"shop": lbl, "smUnits": 0, "smValue": 0.0, "runUnits": 0,
                                           "combos": {}, "cbrRun": {}, "requests": 0, "approved": 0, "smWeeks": {}})
        for _, _x in (_sdf.iterrows() if _sdf is not None else []):
            _nm, _q, _v = str(_x["product"]).strip(), int(_x["qty"] or 0), float(_x["value"] or 0)
            _s = _shop(_label(_x["till"]))
            if _nm in _sm_names:
                _s["smUnits"] += _q; _s["smValue"] += _v
                _w = int(_x["wk"]); _s["smWeeks"][_w] = _s["smWeeks"].get(_w, 0) + _q
                _c = _s["combos"].setdefault(_nm, [0, 0.0]); _c[0] += _q; _c[1] += _v
            elif _nm in _run_names:
                _s["runUnits"] += _q
                if bool(_x["is_cbr"]):
                    _s["cbrRun"][_nm] = _s["cbrRun"].get(_nm, 0) + _q
        for _, _x in (_rq.iterrows() if _rq is not None else []):
            _s = _shop(_label(_x["till"]))
            _s["requests"] += int(_x["requests"] or 0); _s["approved"] += int(_x["approved"] or 0)
        _sm_all = sum(s["smUnits"] for s in _shops.values())
        rows = []
        for s in _shops.values():
            if s["smUnits"] <= 0 and s["runUnits"] <= 0 and s["requests"] <= 0:
                continue
            rows.append({
                "shop": s["shop"], "smUnits": s["smUnits"], "smValue": int(round(s["smValue"])),
                "smCombos": len(s["combos"]), "runUnits": s["runUnits"],
                "smShare": round(s["smUnits"] / (s["smUnits"] + s["runUnits"]) * 100, 1) if (s["smUnits"] + s["runUnits"]) else 0.0,
                "ofAllSm": round(s["smUnits"] / _sm_all * 100, 1) if _sm_all else 0.0,
                "requests": s["requests"], "approved": s["approved"],
                "smWeeks": s["smWeeks"],   # {week no. (Sun–Sat, same as the cards): self-made units}
                # every self-made combo the shop sold: [name, units, revenue], most units first
                "combos": [[n, c[0], int(round(c[1]))] for n, c in sorted(s["combos"].items(), key=lambda kv: (-kv[1][0], kv[0]))],
                # rung through a combo request but its bags match an offer-sheet combo → counted as running
                "cbrAsRunning": [[n, q] for n, q in sorted(s["cbrRun"].items(), key=lambda kv: (-kv[1], kv[0]))],
            })
        rows.sort(key=lambda r: (-r["smUnits"], -r["smValue"], r["shop"]))
        sm_by_shop = {"shops": rows, "smUnits": _sm_all, "smValue": sum(r["smValue"] for r in rows),
                      "requests": sum(r["requests"] for r in rows)}
        if rows:
            print(f"  Self-made by shop     : {rows[0]['shop']} leads with {rows[0]['smUnits']} of {_sm_all} self-made units "
                  f"({rows[0]['ofAllSm']}%) · {sum(1 for r in rows if r['smUnits'])} shops sold self-made · "
                  f"{sm_by_shop['requests']} combo requests")
    except Exception as _e:                                  # noqa: BLE001 — the panel just hides
        print(f"  Self-made by shop unavailable ({_e})")

    return {
        "month": month,
        "monthStart": m_start.isoformat(), "monthEnd": m_end.isoformat(),
        "selfMade": self_made, "running": running,
        "monetaryImplication": monetary_implication,
        "selfMadeByShop": sm_by_shop,
        "smTotals": agg(self_made), "runTotals": agg(running),
        "requests": requests, "reqCounts": st_counts,
        "reqTotal": len(requests),
        "runningCards": running_cards, "combosGoal": combos_goal,
        "offerTrend": offer_trend, "offerKpis": offer_kpis,
        "topBags": top_bags,
        "regions": regions,
        "comboUsage": combo_usage,
        # Component bags across the running combos — deal bags matching these are excluded
        # from the "Deal units sold" headline (already counted under the combos).
        "comboBags": sorted({str(b["name"]).upper() for rc in running_cards for b in rc.get("bags", [])}),
        "fx": _fx_per_ksh(),   # local currency per KSh (Odoo's rate) — Sinza / Uganda show KSh in brackets
    }


def fetch():
    m_start, m_end = report_month.live_month_window()
    ok, _ = db.check_connection()
    if not ok:
        print("  Postgres not reachable — self_made_combos not updated.")
        return None
    payload = build_payload(m_start, m_end)
    deals = _read_deals(m_start.strftime("%B"))               # Power Deals / Deal of the Week
    if deals:
        # Reuse the sheet+Odoo-augmented Kenya stock built in build_payload, so deal
        # products the sheet had at 0 pick up live Odoo shop stock too.
        _stock = _AUGMENTED_STOCK or (_read_offer_analysis() or {}).get("stockMap", {})
        _enrich_deals(deals, m_start, m_end, _stock, set(payload.get("comboBags", [])))
    payload["deals"] = deals
    # Per-shop combo / power-deal view for Shops Efficiency (written to combos_by_shop.json
    # in main(); also carried in the payload so the combos page could use it if needed).
    payload["combosByShop"] = combos_by_shop(payload.get("runningCards", []), deals)
    # ── Bags not on offer, per market ──
    # Kenya: running-combo components + Deal-of-Week + Power-Deal products are "on offer".
    kenya_on = set(payload.get("comboBags", []))
    for grp in ("dealOfWeek", "powerDeals"):
        for x in (deals or {}).get(grp, []):
            kenya_on.add(x.get("product", ""))
    # Same set, tagged by which offer(s) each bag is on — exported to bags_offer_source.json
    # for the Bags on vs not on offer menu (bags_on_offer.py).
    _src = {}
    for b in payload.get("comboBags", []):
        _src.setdefault(b, []).append("Combo component")
    for grp, lbl in (("dealOfWeek", "Deal of the Week"), ("powerDeals", "Power Deal")):
        for x in (deals or {}).get(grp, []):
            p = x.get("product", "")
            if p and lbl not in _src.setdefault(p, []):
                _src[p].append(lbl)
    payload["onOfferSources"] = {k: v for k, v in _src.items() if str(k).strip()}
    payload["bagsNotOnOffer"] = _bags_not_on_offer(
        m_start, m_end, kenya_on, BAG_SALES_SQL, "KES", stock_map=_AUGMENTED_STOCK,
        daily_sql=BAG_SALES_DAILY_SQL)
    # Sinza & Uganda: the region's sheet combos/singles component bags are "on offer".
    payload["bagsNotOnOfferSinza"] = _bags_not_on_offer(
        m_start, m_end, _region_on_offer_bags(payload, "sinza"), BAG_SALES_SINZA_SQL, "TSh",
        stock_map=_SZ_STOCK, daily_sql=BAG_SALES_DAILY_SINZA_SQL)
    payload["bagsNotOnOfferUganda"] = _bags_not_on_offer(
        m_start, m_end, _region_on_offer_bags(payload, "uganda"), BAG_SALES_UGANDA_SQL, "USh",
        stock_map=_UG_STOCK, daily_sql=BAG_SALES_DAILY_UGANDA_SQL)
    _add_noffer_posts(payload)
    _add_oos(payload)
    return payload


def _add_noffer_posts(payload):
    """Marketing posts on every "Bags not on offer" bag (docs/self-made-combos.md › Bags not on offer):
    `posts` = this month's posts (MONTHLY_MARKETING_POST), `postsLastWeek` = last week's (WEEKLY_MARKETING_POST,
    posted a week in arrears). Each sheet row's product name (col C) resolves to its catalogue bag with the
    same classifier as the list; Kenya / Sinza / Uganda posts = cols E / F / G (as on Posting Yields).
    Sheet unreachable → the lists just carry no posts (postsKnown stays unset)."""
    try:
        from lib import offer_data
        from lib.google_auth import get_gspread_client
        sh = get_gspread_client().open_by_key(offer_data.SPREADSHEET_ID)
        mmp = marketing_posts.read(sh, "MONTHLY_MARKETING_POST")
        wmp = marketing_posts.read(sh, "WEEKLY_MARKETING_POST")
    except Exception as e:                                   # noqa: BLE001 — the list still renders
        print(f"  Not-on-offer posts unavailable ({e})")
        return
    infer, _ = bag_classifier(set())

    def per_bag(rows, col):
        out = {}
        for r in rows[1:]:
            name = str(r[2]).strip() if len(r) > 2 else ""
            if not name or "total" in name.lower() or len(r) <= col:
                continue
            try:
                n = int(float(str(r[col]).replace(",", "") or 0))
            except ValueError:
                continue
            if n <= 0:
                continue
            bt = infer(name)
            if bt:
                out[bt] = out.get(bt, 0) + n
        return out

    for key, col in (("bagsNotOnOffer", 4), ("bagsNotOnOfferSinza", 5), ("bagsNotOnOfferUganda", 6)):
        blk = payload.get(key) or {}
        if not blk.get("notOnOffer") and "notOnOffer" not in blk:
            continue
        mo, wk = per_bag(mmp, col), per_bag(wmp, col)
        for x in blk.get("notOnOffer", []):
            x["posts"] = mo.get(x["bag"], 0)
            x["postsLastWeek"] = wk.get(x["bag"], 0)
        blk["postsKnown"] = True
        lst = blk.get("notOnOffer", [])
        print(f"  Not-on-offer posts {key[len('bagsNotOnOffer'):] or 'Kenya':<7}: "
              f"{sum(1 for x in lst if x['posts'])} of {len(lst)} bags posted this month ({sum(x['posts'] for x in lst)} posts)")


def _norm_combo(name):
    """A combo name compared loosely: lower case, letters / digits / '+' only."""
    return re.sub(r"[^a-z0-9+]", "", str(name or "").lower())


def _safe_infer(infer, name):
    try:
        return infer(name) if name else None
    except Exception:                                        # noqa: BLE001 — an odd option just drops out
        return None


def _add_oos(payload):
    """Out of stock — call back (WhatsApp Monitoring): distinct people who asked for each bag while
    it was out of stock, per shop, per market — SMC.oos = {kenya|sinza|uganda: {period: {bag: …}}}.
    Products resolve to catalogue bags with the same bag_classifier() infer as the not-on-offer
    panels (colour shades fold into the bag). SMC.oosAlias maps a displayed bag name to its key."""
    infer, _ = bag_classifier(set())
    rows = oos_callbacks.load_rows()
    markets = {"kenya": lambda r: r["kind"] != "region" and r["shop"].upper() != "SINZA",
               "sinza": lambda r: r["shop"].upper() == "SINZA",
               "uganda": lambda r: r["kind"] == "region" and r["shop"].upper() == "UGANDA"}
    payload["oos"] = {m: oos_callbacks.aggregate(rows, key_fn=infer, shop_filter=f, colour_fn=colours.family)
                      for m, f in markets.items()} if rows else {}
    if rows:                                    # each shop's live on-hand beside its count (one stock read)
        from lib import stock as _lstock
        from lib.odoo_tabs import STOCK_CODE_TO_SHOP
        _stk = _lstock.odoo_stock_by_shop_code(tuple(STOCK_CODE_TO_SHOP))
        for m, blk in payload["oos"].items():     # + "call now": still waiting, bag / colour in stock where they asked
            oos_callbacks.attach_stock(blk, infer, colours.family, stock_by_code=_stk, rows=rows, shop_filter=markets[m])
    # Per running combo (Kenya): clients to convert = distinct people still waiting for ANY bag in
    # the combo (name split on "+" and "or" / "/"). Spec: docs/self-made-combos.md › Per combo.
    payload["oosCombo"] = {}
    for rc in payload.get("runningCards", []) if rows else []:
        keys = {_safe_infer(infer, opt.strip()) for part in re.split(r"\s*\+\s*", rc["name"])
                for opt in re.split(r"\s+or\s+|/", part, flags=re.I)} - {None, ""}
        if not keys:
            continue
        me = _norm_combo(rc["name"])
        blk = oos_callbacks.aggregate(rows, shop_filter=markets["kenya"], key_fn=oos_callbacks.combo_key_fn(
            lambda p, ks=keys, me=me: "COMBO" if (_norm_combo(p) == me if oos_callbacks.is_combo_request(p)
                                                  else infer(p) in ks) else None))
        # Of those, the people who asked for the combo itself (its name, not one of its bags).
        whole_blk = oos_callbacks.aggregate(rows, shop_filter=markets["kenya"], key_fn=oos_callbacks.combo_key_fn(
            lambda p, me=me: "COMBO" if oos_callbacks.is_combo_request(p) and _norm_combo(p) == me else None))
        label = rc.get("sheetLabel") or rc["name"]
        ent = {}
        for p, e in blk.items():
            if not (e.get("COMBO") or {}).get("total"):
                continue
            w = (whole_blk.get(p) or {}).get("COMBO") or {}
            # where they asked: [[shop, people, online, walk-in], …] high → low
            where = [[s, n] + (w.get("shopCh") or {}).get(s, [0, 0]) for s, n in w.get("shops", [])]
            ent[p] = {"total": e["COMBO"]["total"], "whole": w.get("total", 0), "wholeShops": where}
        if ent:
            payload["oosCombo"][label] = ent
    shown = {b["name"] for rc in payload.get("runningCards", []) for b in rc.get("bags", [])}
    for reg in (payload.get("regions") or {}).values():
        for g in reg.get("groups", []):
            shown |= {b["name"] for c in g.get("cards", []) for b in c.get("bags", [])}
    for k in ("bagsNotOnOffer", "bagsNotOnOfferSinza", "bagsNotOnOfferUganda"):
        shown |= {x["bag"] for x in (payload.get(k) or {}).get("notOnOffer", [])}
    alias = {}
    for n in shown:
        key = infer(n)
        if key and key != str(n).upper().strip():
            alias[str(n).upper().strip()] = key
    payload["oosAlias"] = alias
    life = (payload["oos"].get("kenya") or {}).get("lifetime", {})
    print(f"  OOS call-backs: Kenya {len(life)} bags asked for (lifetime), "
          f"{sum(1 for n in shown if alias.get(str(n).upper().strip(), str(n).upper().strip()) in life)} of {len(shown)} shown bags have asks")


def inject(payload):
    with open(HTML, "r", encoding="utf-8") as f:
        html = f.read()
    # Function replacement: a plain string is a re.sub template, which turns the JSON's "\n" escapes back into real
    # newlines — a multi-line CBR reject reason (17 Oct 2026) broke the whole page. "</" escaped so text can't close
    # the <script>.
    block = ("<!-- SMC_DATA_START -->\n<script>\nconst SMC = "
             + json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
             + ";\n</script>\n<!-- SMC_DATA_END -->")
    html = re.sub(r"<!-- SMC_DATA_START -->.*?<!-- SMC_DATA_END -->", lambda _m: block, html, flags=re.DOTALL)
    # Embed the offer/combo data block here too, so the Monthly Report reads it from
    # this page (Offer Type Analysis has been retired). Function replacement avoids
    # re.sub treating backslashes in the block as backreferences.
    try:
        from lib import offer_data
        oa_block = offer_data.build()[1]
        html = re.sub(r"<!-- OFFER_DATA_START -->.*?<!-- OFFER_DATA_END -->",
                      lambda _m: oa_block, html, flags=re.DOTALL)
    except Exception as e:                                   # noqa: BLE001 — the page keeps its old block
        print(f"  WARNING: OFFER_DATA block not refreshed ({e}) — the Monthly Report reads the old one")
    paths.write_atomic(HTML, html)


def write_bags_offer_source(payload):
    """Kenya on-offer bag set (tagged by offer) + the not-on-offer list, for bags_on_offer.py."""
    try:
        deals = payload.get("deals") or {}
        doc = {"month": payload.get("month", ""),
               "onOffer": payload.get("onOfferSources", {}),
               # Where / when each Deal of the Week runs — a single sale is a DoW sale
               # only at these shops in these Sun-Sat weeks.
               "dowRuns": [{"product": d.get("product", ""), "tier": d.get("tier"),
                            "weeks": dow_tier_weeks(d.get("tier"), deals.get("curWeek", 1) or 1,
                                                    d.get("start"), d.get("end"), deals.get("monthStart")),
                            "locations": d.get("locations") or []}
                           for d in deals.get("dealOfWeek", [])],
               "bagsNotOnOffer": payload.get("bagsNotOnOffer", {}),
               # Running combos and their bags — Bags on Offer's "inside combos vs on its own" panel.
               "combos": [{"label": rc.get("sheetLabel") or rc.get("name", ""),
                           "bags": [b.get("name", "") for b in rc.get("bags", [])]}
                          for rc in payload.get("runningCards", [])],
               # Kenya stock per bag type (sheet + Odoo live fallback) — so every bag on
               # the Bags on/off offer page gets stock + days of cover.
               "stockMap": {str(k).strip().upper(): int(v or 0)
                            for k, v in (_AUGMENTED_STOCK or {}).items()}}
        names = ["bags_offer_source.json"]
        try:   # plus a per-month archive, so a window straddling two months uses each month's list
            names.append(f"bags_offer_source_{datetime.datetime.strptime(doc['month'], '%B %Y'):%Y-%m}.json")
        except ValueError:
            pass
        for nm in names:
            paths.write_json(paths.data(nm), doc, ensure_ascii=False)
    except OSError:
        pass


def write_dow_export(payload):
    """Deal of the Week table as Excel (one row per deal + a By shop sheet) for the page's Excel button."""
    import pandas as pd
    rows = (payload.get("deals") or {}).get("dealOfWeek", [])
    deals = pd.DataFrame([{
        "Product": d.get("product", ""), "Tier": d.get("tier", ""), "Region": d.get("region", ""),
        "Start": d.get("start", ""), "End": d.get("end", ""),
        "Shops": ", ".join(d.get("locations") or []),
        "Was (KES)": d.get("orig"), "Now (KES)": d.get("now"), "Discount (KES)": d.get("disc"),
        "Sold": d.get("sold"), "Revenue (KES)": d.get("revenue"), "Stock": d.get("stock"),
        "Kenya sold": d.get("kenyaSold"), "Kenya revenue (KES)": d.get("kenyaRevenue"),
        "Source": d.get("source", "")} for d in rows])
    by_shop = pd.DataFrame([{
        "Product": d.get("product", ""), "Tier": d.get("tier", ""), "Start": d.get("start", ""),
        "End": d.get("end", ""), "Shop": shop,
        "Sold": (d.get("soldByLoc") or {}).get(shop, 0), "Stock": (d.get("stockByLoc") or {}).get(shop)}
        for d in rows for shop in (d.get("locations") or [])])
    try:
        with pd.ExcelWriter(paths.data("deals_of_week_export.xlsx")) as xw:
            deals.to_excel(xw, sheet_name="Deal of the Week", index=False)
            by_shop.to_excel(xw, sheet_name="By shop", index=False)
    except OSError as e:          # open in Excel — keep the old file
        print(f"  WARNING: deals_of_week_export.xlsx not written ({e})")


def main():
    payload = fetch()
    if payload is None:
        return
    inject(payload)
    # Shared per-shop combo / power-deal file for Shops Efficiency to read & inject.
    try:
        paths.write_json(paths.data("combos_by_shop.json"),
                         {"month": payload.get("month", ""),
                          "byShop": payload.get("combosByShop", {})}, ensure_ascii=False)
    except OSError:
        pass
    write_bags_offer_source(payload)
    write_dow_export(payload)
    sm, run = payload["smTotals"], payload["runTotals"]
    rc = payload["reqCounts"]
    print(f"self_made_combos.html updated — {payload['month']} (Kenya).")
    print(f"  Self-made combos : {sm['count']} combos · {fmt(sm['units'])} units · KES {fmt(sm['value'])}")
    print(f"  Running combos   : {run['count']} combos · {fmt(run['units'])} units · KES {fmt(run['value'])}")
    print(f"  Combo requests   : {payload['reqTotal']} logged "
          f"({rc['approved']} approved · {rc['rejected']} rejected · {rc['pending']} pending)")
    if not os.environ.get("DENRI_LAUNCHER"):
        webbrowser.open_new_tab(pathlib.Path(HTML).as_uri())


if __name__ == "__main__":
    main()
