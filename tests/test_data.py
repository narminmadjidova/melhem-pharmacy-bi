"""The CSVs: keys, relationships, business rules and the patterns the report is meant to show."""
import filecmp
import subprocess
import sys

import pandas as pd
import pytest

from conftest import ROOT

GRAIN = {
    "dim_date": ["date_key"],
    "dim_pharmacy": ["pharmacy_code"],
    "dim_product": ["sku"],
    "fact_sales_day": ["date_key", "pharmacy_code", "sku"],
    "fact_receipts_hour": ["date_key", "pharmacy_code", "hour"],
    "fact_stock_month": ["date_key", "pharmacy_code", "sku"],
    "fact_writeoff": ["date_key", "pharmacy_code", "sku", "reason"],
    "fact_target_month": ["date_key", "pharmacy_code"],
}
FACTS = [name for name in GRAIN if name.startswith("fact_")]
RECALL_DAY = 20250312


def opened_key(tables):
    ph = tables["dim_pharmacy"]
    return dict(zip(ph.pharmacy_code, pd.to_datetime(ph.opened_on).dt.strftime("%Y%m%d").astype(int)))


@pytest.mark.parametrize("name", GRAIN)
def test_one_row_per_grain(tables, name):
    assert not tables[name].duplicated(GRAIN[name]).any()


@pytest.mark.parametrize("name", FACTS)
def test_every_key_has_a_dimension_row(tables, name):
    fact = tables[name]
    assert fact.date_key.isin(tables["dim_date"].date_key).all()
    assert fact.pharmacy_code.isin(tables["dim_pharmacy"].pharmacy_code).all()
    if "sku" in fact:
        assert fact.sku.isin(tables["dim_product"].sku).all()


@pytest.mark.parametrize("name", FACTS)
def test_nothing_before_a_pharmacy_opened(tables, name):
    fact = tables[name]
    opened = fact.pharmacy_code.map(opened_key(tables))
    if name == "fact_target_month":           # targets start in the opening month
        opened = opened // 100 * 100 + 1
    assert (fact.date_key >= opened).all()


def test_calendar_is_complete_and_consistent(tables):
    cal = tables["dim_date"]
    days = pd.to_datetime(cal.date)
    assert days.min() == pd.Timestamp("2024-01-01") and days.max() == pd.Timestamp("2025-12-31")
    assert len(cal) == 731 and days.diff().dropna().eq(pd.Timedelta(days=1)).all()
    assert (days.dt.strftime("%Y%m%d").astype(int) == cal.date_key).all()
    assert (days.dt.isocalendar().day.astype(int) == cal.weekday_no).all()
    assert (pd.to_datetime(cal.month_start) == days.dt.to_period("M").dt.start_time).all()
    assert set(cal[cal.weekend_day == "Yes"].weekday_name) == {"Saturday", "Sunday"}


def test_sales_amounts_add_up(tables):
    s = tables["fact_sales_day"]
    assert (s.units > 0).all()
    assert ((s.gross_amount - s.discount_amount - s.net_amount).abs() < 0.011).all()
    assert (s.discount_amount >= 0).all() and (s.discount_amount < s.gross_amount).all()
    assert (s.cost_amount > 0).all()


def test_selling_prices_follow_the_list(tables):
    s = tables["fact_sales_day"].merge(tables["dim_product"], on="sku")
    price_list = s.list_price_2024.where(s.date_key < 20250101, s.list_price_2025)
    assert ((s.gross_amount - s.units * price_list).abs() < 0.011).all()


def test_2025_list_prices_are_4_5_percent_higher(tables):
    p = tables["dim_product"]
    assert ((p.list_price_2024 * 1.045).round(2) == p.list_price_2025).all()
    assert (p.unit_cost_2024 < p.list_price_2024).all()


def test_like_for_like_flag_matches_opening_date(tables):
    ph = tables["dim_pharmacy"]
    expected = (pd.to_datetime(ph.opened_on) <= "2024-01-01").map({True: "Yes", False: "No"})
    assert (ph.like_for_like_2025 == expected).all()
    assert (ph.like_for_like_2025 == "Yes").sum() == 8


def test_receipts(tables):
    r = tables["fact_receipts_hour"]
    assert (r.receipts > 0).all() and (r.loyalty_receipts <= r.receipts).all()
    hours = r.merge(tables["dim_pharmacy"], on="pharmacy_code").groupby("site_type").hour.agg(["min", "max"])
    assert hours.loc["METRO", "min"] == 7 and hours.loc["MALL", "min"] == 10
    assert hours.loc["HOSPITAL", "max"] == 19


def test_stock_snapshots_are_month_ends(tables):
    st = tables["fact_stock_month"]
    days = pd.to_datetime(st.date_key.astype(str))
    assert days.dt.is_month_end.all()
    assert (st.on_hand_units > 0).all() and (st.expiring_90d_units <= st.on_hand_units).all()


def test_targets_are_monthly(tables):
    tg = tables["fact_target_month"]
    assert (tg.date_key % 100 == 1).all() and (tg.net_sales_target > 0).all()
    # every pharmacy has a target for each month of 2025
    assert tg[tg.date_key > 20250000].groupby("pharmacy_code").size().eq(12).all()


def test_recalled_syrup_leaves_the_shelves(tables):
    sku = tables["dim_product"].set_index("product_name").at["Bronxil syrup 100 ml", "sku"]
    sales = tables["fact_sales_day"]
    assert not sales[(sales.sku == sku) & (sales.date_key >= RECALL_DAY)].shape[0]
    assert sales[(sales.sku == sku) & (sales.date_key < RECALL_DAY)].shape[0] > 0
    stock = tables["fact_stock_month"]
    assert not stock[(stock.sku == sku) & (stock.date_key > RECALL_DAY)].shape[0]
    recall = tables["fact_writeoff"][tables["fact_writeoff"].reason == "RECALL"]
    assert set(recall.sku) == {sku} and set(recall.date_key) == {RECALL_DAY}
    holders = stock[(stock.sku == sku) & (stock.date_key == 20250228)].pharmacy_code
    assert set(recall.pharmacy_code) == set(holders)


def test_writeoff_reasons(tables):
    assert set(tables["fact_writeoff"].reason) == {"EXPIRED", "DAMAGED", "RECALL"}


# ------------------------------------------------------------ patterns
def _by_month(tables, area):
    s = tables["fact_sales_day"].merge(tables["dim_product"], on="sku")
    s = s[s.therapy_area == area]
    return s.groupby(s.date_key // 100 % 100).net_amount.sum()


def test_seasons(tables):
    cold, sun, allergy = (_by_month(tables, a) for a in ("Cold & Flu", "Skin & Sun Care", "Allergy"))
    assert cold[1] > 3 * cold[7]
    assert sun[7] > 2.5 * sun[1]
    assert allergy.idxmax() in (4, 5)


def test_weekday_patterns_by_site(tables):
    r = tables["fact_receipts_hour"].merge(tables["dim_pharmacy"], on="pharmacy_code")
    r = r.merge(tables["dim_date"][["date_key", "weekday_no"]], on="date_key")
    per_day = r.groupby(["site_type", "weekday_no"]).receipts.sum() / r.groupby(["site_type", "weekday_no"]).date_key.nunique()
    assert per_day["HOSPITAL", 2] > 2.5 * per_day["HOSPITAL", 7]
    assert per_day["MALL", 6] > 1.5 * per_day["MALL", 1]
    metro = r[r.site_type == "METRO"].groupby("hour").receipts.sum()
    assert metro.idxmax() in (8, 18)


def test_loyalty_use_grows(tables):
    r = tables["fact_receipts_hour"]
    share = r.groupby(r.date_key // 10000).apply(lambda g: g.loyalty_receipts.sum() / g.receipts.sum())
    assert share[2025] > share[2024] + 0.05


def test_generator_reproduces_the_csvs(tmp_path):
    subprocess.run([sys.executable, str(ROOT / "generator" / "make_pharmacy_data.py"), "--out", str(tmp_path)],
                   check=True, capture_output=True)
    names = sorted(p.name for p in (ROOT / "data").glob("*.csv"))
    match, mismatch, errors = filecmp.cmpfiles(ROOT / "data", tmp_path, names, shallow=False)
    assert not mismatch and not errors and len(match) == 8
