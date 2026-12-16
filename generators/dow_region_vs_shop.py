# -*- coding: utf-8 -*-
"""Deal of the Week: region-based vs shop-based  ->  dow_region_vs_shop_export.xlsx.

The page html/dow_region_vs_shop.html is a static one-off report (15 Dec 2026). Its data is
built by sql/dow_region_vs_shop.py in the Denri-dashboard repo and sits inside the page as
`const D = {...};`. This script makes no database call: it reads D back out of the page and
writes the Excel export the dashboard's Excel button serves (streamlit_app.py _EXPORTS).
Guide: docs/dow-region-vs-shop.html.

Sheets: Summary, Waterfall, Week pairs, Regions and shops, Weekly detail.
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

    if D.get("year"):
        rank = {w["start"]: i for i, w in enumerate(sorted(D["year"], key=lambda w: -w["unitsPerShopWeek"]), 1)}
        era = lambda w: "Region-based DoW" if w["start"] >= aft["start"] else "Shop-based DoW" if w["start"] >= D["weeks"][0]["start"] else "No DoW yet"  # noqa: E731
        out["Year (all bag sales)"] = (["Week start", "Week end", "Shops", "Bag units", "Bag KES", "Units per shop-week",
                                        "KES per shop-week", "Rank", "Period"],
                                       [[w["start"], w["end"], w["shops"], w["units"], w["kes"], w["unitsPerShopWeek"],
                                         w["kesPerShopWeek"], rank[w["start"]], era(w)] for w in D["year"]])
    return out


def write(D, path=EXPORT_XLSX):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    bold, head = Font(bold=True), PatternFill("solid", fgColor="DDE7F0")
    for name, (cols, data) in rows(D).items():
        ws = wb.create_sheet(name)
        ws.append(cols)
        for c in ws[1]:
            c.font, c.fill = bold, head
        for r in data:
            ws.append(r)
        ws.freeze_panes = "A2"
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
    ws = wb["Summary"]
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
    print("wrote", write(load()))
