"""Product Performance: a combo's till money goes to its own bags, matched by parent product id — never lost to
line order (generators/product_performance.load_lines). Run: python -m pytest tests/test_pp_combo_money.py -q
"""
import datetime
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "generators"))

import product_performance as pp   # noqa: E402

D = datetime.date(2026, 11, 20)
COLS = ["id", "receipt", "ref", "pid", "parent", "d", "till", "product", "qty", "amount", "wrapper", "sub", "categ"]


def _lines(monkeypatch, rows):
    df = pd.DataFrame(rows, columns=COLS)
    monkeypatch.setattr(pp.db, "run_query", lambda sql, params=None: df)
    monkeypatch.setattr(pp.queries, "excluded_products", lambda: [])
    monkeypatch.setattr(pp, "_load_json", lambda path, default: {"JUMBO": 3000, "ANTITHEFT": 2000, "MINI": 1500})
    typ = lambda n: next((b for b in ("JUMBO", "ANTITHEFT", "MINI") if b in str(n).upper()), None)  # noqa: E731
    return pp.load_lines(D, D, typ)


def test_single_bag_between_combo_and_its_bags(monkeypatch):
    # ELDORET/20579: the KES 4,500 Jumbo+Antitheft combo, a single Mini rung between the combo line and its bags
    out = _lines(monkeypatch, [
        (1, 7, "ELDORET/20579", 900, None, D, "eldoret", "Jumbo + Antitheft", 1, 4500, True, False, ""),
        (2, 7, "ELDORET/20579", 11, None, D, "eldoret", "Mini Black", 1, 1500, False, False, ""),
        (3, 7, "ELDORET/20579", 12, 900, D, "eldoret", "Jumbo Brown", 1, 0, False, True, ""),
        (4, 7, "ELDORET/20579", 13, 900, D, "eldoret", "Antitheft Grey", 1, 0, False, True, ""),
    ])
    rev = {x["bag"]: x["rev"] for x in out}
    assert rev["MINI"] == 1500
    assert round(rev["JUMBO"] + rev["ANTITHEFT"]) == 4500
    assert round(rev["JUMBO"]) == 2700                       # split by full price 3000 : 2000
    assert round(sum(x["rev"] for x in out)) == 6000         # every shilling on the receipt lands on a bag


def test_refund_lists_bags_before_the_combo(monkeypatch):
    # ELDORET/20556 REFUND: the bag lines come before the combo line; the −3,799 must still come off
    out = _lines(monkeypatch, [
        (1, 8, "ELDORET/20556 REFUND", 12, 901, D, "eldoret", "Jumbo Brown", -1, 0, False, True, ""),
        (2, 8, "ELDORET/20556 REFUND", 13, 901, D, "eldoret", "Antitheft Grey", -1, 0, False, True, ""),
        (3, 8, "ELDORET/20556 REFUND", 901, None, D, "eldoret", "Jumbo + Antitheft", -1, -3799, True, False, ""),
    ])
    assert round(sum(x["rev"] for x in out)) == -3799
    assert all(x["rev"] < 0 for x in out)


def test_two_combos_on_one_receipt_keep_their_own_money():
    a, b, c = ({"rev": 0.0} for _ in range(3))
    pp.split_combo_money([(900, 4500), (901, 1000)], [(a, 900, 3000), (b, 900, 2000), (c, 901, 0)])
    assert (round(a["rev"]), round(b["rev"]), round(c["rev"])) == (2700, 1800, 1000)
