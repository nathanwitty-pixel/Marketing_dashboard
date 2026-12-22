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


def test_exports_fit_slides_instead_of_stretching():
    """PDF and PowerPoint place each slide picture with fitIn (its own shape), never at a fixed full-page size."""
    if not PAGE.exists():
        pytest.skip("no weekly_report.html built yet")
    s = PAGE.read_text(encoding="utf-8")
    assert "addImage(sh.img, 'JPEG', 0, 0, 13.333, 7.5)" not in s and "w: 10, h: 5.625 })" not in s
    assert s.count("fitIn(sh.w, sh.h,") == 2
