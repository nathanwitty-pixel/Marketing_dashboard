"""Current Performance audit fixes (26 Nov 2026): month split of the Sun–Sat week, Odoo KES-only targets,
and the sales SQL rules (Nairobi days, Odoo currency rate). No Odoo needed.
    python -m pytest tests/test_perf_fixes.py -q
"""
import datetime as dt
import glob
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "generators"))

from lib import product_targets as pt  # noqa: E402
import weekly_sales  # noqa: E402

D = dt.date


def test_month_split_week_starting_on_the_1st_has_no_last_month_part():
    # Sun 1 Nov 2026 starts its own week: no October days (the old file said 31)
    assert weekly_sales.month_split(D(2026, 11, 1)) == ((D(2026, 11, 1), D(2026, 11, 1)), None)
    assert weekly_sales.month_split(D(2026, 11, 3)) == ((D(2026, 11, 1), D(2026, 11, 3)), None)


def test_month_split_straddling_week():
    # Sat 31 Oct belongs to the week of Sun 25 Oct; Tue 1 Dec to the week of Sun 29 Nov
    assert weekly_sales.month_split(D(2026, 10, 31)) == ((D(2026, 10, 25), D(2026, 10, 31)), None)
    assert weekly_sales.month_split(D(2026, 12, 1)) == ((D(2026, 12, 1), D(2026, 12, 1)),
                                                        (D(2026, 11, 29), D(2026, 11, 30)))
    assert weekly_sales.month_split(D(2026, 12, 3)) == ((D(2026, 12, 1), D(2026, 12, 3)),
                                                        (D(2026, 11, 29), D(2026, 11, 30)))


def _fake_targets(monkeypatch, rows):
    def run_query(sql, params=None):
        q, a = rows.get(params["m"], (None, None))
        return pd.DataFrame({"qty": [q], "amt": [a], "written": [None]})
    monkeypatch.setattr(pt.db, "run_query", run_query)


def test_total_for_uses_target_amount_when_qty_is_zero(monkeypatch):
    _fake_targets(monkeypatch, {"2026-10-01": (28013, 56030805), "2026-11-01": (0, 66642242)})
    units, info = pt.total_for(D(2026, 11, 1))
    assert info["source"] == "revenue" and info["from"] == "October 2026"
    assert units == round(66642242 / (56030805 / 28013))          # 33,318


def test_total_for_walks_back_past_kes_only_months(monkeypatch):
    # December entered KES-only too: November has no bag figure, so October's KES per bag is used
    _fake_targets(monkeypatch, {"2026-10-01": (28013, 56030805), "2026-11-01": (0, 66642242),
                                "2026-12-01": (0, 70000000)})
    units, info = pt.total_for(D(2026, 12, 1))
    assert info["from"] == "October 2026" and units == round(70000000 / (56030805 / 28013))


def test_total_for_qty_wins_and_no_target_is_none(monkeypatch):
    _fake_targets(monkeypatch, {"2026-10-01": (28013, 56030805)})
    assert pt.total_for(D(2026, 10, 1)) == (28013, {"source": "odoo"})
    assert pt.total_for(D(2026, 12, 1)) == (0, {"source": "none"})
    assert not hasattr(pt, "REVENUE_TARGETS")


def test_sales_sql_uses_nairobi_days_and_odoo_rate():
    bad = []
    for f in glob.glob(os.path.join(ROOT, "sql", "*.sql")):
        if f.endswith("self_made_vs_running_combos.sql"):     # another page's query, not in this fix
            continue
        body = "\n".join(l.split("--", 1)[0] for l in open(f, encoding="utf-8-sig"))   # code, not comments
        for s in ("/ 25", "/ 29", "p.date_order::date", "interval '3 hours'"):
            if s in body:
                bad.append((os.path.basename(f), s))
    assert bad == []
