"""Offers from Odoo (lib/odoo_deals) and the Timed Offers rules that use them. Run:
    python -m pytest tests/test_offers_odoo.py -q
"""
import datetime as dt
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "generators"))

from lib import odoo_deals, offer_data, pos_lines   # noqa: E402
import timed_offers as tof                          # noqa: E402

D = dt.date


def _row(src, cfg, pid, a, b, label=None, note=None, product="SIERRA HANDBAG BLACK", family="Sierra Handbag", shop="THIKA"):
    return {"src": src, "config_id": cfg, "product_id": pid, "date_start": a, "date_end": b, "label": label,
            "note": note, "hub": False, "product": product, "family": family, "shop": shop,
            "deal_incl": 2000.0, "was_incl": 2700.0}


ROWS = [_row("W57", 4, 9046, D(2026, 11, 11), D(2026, 11, 11))]


def test_sale_on_deal_day_at_that_till_is_on_offer():
    idx = odoo_deals.index(ROWS)
    assert odoo_deals.deals_on(idx, 4, 9046, D(2026, 11, 11)) == {"W57"}


def test_same_bag_other_till_or_day_is_not_on_offer():
    idx = odoo_deals.index(ROWS)
    assert not odoo_deals.deals_on(idx, 5, 9046, D(2026, 11, 11))       # other till
    assert not odoo_deals.deals_on(idx, 4, 9046, D(2026, 11, 12))       # other day
    assert not odoo_deals.deals_on(idx, 4, 9047, D(2026, 11, 11))       # other colour (product)
    assert not odoo_deals.deals_on(idx, None, 9046, D(2026, 11, 11))    # no till


def test_campaigns_group_regions_and_name_one_day_deals():
    rows = [_row("W1", 1, 1, D(2026, 11, 22), D(2026, 12, 5), label="Deals of the Week Central"),
            _row("W2", 2, 1, D(2026, 11, 22), D(2026, 12, 5), label="Deals of the week CBD"),
            _row("W3", 1, 1, D(2026, 11, 19), D(2026, 11, 19), note="School bag offers"),
            _row("W4", 1, 1, D(2026, 11, 11), D(2026, 11, 11)),
            _row("W5", 6, 1, D(2026, 11, 11), D(2026, 11, 21), shop="MOMBASA")]
    got = {(c["name"], c["kind"]): c["srcs"] for c in odoo_deals.campaigns(rows)}
    assert got[("Deals of the Week", "dow")] == ["W1", "W2"]
    assert ("School bag offers", "mid") in got
    assert ("Wednesday deals", "mid") in got
    assert ("Shop deal Mombasa", "mid") in got


def test_on_offer_sql_rejects_odd_ids():
    with pytest.raises(ValueError):
        odoo_deals.on_offer_sql(["W1'; DROP TABLE x; --"])


def test_bulk_rule_is_pos_lines():
    assert tof.BULK_LINE_QTY == pos_lines.BULK_UNITS == 10
    assert pos_lines.is_bulk(27) and not pos_lines.is_bulk(9)


def test_campaign_counts_its_deal_lines_and_normal_days_only(monkeypatch):
    """_ok: on its deal day only its own deal lines; any other day only sales on no deal at all."""
    rows = [_row("W57", 4, 9046, D(2026, 11, 11), D(2026, 11, 11)),
            _row("W99", 4, 9046, D(2026, 11, 9), D(2026, 11, 10))]               # another deal, same bag & till
    monkeypatch.setattr(tof, "_IDX", odoo_deals.index(rows))
    monkeypatch.setattr(tof, "_SRCS", ["W57"])
    monkeypatch.setattr(tof, "_PAIRS", {(4, 9046)})
    line = lambda d, cfg=4: {"cfg": cfg, "pid": 9046, "d": d}                     # noqa: E731
    assert tof._ok(line(D(2026, 11, 11)), strict=True)                          # on the campaign
    assert not tof._ok(line(D(2026, 11, 10)), strict=True)
    assert not tof._ok(line(D(2026, 11, 10)))                                   # on the other deal: not normal
    assert tof._ok(line(D(2026, 11, 3)))                                        # a normal day
    assert not tof._ok(line(D(2026, 11, 3), cfg=5))                             # not the campaign's till


def test_baseline_leaves_out_the_bags_deal_days(monkeypatch):
    rows = [_row("W57", 4, 9046, D(2026, 11, 11), D(2026, 11, 11)),
            _row("W99", 4, 9046, D(2026, 11, 9), D(2026, 11, 10)),
            _row("W77", 8, 9046, D(2026, 11, 5), D(2026, 11, 5))]                # another till
    monkeypatch.setattr(tof, "DEALS", rows)
    monkeypatch.setattr(tof, "_BAGS_UP", ["SIERRA HANDBAG"])
    monkeypatch.setattr(tof, "_FAMILY_OF", {})
    dd = tof._deal_days(D(2026, 10, 14), D(2026, 11, 18), configs={4}, skip={"W57"})
    assert dd == {"SIERRA HANDBAG": {"2026-11-09", "2026-11-10"}}


def test_bad_config_json_stops_the_build(tmp_path, monkeypatch):
    bad = tmp_path / "timed_offers_config.json"
    bad.write_text('{"offers": [ {"name": "x", }', encoding="utf-8")
    monkeypatch.setattr(tof, "CONFIG_FILE", str(bad))
    with pytest.raises(SystemExit, match="not valid JSON"):
        tof.load_config()


def test_missing_config_is_no_offers(tmp_path, monkeypatch):
    monkeypatch.setattr(tof, "CONFIG_FILE", str(tmp_path / "nope.json"))
    assert tof.load_config()["offers"] == []


def test_missing_bags_file_is_an_error_not_the_default_list():
    o = tof._norm_offer({"name": "Rejects", "startDate": "2026-11-01", "endDate": "2026-11-30",
                         "bagsFrom": "no_such_file.csv"})
    assert o["bags"] == [] and "no_such_file.csv" in o["error"]


def test_one_day_label():
    assert tof._win_label("2026-11-06", "2026-11-06") == "6 Nov 2026"
    assert tof._win_label("2026-11-17", "2026-11-21") == "17–21 Nov 2026"


def test_offer_csv_rows_match_the_year(tmp_path, monkeypatch):
    (tmp_path / "offers_monthly.csv").write_text(
        "Month,Market,Type,Name,Year\nNovember,Kenya,Combo,Old,2026\nNovember,Kenya,Combo,New,2027\n"
        "November,Kenya,Combo,NoYear,\n", encoding="utf-8")
    monkeypatch.setattr(offer_data.paths, "data", lambda f: str(tmp_path / f))
    assert [r["Name"] for r in offer_data.month_rows("offers_monthly.csv", "November", 2027)] == ["New"]
    assert [r["Name"] for r in offer_data.month_rows("offers_monthly.csv", "November", 2026)] == ["Old", "NoYear"]
    assert offer_data.month_year("December", D(2027, 1, 1)) == 2026


def test_a_failed_odoo_read_stops_the_build(monkeypatch):
    """db returns None when a read fails (replica cancelled it): no page of zeros, the build stops."""
    monkeypatch.setattr(tof.db, "run_query_snap", lambda *a, **k: None)
    with pytest.raises(SystemExit, match="left unchanged"):
        tof.odoo_window_sales(["Kai"], "2026-11-06", "2026-11-06", "Kenya")
