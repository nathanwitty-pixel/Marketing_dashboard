"""lib/weekly_combos.py — the Weekly Report's combos and offers slides:
one per market (Kenya, Sinza, Uganda): running combos vs self-made combos vs power deals (listed singles outside
Kenya), week on week and month to date; then the whole of Denri's offer types.
Spec: docs/weekly-report.md › Combos and offers slides.

    slides(week_start, week_end) → [slide dicts] (the Weekly Report's shape)
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import re
import sys

from lib import paths

FALL = -15                                         # % week on week that counts as a fall
PROMOTE = {"KE": 5, "TZ": 3, "UG": 3}              # a self-made pairing sold this often → consider making it official
ROW_COLOUR = {"OFF": "#94a3b8", "POWER": "#7c3aed", "COMBOS": "#2563eb", "DOW": "#ea580c", "BOTM": "#ca8a04", "CORP": "#0891b2",
              "MID": "#db2777", "SAMPLE": "#64748b", "GIFT": "#059669"}


def _fmt(x):
    return "—" if x is None else f"{round(x):,}"


def _pct(a, b):
    return (a - b) / b * 100 if b else None


def _signed(p):
    return "—" if p is None else f"{'+' if p >= 0 else ''}{p:.0f}%"


def _d(d):
    return f"{d.day} {d:%b}"


def _t(s):
    return re.sub(r"\s+Combo$", "", str(s).strip(), flags=re.I).title()


def _page(html, var):
    t = open(paths.html(html), encoding="utf-8").read()
    m = re.search(r"const " + var + r"\s*=\s*(\{.*?\});\s*</script>", t, re.S)
    return json.loads(m.group(1)) if m else {}


def _gen():
    gen = paths.generator()
    if gen not in sys.path:
        sys.path.insert(0, gen)


def _weeks(m1, end):
    out, s, i = [], m1, 1
    while s <= end:
        e = min(s + dt.timedelta(days=(5 - s.weekday()) % 7), end)
        out.append((i, s, e))
        s, i = e + dt.timedelta(days=1), i + 1
    return out


def _kenya(m1, week_end, smc, boo, weeks):
    """{running, self, power: {wk: units}}, {..._kes: total}, tops — Kenya."""
    _gen()
    import product_performance as pp
    from lib import db, queries
    df = db.run_query(pp.LINES_SQL, {"s": m1.isoformat(), "e": week_end.isoformat(), "excluded": queries.excluded_products()})
    if df is None:
        raise RuntimeError("Odoo unreachable")
    from lib import runway_bags
    typ = runway_bags.type_fn()
    # Running = on THAT month's Kenya combo list (self_made_combos._matches_sheet, as the combos page does);
    # the live page's selfMade names only if the month has no list.
    import self_made_combos as smc_gen
    slots = smc_gen._month_slots(m1.strftime("%B"))
    sm_names = {str(x["name"]).strip().upper() for x in smc.get("selfMade") or []}
    import functools

    @functools.lru_cache(maxsize=None)
    def is_self(p):
        hub = smc_gen.hub_names()                  # Kenya: made in the request hub = self-made (user, 6 Dec 2026)
        if hub is not None:
            return str(p).strip().upper() in hub
        return smc_gen._matches_sheet(p, slots) is None if slots else str(p).strip().upper() in sm_names
    anchor = m1 - dt.timedelta(days=(m1.weekday() + 1) % 7)
    w = {"running": collections.Counter(), "self": collections.Counter(), "power": collections.Counter()}
    kes = collections.Counter()
    prod = {"running": collections.defaultdict(collections.Counter), "self": collections.Counter()}
    for r in df.itertuples():
        if not r.wrapper or not r.qty or pp._market(r.till) != "KE":
            continue
        wk = (r.d - anchor).days // 7 + 1
        side = "self" if is_self(r.product) else "running"
        w[side][wk] += float(r.qty)
        kes[side] += float(r.amount or 0)
        if side == "running":
            prod["running"][wk][r.product] += float(r.qty)
        else:                                          # the pairing by bag style, colours dropped (Sarai + Antitheft)
            parts = re.sub(r"\s+combo$", "", str(r.product).strip(), flags=re.I).split("+")
            prod["self"][" + ".join(sorted((typ(p) or p.strip()).upper() for p in parts))] += float(r.qty)
    for x in (boo.get("periods") or {}).get("monthly", {}).get("offerTypesByWeek") or []:
        n = int(re.sub(r"\D", "", x["label"]) or 0)
        p = (x.get("rows") or {}).get("POWER") or {}
        w["power"][n] += p.get("units", 0)
        if n <= len(weeks):
            kes["power"] += p.get("revenue", 0)
    deals = (smc.get("deals") or {}).get("powerDeals") or []
    return w, kes, prod, deals


def _receipts(key, m1, week_end):
    """Sinza / Uganda from receipts (lib/receipt_combos): {running, self, power(listed singles): {wk: n}}, KES."""
    _gen()
    import self_made_combos as smc_gen
    from lib import receipt_combos
    infer, _ = smc_gen.bag_classifier(set())
    s = receipt_combos.market_summary(key, m1, week_end, infer)
    if not s:
        raise RuntimeError("Odoo unreachable")
    w = {"running": collections.Counter(), "self": collections.Counter(), "power": collections.Counter()}
    kes = collections.Counter()
    for tab, side in (("running", "running"), ("selfMade", "self"), ("singlesOffer", "power")):
        for name, e in (s.get(tab) or {}).items():
            for wk, n in (e.get("weeks") or {}).items():
                w[side][int(wk)] += n
            kes[side] += e.get("revenue", 0)
    return w, kes, s


def _not_sold(mkt, weeks):
    """The month's listed combos with 0 sold, from the offer check (data/offer_check.json, written by
    bags_on_offer.py) when it is from today and for the slide's month (user, 6 Dec 2026: show the combos that
    didn't sell too)."""
    try:
        r = json.load(open(paths.data("offer_check.json"), encoding="utf-8"))
        as_of = dt.date.fromisoformat(r["asOf"])
        last_end = weeks[-1][2] if weeks else None
        if as_of != dt.date.today() or not last_end or (last_end.year, last_end.month) != (as_of.year, as_of.month):
            return []
    except Exception:                                        # noqa: BLE001
        return []
    market = {"KE": "Kenya", "TZ": "Sinza", "UG": "Uganda"}[mkt]
    return [x["offer"] for x in r.get("rows", []) if x.get("list") == "Combos" and x.get("market") == market
            and "sold" in x and not x["sold"]]


def _market_slide(mkt, name, kname, w, kes, weeks, rw, extra):
    from lib import fx as fx_rates
    fx = 1 if mkt == "KE" else fx_rates.rates()[mkt]    # local currency per KES, Odoo's rate (as the combos page)
    third = "Power deals" if mkt == "KE" else "Listed single offers"
    third_unit = "bags" if mkt == "KE" else "sold"
    wk_nums = [n for n, _, _ in weeks]
    prev = rw - 1 if rw - 1 in wk_nums else None
    mtd = {k: sum(w[k][n] for n in wk_nums) for k in w}
    last = {k: w[k][rw] for k in w}
    before = {k: (w[k][prev] if prev else None) for k in w}
    combos_l, combos_p = last["running"] + last["self"], (before["running"] or 0) + (before["self"] or 0)
    rows = []
    for k, label in (("running", "Running combos"), ("self", "Self-made combos"), ("power", third)):
        rows.append([label] + [_fmt(w[k][n]) for n in wk_nums] + [_fmt(mtd[k]), f"KES {_fmt(kes[k] / fx)}",
                     _signed(_pct(last[k], before[k])) if prev else "—"])
    rows.append(["All combos"] + [_fmt(w["running"][n] + w["self"][n]) for n in wk_nums]
                + [_fmt(mtd["running"] + mtd["self"]), f"KES {_fmt((kes['running'] + kes['self']) / fx)}",
                   _signed(_pct(combos_l, combos_p)) if prev else "—"])
    slide = {"id": f"combos-{mkt}", "kicker": f"Combos and offers, {kname}: running vs self-made vs {third.lower()}",
             "tone": "neutral", "insight": [], "rec": [],
             "source": ("Odoo combo lines on the Kenya tills (self-made = not on that month's Kenya combo list); power deals = "
                        "the Bags On vs Off Offer page's Power deals row." if mkt == "KE" else
                        "Odoo receipts (lib/receipt_combos, the combos page's method); listed single offers from the month's "
                        "offer list. KES = local ÷ " + f"{fx:.2f}" + " (Odoo's rate)."),
             "graph": {"ok": True, "kind": "combos", "labels": [f"Wk {n} ({s.day}–{e.day} {e:%b})" for n, s, e in weeks],
                       "running": [round(w["running"][n]) for n in wk_nums], "self": [round(w["self"][n]) for n in wk_nums],
                       "third": [round(w["power"][n]) for n in wk_nums], "thirdLabel": third,
                       "table": {"title": f"Week on week and month to date ({_d(weeks[0][1])} to {_d(weeks[-1][2])})",
                                 "cols": ["Measure"] + [f"Wk {n}" for n in wk_nums] + ["Month", "KES month", "Week on week"],
                                 "rows": rows, "trend": [1, len(wk_nums)]}}}
    ch = _signed(_pct(combos_l, combos_p)) if prev else None
    slide["headline"] = (f"{name} sold {_fmt(combos_l)} combos {LW}" + (f" ({ch} on Wk {rw - 1})" if ch else "")
                         + f": {_fmt(last['running'])} running, {_fmt(last['self'])} self-made; "
                         + f"{third.lower()} {_fmt(last['power'])} {third_unit}"
                         + (f" ({_signed(_pct(last['power'], before['power']))})." if prev and before["power"] else "."))
    tot_c = mtd["running"] + mtd["self"]
    if tot_c:
        slide["insight"].append(f"This month {_fmt(tot_c)} combos have sold, <b>{mtd['self'] / tot_c * 100:.0f}%</b> of them self-made; "
                                f"running combos brought in KES {_fmt(kes['running'] / fx)} and self-made ones KES {_fmt(kes['self'] / fx)}.")
    if extra.get("topRun"):
        slide["insight"].append(f"The best running combos {LW} were " + ", ".join(f"{_t(n)} ({_fmt(u)})" for n, u in extra["topRun"]) + ".")
    idle = _not_sold(mkt, weeks)
    if idle:
        slide["insight"].append(f"<b>Not sold yet this month</b> (on the {kname} combo list): " + ", ".join(idle) + ".")
    if extra.get("topSelf"):
        slide["insight"].append("Buyers' favourite self-made pairings this month were " + ", ".join(f"{_t(n)} ({_fmt(u)})" for n, u in extra["topSelf"]) + ".")
    if extra.get("topDeal"):
        slide["insight"].append(f"The top power deal {LW} was {extra['topDeal'][0]}, with {_fmt(extra['topDeal'][1])} bags sold.")
    # recommendations
    pr = _pct(last["running"], before["running"]) if prev else None
    if pr is not None and pr <= FALL:
        faller = extra.get("runFaller")
        slide["rec"].append(f"Push the running combos: down {abs(pr):.0f}% {LW}"
                            + (f", {_t(faller[0])} fell most ({_fmt(faller[1])} → {_fmt(faller[2])})." if faller else "."))
    promo = [(n, u) for n, u in (extra.get("topSelf") or []) if u >= PROMOTE[mkt]]
    if promo:
        slide["rec"].append(f"Consider making {_t(promo[0][0])} an official combo: sold {_fmt(promo[0][1])} times as a self-made "
                            f"pairing this month.")
    pp_ = _pct(last["power"], before["power"]) if prev and before["power"] else None
    if pp_ is not None and pp_ <= FALL:
        slide["rec"].append(f"Check {third.lower()}' stock and display: down {abs(pp_):.0f}% {LW}.")
    slide["rec"] = slide["rec"][:3] or [f"Keep the combo list as it is: running combos held up {LW}."]
    return slide


def _rank_slide(mkt, kname, smc, m1, weeks, rw):
    """Every listed combo and power deal (Sinza / Uganda: listed single offers), best to weakest, with the stock
    there now and what marketing should do (user, 7 Dec 2026: "which combo to push due to stocks being there").
    From the combos page's cards (SMC), cut to the report's weeks, so it follows the report's period filter."""
    if str(smc.get("monthStart") or "")[:7] != f"{m1:%Y-%m}":
        return None                                          # the page holds another month: no honest figures
    from lib import fx as fx_rates
    fx = 1 if mkt == "KE" else fx_rates.rates()[mkt]
    third = "Power deal" if mkt == "KE" else "Single offer"
    wsum = lambda wk, upto: sum((x or {}).get("sold", 0) for x in (wk or [])[:upto])          # noqa: E731
    wone = lambda wk, n: ((wk or [])[n - 1] or {}).get("sold", 0) if len(wk or []) >= n else 0  # noqa: E731
    items = []
    if mkt == "KE":
        for c in smc.get("runningCards") or []:
            items.append((c.get("sheetLabel") or c["name"], "Combo", c.get("weeks"), c.get("price") or 0, c.get("totalStock")))
        for d in (smc.get("deals") or {}).get("powerDeals") or []:
            items.append((d["product"], third, d.get("weeks"), d.get("now") or 0, d.get("stock")))
    else:
        reg = (smc.get("regions") or {}).get({"TZ": "sinza", "UG": "uganda"}[mkt]) or {}
        for g in reg.get("groups") or []:
            typ = "Combo" if "combo" in str(g.get("label", "")).lower() else third
            for c in g.get("cards") or []:
                items.append((c["name"], typ, c.get("weeks"), (c.get("price") or 0) / fx, c.get("stock")))
    if not items:
        return None
    rows_ = [{"name": _t(n), "type": t, "month": wsum(wk, rw), "last": wone(wk, rw), "kes": wsum(wk, rw) * p,
              "stock": s} for n, t, wk, p, s in items]
    return _rank_build(
        f"rank-{mkt}", f"Combos and {third.lower()}s, {kname}: best to weakest, with stock",
        "The Self-made vs Running Combos page: every listed running combo and " + third.lower() + " of the month, "
        "sales cut to this report's weeks; stock = bags in the shops now (a combo's stock = its bags' stock). "
        + ("" if mkt == "KE" else f"KES = local ÷ {fx:.2f} (Odoo's rate)."),
        f"Every combo, then every {third.lower()}, most sold first in each ({_d(weeks[0][1])} to {_d(weeks[-1][2])})",
        f"Wk {rw}", f"{kname}: {len(rows_)} combos and {third.lower()}s on the list", rows_)


def _rank_build(sid, kicker, source, title, last_col, head, rows_):
    """A table-only ranking slide: rows {name, type, month, last, kes, stock}, ranked within each type (in the
    order the types first appear: a combo and a single bag sell at different levels), with a marketing action."""
    order = list(dict.fromkeys(r["type"] for r in rows_))
    rows_.sort(key=lambda r: (order.index(r["type"]), -r["month"], -(r["stock"] or 0)))
    for typ in order:
        grp = [r for r in rows_ if r["type"] == typ]
        sold = sorted(r["month"] for r in grp)
        median = sold[len(sold) // 2]
        for i, r in enumerate(grp):
            st = r["stock"]
            r["rank"] = i + 1
            r["act"] = ("Restock first" if st is not None and st <= 0 else
                        "Best: keep pushing" if i < 3 and r["month"] > 0 else
                        "Not sold: push" if r["month"] == 0 else
                        "Weak: push" if r["month"] < median else "Steady")
    slide = {"id": sid, "kicker": kicker, "tone": "neutral", "insight": [], "rec": [], "source": source,
             "graph": {"ok": True, "kind": "ranklist",
                       "table": {"title": title, "only": True, "left": [1, 2, 7], "group": 2, "act": 7, "hideGroup": True,
                                 "cols": ["#", "Offer", "Type", "Month", last_col, "KES month", "Stock now", "Action"],
                                 "rows": [[str(r["rank"]), r["name"], r["type"], _fmt(r["month"]), _fmt(r["last"]),
                                           f"KES {_fmt(r['kes'])}", "—" if r["stock"] is None else _fmt(r["stock"]), r["act"]]
                                          for r in rows_]}}}
    best = sorted((r for r in rows_ if r["act"].startswith("Best")), key=lambda r: -r["month"])
    push = [r for r in rows_ if r["act"] in ("Not sold: push", "Weak: push") and (r["stock"] or 0) > 0]
    push.sort(key=lambda r: -(r["stock"] or 0))
    restock = [r for r in rows_ if r["act"] == "Restock first"]
    slide["headline"] = (f"{head}; " + (f"best {best[0]['name']} ({_fmt(best[0]['month'])} sold)" if best else "none sold yet")
                         + (f", {len(push)} have stock but sell weakly." if push else "."))
    if best:
        for typ in dict.fromkeys(r["type"] for r in best):
            slide["insight"].append(f"Best in {typ} so far this month: " + ", ".join(
                f"{r['name']} ({_fmt(r['month'])})" for r in best if r["type"] == typ) + ".")
    if push:
        slide["insight"].append("In stock but weak (most stock first): " + ", ".join(
            f"{r['name']} ({_fmt(r['month'])} sold, {_fmt(r['stock'])} in stock)" for r in push[:6]) + ".")
        slide["rec"].append(f"Marketing: push {', '.join(r['name'] for r in push[:3])}; the stock is in the shops.")
    if restock:
        slide["rec"].append("Restock before pushing: " + ", ".join(r["name"] for r in restock[:4]) + ".")
    if best:
        slide["rec"].append(f"Keep {best[0]['name']} in the posts: it leads the list.")
    slide["rec"] = slide["rec"][:3]
    return slide


def _deal_slides(smc, m1, week_end):
    """Kenya's Bag of the Month and Deals of the Week (user, 7 Dec 2026): sales ON each Odoo deal (its tills, its
    dates; lib/offer_check._deal_sales), from the 1st to the report's last day, ranked, with stock. One slide for
    Bag of the Month, one per Deals of the Week round that started by the report's last day."""
    from lib import offer_check, stock, runway_bags
    deals = [g for g in offer_check._deal_sales(m1, week_end) if g["start"] <= week_end]
    if not deals:
        return []
    ke = stock.odoo_stock_by_product("kenya") or {}
    typ = runway_bags.type_fn()
    by_type = {}
    for prod, q in ke.items():
        t = typ(prod)
        if t:
            by_type[t] = by_type.get(t, 0) + int(q or 0)
    dow_stock = {(str(d["product"]).upper(), str(d.get("start"))[:10]): d.get("stock")
                 for d in (smc.get("deals") or {}).get("dealOfWeek") or []}
    price = lambda g: g["price"] or 0                                              # noqa: E731
    span = f"{_d(m1)} to {_d(week_end)}"
    out = []
    botm = [g for g in deals if g["campaign"] == "Bag of the Month"]
    if botm:
        rows_ = [{"name": _t(g["bag"]), "type": "Bag of the Month", "month": g["sold"], "last": g["sold7"],
                  "kes": g["sold"] * price(g), "stock": ke.get(str(g["bag"]).upper(), 0)} for g in botm]
        out.append(_rank_build("rank-botm", "Bag of the Month, Kenya: every colour, best to weakest, with stock",
                               "Odoo POS Requests: the Bag of the Month deal; sales = bags sold at the deal price on its tills "
                               "(lib/offer_check). Stock = Kenya shops now.",
                               f"Every Bag of the Month colour, most sold first ({span})", "Last 7 days",
                               f"Bag of the Month: {len(rows_)} colours", rows_))
    for start in sorted({g["start"] for g in deals if g["campaign"] == "Deals of the Week"}):
        rnd = [g for g in deals if g["campaign"] == "Deals of the Week" and g["start"] == start]
        label = f"{start:%d %b} to {rnd[0]['end']:%d %b}"
        rows_ = []
        for g in rnd:
            st = dow_stock.get((str(g["bag"]).upper(), start.isoformat()))
            rows_.append({"name": _t(g["bag"]), "type": f"DoW {label}", "month": g["sold"], "last": g["sold7"],
                          "kes": g["sold"] * price(g), "stock": st if st is not None else by_type.get(str(g["bag"]).upper())})
        out.append(_rank_build(f"rank-dow-{start:%m%d}", f"Deals of the Week, Kenya ({label}): best to weakest, with stock",
                               "Odoo POS Requests > Deals: the Deals of the Week round; sales = bags sold at the deal price on "
                               "its tills and dates (lib/offer_check), from " + f"{max(start, m1):%d %b}" + ". Stock = the "
                               "deal shops now (else all Kenya shops).",
                               f"Every Deal of the Week bag in the round, most sold first ({_d(max(start, m1))} to {_d(week_end)})",
                               "Last 7 days", f"Deals of the Week {label}: {len(rows_)} bags", rows_))
    return out


def _offer_mix(boo, weeks, rw):
    pm = (boo.get("periods") or {}).get("monthly") or {}
    names = {r["key"]: r["label"] for r in (pm.get("offerTypes") or {}).get("rows") or []}
    byw = {int(re.sub(r"\D", "", x["label"]) or 0): x.get("rows") or {} for x in pm.get("offerTypesByWeek") or []}
    wk_nums = [n for n, _, _ in weeks if n in byw]
    keys = [k for k in names if any((byw[n].get(k) or {}).get("revenue") for n in wk_nums)]
    rev = lambda k, n: (byw[n].get(k) or {}).get("revenue", 0)                 # noqa: E731
    units = lambda k, n: (byw[n].get(k) or {}).get("units", 0)                 # noqa: E731
    tot = {n: sum(rev(k, n) for k in keys) for n in wk_nums}
    mtd_r = {k: sum(rev(k, n) for n in wk_nums) for k in keys}
    mtd_u = {k: sum(units(k, n) for n in wk_nums) for k in keys}
    all_r = sum(mtd_r.values()) or 1
    prev = rw - 1 if rw - 1 in wk_nums else None
    order = sorted(keys, key=lambda k: -mtd_r[k])
    rows = [[names[k], _fmt(mtd_u[k]), f"KES {_fmt(mtd_r[k])}", f"{mtd_r[k] / all_r * 100:.0f}%",
             _signed(_pct(rev(k, rw), rev(k, prev))) if prev else "—"] for k in order]
    rows.append(["Total", _fmt(sum(mtd_u.values())), f"KES {_fmt(all_r)}", "100%",
                 _signed(_pct(tot.get(rw, 0), tot.get(prev, 0))) if prev else "—"])
    slide = {"id": "offer-mix", "kicker": "Offer types, all of Denri (Kenya + Sinza + Uganda)", "tone": "neutral",
             "insight": [], "rec": [], "source": "The Bags On vs Off Offer page's offer type rows per week (all three countries, KES).",
             "graph": {"ok": bool(wk_nums), "kind": "offermix", "labels": [f"Wk {n} ({s.day}–{e.day} {e:%b})" for n, s, e in weeks if n in byw],
                       "series": [{"key": k, "label": names[k], "colour": ROW_COLOUR.get(k, "#94a3b8"),
                                   "data": [round(rev(k, n)) for n in wk_nums],
                                   "units": [round(units(k, n)) for n in wk_nums]} for k in order],
                       "weekNums": wk_nums,
                       "monthTable": {"cols": ["Offer type", "Bags month", "KES month", "Share", "Week on week"],
                                      "rows": rows}}}      # kept for reference; the charts carry the month totals
    if not wk_nums:
        slide["headline"] = "No offer-type figures for this month yet."
        return slide
    off = mtd_r.get("OFF", 0) / all_r * 100
    on_keys = [k for k in ("POWER", "COMBOS", "DOW", "BOTM", "MID") if k in keys]
    on = sum(mtd_r[k] for k in on_keys) / all_r * 100
    slide["headline"] = (f"Month to date, {on:.0f}% of Denri's revenue came on offer and {off:.0f}% not on offer "
                         f"(KES {all_r / 1e6:.1f}M in all); {LW} KES {tot.get(rw, 0) / 1e6:.1f}M"
                         + (f" ({_signed(_pct(tot.get(rw, 0), tot.get(prev, 0)))} on Wk {prev})." if prev else "."))
    if prev:
        ch = {k: rev(k, rw) - rev(k, prev) for k in keys}
        up, dn = max(ch, key=ch.get), min(ch, key=ch.get)
        slide["insight"].append(f"{LW[0].upper() + LW[1:]} {names[up]} {'rose the most' if ch[up] > 0 else 'fell the least'} ({'+' if ch[up] >= 0 else '-'}KES {_fmt(abs(ch[up]))} on Wk {prev}) and {names[dn]} "
                                f"{'fell the most' if ch[dn] < 0 else 'rose the least'} ({'-' if ch[dn] < 0 else '+'}KES {_fmt(abs(ch[dn]))}).")
        if ch[dn] < 0:
            slide["rec"].append(f"Check {names[dn].lower()}: KES {_fmt(abs(ch[dn]))} less than the week before.")
    shares = [sum(rev(k, n) for k in on_keys) / tot[n] * 100 for n in wk_nums if tot[n]]
    slide["insight"].append("The share of revenue that came from offers was " + ", ".join(
        f"{p:.0f}% in Wk {n}" for n, p in zip(wk_nums, shares)) + ".")
    top = order[0]
    slide["insight"].append(f"So far this month the biggest offer type is {names[top]}, with KES {_fmt(mtd_r[top])} "
                            f"({mtd_r[top] / all_r * 100:.0f}% of revenue) from {_fmt(mtd_u[top])} bags.")
    if off < 40:
        slide["rec"].append(f"Watch the discount cost: only {off:.0f}% of revenue came at full price (not on offer).")
    slide["rec"] = slide["rec"][:3] or [f"Keep the offer mix: no offer type fell {LW}."]
    return slide


def _add_rank(out, mkt, kname, smc, m1, weeks, rw):
    try:
        s = _rank_slide(mkt, kname, smc, m1, weeks, rw)
        if s:
            out.append(s)
    except Exception as e:                                     # noqa: BLE001
        print(f"  WARNING: {kname} combo ranking slide skipped: {e}")


LW = "last week"   # the latest week of the month in words: "last week" for Last Week, else "in Wk 4" (set by slides)


def slides(week_start: dt.date, week_end: dt.date) -> list:
    global LW
    from lib import report_period
    m1 = week_end.replace(day=1)
    weeks = _weeks(m1, week_end)
    rw = weeks[-1][0]
    LW = "last week" if report_period.active().key == "last_week" else f"in Wk {rw}"
    smc, boo = _page("self_made_combos.html", "SMC"), _page("bags_on_offer.html", "BOO")
    out = []
    try:
        w, kes, prod, deals = _kenya(m1, week_end, smc, boo, weeks)
        top_run = prod["running"][rw].most_common(3)
        faller = None
        if rw - 1 in prod["running"]:
            diffs = {p: prod["running"][rw][p] - prod["running"][rw - 1][p] for p in set(prod["running"][rw]) | set(prod["running"][rw - 1])}
            p = min(diffs, key=diffs.get) if diffs else None
            if p and diffs[p] < 0:
                faller = (p, prod["running"][rw - 1][p], prod["running"][rw][p])
        top_deal = None
        for d in deals:
            wks = d.get("weeks") or []
            if len(wks) >= rw and (top_deal is None or wks[rw - 1]["sold"] > top_deal[1]):
                top_deal = (d["product"], wks[rw - 1]["sold"])
        out.append(_market_slide("KE", "Kenya", "Kenya", w, kes, weeks, rw,
                                 {"topRun": top_run, "topSelf": prod["self"].most_common(3), "topDeal": top_deal, "runFaller": faller}))
    except Exception as e:                                     # noqa: BLE001
        print(f"  WARNING: Kenya combos slide skipped: {e}")
    _add_rank(out, "KE", "Kenya", smc, m1, weeks, rw)
    try:
        out.extend(_deal_slides(smc, m1, week_end))
    except Exception as e:                                     # noqa: BLE001
        print(f"  WARNING: Bag of the Month / Deals of the Week slides skipped: {e}")
    for key, mkt, name, kname in (("sinza", "TZ", "Sinza", "Tanzania (Sinza)"), ("uganda", "UG", "Uganda", "Uganda")):
        try:
            w, kes, s = _receipts(key, m1, week_end)
            run_last = sorted(((n, e.get("weeks", {}).get(rw, 0)) for n, e in (s.get("running") or {}).items()), key=lambda t: -t[1])
            top_self = sorted(((n, e.get("count", 0)) for n, e in (s.get("selfMade") or {}).items()), key=lambda t: -t[1])[:3]
            faller = None
            if rw > 1:
                ds = [(n, e.get("weeks", {}).get(rw - 1, 0), e.get("weeks", {}).get(rw, 0)) for n, e in (s.get("running") or {}).items()]
                ds = [t for t in ds if t[2] < t[1]]
                faller = min(ds, key=lambda t: t[2] - t[1]) if ds else None
            out.append(_market_slide(mkt, name, kname, w, kes, weeks, rw,
                                     {"topRun": [t for t in run_last if t[1]][:3], "topSelf": top_self, "runFaller": faller}))
        except Exception as e:                                 # noqa: BLE001
            print(f"  WARNING: {name} combos slide skipped: {e}")
        _add_rank(out, mkt, name, smc, m1, weeks, rw)
    try:
        out.append(_offer_mix(boo, weeks, rw))
    except Exception as e:                                     # noqa: BLE001
        print(f"  WARNING: offer types slide skipped: {e}")
    return out
