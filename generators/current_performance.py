"""
current_performance.py
─────────────────────────────────────────────────────────────────
    python current_performance.py

Target — the month's Odoo targets (every shop till + Corporate), split per bag by
lib/product_targets from the last three months' sales and the days each bag had shop
stock (docs/product-targets.md). Sales / weekly sales come from monthly_sales_db.json /
weekly_sales_db.json (Odoo), corporate from the Corporate app. Spec: docs/current-performance.md.
─────────────────────────────────────────────────────────────────
"""

import re, os, json, datetime, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # project root → lib/
from lib import paths
from lib import report_month   # which month these figures belong to

# ── SNAPSHOT: auto-load previous period values ────────────────

SNAPSHOT_FILE = paths.data("previous_snapshot.json")

def load_snapshot():
    if os.path.exists(SNAPSHOT_FILE):
        with open(SNAPSHOT_FILE, "r") as f:
            data = json.load(f)
        current_iso_week = datetime.date.today().isocalendar()[1]
        saved_week       = data.get("saved_week")
        current_bags     = data.get("current_week_bags", 0)
        previous_bags    = data.get("previous_week_bags", 0)
        # New week: roll current → previous automatically
        if saved_week is not None and saved_week != current_iso_week:
            previous_bags = current_bags
        return current_bags, previous_bags
    return 0, 0

def save_snapshot(current_bags, previous_bags):
    current_iso_week = datetime.date.today().isocalendar()[1]
    with open(SNAPSHOT_FILE, "w") as f:
        json.dump({
            "current_week_bags":  current_bags,
            "previous_week_bags": previous_bags,
            "saved_week":         current_iso_week
        }, f)

_, previous_sales_bags = load_snapshot()


def week_start_of(d):
    """Sunday that starts the Sun–Sat sales week containing d."""
    return d - datetime.timedelta(days=(d.weekday() + 1) % 7)


def weekly_from_db():
    """This Sun–Sat week's bags from weekly_sales_db.json (written by weekly_sales.py from Odoo).
    0, with a warning, when the file is missing or for another week."""
    path = paths.data("weekly_sales_db.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("weekStart", "") == week_start_of(datetime.date.today()).isoformat():
            return int(round(float(data["weeklyBags"])))
        print(f"  WARNING: weekly_sales_db.json is for the week of {data.get('weekStart')} — run weekly_sales.py; Weekly Sales = 0")
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(f"  WARNING: weekly_sales_db.json unreadable ({e}) — run weekly_sales.py; Weekly Sales = 0")
    return 0

def monthly_from_db(sheet_value):
    """Prefer the REPORTING month's real bags from Postgres (monthly_sales_db.json,
    written by monthly_sales.py) over the MONTHLY_TARGET sheet's SALES column.
    Applies only when the file is for the reporting month; otherwise (a past/frozen
    month, or the DB unreachable) falls back to the sheet value unchanged.

    The key is matched against the REPORTING month (lib/report_month.py), not
    today's — on the 1st those differ, and matching on today's is what let
    September's 8 bags land in the August report."""
    path = paths.data("monthly_sales_db.json")
    if not os.path.exists(path):
        return sheet_value
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("monthKey", "") == report_month.live_month_key():
            return int(round(float(data.get("monthlyBags", sheet_value))))
    except (ValueError, OSError, KeyError, TypeError):
        pass
    return sheet_value

def _db_count(key):
    """Reporting month's subset count (e.g. rejectBags, giftBags) from monthly_sales_db.json,
    written by monthly_sales.py. 0 if unavailable / not the reporting month."""
    path = paths.data("monthly_sales_db.json")
    if not os.path.exists(path):
        return 0
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("monthKey", "") == report_month.live_month_key():
            return int(data.get(key) or 0)
    except (ValueError, OSError, KeyError, TypeError):
        pass
    return 0

# ── TARGET (Odoo) ─────────────────────────────────────────────

def fetch_monthly_target():
    """(bag target, sheet sales, targets found). Column C = the month's bag targets from Odoo
    (lib/product_targets — docs/product-targets.md). No Odoo target for the month → target 0 and the
    page says so (targetNote) instead of using the sheet's old hand-set column C."""
    from lib import product_targets
    targets = product_targets.load_targets()
    mt_rows = product_targets.monthly_target_rows(product_targets.monthly_target_sheet_rows(), targets=targets)

    def safe_sum(col):
        total = 0
        for r in mt_rows[1:]:
            try:
                total += int(float(str(r[col] if len(r) > col else "").replace(",", "")))
            except (ValueError, TypeError):
                pass
        return total
    return (safe_sum(2) if targets else 0), safe_sum(3), bool(targets)


print("Fetching target (Odoo) and weekly rows...")
print(f"  Previous snapshot    : {previous_sales_bags:,} bags")
total_target, total_sales, _has_target = fetch_monthly_target()
weekly_sales_total = weekly_from_db()
# e.g. "No December 2026 bag target from Odoo yet" — shown on the cards instead of 0%
target_note = "" if _has_target else (f"No {report_month.live_anchor():%B %Y} bag target from Odoo yet "
                                      "(Sales targets not entered, or Odoo unreachable).")


def bags_between(start, end):
    """BAGS_SOLD_TOTAL for start..end (Nairobi days), or None when Postgres can't be read."""
    try:
        from lib import db, queries
        df = db.run_query(queries.BAGS_SOLD_TOTAL, {"start_date": start.isoformat(), "end_date": end.isoformat(),
                                                    "excluded": queries.excluded_products()})
        if df is not None and not df.empty:
            return int(round(float(df.iloc[0].get("bags") or 0)))
    except Exception as ex:                                  # noqa: BLE001
        print(f"  Bags {start}–{end} (DB): unavailable ({ex})")
    return None


def last_week_from_db(fallback):
    """Bags sold in the previous complete Sun–Sat week, straight from Postgres (same BAGS_SOLD_TOTAL as
    this week's figure). The ISO-week snapshot is only the fallback: it rolls over on Mondays, so a Sunday
    build used to save Sunday alone as "last week" (docs/current-performance.md › Data sources)."""
    start = week_start_of(datetime.date.today()) - datetime.timedelta(days=7)
    bags = bags_between(start, start + datetime.timedelta(days=6))
    return fallback if bags is None else bags


previous_sales_bags = last_week_from_db(previous_sales_bags)
print(f"  Last week (Sun–Sat)  : {previous_sales_bags:,} bags")

# Real current-MONTH bags from Postgres when available (see monthly_sales.py);
# this is the total sales we've done in the month. Falls back to the sheet's
# SALES column for past months or when the DB/file isn't there.
total_sales = monthly_from_db(total_sales)

corporate_error = False   # a corporate read failed → PERF.corporateError, the Sales card says "corporate unavailable"


def _corporate_failed(what, e):
    global corporate_error
    corporate_error = True
    print(f"  WARNING: corporate {what} unavailable ({type(e).__name__}: {e}) — Sales card shows tills only")


# Corporate bags (dynamic, from Odoo customer invoices — NOT the POS tills, so
# they're absent from Weekly Sales, which stays POS-only).
# Added on top of POS in the Sales card only.
def corporate_from_db():
    """Current month's corporate bags, live from Odoo invoices. 0 when the DB
    isn't reachable so the Sales card gracefully shows POS-only."""
    try:
        from lib import db, queries
        ok, _ = db.check_connection()
        if not ok:
            return 0
        m_start, m_end = report_month.live_month_window()   # honours a DENRI_REPORT_MONTH pin
        df = db.run_query(queries.CORPORATE_BAGS,
                          {"start_date": m_start.isoformat(),
                           "end_date":   m_end.isoformat()})
        if df is not None and not df.empty:
            return int(df.iloc[0]["bags"] or 0)
    except Exception as e:                                   # noqa: BLE001
        _corporate_failed("bags", e)
    return 0

def _txt(v):
    """A text cell from a query row: '' for NULL / NaN."""
    return "" if v is None or v != v else str(v)

def _months(v):
    """'2026-09,2026-10' → [{"m": "Sep", "cur": False}, {"m": "Oct", "cur": True}], oldest first."""
    this = report_month.live_month_key()
    return [{"m": datetime.date(int(k[:4]), int(k[5:7]), 1).strftime("%b"), "cur": k == this}
            for k in sorted(set(_txt(v).split(","))) if k]

def corporate_clients_from_db():
    """Current month's corporate activity per client (quoted · invoiced · paid · sold) for
    the Sales card's "Corporate by client" list. [] when the DB isn't reachable."""
    try:
        from lib import db, queries
        m_start, m_end = report_month.live_month_window()   # honours a DENRI_REPORT_MONTH pin
        df = db.run_query(queries.CORPORATE_CLIENTS,
                          {"start_date": m_start.isoformat(),
                           "end_date":   m_end.isoformat()})
        if df is not None and not df.empty:
            return [{"client": str(r["client"]), "quoted": int(r["quoted"] or 0),
                     "invoiced": int(r["invoiced"] or 0), "agreedKes": int(r["agreed_kes"] or 0),
                     "paidKes": int(r["paid_kes"] or 0), "receivedKes": int(r["received_kes"] or 0), "sold": round(float(r["sold"] or 0)),
                     # NULL comes back as NaN (truthy, and NaN != NaN), so `or ""` alone printed "nan"
                     "earlier": _txt(r["earlier"]), "earlierPaidOn": _txt(r["earlier_paid_on"]),
                     # the quotes behind "quoted": [{no, status, on, until, bags, kes, invoice}, …]
                     "quotes": [dict(zip(("no", "status", "on", "until", "bags", "kes", "invoice"), q.split("~")))
                                for q in _txt(r["quotes"]).split("|") if q.count("~") == 6],
                     "invMonths": _months(r["inv_months"])}
                    for _, r in df.iterrows()]
    except Exception as e:                                   # noqa: BLE001
        _corporate_failed("clients", e)
    return []

corporate_bags    = corporate_from_db()
corporate_clients = corporate_clients_from_db()


def corporate_target_from_db():
    """This month's Odoo corporate target {bags, kes} (sales_pos_target, scope 'corporate', period 'month'),
    or None when there is no row / no DB — the "Corporate by client" target strip then stays hidden."""
    try:
        from lib import db
        today = report_month.live_anchor()   # last day of a pinned month, else today
        df = db.run_query("""
            SELECT target_qty::float AS bags, target_amount::float AS kes FROM sales_pos_target
            WHERE target_scope = 'corporate' AND period = 'month'
              AND start_date <= :d AND end_date >= :d
            ORDER BY write_date DESC LIMIT 1""", {"d": today.isoformat()})
        if df is not None and not df.empty:
            return {"bags": int(df.iloc[0]["bags"] or 0), "kes": int(df.iloc[0]["kes"] or 0)}
    except Exception as e:                                   # noqa: BLE001
        _corporate_failed("target", e)
    return None


corporate_target = corporate_target_from_db()


def shop_corporate_from_db():
    """Corporate orders the shops handle (Odoo Sales quotes paid at the tills) for the Sales
    popover's "Shop corporate" tab — see lib/shop_corporate.py. None when the DB isn't reachable."""
    try:
        from lib import shop_corporate
        return shop_corporate.build()
    except Exception as e:                                   # noqa: BLE001
        print(f"  Shop corporate: skipped ({e})")
    return None


shop_corporate = shop_corporate_from_db()


# Corporate-team till orders (lib/shop_corporate) stay in POS — a shop till rang them up; corporate is the
# Corporate-app figures only (user, 16 Oct 2026).
sales_pos   = total_sales                    # POS-only (Weekly basis)
total_sales = sales_pos + corporate_bags     # Sales card = POS + corporate

# Subsets of the POS bags for the Sales-card breakdown — reject-clearance bags ([REJECT] tag)
# and gift bags: "of N sold, R were rejects, G were gift bags". % is of the POS total.
reject_bags = _db_count("rejectBags")
reject_pct  = (reject_bags / sales_pos * 100) if sales_pos else 0
gift_bags   = _db_count("giftBags")
gift_pct    = (gift_bags / sales_pos * 100) if sales_pos else 0
# Samples and customisation sold, shown alongside (samples are in Sales since 26 Oct 2026; customisation charges aren't).
samples     = _db_count("samples")
custom_bags = _db_count("customBags")
custom_fees = _db_count("customFees")

# The Sun–Sat week cut at the month change (docs/current-performance.md › Weekly Sales across a month change):
# this month's part = max(week start, 1st)→today, last month's part = week start→last day of last month,
# both straight from Odoo. Live month = today's month, so on Sun 1 Nov the week is 1 Nov alone.
from weekly_sales import month_split
_today = datetime.date.today()
(_tm_start, _tm_end), _carry_win = month_split(_today)
_prev_name = (_today.replace(day=1) - datetime.timedelta(days=1)).strftime("%B")
this_month_days = (_tm_end - _tm_start).days + 1      # days of THIS month inside the current week (1 Nov → 1)
prev_month_days = 0                                    # days last month contributed to this week
carryover_bags  = None                                 # last month's part of this week, when it straddles
weekly_this_month = weekly_sales_total
if _carry_win:
    _tm, _cb = bags_between(_tm_start, _tm_end), bags_between(*_carry_win)
    if _tm is not None and _cb is not None:
        weekly_this_month, carryover_bags = _tm, _cb
        prev_month_days = (_carry_win[1] - _carry_win[0]).days + 1


# ── CALCULATIONS ──────────────────────────────────────────────

# 1. Remaining Target
#    The number of bags still needed to reach the full target.
#    Target is the month's Odoo target split per bag (lib/product_targets — past
#    sales + stock days); sales is the Odoo month total, so
#    remaining = target − Odoo sales (floored at 0). This replaces the
#    sheet's col-E deficit, which was computed off the sheet's own sales and
#    would ignore the Postgres figure.
remaining_target = max(total_target - total_sales, 0)

# 2. Sales % Achieved
#    How much of the target has been sold so far, as a percentage.
#    Formula: total_sales ÷ total_target × 100
sales_pct_achieved = (total_sales / total_target) * 100 if total_target else 0

# 3. Sales
#    The raw count of bags sold — straight from column D sum.
sales = total_sales

# 4. Previous Sales % Achieved
#    (Sales - Weekly Sales) / (Remaining Target + Sales) × 100
#    Weekly Sales here = THIS month's part of the week only (weekly_this_month): in a
#    Sun–Sat week spanning two months, last month's days are not in total_sales.
previous_sales_pct = ((total_sales - weekly_this_month) / (remaining_target + total_sales)) * 100 if (remaining_target + total_sales) else 0
previous_achieved_bags = total_sales - weekly_this_month      # the bags behind Previous Sales % (sold before this week)

# 6. Growth % Towards Achieved Monthly Sales
#    How much Sales % Achieved grew this week: Sales % Achieved - Previous Sales % Achieved
weekly_sales_pct = sales_pct_achieved - previous_sales_pct

# ── FORMAT HELPERS ────────────────────────────────────────────

def fmt_int(n):
    return f"{n:,}"

def fmt_pct(p):
    return f"{p:.2f}%"


# ── Previous month's weekly climb (for the Sept-vs-Aug comparison line) ──
# Same per-week "% of target" series the monthly report overlays: this month
# solid, last month dashed. Read from monthly_report_history.json.
_cp_prev_weekly, _cp_prev_label, _cp_cur_label = [], "", "This month"
try:
    _lk = report_month.live_month_key()          # e.g. "2026-09"
    _ly, _lm = int(_lk[:4]), int(_lk[5:7])
    _pm_num  = _lm - 1 if _lm > 1 else 12
    _pm_year = _ly if _lm > 1 else _ly - 1
    _pm_key  = f"{_pm_year}-{_pm_num:02d}"
    _hist_p  = paths.data("monthly_report_history.json")
    import calendar as _cpcal
    _cp_cur_label = f"{_cpcal.month_name[_lm]} {_ly}"
    with open(_hist_p, encoding="utf-8") as _pf:
        _pm_snap = json.load(_pf).get(_pm_key)
    if _pm_snap:
        _cp_prev_weekly = [{"label": w.get("label", ""),
                            "pct": round(float(w.get("pct") or 0), 2)}
                           for w in _pm_snap.get("currentPerformance", {}).get("weekly", [])]
        _cp_prev_label = f"{_pm_snap.get('month', '')} {_pm_snap.get('year', '')}".strip()
except (ValueError, OSError, KeyError, TypeError):
    pass


# ── INJECT INTO HTML ──────────────────────────────────────────

# Corporate by Client's headline + recommendation (docs/current-performance.md › Three beats)
try:
    import calendar as _bcal
    from lib import beats as _beats
    _anchor = report_month.live_anchor()
    _gone = (_anchor.day - 1) / _bcal.monthrange(_anchor.year, _anchor.month)[1] * 100
    corporate_beat = _beats.corporate(corporate_bags, corporate_target, corporate_clients, _gone)
except Exception as _e:                          # noqa: BLE001
    print(f"  WARNING: corporate beat skipped: {_e}")
    corporate_beat = None
_corp_beat_js = json.dumps(corporate_beat).replace("</", "<\\/")

_corp_clients_js = json.dumps(corporate_clients).replace("</", "<\\/")   # client names can't close the <script>
_shop_corp_js    = json.dumps(shop_corporate, default=str).replace("</", "<\\/")

inline_script = (
    "<!-- PERF_DATA_START -->\n"
    "<script>\n"
    "const PERF = {\n"
    f'  cpPrevWeekly:       {json.dumps(_cp_prev_weekly)},\n'
    f'  cpPrevLabel:        "{_cp_prev_label}",\n'
    f'  cpCurLabel:         "{_cp_cur_label}",\n'
    f'  remainingTarget:    "{fmt_int(remaining_target) if total_target else "No target yet"}",\n'
    f'  salesPctAchieved:   "{fmt_pct(sales_pct_achieved) if total_target else "No target"}",\n'
    f'  targetNote:         {json.dumps(target_note)},\n'
    f'  corporateError:     {json.dumps(corporate_error)},\n'
    f'  sales:              "{fmt_int(sales)}",\n'
    f'  salesPos:           "{fmt_int(sales_pos)}",\n'
    f'  corporateBags:      "{fmt_int(corporate_bags)}",\n'
    f'  corporateClients:   {_corp_clients_js},\n'
    f'  corporateTarget:    {json.dumps(corporate_target)},\n'
    f'  corporateBeat:      {_corp_beat_js},\n'
    f'  shopCorporate:      {_shop_corp_js},\n'
    f'  rejectBags:        "{fmt_int(reject_bags)}",\n'
    f'  rejectPct:          "{fmt_pct(reject_pct)}",\n'
    f'  giftBags:           "{fmt_int(gift_bags)}",\n'
    f'  giftPct:            "{fmt_pct(gift_pct)}",\n'
    f'  samples:            "{fmt_int(samples)}",\n'
    f'  customBags:         "{fmt_int(custom_bags)}",\n'
    f'  customFees:         "{fmt_int(custom_fees)}",\n'
    f'  previousSalesPct:   "{fmt_pct(previous_sales_pct)}",\n'
    f'  previousSalesBags:  "{fmt_int(previous_sales_bags)}",\n'
    f'  previousAchievedBags: "{fmt_int(previous_achieved_bags)}",\n'
    f'  weeklySalesTotal:   "{fmt_int(weekly_sales_total)}",\n'
    f'  weeklySalesPct:     "{fmt_pct(weekly_sales_pct)}",\n'
    f'  weeklyThisMonth:    "{fmt_int(weekly_this_month)}",\n'
    f'  weeklyThisMonthDays: {this_month_days},\n'
    f'  prevMonthDays:      {prev_month_days},\n'
    f'  weeklyCarryover:    "{fmt_int(carryover_bags) if carryover_bags is not None else ""}",\n'
    f'  carryoverMonth:     "{_prev_name if carryover_bags is not None else ""}",\n'
    f'  prevMonthWeekly:    "{fmt_int(carryover_bags) if carryover_bags is not None else ""}",\n'
    f'  prevMonthLabel:     "{_prev_name}"\n'
    "};\n"
    "</script>\n"
    "<!-- PERF_DATA_END -->"
)

html_path = paths.html("current_performance.html")

with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

html = re.sub(
    r"<!-- PERF_DATA_START -->.*?<!-- PERF_DATA_END -->",
    lambda _m: inline_script,      # literal: the JSON's \uXXXX escapes aren't regex templates
    html,
    flags=re.DOTALL
)

paths.write_atomic(html_path, html)

save_snapshot(weekly_sales_total, previous_sales_bags)
print("current_performance.html updated.")
print(f"  Total Target (bags)  : {fmt_int(total_target)}")
print(f"  POS Sales    (Odoo)  : {fmt_int(sales_pos)}")
print(f"  Corporate    (invoices): {fmt_int(corporate_bags)}")
if shop_corporate:
    print(f"  Shop corporate         : {len(shop_corporate['rows'])} clients · "
          f"KES {sum(r['paidKes'] for r in shop_corporate['rows']):,} paid · "
          f"KES {sum(r['balance'] for r in shop_corporate['rows']):,} owed")
print(f"  Sales (POS+corp)     : {fmt_int(total_sales)}")
print(f"  Remaining (tgt-sales): {fmt_int(remaining_target)}")
print(f"  Sales % Achieved     : {fmt_pct(sales_pct_achieved)}")
print(f"  Sales                : {fmt_int(sales)}")
print(f"  Previous Sales %     : {fmt_pct(previous_sales_pct)}")
print(f"  Previous Sales bags  : {fmt_int(previous_sales_bags)}")
print(f"  Weekly Sales Total   : {fmt_int(weekly_sales_total)}")
print(f"  Weekly Sales %       : {fmt_pct(weekly_sales_pct)}")
if target_note:
    print(f"  {target_note}")
if carryover_bags is not None:
    print(f"  Week across the month: {fmt_int(weekly_this_month)} in {_tm_start:%b} ({this_month_days} days), "
          f"{fmt_int(carryover_bags)} in {_prev_name} ({prev_month_days} days)")
