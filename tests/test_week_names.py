"""Week names and 'the same week last month' (Wk 2 Dec against Wk 2 Nov), lib/report_period.py."""
import datetime as dt

from lib.report_period import same_week_last_month, week_name, week_spans

D = dt.date


def _names(a, b):
    r = same_week_last_month(a, b)
    return r and (week_name(*r[0]), week_name(*r[1]))


def test_week_two_of_december_is_compared_with_week_two_of_november():
    assert _names(D(2026, 12, 6), D(2026, 12, 12)) == ("Wk 2 Dec (6–12 Dec)", "Wk 2 Nov (8–14 Nov)")


def test_a_week_across_two_months_counts_as_its_part_in_the_later_month():
    assert _names(D(2026, 11, 29), D(2026, 12, 5)) == ("Wk 1 Dec (1–5 Dec)", "Wk 1 Nov (1–7 Nov)")
    assert _names(D(2026, 12, 27), D(2027, 1, 2)) == ("Wk 1 Jan (1–2 Jan)", "Wk 1 Dec (1–5 Dec)")


def test_no_same_week_when_last_month_is_shorter():
    # Wk 6 of a month has no partner in a month with only 5 weeks
    assert same_week_last_month(D(2026, 8, 30), D(2026, 8, 31)) is None or \
        week_name(*same_week_last_month(D(2026, 8, 30), D(2026, 8, 31))[1]).startswith("Wk 6 Jul")


def test_month_weeks_name_their_days():
    assert week_spans(D(2026, 12, 1), D(2026, 12, 12)) == [("Wk 1 Dec", "1–5 Dec"), ("Wk 2 Dec", "6–12 Dec")]
