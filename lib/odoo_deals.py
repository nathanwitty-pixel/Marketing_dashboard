"""lib/odoo_deals.py — the offers run, as recorded in Odoo (POS Requests → Deals, denriafrica.com/pos_requests/deals).

THE on-offer rule, shared by Timed Offers and Bags on Offer (docs/timed-offers.md › Source): a till line is ON OFFER
when its till (pos_config), product and Kenya-time order date fall inside a deal below, and it is a sale of its own
(a combo's bag lines are priced by the combo, never by a deal). A deal row is
  pos_weekly_deal_request (state 'approved') × pos_weekly_deal_bag — one request per till, dates inclusive; the
      bag (and its request line) not removed (removed_on NULL), and the deal price below the price before it
      (deal_incl < was_incl: rows where the deal changed nothing are not an offer);
  pos_monthly_offer (state 'active') — a product or a whole family, at one till or (config_id NULL) every till
      selling in that currency (e.g. the 6 Nov 2026 offer).
Odoo holds the offers from November 2026 (FROM); older months stay in data/timed_offers_config.json.
A Deals of the Week row on one Nairobi CBD till also counts at the other CBD tills (CBD_TILLS, from CBD_FROM):
the four share one deal set (user, 15 Dec 2026).
"""
import datetime as _dt
import re

from lib import db

FROM = _dt.date(2026, 11, 1)

# Kenya-time day of a till order (p = the pos_order alias). Deals are dates; date_order is UTC.
def ke_date(order="p"):
    return f"({order}.date_order AT TIME ZONE 'UTC' AT TIME ZONE 'Africa/Nairobi')::date"


_WEEKLY_SQL = """
SELECT 'W' || r.id AS src, r.config_id, b.product_id, COALESCE(l.family_id, pt.family_id) AS family_id,
       r.date_start, r.date_end, r.label, r.note, COALESCE(r.from_hub, false) AS hub,
       b.deal_incl::float AS deal_incl, b.was_incl::float AS was_incl
FROM pos_weekly_deal_request r
JOIN pos_weekly_deal_bag b ON b.request_id = r.id
LEFT JOIN pos_weekly_deal_request_line l ON l.id = b.line_id
JOIN product_product pp ON pp.id = b.product_id
JOIN product_template pt ON pt.id = pp.product_tmpl_id
WHERE r.state = 'approved' AND b.removed_on IS NULL AND l.removed_on IS NULL AND b.deal_incl < b.was_incl
"""

# Nairobi CBD shared Deals of the Week (user, 15 Dec 2026): from the regional lists on, Hilton, Starmall, KTDA
# and Hazina share ONE Deals of the Week set, entered in Odoo on one CBD till. Each such row is copied to the
# other CBD tills (same src, so it stays the same deal), so every rule below — deals_on, deal_on, campaigns,
# on_offer_sql — counts the deal at all four. A Deals of the Week row is campaigns()' rule: a 'Deals of the
# Week' label, or no label, several days, not a Bag of the Month note, and 5+ tills on the same dates.
CBD_TILLS = ("HILTON", "STARMALL", "KTDA SHOP", "HAZINA")
CBD_FROM = _dt.date(2026, 10, 25)
_CBD_IN = "(" + ", ".join(f"'{t}'" for t in CBD_TILLS) + ")"
_CBD_COPIES_SQL = f"""
SELECT w.src, cc.id AS config_id, w.product_id, w.family_id, w.date_start, w.date_end, w.label, w.note, w.hub,
       w.deal_incl, w.was_incl
FROM ({_WEEKLY_SQL}) w
JOIN pos_config wc ON wc.id = w.config_id AND UPPER(wc."name") IN {_CBD_IN}
JOIN pos_config cc ON UPPER(cc."name") IN {_CBD_IN} AND cc.id <> w.config_id
WHERE w.date_end >= DATE '{CBD_FROM}'
  AND (COALESCE(w.label, '') ~* 'deals? of the week'
       OR (COALESCE(w.label, '') = '' AND w.date_end > w.date_start
           AND COALESCE(w.note, '') !~* 'bag of the month'
           AND (SELECT COUNT(DISTINCT r2.config_id) FROM pos_weekly_deal_request r2
                WHERE r2.state = 'approved' AND r2.date_start = w.date_start AND r2.date_end = w.date_end
                  AND COALESCE(r2.label, '') = '') >= 5))
"""

DEALS_SQL = f"""
{_WEEKLY_SQL}
UNION ALL
{_CBD_COPIES_SQL}
UNION ALL
SELECT 'M' || m.id, pc.id, pp.id, pt.family_id, m.date_start, m.date_end, 'Monthly offer', m.name, false,
       m.price_incl::float, NULL
FROM pos_monthly_offer m
JOIN product_template pt ON (m.product_id IS NULL AND pt.family_id = m.family_id)
                         OR pt.id = (SELECT product_tmpl_id FROM product_product WHERE id = m.product_id)
JOIN product_product pp ON pp.product_tmpl_id = pt.id AND (m.product_id IS NULL OR pp.id = m.product_id)
JOIN pos_config pc ON pc.id = m.config_id
                   OR (m.config_id IS NULL AND pc.pricelist_id IN (SELECT id FROM product_pricelist
                                                                   WHERE currency_id = m.currency_id))
WHERE m.state = 'active'
"""

_SRC = re.compile(r"^[WM]\d+$")


def on_offer_sql(srcs=None, order="p", line="pl", config="ps.config_id"):
    """SQL condition (use it ANDed into a WHERE — Postgres makes it a hash semi-join; inside an OR or a SELECT
    list it would run per line): the till line is on a deal (one of `srcs` when given)."""
    cond = [f"dl.config_id = {config}", f"dl.product_id = {line}.product_id",
            f"{ke_date(order)} BETWEEN dl.date_start AND dl.date_end"]
    if srcs is not None:
        bad = [s for s in srcs if not _SRC.match(str(s))]
        if bad:
            raise ValueError(f"odoo_deals: bad deal ids {bad}")
        cond.append("dl.src IN (" + (", ".join(f"'{s}'" for s in srcs) or "NULL") + ")")
    return (f"NOT COALESCE({line}.sub_product_line, false) AND EXISTS (SELECT 1 FROM ({DEALS_SQL}) dl WHERE "
            + " AND ".join(cond) + ")")


def deals(start, end):
    """Every deal row overlapping [start, end] — [{src, config_id, shop, product_id, product_tmpl_id, product,
    family, date_start, date_end, label, note, hub, deal_incl, was_incl}]. Raises when Odoo can't be read."""
    df = db.run_query(f"""
        SELECT dl.*, UPPER(pc."name") AS shop, pp.product_tmpl_id, pt."name" AS product,
               COALESCE(pf."name", pt."name") AS family
        FROM ({DEALS_SQL}) dl
        JOIN pos_config pc ON pc.id = dl.config_id
        JOIN product_product pp ON pp.id = dl.product_id
        JOIN product_template pt ON pt.id = pp.product_tmpl_id
        LEFT JOIN product_family pf ON pf.id = dl.family_id
        WHERE dl.date_start <= CAST(:e AS date) AND dl.date_end >= CAST(:s AS date)""",
                      {"s": str(start), "e": str(end)})
    if df is None:
        raise RuntimeError("Odoo deals (POS Requests → Deals) could not be read")
    out = df.astype(object).where(df.notna(), None).to_dict("records")
    for r in out:
        r["date_start"], r["date_end"] = _day(r["date_start"]), _day(r["date_end"])
    return out


def _day(v):
    return v if isinstance(v, _dt.date) and not isinstance(v, _dt.datetime) else _dt.date.fromisoformat(str(v)[:10])


def index(rows):
    """{(config_id, product_id): [(date_start, date_end, src)]} — deal rows from deals(), for deals_on()."""
    out = {}
    for r in rows:
        out.setdefault((int(r["config_id"]), int(r["product_id"])), []).append((r["date_start"], r["date_end"], r["src"]))
    return out


def deals_on(idx, config_id, product_id, day):
    """The rule in Python: the ids of the deals that till had that product on that day (empty = not on offer).
    A combo's bag lines are never on a deal — callers leave them out (pos_order_line.sub_product_line)."""
    if config_id is None or product_id is None:
        return set()
    return {s for a, b, s in idx.get((int(config_id), int(product_id)), ()) if a <= day <= b}


def deal_on(idx, config_id, product_id, day):
    """The ONE deal a till line counts for, or None. Deals overlap (a Deals of the Week bag on a Final Takeover day):
    the shortest deal wins, then the latest start — as Odoo's own Deals "By label" report does (checked 11 Dec 2026:
    counting a line under every deal it was on gave Deals of the Week Rift Valley 93 vs Odoo's 59; this rule gives 59)."""
    if config_id is None or product_id is None:
        return None
    hits = [((b - a).days, -a.toordinal(), s) for a, b, s in idx.get((int(config_id), int(product_id)), ())
            if a <= day <= b]
    return min(hits)[2] if hits else None


_DOW = re.compile(r"deals? of the week", re.I)


def campaigns(rows):
    """Deal rows → the campaigns the Timed Offers page lists, in date order:
    [{name, kind ('dow' | 'mid'), start, end, srcs, shops, rows}].
      label 'Deals of the Week <region>'           → one "Deals of the Week" per start date (all regions)
      label or note 'Bag of the Month'              → "Bag of the Month"
      other label (e.g. 'Final Takeover')          → that label
      pos_monthly_offer                             → "Monthly offer"
      one day, no label                             → the request's note, else "<weekday> deals"
      several days, no label, 5+ tills on the dates → "Deals of the Week" (the regional deals before labels, Oct–Nov 2026)
      several days, no label, fewer tills           → "Shop deal <TILL>" (a shop's own request)."""
    tills = {}
    for r in rows:
        tills.setdefault((r["date_start"], r["date_end"], r["label"] or ""), set()).add(r["config_id"])
    out = {}
    for r in rows:
        label, note = (r["label"] or "").strip(), (r["note"] or "").strip()
        one_day = r["date_start"] == r["date_end"]
        if r["src"].startswith("M"):
            name = "Monthly offer"
        elif _DOW.search(label):
            name = "Deals of the Week"
        elif "bag of the month" in (label + " " + note).lower():
            name = "Bag of the Month"
        elif label:
            name = label
        elif one_day:
            name = note or f"{r['date_start']:%A} deals"
        elif len(tills[(r["date_start"], r["date_end"], "")]) >= 5:
            name = "Deals of the Week"
        else:
            name = "Shop deal " + str(r.get("shop") or r["config_id"]).title()
        c = out.setdefault((name, r["date_start"]), {"name": name, "kind": "dow" if name == "Deals of the Week" else "mid",
                                                     "start": r["date_start"], "end": r["date_end"],
                                                     "srcs": set(), "shops": set(), "rows": []})
        c["end"] = max(c["end"], r["date_end"])
        c["srcs"].add(r["src"])
        c["shops"].add(r.get("shop") or str(r["config_id"]))
        c["rows"].append(r)
    res = sorted(out.values(), key=lambda c: (c["start"], c["end"], c["name"]))
    for c in res:
        c["srcs"], c["shops"] = sorted(c["srcs"]), sorted(c["shops"])
    return res
