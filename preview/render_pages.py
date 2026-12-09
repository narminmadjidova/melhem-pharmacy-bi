"""
Draw the four report pages with matplotlib, from the same CSVs.

These pictures are a layout guide and a quick look at the data. They are not
Power BI screenshots: the real report is built by following docs/build_guide.md.

    python preview/render_pages.py          # writes docs/preview_*.png
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402
from matplotlib.patches import PathPatch  # noqa: E402
from matplotlib.path import Path as MplPath  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "checks"))
import expected_values  # noqa: E402

DPI = 200                      # 2x of a 1600 x 900 page
PX = DPI / 100                 # one layout pixel in device pixels
INK, INK_2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
BLUE, ORANGE, AQUA, MUTED = "#257de0", "#f47230", "#00b894", "#b4b4b4"
GOOD_TEXT, BAD_TEXT = "#006c10", "#dc3c3d"
BLUE_RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
DIVERGING = LinearSegmentedColormap.from_list("blue_red", ["#1b64be", "#84b9f3", "#efefef", "#f4a3a3", "#c93a3b"])
SEQUENTIAL = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.labelcolor": INK_2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "xtick.color": INK_2, "ytick.color": INK_2,
    "xtick.major.size": 0, "ytick.major.size": 0, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlepad": 10,
})


# ------------------------------------------------------------------ helpers
def bar(ax, x0, x1, y0, y1, color, horizontal, radius=4):
    """A bar with a rounded data end and a square baseline end."""
    if horizontal:
        rx = radius * PX * abs(np.diff(ax.get_xlim())[0]) / ax.bbox.width
        ry = radius * PX * abs(np.diff(ax.get_ylim())[0]) / ax.bbox.height
        rx = min(rx, abs(x1 - x0))
        verts = [(x0, y0), (x1 - rx, y0), (x1, y0), (x1, y0 + ry), (x1, y1 - ry), (x1, y1), (x1 - rx, y1),
                 (x0, y1), (x0, y0)]
    else:
        rx = radius * PX * abs(np.diff(ax.get_xlim())[0]) / ax.bbox.width
        ry = radius * PX * abs(np.diff(ax.get_ylim())[0]) / ax.bbox.height
        ry = min(ry, abs(y1 - y0))
        verts = [(x0, y0), (x0, y1 - ry), (x0, y1), (x0 + rx, y1), (x1 - rx, y1), (x1, y1), (x1, y1 - ry),
                 (x1, y0), (x0, y0)]
    codes = [MplPath.MOVETO, MplPath.LINETO, MplPath.CURVE3, MplPath.CURVE3, MplPath.LINETO, MplPath.CURVE3,
             MplPath.CURVE3, MplPath.LINETO, MplPath.CLOSEPOLY]
    ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=color, edgecolor="none"))


def tidy(ax, grid_axis="x"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines["left" if grid_axis == "x" else "bottom"].set_visible(grid_axis != "x")
    ax.spines["bottom" if grid_axis == "x" else "left"].set_visible(grid_axis == "x")
    if grid_axis == "x":
        ax.spines["left"].set_visible(False)


def compact(value, _=None):
    if abs(value) >= 1e6:
        return f"{value / 1e6:.1f}M"
    if abs(value) >= 1e4:
        return f"{value / 1e3:.0f}K"
    return f"{value:,.0f}"


def page(title, subtitle, filters):
    fig = plt.figure(figsize=(16, 9), dpi=DPI, facecolor=SURFACE)
    fig.text(0.03, 0.955, title, fontsize=17, fontweight="bold", color=INK)
    fig.text(0.03, 0.925, subtitle, fontsize=9.5, color=INK_2)
    fig.text(0.97, 0.955, filters, fontsize=9, color=INK_2, ha="right")
    fig.text(0.97, 0.012, "Preview drawn with matplotlib from data/*.csv. Layout guide for the Power BI page, "
             "not a Power BI screenshot.", fontsize=7.5, color=INK_2, ha="right")
    return fig


def tile(fig, x, y, label, value, delta=None, good=True, hero=False):
    fig.text(x, y, label, fontsize=9, color=INK_2)
    fig.text(x, y - (0.062 if hero else 0.045), value, fontsize=30 if hero else 19, fontweight="bold", color=INK)
    if delta:
        fig.text(x, y - (0.092 if hero else 0.072), delta, fontsize=8.5, color=GOOD_TEXT if good else BAD_TEXT)


def year_of(df):
    return df["date_key"] // 10000


# ------------------------------------------------------------------ page 1
def overview(t, out):
    now, before = expected_values.year_figures(t, 2025), expected_values.year_figures(t, 2024)
    fig = page("Chain overview", "Ten Melhem pharmacies, net sales in AZN. 2025 against 2024.",
               "Year: 2025    City: All    Site type: All")

    tile(fig, 0.03, 0.87, "Net sales", f"{now['Net Sales'] / 1e6:.2f}M AZN",
         f"+{now['Net Sales YoY %']:.1%} on 2024, two new pharmacies included", hero=True)
    tile(fig, 0.30, 0.87, "Like-for-like growth", f"+{now['LFL Growth %']:.1%}",
         f"price +{now['Price Effect %']:.1%}, volume +{now['LFL Volume Growth %']:.1%}")
    tile(fig, 0.46, 0.87, "Gross margin", f"{now['Gross Margin %']:.1%}",
         f"{(now['Gross Margin %'] - before['Gross Margin %']) * 100:+.1f} pts on 2024")
    tile(fig, 0.60, 0.87, "Average basket", f"{now['Average Basket']:.2f} AZN",
         f"{now['Average Basket'] / before['Average Basket'] - 1:+.1%} on 2024")
    tile(fig, 0.74, 0.87, "Target attainment", f"{now['Target Attainment %']:.1%}",
         "above the 2025 target", good=now["Target Attainment %"] >= 1)
    tile(fig, 0.87, 0.87, "Loyalty card receipts", f"{now['Loyalty Card %']:.1%}",
         f"{(now['Loyalty Card %'] - before['Loyalty Card %']) * 100:+.1f} pts on 2024")

    s = t["fact_sales_day"]
    monthly = s.groupby([year_of(s), s.date_key // 100 % 100]).net_amount.sum().unstack(0)

    ax = fig.add_axes([0.05, 0.11, 0.40, 0.55])
    ax.set_title("Net sales by month")
    x = np.arange(1, 13)
    ax.plot(x, monthly[2024], color=MUTED, linewidth=2, solid_capstyle="round")
    ax.plot(x, monthly[2025], color=BLUE, linewidth=2, solid_capstyle="round")
    for year, color in ((2024, MUTED), (2025, BLUE)):
        ax.scatter([12], [monthly.at[12, year]], s=40, color=color, edgecolor=SURFACE, linewidth=2, zorder=3)
        ax.annotate(f"{year}  {compact(monthly.at[12, year])}", (12, monthly.at[12, year]), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.set_xticks(x, MONTHS)
    ax.set_xlim(0.6, 13.6)
    ax.set_ylim(0, monthly.values.max() * 1.15)
    ax.yaxis.set_major_formatter(compact)
    tidy(ax, "y")
    ax.text(0, -0.1, "2025 is above 2024 in every month. List prices rose 4.5 % on 1 January 2025.",
            transform=ax.transAxes, fontsize=8, color=INK_2)
    for n, (label, color) in enumerate((("2025", BLUE), ("2024", MUTED))):
        ax.plot([0.78 + n * 0.11, 0.81 + n * 0.11], [1.04, 1.04], color=color, linewidth=2, transform=ax.transAxes,
                clip_on=False, solid_capstyle="round")
        ax.text(0.825 + n * 0.11, 1.04, label, transform=ax.transAxes, va="center", fontsize=8.5, color=INK_2)

    stores = expected_values.stores(t, 2025).iloc[::-1]
    ax = fig.add_axes([0.58, 0.11, 0.17, 0.55])
    ax.set_title("Net sales by pharmacy, 2025")
    ax.set_xlim(0, stores.net_sales.max() * 1.32)
    ax.set_ylim(-0.6, len(stores) - 0.4)
    for i, (_, r) in enumerate(stores.iterrows()):
        bar(ax, 0, r.net_sales, i - 0.22, i + 0.22, BLUE, horizontal=True)
        ax.text(r.net_sales + stores.net_sales.max() * 0.03, i, compact(r.net_sales), va="center", fontsize=8.5)
    ax.set_yticks(range(len(stores)), [name.replace("Melhem ", "") for name in stores.pharmacy])
    ax.set_xticks([])
    tidy(ax, "x")
    ax.spines["bottom"].set_visible(False)

    ax = fig.add_axes([0.80, 0.11, 0.16, 0.55])
    ax.set_title("Against target, 2025")
    gap = (stores.attainment - 1) * 100
    span = max(abs(gap).max() * 1.6, 6)
    ax.set_xlim(-span, span)
    ax.set_ylim(-0.6, len(stores) - 0.4)
    for i, g in enumerate(gap):
        color = "#2370cd" if g >= 0 else "#dc3c3d"
        bar(ax, 0, g, i - 0.22, i + 0.22, color, horizontal=True)
        ax.text(g + (0.4 if g >= 0 else -0.4), i, f"{g:+.1f} pts", va="center", ha="left" if g >= 0 else "right",
                fontsize=8.5)
    ax.axvline(0, color=AXIS, linewidth=0.8)
    ax.set_yticks([])
    ax.set_xticks([])
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.text(0, -0.1, "Net sales vs the monthly targets, % points", transform=ax.transAxes, fontsize=8,
            color=INK_2)
    fig.savefig(out, dpi=DPI)
    plt.close(fig)


# ------------------------------------------------------------------ page 2
def assortment(t, out):
    s = t["fact_sales_day"].merge(t["dim_product"], on="sku")
    s["year"], s["month"] = year_of(s), s.date_key // 100 % 100
    fig = page("Therapy areas and seasons", "Which areas sell when, and how they grew.",
               "Year: 2024-2025    City: All    Site type: All")

    by_month = s.groupby(["therapy_area", "month"]).net_amount.sum().unstack()
    index = by_month.div(by_month.mean(axis=1), axis=0)
    index = index.loc[index.max(axis=1).sort_values(ascending=False).index]
    ax = fig.add_axes([0.13, 0.12, 0.45, 0.72])
    ax.set_title("Seasonality index: a month's sales against the area's average month (both years)")
    norm = TwoSlopeNorm(vcenter=1.0, vmin=0.3, vmax=2.3)
    img = ax.imshow(index.values, cmap=DIVERGING, norm=norm, aspect="auto")
    ax.set_xticks(range(12), MONTHS)
    ax.set_yticks(range(len(index)), index.index)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks(np.arange(-0.5, 12), minor=True)
    ax.set_yticks(np.arange(-0.5, len(index)), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(which="minor", length=0)
    peak = index.max(axis=1)
    for row, area in enumerate(index.index):
        col = int(index.loc[area].values.argmax())
        if peak[area] >= 1.5:
            ax.text(col, row, f"{peak[area]:.1f}", ha="center", va="center", fontsize=8,
                    color="#ffffff" if peak[area] >= 2 else INK)
    bar_ax = fig.add_axes([0.13, 0.055, 0.2, 0.015])
    cb = fig.colorbar(img, cax=bar_ax, orientation="horizontal", ticks=[0.5, 1.0, 1.5, 2.0])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=INK_2)
    fig.text(0.34, 0.058, "1.0 = an average month. Peak months of 1.5 and above are labelled.", fontsize=8,
             color=INK_2)

    area = s.groupby(["therapy_area", "year"]).net_amount.sum().unstack()
    area["growth"] = area[2025] / area[2024] - 1
    area = area.sort_values(2025)
    ax = fig.add_axes([0.74, 0.12, 0.10, 0.72])
    ax.set_title("Net sales 2025")
    ax.set_xlim(0, area[2025].max() * 1.45)
    ax.set_ylim(-0.6, len(area) - 0.4)
    for i, v in enumerate(area[2025]):
        bar(ax, 0, v, i - 0.22, i + 0.22, BLUE, horizontal=True)
        ax.text(v + area[2025].max() * 0.04, i, compact(v), va="center", fontsize=8.5)
    ax.set_yticks(range(len(area)), area.index)
    ax.set_xticks([])
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)

    generic = s[s.year == 2025].groupby("therapy_area").apply(
        lambda g: g.loc[g.is_generic == "Yes", "units"].sum() / g.units.sum(), include_groups=False)
    medicines = set(t["dim_product"].loc[t["dim_product"].product_group.isin(["OTC", "Rx"]), "therapy_area"])
    for x, title in ((0.86, "Growth"), (0.925, "Generics")):
        ax = fig.add_axes([x, 0.12, 0.06, 0.72])
        ax.set_title(title)
        ax.set_xlim(0, 1)
        ax.set_ylim(-0.6, len(area) - 0.4)
        ax.axis("off")
        for i, name in enumerate(area.index):
            if title == "Growth":
                ax.text(0.0, i, f"{area.at[name, 'growth']:+.1%}", va="center", fontsize=8.5)
            else:
                ax.text(0.0, i, f"{generic[name]:.0%}" if name in medicines else "n/a", va="center", fontsize=8.5,
                        color=INK_2)
    fig.text(0.74, 0.07, "Growth: 2025 on 2024, all pharmacies. Generics: share of units sold.", fontsize=8,
             color=INK_2)
    fig.savefig(out, dpi=DPI)
    plt.close(fig)


# ------------------------------------------------------------------ page 3
def traffic(t, out):
    r = t["fact_receipts_hour"].merge(t["dim_pharmacy"], on="pharmacy_code")
    r = r.merge(t["dim_date"][["date_key", "weekday_no"]], on="date_key")
    r = r[year_of(r) == 2025]
    fig = page("When customers come", "Receipts by weekday and hour, 2025. Each map is one kind of site; "
               "a cell is its share of that site type's weekly receipts.", "Year: 2025    City: All")

    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    hours = range(7, 23)
    maps = {}
    for site in ("HOSPITAL", "METRO", "STREET", "MALL"):
        grid = r[r.site_type == site].pivot_table(index="weekday_no", columns="hour", values="receipts", aggfunc="sum")
        grid = grid.reindex(index=range(1, 8), columns=hours)
        maps[site] = grid / grid.sum().sum()
    vmax = max(m.max().max() for m in maps.values())
    titles = {"HOSPITAL": "Hospital pharmacies (2)", "METRO": "Metro (1)", "STREET": "Street (6)", "MALL": "Mall (1)"}
    for n, (site, grid) in enumerate(maps.items()):
        ax = fig.add_axes([0.05 + (n % 2) * 0.33, 0.50 - (n // 2) * 0.39, 0.29, 0.30])
        ax.set_title(titles[site])
        masked = np.ma.masked_invalid(grid.values)
        img = ax.imshow(masked, cmap=SEQUENTIAL, vmin=0, vmax=vmax, aspect="auto")
        ax.set_facecolor("#f4f4f4")
        ax.set_yticks(range(7), days)
        ax.set_xticks(range(0, 16, 2), [f"{h:02d}" for h in hours][::2])
        ax.set_xticks(np.arange(-0.5, 16), minor=True)
        ax.set_yticks(np.arange(-0.5, 7), minor=True)
        ax.grid(which="minor", color=SURFACE, linewidth=1.5)
        ax.tick_params(which="minor", length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    bar_ax = fig.add_axes([0.05, 0.045, 0.2, 0.015])
    cb = fig.colorbar(img, cax=bar_ax, orientation="horizontal", format=lambda v, _: f"{v:.1%}")
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=INK_2)
    fig.text(0.26, 0.048, "Share of the week's receipts. Grey: closed.", fontsize=8, color=INK_2)

    rr = t["fact_receipts_hour"]
    month = rr.groupby(rr.date_key // 100).agg(receipts=("receipts", "sum"), loyal=("loyalty_receipts", "sum"))
    share = month.loyal / month.receipts
    ax = fig.add_axes([0.73, 0.50, 0.24, 0.30])
    ax.set_title("Receipts with a loyalty card")
    x = np.arange(len(share))
    ax.plot(x, share.values * 100, color=BLUE, linewidth=2, solid_capstyle="round")
    ax.scatter([x[-1]], [share.values[-1] * 100], s=40, color=BLUE, edgecolor=SURFACE, linewidth=2, zorder=3)
    ax.annotate(f"{share.values[-1]:.0%}", (x[-1], share.values[-1] * 100), xytext=(8, 0),
                textcoords="offset points", va="center", fontsize=9)
    ax.set_xticks([0, 6, 12, 18, 23], ["Jan 24", "Jul 24", "Jan 25", "Jul 25", "Dec 25"])
    ax.set_ylim(0, 50)
    ax.set_xlim(-1.5, len(share) + 1.5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    tidy(ax, "y")

    basket = (t["fact_sales_day"].assign(year=lambda d: year_of(d)).groupby(["pharmacy_code", "year"]).net_amount.sum()
              / rr.assign(year=year_of(rr)).groupby(["pharmacy_code", "year"]).receipts.sum()).unstack()[2025]
    names = t["dim_pharmacy"].set_index("pharmacy_code").pharmacy_name.str.replace("Melhem ", "")
    basket = basket.sort_values()
    ax = fig.add_axes([0.80, 0.08, 0.13, 0.30])
    ax.set_title("Average basket, 2025 (AZN)")
    ax.set_xlim(0, basket.max() * 1.3)
    ax.set_ylim(-0.6, len(basket) - 0.4)
    for i, v in enumerate(basket):
        bar(ax, 0, v, i - 0.3, i + 0.3, BLUE, horizontal=True)
        ax.text(v + basket.max() * 0.04, i, f"{v:.1f}", va="center", fontsize=8)
    ax.set_yticks(range(len(basket)), names[basket.index], fontsize=8)
    ax.set_xticks([])
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    fig.savefig(out, dpi=DPI)
    plt.close(fig)


# ------------------------------------------------------------------ page 4
def stock(t, out):
    fig = page("Stock and expiry", "Write-offs by month, stock cover at the end of 2025, and the slow movers.",
               "Year: 2024-2025    City: All")
    w = t["fact_writeoff"]
    by_month = w.groupby([w.date_key // 100, "reason"]).cost_amount.sum().unstack(fill_value=0)
    by_month = by_month.reindex(columns=["EXPIRED", "DAMAGED", "RECALL"], fill_value=0)
    months = sorted(set(t["dim_date"].date_key // 100))
    by_month = by_month.reindex(months, fill_value=0)

    ax = fig.add_axes([0.05, 0.12, 0.50, 0.68])
    ax.set_title("Write-offs at cost, by month and reason (AZN)")
    ax.set_xlim(-0.7, len(months) - 0.3)
    ax.set_ylim(0, by_month.sum(axis=1).max() * 1.2)
    colors = {"EXPIRED": BLUE, "DAMAGED": ORANGE, "RECALL": AQUA}
    gap = 2 * PX * np.diff(ax.get_ylim())[0] / ax.bbox.height
    for i, month in enumerate(months):
        base = 0.0
        parts = [(reason, by_month.at[month, reason]) for reason in colors if by_month.at[month, reason] > 0]
        for k, (reason, value) in enumerate(parts):
            top = base + value
            last = k == len(parts) - 1
            if last:
                bar(ax, i - 0.3, i + 0.3, base, top, colors[reason], horizontal=False)
            else:
                ax.add_patch(plt.Rectangle((i - 0.3, base), 0.6, max(value - gap, 0), color=colors[reason], lw=0))
            base = top
    labels = [f"{MONTHS[m % 100 - 1]}\n{m // 100}" if m % 100 in (1, 7) else MONTHS[m % 100 - 1][0] for m in months]
    ax.set_xticks(range(len(months)), labels, fontsize=8)
    ax.yaxis.set_major_formatter(compact)
    tidy(ax, "y")
    recall_month = months.index(202503)
    recall_top = by_month.loc[202503].sum()
    ax.annotate(f"Bronxil syrup recall\n{by_month.at[202503, 'RECALL']:,.0f} AZN", (recall_month, recall_top),
                xytext=(recall_month - 3.5, recall_top * 1.08), fontsize=8, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK_2, linewidth=0.6))
    for n, (reason, color) in enumerate(colors.items()):
        fig.text(0.05 + n * 0.09, 0.055, "■", color=color, fontsize=11, va="center")
        fig.text(0.062 + n * 0.09, 0.055, reason.lower(), color=INK_2, fontsize=8.5, va="center")

    st = t["fact_stock_month"].merge(t["dim_product"], on="sku")
    closing = st[st.date_key == 20251231]
    cost_2025 = t["fact_sales_day"].merge(t["dim_product"], on="sku")
    cost_2025 = cost_2025[year_of(cost_2025) == 2025].groupby("therapy_area").cost_amount.sum() / 365
    cover = (closing.groupby("therapy_area").on_hand_cost.sum() / cost_2025).sort_values()
    ax = fig.add_axes([0.70, 0.47, 0.12, 0.33])
    ax.set_title("Days of cover, 31 Dec 2025")
    ax.set_xlim(0, cover.max() * 1.3)
    ax.set_ylim(-0.6, len(cover) - 0.4)
    for i, v in enumerate(cover):
        bar(ax, 0, v, i - 0.3, i + 0.3, BLUE, horizontal=True)
        ax.text(v + cover.max() * 0.04, i, f"{v:.0f}", va="center", fontsize=8)
    ax.set_yticks(range(len(cover)), cover.index, fontsize=8)
    ax.set_xticks([])
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)

    slow = closing.groupby(["product_name", "therapy_area"])[["on_hand_units", "expiring_90d_units"]].sum()
    slow["share"] = slow.expiring_90d_units / slow.on_hand_units
    slow = slow[slow.on_hand_units >= 20].sort_values("share", ascending=False).head(8).reset_index()
    ax = fig.add_axes([0.62, 0.08, 0.35, 0.30])
    ax.set_title("Slow movers: stock expiring within 90 days, 31 Dec 2025")
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(len(slow) + 0.5, -1)
    for col, (x, head) in enumerate([(0, "Product"), (0.46, "Therapy area"), (0.76, "On hand"), (0.9, "Expiring")]):
        ax.text(x, -0.5, head, fontsize=8, color=INK_2, ha="right" if col >= 2 else "left")
    for i, row in slow.iterrows():
        ax.text(0, i + 0.5, row.product_name, fontsize=8.5)
        ax.text(0.46, i + 0.5, row.therapy_area, fontsize=8.5, color=INK_2)
        ax.text(0.76, i + 0.5, f"{row.on_hand_units:,}", fontsize=8.5, ha="right")
        ax.text(0.9, i + 0.5, f"{row.share:.0%}", fontsize=8.5, ha="right")
        ax.axhline(i + 0.95, color=GRID, linewidth=0.6)
    fig.savefig(out, dpi=DPI)
    plt.close(fig)


def main():
    t = expected_values.load()
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    for name, draw in (("1_overview", overview), ("2_therapy_areas", assortment), ("3_traffic", traffic),
                       ("4_stock", stock)):
        draw(t, docs / f"preview_{name}.png")
        print("wrote", f"docs/preview_{name}.png")


if __name__ == "__main__":
    main()
