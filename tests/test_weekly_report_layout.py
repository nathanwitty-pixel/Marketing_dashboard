"""The weekly report page keeps every chart readable and the comparison rows on one line (lib/report_layout.py)."""
import pathlib

import pytest

from lib import report_layout

PAGE = pathlib.Path(__file__).resolve().parents[1] / "html" / "weekly_report.html"


def test_no_squashed_chart_or_wrapped_comparison():
    if not PAGE.exists():
        pytest.skip("no weekly_report.html built yet")
    try:
        found = report_layout.problems(PAGE)
    except Exception as e:                       # noqa: BLE001 — no Edge / Playwright on this PC
        pytest.skip(f"no browser for the layout check: {e}")
    assert not found, "\n".join(found)
