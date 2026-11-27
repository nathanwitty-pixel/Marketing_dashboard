"""The one bulk rule (lib/pos_lines.is_bulk: one sales line of 10+ units) in Product Performance's shop breakdown:
refunds and combo bag lines are never bulk. Run: python -m pytest tests/test_pp_bulk.py -q
"""
import datetime
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "generators"))

import product_performance as pp   # noqa: E402
from lib.pos_lines import is_bulk  # noqa: E402

D = datetime.date(2026, 11, 20)
P = {"lastweek": (D, D, D - datetime.timedelta(days=7), D - datetime.timedelta(days=7), "Last week")}


def _line(units, sub=False):
    return {"d": D, "mkt": "KE", "bag": "JUMBO", "units": units, "rev": 100.0 * units, "sub": sub,
            "till": "eldoret", "ref": "R", "product": "Jumbo Brown"}


def test_is_bulk():
    assert is_bulk(10) and is_bulk(12)
    assert not is_bulk(9) and not is_bulk(-12) and not is_bulk(None)


def test_shop_breakdown_counts_only_sales_lines_as_bulk():
    lines = [_line(12), _line(-12), _line(15, sub=True), _line(3)]
    shop = pp.shop_breakdown(lines, P)["lastweek"]["KE"]["shops"][0]
    assert shop["units"] == 18                      # 12 − 12 + 15 + 3
    assert shop["bulkUnits"] == 12                  # only the 12-unit sales line; the refund and combo bags aren't bulk
