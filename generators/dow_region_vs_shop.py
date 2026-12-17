# -*- coding: utf-8 -*-
"""Deal of the Week: region-based vs shop-based  ->  dow_region_vs_shop_export.xlsx.

The page html/dow_region_vs_shop.html is a static one-off report (15 Dec 2026). Its data is
built by sql/dow_region_vs_shop.py in the Denri-dashboard repo and sits inside the page as
`const D = {...};`. This script makes no database call: it reads D back out of the page and
writes the Excel export the dashboard's Excel button serves (streamlit_app.py _EXPORTS).
Guide: docs/dow-region-vs-shop.html.

Sheets: Summary, Waterfall, Week pairs, Regions and shops, Weekly detail, Bags, Deal by deal (with the
best shop-based DoW deals from January), Best 2-week periods, Bag mix and lift, Year (DoW units).
The page's toggle (CODE 3, MAN BAG, ANTITHEFT left out) is the second data block `const D3 = {...}`: the
same sheets again, named "No3 ..." with amber tabs (Excel has no toggle that swaps a whole workbook).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # project root -> lib/
from lib import paths  # noqa: E402

HTML = paths.html("dow_region_vs_shop.html")
EXPORT_XLSX = paths.data("dow_region_vs_shop_export.xlsx")


def load(html_path=HTML):
    """The page's data object D."""
    with open(html_path, encoding="utf-8") as f:
        m = re.search(r"const D = (\{.*?\});\n", f.read(), re.S)
    if not m:
        raise SystemExit("dow_region_vs_shop.html has no `const D = {...};` data block")
    return json.loads(m.group(1))


def load_no3(html_path=HTML):
    """The toggle's data D3 (CODE 3, MAN BAG, ANTITHEFT left out), or None for an older page."""
    with open(html_path, encoding="utf-8") as f:
        m = re.search(r"const D3 = (\{.*?\}), NO3", f.read(), re.S)
    return json.loads(m.group(1)) if m else None


def pct(a, b):
    """Change a vs b as a fraction; None when b is 0 (a new shop)."""
    return (a / b - 1) if b else None


def in_window(w, x):
    return w["start"] >= x["start"] and w["end"] <= x["end"]


def rows(D):
    """{sheet name: (columns, rows)}."""
    W = D["windows"]
    bef, aft = W["before"], W["region"]
    out = {}

    measures = [("Units per shop per week", "unitsPerShopWeek"), ("KES per shop per week", "kesPerShopWeek"),
                ("Share of bag sales", "share"), ("DoW units", "units"), ("DoW KES", "kes"),
                ("DoW days", "days"), ("Shop-days", "shopDays"), ("All bag sales KES (DoW shops, DoW days)", "bagKes")]
    summ = [[name, bef[k], aft[k], (aft[k] - bef[k]) if k == "share" else pct(aft[k], bef[k])] for name, k in measures]
    alt = D.get("noCbdShare")
    if alt:
        summ += [[], ["Without the CBD shared deal set (each CBD till on its own Odoo deals)", "", "", ""]]
        summ += [[name, bef[k], alt[k], (alt[k] - bef[k]) if k == "share" else pct(alt[k], bef[k])]
                 for name, k in measures if k in alt]
    best = W.get("best")
    if best and best.get("weeks") != bef.get("weeks"):
        summ += [[], [f"Against the best {D['weeksN']} shop-based weeks (weeks of {', '.join(best['weeks'])})", "", "", ""]]
        summ += [[name, best[k], aft[k], (aft[k] - best[k]) if k == "share" else pct(aft[k], best[k])] for name, k in measures]
    summ += [[], ["Before", f"{bef['start']} to {bef['end']} (shop-based)", "", ""],
             ["After", f"{aft['start']} to {aft['end']} (region-based)", "", ""],
             ["Built", D["built"], "", ""],
             ["Note", "Share change is in points (after minus before); other changes are %.", "", ""]]
    out["Summary"] = (["Measure", "Before", "After", "Change"], summ)

    wu, wk = D["waterfalls"]["before_units"], D["waterfalls"]["before_kes"]
    kes_by = {r["region"]: r["delta"] for r in wk["regions"]}
    wf = [["Before: " + wu["then"]["label"], wu["then"]["total"], wk["then"]["total"]],
          [f"Selling days ({wu['now']['days']} vs {wu['then']['days']})", wu["daysEffect"], wk["daysEffect"]]]
    wf += [[r["region"], r["delta"], kes_by[r["region"]]] for r in sorted(wu["regions"], key=lambda r: -r["delta"])]
    wf += [["After: " + wu["now"]["label"], wu["now"]["total"], wk["now"]["total"]]]
    out["Waterfall"] = (["Step", "Units", "KES"], wf)

    b_wks = [w for w in D["weeks"] if in_window(w, bef)]
    a_wks = [w for w in D["weeks"] if in_window(w, aft)]
    pm = [("Units/shop-week", "unitsPerShopWeek"), ("KES/shop-week", "kesPerShopWeek"),
          ("Share", "share"), ("Units", "units"), ("KES", "kes")]
    cols = ["Pair", "Before week", "After week", "After DoW days"]
    for name, _k in pm:
        cols += [f"{name} before", f"{name} after", f"{name} change"]
    pairs = []
    for i, (b, a) in enumerate(zip(b_wks, a_wks), 1):
        r = [f"Week {i}", f"{b['start']} to {b['end']}", f"{a['start']} to {a['end']}", a["days"]]
        for _n, k in pm:
            r += [b[k], a[k], (a[k] - b[k]) if k == "share" else pct(a[k], b[k])]
        pairs.append(r)
    tot = [f"All {len(pairs)} weeks", f"{bef['start']} to {bef['end']}", f"{aft['start']} to {aft['end']}", aft["days"]]
    for _n, k in pm:
        tot += [bef[k], aft[k], (aft[k] - bef[k]) if k == "share" else pct(aft[k], bef[k])]
    out["Week pairs"] = (cols, pairs + [tot])

    def get(win, reg, shop, k):
        r = win.get("regions", {}).get(reg, {})
        return (r.get(k, 0) if shop is None else r.get("shops", {}).get(shop, {}).get(k, 0)) or 0

    regs = sorted(set(bef["regions"]) | set(aft["regions"]),
                  key=lambda r: (-get(aft, r, None, "units"), -get(bef, r, None, "units")))
    rs = []
    for reg in regs:
        shops = sorted(set(bef["regions"].get(reg, {}).get("shops", {})) | set(aft["regions"].get(reg, {}).get("shops", {})),
                       key=lambda s: (-get(aft, reg, s, "units"), -get(bef, reg, s, "units")))
        for lvl, shop in [("Region", None)] + [("Shop", s) for s in shops]:
            bu, au = get(bef, reg, shop, "units"), get(aft, reg, shop, "units")
            bk, ak = get(bef, reg, shop, "kes"), get(aft, reg, shop, "kes")
            up = sum(get(a, reg, shop, "units") > get(b, reg, shop, "units") for b, a in zip(b_wks, a_wks))
            rs.append([lvl, reg, shop or "", bu, au, pct(au, bu), bk, ak, pct(ak, bk), f"{up} of {len(pairs)}"])
    up = sum(a["units"] > b["units"] for b, a in zip(b_wks, a_wks))
    rs.append(["All shops", "", "", bef["units"], aft["units"], pct(aft["units"], bef["units"]),
               bef["kes"], aft["kes"], pct(aft["kes"], bef["kes"]), f"{up} of {len(pairs)}"])
    out["Regions and shops"] = (["Level", "Region", "Shop", "Units before", "Units after", "Units change",
                                 "KES before", "KES after", "KES change", "Weeks up (units)"], rs)

    det = []
    for w in D["weeks"]:
        for reg, r in w["regions"].items():
            for shop, v in r["shops"].items():
                det.append([w["start"], w["end"], "Shop-based" if w["era"] == "shop" else "Region-based",
                            w["days"], reg, shop, v["units"], v["kes"]])
    out["Weekly detail"] = (["Week start", "Week end", "Period", "DoW days that week", "Region", "Shop",
                             "DoW units", "DoW KES"], det)

    # Bags: all shops, then each shop; per window units, bag shop-days on DoW, units per shop-week, stock.
    if D.get("bags"):
        wins = [("Best 7", "best"), ("Before", "before"), ("After", "region")]
        rate = lambda u, sd: u / sd * 7 if sd else 0  # noqa: E731
        cols = ["Bag", "Region", "Shop"] + [f"{n} {c}" for n, _ in wins
                                           for c in ("units", "shop-days", "per shop-week", "stock at week starts")]
        cols += ["Change vs best", "Change vs before"]
        br = []
        for b in D["bags"]:
            shops = sorted({s for _, k in wins for s in b[k].get("byShop", {})})
            for shop in [None] + shops:
                r = [b["bag"], D.get("shopRegion", {}).get(shop, "") if shop else "", shop or "All shops"]
                rates = {}
                for _, k in wins:
                    x = b[k]
                    u, sd, st = ((x["units"], x["shopDays"], (x.get("stock") or [0])[0]) if shop is None else
                                 (lambda v: (v[0], v[2], v[3] if len(v) > 3 else 0))(x.get("byShop", {}).get(shop, [0, 0, 0])))
                    rates[k] = rate(u, sd)
                    r += [u, sd, rates[k], st]
                r += [pct(rates["region"], rates["best"]), pct(rates["region"], rates["before"])]
                br.append(r)
        out["Bags"] = (cols, br)

    # Deal by deal: shop deal N vs region deal N over equal weeks, then the full shop deals best first.
    if D.get("deals"):
        dm = [("Units", "units"), ("Units/shop-week", "unitsPerShopWeek"), ("Share", "share")]
        cols = ["Deal", "Shop-based", "Weeks", "Region-based", "Region weeks"]
        for name, _k in dm:
            cols += [f"{name} shop-based", f"{name} region-based", f"{name} change"]
        dd = []
        for d in D["deals"]:
            a, b = d["shop"], d["region"]
            r = [f"Deal {d['n']}", f"{a['start']} to {a['end']}", a["weeks"], f"{b['start']} to {b['end']}", b["weeks"]]
            for _n, k in dm:
                r += [a[k], b[k], (b[k] - a[k]) if k == "share" else pct(b[k], a[k])]
            dd.append(r)
        f = W["first"]
        r = [f"All {len(dd)} deals", f"{f['start']} to {f['end']}", len(f["weeks"]), f"{aft['start']} to {aft['end']}", len(aft["weeks"])]
        for _n, k in dm:
            r += [f[k], aft[k], (aft[k] - f[k]) if k == "share" else pct(aft[k], f[k])]
        dd.append(r)
        # Best shop-based DoW 1-N: every shop-based deal from January (the Hot Picks poster deals and the Sep-Oct
        # deals, whole 2 weeks each) ranked by DoW units per shop-week, vs region-based deals by rank (as the page).
        sd = sorted(D.get("shopDeals", []), key=lambda d: -d["unitsPerShopWeek"])
        rd = sorted(D["deals"], key=lambda d: -d["region"]["unitsPerShopWeek"])
        till = lambda d: ("" if d.get("till") and (d["till"]["start"], d["till"]["end"]) == (d["start"], d["end"])  # noqa: E731
                          else f" (Odoo till 'now' price {d['till']['start']} to {d['till']['end']}"
                          + (": already at the till before the deal" if d["till"]["start"] < d["start"] else "") + ")" if d.get("till")
                          else " (Odoo till: 'now' price not on most units on day 1)")
        bl = lambda b: f"before {b['before'] or 0:.1f}, during {b['during'] or 0:.1f}, after {b['after'] or 0:.1f}"  # noqa: E731
        dd += [[], ["Best shop-based DoW deals from January (Hot Picks poster deals + deals 1-4, whole 2 weeks each) vs region-based deals, best against best. "
                    "* = in the Best shop-based DoW filter. Poster bags per shop-week, week before / during / week after: "
                    + "; ".join(f"{d['name']}: {bl(d['baseline'])}{till(d)}" for d in sd if d.get("poster"))],
               ["Rank", "Shop-based deal", "Weeks", "Region-based deal (same rank)", "Region weeks"] + cols[5:]]
        for i, a in enumerate(sd):
            d = rd[i] if i < len(rd) else None
            r = [f"Rank {i + 1}{' *' if a['best'] else ''}", f"{a['name']}: {a['start']} to {a['end']}", a["weeks"],
                 f"Deal {d['n']}: {d['region']['start']} to {d['region']['end']}" if d else "", d["region"]["weeks"] if d else ""]
            for _n, k in dm:
                b = d["region"][k] if d else None
                r += [a[k], b, None if b is None else (b - a[k]) if k == "share" else pct(b, a[k])]
            dd.append(r)
        bd = W.get("bestdeal")
        if bd:
            r = [f"Best {len(D['deals'])} (*)", ", ".join(bd["weeks"]), len(bd["weeks"]), f"{aft['start']} to {aft['end']}", len(aft["weeks"])]
            for _n, k in dm:
                r += [bd[k], aft[k], (aft[k] - bd[k]) if k == "share" else pct(aft[k], bd[k])]
            dd.append(r)
        out["Deal by deal"] = (cols, dd)

    if D.get("year"):
        # Best 2-week periods (a DoW deal's length): every 2 weeks in a row, ranked; the best weeksN that
        # share no week are marked, the same rule as the page.
        Y = D["year"]
        per = []
        for a, b in ((a, b) for a, b in zip(Y, Y[1:]) if a["shopDays"] and b["shopDays"]):   # DoW in both weeks
            sd = a["shopDays"] + b["shopDays"]
            per.append({"start": a["start"], "end": b["end"], "wk": {a["start"], b["start"]},
                        "units": a["units"] + b["units"], "ups": (a["units"] + b["units"]) / sd * 7 if sd else 0,
                        "kps": (a["kes"] + b["kes"]) / sd * 7 if sd else 0})
        per.sort(key=lambda p: -p["ups"])
        used, top = set(), set()
        for p in per:
            if len(top) < D["weeksN"] and p["end"] < aft["start"] and not p["wk"] & used:   # benchmark: before the switch
                top.add(p["start"])
                used |= p["wk"]
        deal_at = {w["start"]: f"Shop-based DoW deal {i // 2 + 1}" for i, w in enumerate(w for w in D["weeks"] if w["era"] == "shop") if i % 2 == 0}
        deal_at.update({d["region"]["start"]: f"Region-based DoW deal {d['n']}" for d in D.get("deals", []) if d["region"]["weeks"] == 2})
        deal_at.update({d["start"]: d["name"] + " deal" for d in D.get("shopDeals", []) if d.get("poster")})
        jan = {w["start"] for w in D.get("posterWeeks", [])}
        era2 = lambda s: "Region-based DoW" if s >= aft["start"] else "Shop-based DoW" if s >= D["weeks"][0]["start"] or s in jan else "No DoW"  # noqa: E731
        out["Best 2-week periods"] = (["Rank", "Start", "End", "DoW units (single bags)", "Units per shop-week", "KES per shop-week",
                                       f"Best {D['weeksN']} (no shared week)", "DoW deal", "Period"],
                                      [[i, p["start"], p["end"], p["units"], p["ups"], p["kps"], "Yes" if p["start"] in top else "",
                                        deal_at.get(p["start"], ""), " → ".join(dict.fromkeys(era2(s) for s in sorted(p["wk"])))]
                                       for i, p in enumerate(per, 1)])

    # Bag mix and lift (user, 17 Dec): the page's box above the waterfall, per window and per deal.
    core = list(W["region"].get("core", {}))
    if core:
        sw = lambda x, w: x / w["shopDays"] * 7 if w["shopDays"] else 0  # noqa: E731
        mix = [[w["name"], w["start"], w["end"], w["unitsPerShopWeek"], *[w["core"][b] for b in core],
                sum(w["core"].values()) / w["units"] if w["units"] else 0, w["noCorePerShopWeek"],
                sw(w["expected"], w), w["liftPerShopWeek"], sw(sum(w["coreAll"].values()), w)]
               for k in ("first", "bestdeal", "best", "before", "region") for w in [W[k]]]
        mix += [[], ["Each deal: DoW units and lift per shop-week (lift = DoW units minus what the same bags sell anyway, season-adjusted)"]]
        mix += [[d["name"] + (" *" if d["best"] else ""), d["start"], d["end"], d["unitsPerShopWeek"], *[""] * len(core), "", "", "", d["liftPerShopWeek"]]
                for d in sorted(D.get("shopDeals", []), key=lambda d: -d["unitsPerShopWeek"])]
        mix += [[f"Region-based deal {d['n']}", d["region"]["start"], d["region"]["end"], d["region"]["unitsPerShopWeek"],
                 *[""] * len(core), "", "", "", d["region"]["liftPerShopWeek"]] for d in D["deals"]]
        out["Bag mix and lift"] = (["Window", "Start", "End", "DoW units per shop-week", *[f"{b} DoW units" for b in core],
                                    "Share of DoW units (these bags)", "Without these bags, per shop-week",
                                    "Same bags sell anyway, per shop-week", "Lift per shop-week", "These bags, all sales per shop-week"], mix)

    if D.get("year"):
        # Months and quarters (user, 17 Dec), the page's rule: a Sun-Sat week counts in its Wednesday's month.
        import datetime as _dt
        grp = {}
        for w in (w for w in D["year"] if w["shopDays"]):
            m = _dt.date.fromisoformat(w["start"]) + _dt.timedelta(days=3)
            for key in ((0, m.year, m.month, m.strftime("%B")), (1, m.year, (m.month - 1) // 3 + 1, f"Q{(m.month - 1) // 3 + 1}")):
                g = grp.setdefault(key, [0, 0.0, 0.0, 0])
                g[0] += 1; g[1] += w["units"]; g[2] += w["kes"]; g[3] += w["shopDays"]  # noqa: E702
        mq = [[k[3], n, u, u / sd * 7 if sd else 0, kes / sd * 7 if sd else 0] for k, (n, u, kes, sd) in sorted(grp.items())]
        for kind in (0, 1):
            part = [r for (k, _v), r in zip(sorted(grp.items()), mq) if k[0] == kind]
            best = max(part, key=lambda r: r[3])
            for r in part:
                r.append("Best" if r is best else "")
        out["Months and quarters"] = (["Month / quarter", "DoW weeks", "DoW units (single bags)", "Units per shop-week",
                                       "KES per shop-week", "Best"], mq)
        rank = {w["start"]: i for i, w in enumerate(sorted((w for w in D["year"] if w["shopDays"]), key=lambda w: -w["unitsPerShopWeek"]), 1)}
        jan = {w["start"] for w in D.get("posterWeeks", [])}
        era = lambda w: "Region-based DoW" if w["start"] >= aft["start"] else "Shop-based DoW" if w["start"] >= D["weeks"][0]["start"] else "Hot Picks (shop-based)" if w["start"] in jan else "No DoW"  # noqa: E731
        out["Year (DoW units)"] = (["Week start", "Week end", "Shops on DoW", "DoW units (single bags)", "DoW KES", "Units per shop-week",
                                        "KES per shop-week", "Rank", "Period"],
                                       [[w["start"], w["end"], w["shops"], w["units"], w["kes"], w["unitsPerShopWeek"],
                                         w["kesPerShopWeek"], rank.get(w["start"], ""), era(w) if w["shopDays"] else "No DoW"] for w in D["year"]])
    return out


def write(D, path=EXPORT_XLSX, D3=None):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    bold, head = Font(bold=True), PatternFill("solid", fgColor="DDE7F0")
    sets = [("", D)] + ([("No3 ", D3)] if D3 else [])
    for pre, X in sets:
        for name, (cols, data) in rows(X).items():
          ws = wb.create_sheet((pre + name)[:31])
          if pre:
              ws.sheet_properties.tabColor = "F59E0B"
          ws.append(cols)
          for c in ws[1]:
              c.font, c.fill = bold, head
          for r in data:
              ws.append(r)
          ws.freeze_panes = "A2"
          ws.auto_filter.ref = ws.dimensions   # Excel's filter arrows on the header row
          for j, col in enumerate(cols, 1):
              low = col.lower()
              fmt = ("0.0%" if "change" in low or "share" in low and "kes" not in low
                     else "#,##0.0" if "shop-week" in low or "per week" in low else "#,##0")
              for (c,) in ws.iter_rows(min_row=2, min_col=j, max_col=j):
                  if isinstance(c.value, float) or isinstance(c.value, int):
                      c.number_format = fmt
              width = max([len(str(col))] + [len(str(r[j - 1])) for r in data if len(r) >= j]) + 2
              ws.column_dimensions[get_column_letter(j)].width = min(width, 48)
          for r in ws.iter_rows(min_row=2):
              if r[0].value in ("Region", "All shops") or str(r[0].value).startswith(("All ", "Before:", "After:")):
                  for c in r:
                      c.font = bold
    # Summary: per-shop-week rows are decimals, share rows are %, the rest whole numbers.
    for pre, _X in sets:
        ws = wb[pre + "Summary"]
        for r in ws.iter_rows(min_row=2):
          label = str(r[0].value or "")
          for c in r[1:3]:
              if isinstance(c.value, (int, float)):
                  c.number_format = "0.0%" if "Share" in label else "#,##0.0" if "per week" in label else "#,##0"
          if isinstance(r[3].value, (int, float)):
              r[3].number_format = "0.0%"
    tmp = f"{path}.{os.getpid()}.tmp"
    wb.save(tmp)
    os.replace(tmp, path)
    return path


if __name__ == "__main__":
    print("wrote", write(load(), D3=load_no3()))
