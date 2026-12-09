"""
The headline measures of model/measures.dax, recomputed with pandas.

Power BI cannot run here, so these numbers are the yardstick: after building
the report, the EVALUATE query at the end of measures.dax should return the
same values per year. Writes docs/expected_values.md.

    python checks/expected_values.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TABLES = ["dim_date", "dim_pharmacy", "dim_product", "fact_sales_day", "fact_receipts_hour",
          "fact_stock_month", "fact_writeoff", "fact_target_month"]


def load(data_dir=ROOT / "data"):
    return {name: pd.read_csv(Path(data_dir) / f"{name}.csv") for name in TABLES}


def _ratio(a, b):
    return a / b if b else None


def _year(df):
    return df["date_key"] // 10000


def year_figures(t, year):
    """All headline measures for one calendar year, the way the DAX defines them."""
    sales = t["fact_sales_day"].merge(t["dim_product"][["sku", "list_price_2024", "is_generic", "rx_only"]], on="sku")
    sales = sales.merge(t["dim_pharmacy"][["pharmacy_code", "like_for_like_2025"]], on="pharmacy_code")
    sales["at_2024_prices"] = sales["units"] * sales["list_price_2024"]
    this, last = sales[_year(sales) == year], sales[_year(sales) == year - 1]
    lfl_this, lfl_last = this[this.like_for_like_2025 == "Yes"], last[last.like_for_like_2025 == "Yes"]

    net, net_ly = this.net_amount.sum(), last.net_amount.sum()
    cost = this.cost_amount.sum()

    receipts = t["fact_receipts_hour"][_year(t["fact_receipts_hour"]) == year]
    target = t["fact_target_month"][_year(t["fact_target_month"]) == year].net_sales_target.sum()

    stock = t["fact_stock_month"][_year(t["fact_stock_month"]) == year]
    closing = stock[stock.date_key == stock.date_key.max()] if len(stock) else stock
    trading_days = this.date_key.nunique()

    writeoffs = t["fact_writeoff"][_year(t["fact_writeoff"]) == year]

    return {
        "Net Sales": net,
        "Gross Margin %": _ratio(net - cost, net),
        "Discount %": _ratio(this.discount_amount.sum(), this.gross_amount.sum()),
        "Net Sales YoY %": _ratio(net - net_ly, net_ly) if net_ly else None,
        "LFL Growth %": _ratio(lfl_this.net_amount.sum() - lfl_last.net_amount.sum(), lfl_last.net_amount.sum())
        if len(lfl_last) else None,
        "Price Effect %": this.gross_amount.sum() / this.at_2024_prices.sum() - 1 if len(this) else None,
        "LFL Volume Growth %": _ratio(lfl_this.at_2024_prices.sum() - lfl_last.at_2024_prices.sum(),
                                      lfl_last.at_2024_prices.sum()) if len(lfl_last) else None,
        "Receipt Count": receipts.receipts.sum(),
        "Average Basket": _ratio(net, receipts.receipts.sum()),
        "Items per Receipt": _ratio(this.units.sum(), receipts.receipts.sum()),
        "Loyalty Card %": _ratio(receipts.loyalty_receipts.sum(), receipts.receipts.sum()),
        "Target Attainment %": _ratio(net, target),
        "Generic Share of Units": _ratio(this[this.is_generic == "Yes"].units.sum(), this.units.sum()),
        "Rx Share of Sales": _ratio(this[this.rx_only == "Yes"].net_amount.sum(), net),
        "Stock at Cost": closing.on_hand_cost.sum(),
        "Days of Cover": _ratio(closing.on_hand_cost.sum(), cost / trading_days) if trading_days else None,
        "Expiring within 90 Days %": _ratio(closing.expiring_90d_units.sum(), closing.on_hand_units.sum()),
        "Write-off Cost": writeoffs.cost_amount.sum(),
        "Write-off % of Cost of Sales": _ratio(writeoffs.cost_amount.sum(), cost),
    }


def yearly(t):
    years = sorted(t["dim_date"]["year"].unique())
    return pd.DataFrame({year: year_figures(t, year) for year in years}).T


def stores(t, year):
    """Net sales, growth, target attainment and sales per m2 per pharmacy for one year."""
    s = t["fact_sales_day"]
    net = s[_year(s) == year].groupby("pharmacy_code").net_amount.sum()
    net_ly = s[_year(s) == year - 1].groupby("pharmacy_code").net_amount.sum()
    tg = t["fact_target_month"]
    target = tg[_year(tg) == year].groupby("pharmacy_code").net_sales_target.sum()
    ph = t["dim_pharmacy"].set_index("pharmacy_code")
    out = pd.DataFrame({"pharmacy": ph.pharmacy_name, "site": ph.site_type, "net_sales": net,
                        "yoy": (net - net_ly) / net_ly, "attainment": net / target,
                        "per_m2": net / ph.floor_area_m2})
    out = out.dropna(subset=["net_sales"]).sort_values("net_sales", ascending=False)
    out["rank"] = range(1, len(out) + 1)
    return out


WHOLE_NUMBERS = {"Net Sales", "Receipt Count", "Stock at Cost", "Write-off Cost"}
TWO_DECIMALS = {"Average Basket", "Items per Receipt"}


def _fmt(name, value):
    if value is None or pd.isna(value):
        return "(blank)"
    if name in WHOLE_NUMBERS:
        return f"{value:,.0f}"
    if name in TWO_DECIMALS:
        return f"{value:,.2f}"
    if name == "Days of Cover":
        return f"{value:,.1f}"
    return f"{value * 100:.2f} %"


def write_markdown(t, path=ROOT / "docs" / "expected_values.md"):
    table = yearly(t)
    lines = ["# Expected values", "",
             "Computed with pandas by `checks/expected_values.py` from the CSVs in `data/`.",
             "The EVALUATE query at the end of `model/measures.dax` should give the same numbers",
             "(it rounds percentages to four decimals, shown here as percent).", "",
             "| Measure | " + " | ".join(str(y) for y in table.index) + " |",
             "|---|" + "---:|" * len(table.index)]
    for name in table.columns:
        lines.append(f"| {name} | " + " | ".join(_fmt(name, table.at[y, name]) for y in table.index) + " |")

    last_year = int(table.index.max())
    lines += ["", f"## Pharmacies, {last_year}", "",
              "| Rank | Pharmacy | Site | Net Sales | YoY | Target Attainment | Net Sales per m2 |",
              "|---:|---|---|---:|---:|---:|---:|"]
    for _, r in stores(t, last_year).iterrows():
        lines.append(f"| {r['rank']} | {r.pharmacy} | {r.site} | {r.net_sales:,.0f} | {_fmt('%', r.yoy)} | "
                     f"{_fmt('%', r.attainment)} | {r.per_m2:,.0f} |")
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return table


if __name__ == "__main__":
    result = write_markdown(load())
    with pd.option_context("display.width", 140, "display.max_columns", 30):
        print(result.T)
