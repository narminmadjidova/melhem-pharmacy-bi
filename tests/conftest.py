import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "checks"))
sys.path.insert(0, str(ROOT / "generator"))

import expected_values  # noqa: E402


@pytest.fixture(scope="session")
def tables():
    return expected_values.load(ROOT / "data")


def _frame(columns, rows):
    import pandas as pd
    return pd.DataFrame(rows, columns=columns.split())


@pytest.fixture
def tiny_tables():
    """
    Two pharmacies and two products, small enough to work out by hand.
    A traded all of 2024 (like-for-like); B opened in July 2024.
    Product 2 is missing from the last stock snapshot of 2025.
    """
    return {
        "dim_date": _frame("date_key year", [(20240101, 2024), (20250101, 2025)]),
        "dim_pharmacy": _frame("pharmacy_code pharmacy_name site_type floor_area_m2 like_for_like_2025",
                               [("A", "Pharmacy A", "STREET", 50, "Yes"), ("B", "Pharmacy B", "MALL", 40, "No")]),
        "dim_product": _frame("sku list_price_2024 is_generic rx_only",
                              [(1, 10.00, "Yes", "No"), (2, 20.00, "No", "Yes")]),
        "fact_sales_day": _frame("date_key pharmacy_code sku units gross_amount discount_amount net_amount cost_amount", [
            (20240110, "A", 1, 10, 100.00, 0.00, 100.00, 60.00),
            (20240210, "A", 2, 5, 100.00, 10.00, 90.00, 50.00),
            (20240801, "B", 1, 4, 40.00, 0.00, 40.00, 24.00),
            (20250105, "A", 1, 12, 125.40, 0.00, 125.40, 75.00),
            (20250105, "A", 2, 5, 104.50, 4.50, 100.00, 52.00),
            (20250301, "B", 1, 8, 83.60, 0.00, 83.60, 50.00),
        ]),
        "fact_receipts_hour": _frame("date_key pharmacy_code hour receipts loyalty_receipts", [
            (20240110, "A", 9, 10, 1), (20250105, "A", 9, 20, 5), (20250301, "B", 18, 5, 0),
        ]),
        "fact_target_month": _frame("date_key pharmacy_code net_sales_target", [
            (20240101, "A", 250.0), (20250101, "A", 200.0), (20250301, "B", 100.0),
        ]),
        "fact_stock_month": _frame("date_key pharmacy_code sku on_hand_units on_hand_cost expiring_90d_units", [
            (20251130, "A", 1, 10, 60.0, 0), (20251130, "A", 2, 4, 40.0, 0),
            (20251231, "A", 1, 5, 30.0, 1), (20251231, "B", 1, 5, 30.0, 4),
        ]),
        "fact_writeoff": _frame("date_key pharmacy_code sku reason units cost_amount", [
            (20250312, "A", 2, "RECALL", 1, 2.0), (20250520, "B", 1, "EXPIRED", 2, 10.0),
        ]),
    }
