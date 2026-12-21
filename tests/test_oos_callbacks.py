"""Tests for lib/oos_callbacks.py (WhatsApp "Out of stock — call back" demand). Run:
    python -m pytest tests/test_oos_callbacks.py -q
The reconciliation tests (WhatsApp channel vs sql/oos_callbacks.sql) read live Odoo and are skipped when it is unreachable.
"""
import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import db, oos_callbacks as oc   # noqa: E402

TOP_BAG = "Mini Maya Wooven Black"


def _base_sql():
    with open(oc._SQL_PATH, encoding="utf-8") as f:
        return f.read().strip().rstrip(";")


@pytest.fixture(scope="module")
def live():
    if not db.check_connection()[0]:
        pytest.skip("Odoo unreachable")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DENRI_FORCE_FRESH", "1")   # live vs live: a 20-min cached copy misses the newest leads
        return oc.oos_by_bag_shop()


@pytest.fixture(scope="module")
def online(live):
    """Lifetime {product: {shop: people}} from the WhatsApp channel only — oos_callbacks.sql's rows
    (live also holds walk-in leads, which that SQL doesn't see)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DENRI_FORCE_FRESH", "1")
        rows = oc._online_rows()
    return {k: {s: len(v) for s, v in shops.items()} for k, shops in oc.collect(rows)["lifetime"].items()}


# ── reconciliation against raw SQL ───────────────────────────
def test_lifetime_total_matches_raw_sql(online):
    got = sum(n for shops in online.values() for n in shops.values())
    raw = db.run_query(f"SELECT COUNT(*) AS n FROM (SELECT DISTINCT person, product, shop FROM ({_base_sql()}) q) x")
    assert got == int(raw.n[0])


def test_top_bag_per_shop_matches_raw_sql(online):
    raw = db.run_query(f"SELECT shop, COUNT(DISTINCT person) AS n FROM ({_base_sql()}) q "
                       "WHERE product = :p GROUP BY shop", {"p": TOP_BAG})
    assert online[TOP_BAG] == {r.shop: int(r.n) for r in raw.itertuples()}


def test_current_and_periods_never_exceed_lifetime(live):
    for p in ("current", "monthly", "weekly", "lastweek"):
        for bag, shops in live[p].items():
            for shop, n in shops.items():
                assert n <= live["lifetime"][bag][shop], (p, bag, shop)


# ── pure logic ───────────────────────────────────────────────
D = datetime.date(2026, 9, 15)
ROWS = [
    {"date": D, "shop": "Hilton", "kind": "shop", "person": "a", "purchased": False, "product": "Kai Black"},
    {"date": D, "shop": "Hilton", "kind": "shop", "person": "a", "purchased": False, "product": "Kai Brown"},
    {"date": D, "shop": "Thika",  "kind": "shop", "person": "a", "purchased": True,  "product": "Kai Black"},
    {"date": D, "shop": "Thika",  "kind": "shop", "person": "b", "purchased": False, "product": "Kai Black"},
    {"date": D, "shop": "Uganda", "kind": "region", "person": "c", "purchased": False, "product": "Kai Black"},
    {"date": D, "shop": "Thika",  "kind": "shop", "person": "d", "purchased": False, "product": "DRAWER REPAIR"},
]


def _kai(name):
    return "KAI" if name.upper().startswith("KAI ") else None


def test_rekey_unions_people_not_counts():
    b = oc.aggregate(ROWS, key_fn=_kai, today=datetime.date(2026, 9, 20))["lifetime"]
    assert set(b) == {"KAI"}                                  # DRAWER REPAIR dropped
    # NET: a bought at Thika, so only b is still waiting there
    assert dict(map(tuple, b["KAI"]["shops"])) == {"Hilton": 1, "Thika": 1, "Uganda": 1}
    assert b["KAI"]["total"] == 3                             # a counted once across shades + shops


def test_totals_never_exceed_sum_of_shops():
    blk = oc.aggregate(ROWS, key_fn=_kai, today=datetime.date(2026, 9, 20))
    for p, bags in blk.items():
        for k, v in bags.items():
            assert v["total"] <= sum(n for _, n in v["shops"])


def test_current_skips_purchased_and_shop_filter_scopes():
    b = oc.aggregate(ROWS, key_fn=_kai, shop_filter=lambda r: r["kind"] == "shop",
                     today=datetime.date(2026, 9, 20))["current"]
    assert dict(map(tuple, b["KAI"]["shops"])) == {"Hilton": 1, "Thika": 1}


def test_shops_sorted_high_to_low():
    shops = oc.aggregate(ROWS, key_fn=_kai, today=datetime.date(2026, 9, 20))["lifetime"]["KAI"]["shops"]
    assert [n for _, n in shops] == sorted((n for _, n in shops), reverse=True)


def test_colours_break_down_each_bag():
    col = lambda n: n.split()[-1]
    b = oc.aggregate(ROWS, key_fn=_kai, colour_fn=col, today=datetime.date(2026, 9, 20))["lifetime"]["KAI"]
    cols = {c: (n, dict(map(tuple, shops))) for c, n, shops, *_ in b["colours"]}   # 4th item = channel split
    assert cols == {"Black": (3, {"Hilton": 1, "Thika": 1, "Uganda": 1}), "Brown": (1, {"Hilton": 1})}
    assert b["total"] == 3 and dict(map(tuple, b["shops"]))["Hilton"] == 1   # shades merged per shop


def test_attach_stock_per_shop_and_colour():
    col = lambda n: n.split()[-1].title()
    blk = oc.aggregate(ROWS, key_fn=_kai, colour_fn=col, today=datetime.date(2026, 9, 20))
    stock = {"HTN": {"KAI BLACK": 4, "KAI BROWN": 0}, "THK": {"KAI BROWN": 2}}
    oc.attach_stock(blk, _kai, col, stock_by_code=stock)
    e = blk["lifetime"]["KAI"]
    assert {s: st for s, _, st in e["shops"]} == {"Hilton": 4, "Thika": 2, "Uganda": None}
    black = {s: st for s, _, st in next(c for c in e["colours"] if c[0] == "Black")[2]}
    assert black == {"Hilton": 4, "Thika": 0, "Uganda": None}     # Thika holds Brown only


def test_call_now_needs_the_named_colour_in_stock_at_their_shop():
    col = lambda n: n.split()[-1].title()
    blk = oc.aggregate(ROWS, key_fn=_kai, colour_fn=col, today=datetime.date(2026, 9, 20))
    stock = {"HTN": {"KAI BLACK": 4, "KAI BROWN": 0}, "THK": {"KAI BROWN": 2}}
    oc.attach_stock(blk, _kai, col, stock_by_code=stock, rows=ROWS, today=datetime.date(2026, 9, 20))
    e = blk["lifetime"]["KAI"]
    # a: Hilton Black in stock → call now. b: Thika Black, Thika holds Brown only → waiting. c: Uganda, no shelf.
    assert e["total"] == 3 and e["callNow"] == 1


def test_call_now_without_a_colour_uses_the_bag_stock():
    rows = [{"date": D, "shop": "Thika", "kind": "shop", "person": "x", "purchased": False, "product": "Kai"}]
    kai = lambda n: "KAI" if n.upper().startswith("KAI") else None
    blk = oc.aggregate(rows, key_fn=kai, colour_fn=lambda n: None, today=datetime.date(2026, 9, 20))
    oc.attach_stock(blk, kai, lambda n: None, stock_by_code={"THK": {"KAI BROWN": 2}}, rows=rows,
                    today=datetime.date(2026, 9, 20))
    assert blk["lifetime"]["KAI"]["callNow"] == 1


def test_combo_request_stays_off_single_bags():
    rows = [{"date": D, "shop": "Hilton", "kind": "shop", "person": "y", "purchased": False,
             "product": "Kai Black + Moon Bag"}]
    assert oc.aggregate(rows, key_fn=_kai, today=datetime.date(2026, 9, 20)) == {"lifetime": {}, "monthly": {}, "weekly": {},
                                                                                 "lastweek": {}, "current": {}}
    combo = oc.combo_key_fn(lambda p: "COMBO" if oc.is_combo_request(p) else None)
    assert oc.aggregate(rows, key_fn=combo, today=datetime.date(2026, 9, 20))["lifetime"]["COMBO"]["total"] == 1


# ── offline ──────────────────────────────────────────────────
@pytest.mark.parametrize("fail", ["raise", "none"])
def test_offline_returns_empty(monkeypatch, fail):
    def broken(*a, **k):
        if fail == "raise":
            raise RuntimeError("db down")
        return None
    monkeypatch.setattr(db, "run_query", broken)
    monkeypatch.setattr(db, "run_query_cached", broken)
    assert oc.oos_by_bag_shop() == {}
    assert oc.aggregate(oc.load_rows()) == {}
