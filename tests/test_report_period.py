"""Tests for lib/report_period.py: the Weekly Report's Period picker. Every slide takes its days and the days it is
compared with from here, so a slip of one day moves the whole report. Run:
    python -m pytest tests/test_report_period.py -q
"""
import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import report_period as rp   # noqa: E402

D = datetime.date
ONE = datetime.timedelta(days=1)
WEEK = [D(2026, 12, 6) + ONE * i for i in range(7)]   # Sun 6 Dec .. Sat 12 Dec 2026


@pytest.mark.parametrize("today", WEEK)
def test_last_week_is_the_last_full_sun_to_sat_before_today(today):
    p = rp.make("last_week", today)
    assert p.start.weekday() == 6 and p.end.weekday() == 5          # Sunday .. Saturday
    assert p.days == 7 and p.end < today <= p.end + 7 * ONE        # the latest one that is over
    assert (p.cs, p.ce) == (p.start - 7 * ONE, p.end - 7 * ONE)    # compared with the week before
    assert p.is_week


def test_last_week_on_a_saturday_is_not_today():
    p = rp.make("last_week", D(2026, 12, 12))                       # Saturday: this week isn't over yet
    assert (p.start, p.end) == (D(2026, 11, 29), D(2026, 12, 5))


@pytest.mark.parametrize("key", ["yesterday", "last_7", "last_30", "this_week", "today"])
def test_compare_period_is_as_long_as_the_period(key):
    p = rp.make(key, D(2026, 12, 9))
    assert (p.ce - p.cs) == (p.end - p.start)
    assert p.ce < p.start


def test_month_to_date_on_the_first_and_later():
    p = rp.make("mtd", D(2026, 12, 9))
    assert (p.start, p.end) == (D(2026, 12, 1), D(2026, 12, 8))     # to yesterday
    assert (p.cs, p.ce) == (D(2026, 11, 1), D(2026, 11, 8))         # same days of the month before
    p1 = rp.make("mtd", D(2026, 12, 1))
    assert (p1.start, p1.end) == (D(2026, 12, 1), D(2026, 12, 1))   # the 1st: today, never last month


def test_mtd_compare_is_clipped_to_a_short_month():
    p = rp.make("mtd", D(2027, 3, 31))                              # 1-30 Mar vs February
    assert (p.cs, p.ce) == (D(2027, 2, 1), D(2027, 2, 28))


def test_custom_is_sorted_capped_at_today_and_92_days():
    t = D(2026, 12, 9)
    p = rp.make("custom", t, D(2026, 12, 20), D(2026, 12, 1))       # reversed, and past today
    assert (p.start, p.end) == (D(2026, 12, 1), t)
    long = rp.make("custom", t, D(2026, 1, 1), D(2026, 12, 1))
    assert long.days == rp.MAX_DAYS and long.end == D(2026, 12, 1)
    seven = rp.make("custom", t, D(2026, 11, 22), D(2026, 11, 28))
    assert seven.prev == "the week before" and (seven.cs, seven.ce) == (D(2026, 11, 15), D(2026, 11, 21))


def test_unknown_or_missing_choice_falls_back_to_last_week(tmp_path, monkeypatch):
    monkeypatch.setattr(rp.paths, "data", lambda name: str(tmp_path / name))
    assert rp.load(D(2026, 12, 9)).key == "last_week"               # no file
    (tmp_path / rp.FILE).write_text("{not json", encoding="utf-8")
    assert rp.load(D(2026, 12, 9)).key == "last_week"               # broken file
    rp.save("yesterday")
    assert rp.load(D(2026, 12, 9)).start == D(2026, 12, 8)
    rp.save(None)                                                   # back to the default: the file is removed
    assert not (tmp_path / rp.FILE).exists()


def test_full_week_is_the_last_whole_week_inside_the_period():
    t = D(2026, 12, 9)
    assert rp.full_week(rp.make("last_week", t), t).key == "last_week"
    fw = rp.full_week(rp.make("custom", t, D(2026, 11, 1), D(2026, 11, 18)), t)   # ends on a Wednesday
    assert (fw.start, fw.end) == (D(2026, 11, 8), D(2026, 11, 14))
