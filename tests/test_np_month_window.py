"""New Products uses ONE month for every monthly figure — today's (report_month.live_month_window), the month
the targets are for — so on the 1st Sold isn't last month against this month's targets.
Run: python -m pytest tests/test_np_month_window.py -q
"""
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lib import new_products_list, report_month   # noqa: E402
from lib.weekly_products import _page_month_why  # noqa: E402

DEC1 = datetime.date(2026, 12, 1)


def test_live_window_on_the_first_is_the_new_month(monkeypatch):
    monkeypatch.delenv("DENRI_REPORT_MONTH", raising=False)
    assert report_month.live_month_window(DEC1) == (DEC1, datetime.date(2026, 12, 31))
    assert report_month.month_window(DEC1)[0] == datetime.date(2026, 11, 1)   # the archive's month — not for the page


def test_new_products_never_uses_the_report_month_window():
    src = open(os.path.join(ROOT, "generators", "new_products.py"), encoding="utf-8").read()
    assert "live_month_window()" in src
    assert not re.search(r"\bmonth_window\(\)", src.replace("live_month_window()", ""))
    assert "load_targets(M_START)" in src and "date_order::date" not in src


def test_perfect_weeks():
    assert new_products_list.complete_weeks(datetime.date(2026, 11, 15)) == 4   # Sun 1 Nov … Sat 28 Nov
    assert new_products_list.complete_weeks(DEC1) == 5   # Sun 29 Nov–Sat 5 Dec has 5 December days


def test_weekly_slides_take_why_from_the_slide_month():
    page = {"periods": {"monthly": {"cur": ["2026-12-01", "2026-12-01"]}, "lastmonth": {"cur": ["2026-11-01", "2026-11-30"]}},
            "why": {"monthly": {"KE": {"A": 1}}, "lastmonth": {"KE": {"B": 2}}}}
    assert _page_month_why(page, datetime.date(2026, 11, 1)) == {"KE": {"B": 2}}
    assert _page_month_why(page, datetime.date(2026, 12, 1)) == {"KE": {"A": 1}}
    assert _page_month_why(page, datetime.date(2026, 10, 1)) == {}
