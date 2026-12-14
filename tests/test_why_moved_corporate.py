"""'Why did sales move' must build when Corporate (a region with no shop) moves the most."""
import datetime as dt
import types

from lib import report_period, weekly_sales


class _Pg:
    def __init__(self, wm):
        self.wm = wm

    def get(self, key, *_a):
        return self.wm if key == "whyMoved" else None


def test_corporate_rising_most_does_not_skip_the_slide(monkeypatch):
    weeks = [
        {"label": "Wk 1 Dec", "start": "2026-11-29", "days": 7,
         "rows": [["Corporate", None, 28, 0], ["CBD", "Hilton", 300, 0], ["CBD", "Moi Avenue", 200, 0]]},
        {"label": "Wk 2 Dec", "start": "2026-12-06", "days": 7,
         "rows": [["Corporate", None, 288, 0], ["CBD", "Hilton", 250, 0], ["CBD", "Moi Avenue", 210, 0]]},
    ]
    monkeypatch.setattr(report_period, "active",
                        lambda: types.SimpleNamespace(cs=dt.date(2026, 11, 29), ce=dt.date(2026, 12, 5)))
    monkeypatch.setattr(weekly_sales, "_W", None)
    s = weekly_sales._why_moved(_Pg({"weeks": weeks}), dt.date(2026, 12, 6), dt.date(2026, 12, 12))
    recs = " ".join(s["rec"])
    assert "Copy what Corporate did: Corporate rose most." in recs
    assert "None" not in recs + " ".join(s["insight"])
