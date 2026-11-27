"""Self-made combos page fixes (docs/self-made-combos.md). Run:
    python -m pytest tests/test_combos_fixes.py -q
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "generators")]

import self_made_combos as smc   # noqa: E402

SALE = "[{'1': {'full_name_product': 'Safiri Travel Black'}, '2': {'full_name_product': 'Antitheft Grey'}}]"


def test_refund_takes_bag_list_from_original_sale():
    assert smc._attr_bag_names(smc._line_attrs(-1, "[]", SALE)) == ["Safiri Travel Black", "Antitheft Grey"]
    assert smc._attr_bag_names(smc._line_attrs(-1, "", SALE)) == ["Safiri Travel Black", "Antitheft Grey"]
    assert smc._line_attrs(2, SALE, "") == SALE                 # a sale keeps its own list
    assert smc._attr_bag_names("[]") == [] and smc._attr_bag_names("not a list") == []


def test_unmatched_bag_goes_to_missing_price():
    known = {"JUMBO": 2800, "ANTITHEFT": 2600, "PRIME": 0}
    match = lambda tok: next((k for k in known if tok.strip().upper().startswith(k)), None)   # noqa: E731
    price = known.get
    assert smc._combo_full_price("Jumbo + Antitheft + School Combo", match, price) == (5400, ["School"])
    assert smc._combo_full_price("Jumbo Grey + Jumbo Black Combo", match, price) == (5600, [])  # both Jumbos count
    assert smc._combo_full_price("Prime + Antitheft", match, price) == (2600, ["PRIME"])        # known bag, no price


def test_current_tier_is_latest_running_wave_with_deals():
    tiers = [{"tier": "1", "products": 0, "weeksElapsed": 2, "inProgress": False},
             {"tier": "2", "products": 0, "weeksElapsed": 2, "inProgress": True},
             {"tier": "3", "products": 22, "weeksElapsed": 4, "inProgress": True},
             {"tier": "4", "products": 15, "weeksElapsed": 3, "inProgress": True}]
    assert smc._cur_tier({"tierCompare": {"tiers": tiers}}) == "4"
    assert smc._cur_tier({"tierCompare": {"tiers": tiers[:2]}}) == "2"   # no wave has deals: first in progress
    assert smc._cur_tier({}) == "2"


def test_month_list_decides_running_vs_self_made():
    oct_, nov = smc._month_slots("October"), smc._month_slots("November")
    assert oct_ and nov
    assert smc._matches_sheet("Jumbo + Jumbo Combo", oct_) == "Jumbo+Jumbo"
    assert smc._matches_sheet("Jumbo + Jumbo Combo", nov) is None                       # self-made in November
    assert smc._matches_sheet("Safiri Travel + Antitheft Combo", nov) == "Safiri+Standard/Antitheft"
