"""foot_traffic.summary runs its queries once per period (the weekly report asks for the same week several times)."""
import datetime as dt

from lib import db, foot_traffic


def test_summary_queries_once_per_period(monkeypatch):
    calls = []

    def fake(sql, params=None):
        calls.append(sql)
        return None                                   # = DB unreachable, the path summary() already handles

    monkeypatch.setattr(db, "run_query", fake)
    foot_traffic.summary.cache_clear()
    a, b = dt.date(2026, 12, 13), dt.date(2026, 12, 19)
    first = foot_traffic.summary(a, b)
    n = len(calls)
    assert n > 0 and foot_traffic.summary(a, b) is first and len(calls) == n      # same week: no new query
    foot_traffic.summary(a - dt.timedelta(days=7), b - dt.timedelta(days=7))
    assert len(calls) == 2 * n                                                      # another week: queried
    foot_traffic.summary.cache_clear()
