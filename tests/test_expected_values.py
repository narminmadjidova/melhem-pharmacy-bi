"""The pandas versions of the measures, on a data set small enough to check by hand."""
import pandas as pd
import pytest

import expected_values


@pytest.fixture
def figures(tiny_tables):
    return expected_values.yearly(tiny_tables)


def test_sales_and_margin(figures):
    assert figures.at[2024, "Net Sales"] == pytest.approx(230.00)
    assert figures.at[2025, "Net Sales"] == pytest.approx(309.00)
    assert figures.at[2025, "Gross Margin %"] == pytest.approx((309 - 177) / 309)
    assert figures.at[2025, "Discount %"] == pytest.approx(4.50 / 313.50)


def test_growth_needs_a_previous_year(figures):
    # blank in Power BI, NaN here
    assert pd.isna(figures.at[2024, "Net Sales YoY %"])
    assert pd.isna(figures.at[2024, "LFL Growth %"])
    assert pd.isna(figures.at[2024, "LFL Volume Growth %"])
    assert figures.at[2025, "Net Sales YoY %"] == pytest.approx(79 / 230)


def test_like_for_like_leaves_out_the_new_pharmacy(figures):
    # A only: 190.00 -> 225.40
    assert figures.at[2025, "LFL Growth %"] == pytest.approx(35.40 / 190)


def test_price_and_volume_split(figures):
    # 2025 units at 2024 prices: 12*10 + 5*20 + 8*10 = 300; gross 313.50
    assert figures.at[2025, "Price Effect %"] == pytest.approx(0.045)
    assert figures.at[2024, "Price Effect %"] == pytest.approx(0.0)
    # A at 2024 prices: 220 in 2025 against 200 in 2024
    assert figures.at[2025, "LFL Volume Growth %"] == pytest.approx(0.10)


def test_traffic(figures):
    assert figures.at[2025, "Receipt Count"] == 25
    assert figures.at[2025, "Average Basket"] == pytest.approx(309 / 25)
    assert figures.at[2025, "Items per Receipt"] == pytest.approx(1.0)
    assert figures.at[2025, "Loyalty Card %"] == pytest.approx(0.2)


def test_target_and_assortment(figures):
    assert figures.at[2025, "Target Attainment %"] == pytest.approx(309 / 300)
    assert figures.at[2024, "Target Attainment %"] == pytest.approx(230 / 250)
    assert figures.at[2025, "Generic Share of Units"] == pytest.approx(20 / 25)
    assert figures.at[2025, "Rx Share of Sales"] == pytest.approx(100 / 309)


def test_stock_uses_only_the_last_snapshot(figures):
    # 31 Dec: product 2 is gone, so its November stock must not count
    assert figures.at[2025, "Stock at Cost"] == pytest.approx(60.0)
    assert figures.at[2025, "Expiring within 90 Days %"] == pytest.approx(0.5)
    # cost of sales 177 over two trading days
    assert figures.at[2025, "Days of Cover"] == pytest.approx(60 / (177 / 2))
    assert figures.at[2024, "Stock at Cost"] == 0


def test_writeoffs(figures):
    assert figures.at[2025, "Write-off Cost"] == pytest.approx(12.0)
    assert figures.at[2025, "Write-off % of Cost of Sales"] == pytest.approx(12 / 177)


def test_store_table(tiny_tables):
    table = expected_values.stores(tiny_tables, 2025)
    assert list(table.index) == ["A", "B"] and list(table["rank"]) == [1, 2]
    assert table.at["A", "per_m2"] == pytest.approx(225.40 / 50)
    assert table.at["B", "yoy"] == pytest.approx((83.60 - 40) / 40)
    assert table.at["B", "attainment"] == pytest.approx(0.836)


def test_markdown_is_written(tiny_tables, tmp_path):
    out = tmp_path / "expected.md"
    expected_values.write_markdown(tiny_tables, out)
    text = out.read_text(encoding="utf-8")
    assert "| Net Sales | 230 | 309 |" in text
    assert "| LFL Growth % | (blank) | 18.63 % |" in text
