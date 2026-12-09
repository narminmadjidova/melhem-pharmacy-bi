"""
Synthetic data for the Melhem pharmacy chain, 2024-2025.

Ten pharmacies (two opened during 2024), about 150 products in twelve
therapy areas. What the data is meant to show:

  * seasons: cold & flu in winter, allergy in spring, sun care in summer,
    vitamins in autumn, digestive products around Novruz and New Year;
  * a 4.5 % list-price rise on 1 January 2025 and real growth on top of it;
  * hospital pharmacies busy on weekdays, mall pharmacies at weekends and evenings;
  * slow movers that expire on the shelf, and a cough-syrup recall in March 2025;
  * loyalty-card use growing over the two years.

Writes data/*.csv. Standard library only.

    python generator/make_pharmacy_data.py                    # seed 2025, into data/
    python generator/make_pharmacy_data.py --seed 7 --out /tmp/other
"""
import argparse
import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
FIRST, LAST = date(2024, 1, 1), date(2025, 12, 31)
PRICE_RISE_2025 = 1.045
RECALL_DAY, RECALL_SKU_NAME = date(2025, 3, 12), "Bronxil syrup 100 ml"

PHARMACIES = [
    # code, name, city, district, site type, floor m2, opened
    ("BK-NSM", "Melhem Nasimi", "Baku", "Nasimi", "STREET", 96, date(2016, 4, 1)),
    ("BK-YSM", "Melhem Yasamal", "Baku", "Yasamal", "STREET", 74, date(2018, 9, 15)),
    ("BK-NRM", "Melhem Narimanov Metro", "Baku", "Narimanov", "METRO", 48, date(2019, 2, 1)),
    ("BK-CTY", "Melhem City Mall", "Baku", "Khatai", "MALL", 132, date(2020, 11, 20)),
    ("BK-CLN", "Melhem Central Clinic", "Baku", "Sabail", "HOSPITAL", 58, date(2017, 6, 1)),
    ("BK-BNQ", "Melhem Binagadi", "Baku", "Binagadi", "STREET", 81, date(2024, 5, 15)),
    ("SM-MRK", "Melhem Sumgait Centre", "Sumgait", "Centre", "STREET", 88, date(2021, 3, 1)),
    ("GN-NZM", "Melhem Ganja Nizami", "Ganja", "Nizami", "STREET", 92, date(2019, 10, 1)),
    ("GN-HSP", "Melhem Ganja Hospital", "Ganja", "Kapaz", "HOSPITAL", 52, date(2022, 1, 10)),
    ("MN-PRK", "Melhem Mingachevir", "Mingachevir", "Centre", "STREET", 70, date(2024, 9, 2)),
]
SITE_FACTOR = {"STREET": 1.0, "METRO": 0.85, "MALL": 1.35, "HOSPITAL": 0.9}
CITY_FACTOR = {"Baku": 1.0, "Sumgait": 0.8, "Ganja": 0.75, "Mingachevir": 0.6}
# weekday multipliers Mon..Sun
WEEKDAY = {"STREET": [1.0, 1.0, 1.0, 1.0, 1.05, 0.95, 0.75], "METRO": [1.15, 1.15, 1.1, 1.1, 1.1, 0.6, 0.45],
           "MALL": [0.8, 0.8, 0.85, 0.85, 1.05, 1.45, 1.4], "HOSPITAL": [1.25, 1.2, 1.2, 1.15, 1.1, 0.55, 0.35]}
# share of the day's receipts per opening hour
HOURS = {"STREET": range(8, 23), "METRO": range(7, 22), "MALL": range(10, 23), "HOSPITAL": range(8, 20)}
HOUR_SHAPE = {"STREET": {9: 1.2, 10: 1.2, 18: 1.6, 19: 1.7, 20: 1.4}, "METRO": {7: 1.4, 8: 2.2, 9: 1.3, 17: 1.6, 18: 2.2, 19: 1.8},
              "MALL": {13: 1.2, 17: 1.4, 18: 1.6, 19: 1.8, 20: 1.6}, "HOSPITAL": {9: 1.6, 10: 1.8, 11: 1.7, 12: 1.4, 14: 1.3}}

# therapy area -> (group, typical price AZN, rx only, monthly season multipliers Jan..Dec)
AREAS = {
    "Pain & Fever":       ("OTC", (3, 9),   False, [1.3, 1.2, 1.0, 0.9, 0.9, 0.9, 0.9, 0.9, 1.0, 1.1, 1.2, 1.3]),
    "Cold & Flu":         ("OTC", (5, 16),  False, [2.2, 2.0, 1.3, 0.7, 0.4, 0.3, 0.3, 0.3, 0.7, 1.2, 1.8, 2.3]),
    "Allergy":            ("OTC", (6, 18),  False, [0.5, 0.5, 0.9, 1.9, 2.3, 1.7, 1.0, 0.9, 1.0, 0.7, 0.5, 0.5]),
    "Antibiotics":        ("Rx",  (8, 28),  True,  [1.5, 1.4, 1.1, 0.9, 0.8, 0.7, 0.7, 0.7, 0.9, 1.1, 1.3, 1.5]),
    "Cardiovascular":     ("Rx",  (7, 35),  True,  [1.0] * 12),
    "Diabetes":           ("Rx",  (12, 60), True,  [1.0] * 12),
    "Digestive":          ("OTC", (4, 14),  False, [1.5, 0.9, 1.4, 1.1, 0.9, 1.0, 1.1, 1.1, 0.9, 0.9, 0.9, 1.3]),
    "Vitamins":           ("OTC", (9, 32),  False, [1.1, 1.3, 1.0, 0.8, 0.7, 0.6, 0.6, 0.7, 1.3, 1.5, 1.5, 1.2]),
    "Skin & Sun Care":    ("OTC", (7, 30),  False, [0.6, 0.6, 0.7, 0.9, 1.3, 2.0, 2.4, 2.2, 1.1, 0.7, 0.6, 0.6]),
    "Mother & Baby":      ("OTC", (6, 25),  False, [1.0] * 12),
    "Medical Devices":    ("Device", (12, 95), False, [1.2, 1.0, 1.0, 0.9, 0.9, 0.9, 0.9, 0.9, 1.0, 1.0, 1.1, 1.3]),
    "Personal Care":      ("Non-pharma", (3, 15), False, [1.0] * 12),
}
# name parts per therapy area: stems, endings, pack forms
NAMING = {
    "Pain & Fever":    (["Para", "Ibu", "Analg", "Febri", "Dolo"], ["flex", "min", "cid", "nor"],
                        ["tab N10", "tab N20", "effervescent N10", "syrup 100 ml", "gel 50 g"]),
    "Cold & Flu":      (["Bronx", "Tuss", "Rino", "Nazo", "Grip"], ["il", "ex", "olin", "fen"],
                        ["syrup 100 ml", "spray 15 ml", "drops 10 ml", "sachet N10", "lozenges N24"]),
    "Allergy":         (["Aller", "Histo", "Loran", "Cetri"], ["gen", "tin", "zin", "dal"],
                        ["tab N10", "tab N30", "drops 20 ml", "nasal spray 10 ml"]),
    "Antibiotics":     (["Amox", "Cefa", "Azi", "Klar", "Doksi"], ["cil", "lin", "mid", "trin"],
                        ["caps N16", "tab N6", "tab N14", "susp 100 ml"]),
    "Cardiovascular":  (["Kardo", "Lizo", "Amlo", "Bisop", "Valsa"], ["pril", "dipin", "lol", "tan"],
                        ["tab N28", "tab N30", "tab N56"]),
    "Diabetes":        (["Gluko", "Metfo", "Glime", "Diabe"], ["form", "pirid", "ton", "nil"],
                        ["tab N30", "tab N60", "pen 3 ml"]),
    "Digestive":       (["Gastro", "Lacto", "Omep", "Enzi", "Panto"], ["zol", "flor", "mal", "fit"],
                        ["caps N14", "caps N28", "sachet N10", "tab N20"]),
    "Vitamins":        (["Vita", "Magne", "Zinko", "Ferro", "Kalci", "Omeg"], ["vit", "plus", "max", "forte"],
                        ["caps N30", "caps N60", "effervescent N20", "tab N30", "drops 30 ml"]),
    "Skin & Sun Care": (["Derma", "Solar", "Hidra", "Panta"], ["sol", "vel", "derm", "lux"],
                        ["cream 50 ml", "gel 30 g", "SPF50 lotion 200 ml", "ointment 25 g"]),
    "Mother & Baby":   (["Bebi", "Mama", "Neona", "Kidi"], ["kid", "mil", "san", "vit"],
                        ["drops 15 ml", "cream 100 ml", "syrup 150 ml", "tab N30"]),
    "Personal Care":   (["Denta", "Aqua", "Flora", "Puro"], ["fresh", "mint", "soft", "care"],
                        ["toothpaste 75 ml", "mouthwash 250 ml", "hand gel 100 ml", "shampoo 200 ml"]),
}
NOVRUZ = {date(2024, 3, 20) + timedelta(days=i) for i in range(5)} | {date(2025, 3, 20) + timedelta(days=i) for i in range(5)}


def poisson(rng, lam):
    if lam <= 0:
        return 0
    if lam > 30:                      # normal approximation for busy cases
        return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def make_products(rng):
    products, used, sku = [], set(), 40100
    counts = {"Pain & Fever": 16, "Cold & Flu": 18, "Allergy": 10, "Antibiotics": 14, "Cardiovascular": 14,
              "Diabetes": 8, "Digestive": 12, "Vitamins": 16, "Skin & Sun Care": 14, "Mother & Baby": 10,
              "Medical Devices": 8, "Personal Care": 12}
    used.add(RECALL_SKU_NAME)
    for area, n in counts.items():
        group, (low, high), rx_only, _ = AREAS[area]
        for i in range(n):
            if area == "Cold & Flu" and i == 0:
                name = RECALL_SKU_NAME
            else:
                while True:
                    if area == "Medical Devices":
                        name = f"{rng.choice(['Termo', 'Tono', 'Neb', 'Gluko'])}{rng.choice(['Check', 'Pro', 'Easy'])} " \
                               f"{rng.choice(['digital', 'compact', 'home'])}"
                    else:
                        stems, endings, forms = NAMING[area]
                        name = f"{rng.choice(stems)}{rng.choice(endings)} {rng.choice(forms)}"
                    if name not in used:
                        used.add(name)
                        break
            sku += rng.choice([1, 2, 3])
            price = round(rng.uniform(low, high), 1) - 0.01 if group != "Device" else round(rng.uniform(low, high)) - 0.01
            generic = group in ("OTC", "Rx") and rng.random() < 0.45
            if generic:
                price = round(price * 0.7, 1) - 0.01
            products.append(dict(
                sku=sku, product_name=name, therapy_area=area, product_group=group,
                brand=name.split()[0], is_generic="Yes" if generic else "No", rx_only="Yes" if rx_only else "No",
                list_price_2024=round(price, 2),
                unit_cost_2024=round(price * rng.uniform(0.6, 0.76), 2),
                _popularity=rng.lognormvariate(0, 0.8) * (1.5 if generic else 1.0) * (0.5 if group == "Device" else 1.0),
                _slow=rng.random() < 0.12,
            ))
    return products


def make(seed):
    rng = random.Random(seed)
    products = make_products(rng)
    by_name = {p["product_name"]: p for p in products}
    recall_sku = by_name[RECALL_SKU_NAME]["sku"]

    pharmacies = []
    for code, name, city, district, site, area_m2, opened in PHARMACIES:
        pharmacies.append(dict(pharmacy_code=code, pharmacy_name=name, city=city, district=district, site_type=site,
                               floor_area_m2=area_m2, opened_on=opened,
                               like_for_like_2025="Yes" if opened <= date(2024, 1, 1) else "No",
                               _size=rng.uniform(0.85, 1.2) * SITE_FACTOR[site] * CITY_FACTOR[city]))

    # a few products are listed only in Baku, devices mostly in bigger shops
    assortment = {}
    for ph in pharmacies:
        keep = []
        for p in products:
            if p["product_group"] == "Device" and ph["site_type"] in ("METRO",) and rng.random() < 0.7:
                continue
            if ph["city"] != "Baku" and rng.random() < 0.12:
                continue
            keep.append(p)
        assortment[ph["pharmacy_code"]] = keep

    dates, d = [], FIRST
    while d <= LAST:
        dates.append(d)
        d += timedelta(days=1)

    sales, receipts_hour = [], []
    daily_units = {}          # (pharmacy, sku) -> list of (date, units) for stock and write-offs
    for ph in pharmacies:
        code, site = ph["pharmacy_code"], ph["site_type"]
        for day in dates:
            if day < ph["opened_on"]:
                continue
            age_days = (day - ph["opened_on"]).days
            ramp = min(1.0, 0.45 + age_days / 300)                 # new shops take time to build traffic
            growth = 1 + 0.06 * (day - FIRST).days / 365            # real growth, about 6 % a year
            year_price = PRICE_RISE_2025 if day.year == 2025 else 1.0
            dow = WEEKDAY[site][day.weekday()]
            holiday = 0.55 if day in NOVRUZ or (day.month == 1 and day.day <= 2) else 1.0
            loyalty_share = 0.22 + 0.18 * (day - FIRST).days / 730
            day_units = day_net = 0
            for p in assortment[code]:
                season = AREAS[p["therapy_area"]][3][day.month - 1]
                if p["therapy_area"] == "Digestive" and (day in NOVRUZ or (day.month == 1 and day.day <= 7)):
                    season *= 1.8
                if p["sku"] == recall_sku and day >= RECALL_DAY:
                    continue                                        # pulled from the shelves
                if p["therapy_area"] in ("Antibiotics", "Cardiovascular", "Diabetes") and site == "HOSPITAL":
                    season *= 1.8
                lam = 0.9 * p["_popularity"] * ph["_size"] * ramp * growth * dow * holiday * season
                if p["_slow"]:
                    lam *= 0.25
                units = poisson(rng, lam)
                if not units:
                    continue
                price = round(p["list_price_2024"] * year_price, 2)
                gross = round(units * price, 2)
                promo = (day.month + p["sku"]) % 9 == 0                 # rotating monthly promotions
                discount = round(gross * (0.12 if promo else 0) + gross * loyalty_share * 0.03, 2)
                cost = round(units * p["unit_cost_2024"] * (1.03 if day.year == 2025 else 1.0), 2)
                sales.append(dict(date_key=int(day.strftime("%Y%m%d")), pharmacy_code=code, sku=p["sku"],
                                  units=units, gross_amount=gross, discount_amount=discount,
                                  net_amount=round(gross - discount, 2), cost_amount=cost))
                daily_units.setdefault((code, p["sku"]), []).append((day, units))
                day_units += units
                day_net += gross - discount
            if not day_units:
                continue
            # receipts: about 1.7 items each, spread over the opening hours
            receipts = max(1, round(day_units / rng.uniform(1.55, 1.85)))
            hours = list(HOURS[site])
            weights = [HOUR_SHAPE[site].get(h, 1.0) * (1.25 if site == "MALL" and day.weekday() >= 5 and h >= 17 else 1.0)
                       for h in hours]
            spread = [0] * len(hours)
            for _ in range(receipts):
                spread[rng.choices(range(len(hours)), weights=weights)[0]] += 1
            for h, n in zip(hours, spread):
                if n:
                    loyal = sum(1 for _ in range(n) if rng.random() < loyalty_share)
                    receipts_hour.append(dict(date_key=int(day.strftime("%Y%m%d")), pharmacy_code=code, hour=h,
                                              receipts=n, loyalty_receipts=loyal))

    # month-end stock, expiry and write-offs
    month_ends = [d for d in dates if (d + timedelta(days=1)).day == 1]
    products_by_sku = {p["sku"]: p for p in products}
    stock, writeoffs = [], []
    for (code, sku), history in daily_units.items():
        p = products_by_sku[sku]
        opened = next(ph["opened_on"] for ph in pharmacies if ph["pharmacy_code"] == code)
        per_month = {}
        for day, units in history:
            per_month[(day.year, day.month)] = per_month.get((day.year, day.month), 0) + units
        # 31 Dec 2023 is not in the data, but what was about to expire then is written off in January
        for me in [FIRST - timedelta(days=1)] + month_ends:
            if me < opened:
                continue
            in_data = me >= FIRST
            month = (me.year, me.month) if in_data else (FIRST.year, FIRST.month)
            avg_daily = per_month.get(month, 0) / me.day
            if sku == recall_sku and me >= RECALL_DAY:
                continue
            cover_days = rng.uniform(25, 55) * (2.6 if p["_slow"] else 1.0)
            on_hand = max(1 if not p["_slow"] else 2, round(avg_daily * cover_days))
            expiring = round(on_hand * (rng.uniform(0.15, 0.4) if p["_slow"] else rng.uniform(0, 0.03)))
            unit_cost = p["unit_cost_2024"] * (1.03 if me.year == 2025 else 1.0)
            if in_data:
                stock.append(dict(date_key=int(me.strftime("%Y%m%d")), pharmacy_code=code, sku=sku,
                                  on_hand_units=on_hand, on_hand_cost=round(on_hand * unit_cost, 2),
                                  expiring_90d_units=expiring))
            # part of what was about to expire is destroyed during the next month
            if expiring and rng.random() < 0.55:
                units = max(1, round(expiring * rng.uniform(0.2, 0.5)))
                wday = me + timedelta(days=rng.randint(3, 25))
                if wday <= LAST:
                    writeoffs.append(dict(date_key=int(wday.strftime("%Y%m%d")), pharmacy_code=code, sku=sku,
                                          reason="EXPIRED", units=units, cost_amount=round(units * unit_cost, 2)))
            if in_data and rng.random() < 0.015:
                units = rng.randint(1, 3)
                wday = max(opened, me - timedelta(days=rng.randint(0, 27)))
                writeoffs.append(dict(date_key=int(wday.strftime("%Y%m%d")), pharmacy_code=code, sku=sku,
                                      reason="DAMAGED", units=units, cost_amount=round(units * unit_cost, 2)))
    # the recall: every pharmacy sends back what it holds
    feb_end = 20250228
    for row in [s for s in stock if s["sku"] == recall_sku and s["date_key"] == feb_end]:
        units = row["on_hand_units"] + rng.randint(0, 3)
        writeoffs.append(dict(date_key=int(RECALL_DAY.strftime("%Y%m%d")), pharmacy_code=row["pharmacy_code"],
                              sku=recall_sku, reason="RECALL", units=units,
                              cost_amount=round(units * products_by_sku[recall_sku]["unit_cost_2024"] * 1.03, 2)))

    # Monthly targets. 2025: last year's month times a growth ask that differs per pharmacy.
    # 2024 (no 2023 data here) and months of a shop's first year: a plan figure set near the outcome.
    actual = {}
    for s in sales:
        key = (s["pharmacy_code"], s["date_key"] // 100)
        actual[key] = actual.get(key, 0) + s["net_amount"]
    targets = []
    for ph in pharmacies:
        ask = rng.uniform(1.05, 1.14)
        for y in (2024, 2025):
            for m in range(1, 13):
                if date(y, m, 1) < ph["opened_on"].replace(day=1):
                    continue
                ly = actual.get((ph["pharmacy_code"], (y - 1) * 100 + m))
                this = actual.get((ph["pharmacy_code"], y * 100 + m), 0)
                if ly and ly > 0.6 * this:
                    target = ly * ask * rng.uniform(0.97, 1.03)
                else:
                    target = this * rng.uniform(0.92, 1.1)          # plan set by hand
                targets.append(dict(date_key=y * 10000 + m * 100 + 1, pharmacy_code=ph["pharmacy_code"],
                                    net_sales_target=round(target, -2)))

    calendar = []
    month_names = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                   "October", "November", "December"]
    for day in dates:
        iso = day.isocalendar()
        calendar.append(dict(date_key=int(day.strftime("%Y%m%d")), date=day, year=day.year, quarter=f"Q{(day.month - 1) // 3 + 1}",
                             month_no=day.month, month_label=month_names[day.month - 1], month_start=day.replace(day=1),
                             iso_week=iso[1], weekday_no=iso[2], weekday_name=day.strftime("%A"),
                             weekend_day="Yes" if iso[2] >= 6 else "No",
                             is_public_holiday="Yes" if day in NOVRUZ or (day.month == 1 and day.day <= 2) else "No"))

    for p in products:
        p["list_price_2025"] = round(p["list_price_2024"] * PRICE_RISE_2025, 2)
    return dict(dim_date=calendar, dim_pharmacy=pharmacies, dim_product=products, fact_sales_day=sales,
                fact_receipts_hour=receipts_hour, fact_stock_month=stock, fact_writeoff=writeoffs,
                fact_target_month=targets)


COLUMNS = {
    "dim_date": ["date_key", "date", "year", "quarter", "month_no", "month_label", "month_start", "iso_week",
                 "weekday_no", "weekday_name", "weekend_day", "is_public_holiday"],
    "dim_pharmacy": ["pharmacy_code", "pharmacy_name", "city", "district", "site_type", "floor_area_m2", "opened_on",
                     "like_for_like_2025"],
    "dim_product": ["sku", "product_name", "therapy_area", "product_group", "brand", "is_generic", "rx_only",
                    "list_price_2024", "list_price_2025", "unit_cost_2024"],
    "fact_sales_day": ["date_key", "pharmacy_code", "sku", "units", "gross_amount", "discount_amount", "net_amount",
                       "cost_amount"],
    "fact_receipts_hour": ["date_key", "pharmacy_code", "hour", "receipts", "loyalty_receipts"],
    "fact_stock_month": ["date_key", "pharmacy_code", "sku", "on_hand_units", "on_hand_cost", "expiring_90d_units"],
    "fact_writeoff": ["date_key", "pharmacy_code", "sku", "reason", "units", "cost_amount"],
    "fact_target_month": ["date_key", "pharmacy_code", "net_sales_target"],
}


def write_csv(tables, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        rows = sorted(rows, key=lambda r: tuple(str(r[c]) for c in COLUMNS[name][:4]))
        with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=COLUMNS[name], extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description="Generate the Melhem pharmacy data set")
    ap.add_argument("--seed", type=int, default=2025)
    ap.add_argument("--out", type=Path, default=DATA, help="output folder (default: data/)")
    args = ap.parse_args()
    tables = make(args.seed)
    write_csv(tables, args.out)
    print(", ".join(f"{k}={len(v)}" for k, v in tables.items()))


if __name__ == "__main__":
    main()
