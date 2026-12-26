import json
import pandas as pd
import numpy as np

# 1. LOAD DATA
orders_raw = pd.read_csv("orders.csv", low_memory=False)
customers = pd.read_csv("customers.csv")
stores = pd.read_csv("stores.csv")
riders = pd.read_csv("riders.csv")
exp = pd.read_csv("experiment_assignment.csv")
rider_cost = pd.read_csv("cost_rider_by_hour.csv")

with open("cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

print("=== 0. RAW DATA AUDIT ===")
print(f"Raw orders shape: {orders_raw.shape}")
print("\nUnique source_system values:\n", orders_raw["source_system"].value_counts(dropna=False))
print("\nUnique status values:\n", orders_raw["status"].value_counts(dropna=False))
print("\nUnique is_test values:\n", orders_raw["is_test"].value_counts(dropna=False))
print("\nUnique raw city values:\n", orders_raw["city"].value_counts(dropna=False))

# Q11: Check raw rows stamped in UTC
is_utc_str = orders_raw["created_at"].astype(str).str.strip().str.endswith("Z")
is_utc_sys = orders_raw["source_system"].astype(str).str.lower().eq("legacy_pos")
print(f"\nUTC check -> ends with 'Z': {is_utc_str.sum():,} | source_system=='legacy_pos': {is_utc_sys.sum():,}")
q11_utc_rows = int(is_utc_str.sum())

# 2. CLEAN TIMESTAMPS -> CONVERT ALL TO IST (naive IST datetime)
orders = orders_raw.copy()
created_str = orders["created_at"].astype(str).str.strip()

# Parse UTC rows (ending in Z) and convert to IST (+05:30)
dt_utc = pd.to_datetime(created_str[is_utc_str], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
# Parse IST rows
dt_ist = pd.to_datetime(created_str[~is_utc_str])

orders["created_at_ist"] = pd.NaT
orders.loc[is_utc_str, "created_at_ist"] = dt_utc
orders.loc[~is_utc_str, "created_at_ist"] = dt_ist

# 3. STANDARDIZE CITY SPELLINGS
def clean_city(c):
    if pd.isna(c):
        return c
    s = str(c).strip().lower()
    if s in ["bengaluru", "bangalore", "blr", "bengalooru"]:
        return "Bengaluru"
    if s in ["mumbai", "bombay", "mum"]:
        return "Mumbai"
    if s in ["delhi", "new delhi", "del", "ncr"]:
        return "Delhi"
    if s in ["gurugram", "gurgaon", "ggn"]:
        return "Gurugram"
    if s in ["hyderabad", "hyd"]:
        return "Hyderabad"
    if s in ["pune", "pnq"]:
        return "Pune"
    return str(c).strip().title()

orders["city_clean"] = orders["city"].apply(clean_city)
print("\nUnique cleaned city values:\n", orders["city_clean"].value_counts(dropna=False))

# 4. CHECK & REMOVE DUPLICATES + TEST ORDERS
# First check exact duplicates across the whole table
exact_dups = orders.duplicated().sum()
# Check duplicates on (order_id, status)
id_status_dups = orders.duplicated(subset=["order_id", "status"]).sum()
print(f"\nExact duplicate rows: {exact_dups:,}")
print(f"Duplicate (order_id, status) rows: {id_status_dups:,}")

# Drop exact duplicate rows (keep first)
orders_dedup = orders.drop_duplicates(keep="first").copy()
# If any duplicate (order_id, status) remain, drop them too
remaining_id_dups = orders_dedup.duplicated(subset=["order_id", "status"]).sum()
if remaining_id_dups > 0:
    orders_dedup = orders_dedup.drop_duplicates(subset=["order_id", "status"], keep="first").copy()

q10_dups_removed = len(orders) - len(orders_dedup)

# Remove test orders
test_count = orders_dedup["is_test"].fillna(False).astype(bool).sum()
print(f"Test orders removed: {test_count:,}")
orders_clean = orders_dedup[~orders_dedup["is_test"].fillna(False).astype(bool)].copy()

# Time flags
launch_dt = pd.Timestamp("2026-09-28 00:00:00")
orders_clean["hour_ist"] = orders_clean["created_at_ist"].dt.hour
orders_clean["date_ist"] = orders_clean["created_at_ist"].dt.date
orders_clean["is_night"] = orders_clean["hour_ist"].between(0, 3)  # 00:00 to 03:59:59 IST
orders_clean["since_launch"] = orders_clean["created_at_ist"] >= launch_dt

# Split delivered vs refunded
delivered = orders_clean[orders_clean["status"] == "DELIVERED"].copy()
refunds = orders_clean[orders_clean["status"] == "REFUNDED"].copy()

# Aggregate refunds per order_id (gmv on REFUNDED rows is negative)
refunds["order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
refund_by_order = refunds.groupby("order_id", as_index=False)["gmv"].sum().rename(columns={"gmv": "refund_gmv_neg"})
delivered = delivered.merge(refund_by_order, on="order_id", how="left")
delivered["refund_gmv_neg"] = delivered["refund_gmv_neg"].fillna(0.0)
delivered["refund_gmv_abs"] = -delivered["refund_gmv_neg"]
delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv_neg"]  # gmv - abs(refund)

# Merge rider cost by hour
delivered = delivered.merge(rider_cost.rename(columns={"hour": "hour_ist"}), on="hour_ist", how="left")

# Net revenue & costs from cost_sheet.json
gm_pct = cost_sheet["gross_margin_on_goods"]          # 0.22
pkg_cost = cost_sheet["packaging_cost_per_order"]     # 7.0
night_store_cost_per_night = cost_sheet["night_store_cost_per_store_per_night_inr"]  # 2300.0

delivered["net_revenue"] = gm_pct * (delivered["gmv"] - delivered["discount"]) + delivered["delivery_fee"]
delivered["base_cm"] = delivered["net_revenue"] - delivered["rider_cost_per_order"] - pkg_cost

# Since launch subset
sl = delivered[delivered["since_launch"]].copy()
sl_night = sl[sl["is_night"]].copy()
sl_day = sl[~sl["is_night"]].copy()

# Night store fixed cost including zero-order store-nights
min_date = launch_dt.date()
max_date = sl["date_ist"].max()
all_nights = pd.date_range(start=min_date, end=max_date, freq="D").date
num_nights = len(all_nights)
night_stores = stores[stores["night_enabled"] == True].copy()
num_night_stores = len(night_stores)
total_store_nights = num_night_stores * num_nights
total_night_store_cost = total_store_nights * night_store_cost_per_night

print(f"\nNight launch window: {min_date} to {max_date} ({num_nights} nights)")
print(f"Night-enabled stores: {num_night_stores} | Total store-nights: {total_store_nights} | Total night store cost: INR {total_night_store_cost:,.2f}")

# ==================== 12 BUSINESS QUESTIONS ====================
print("\n" + "=" * 60)
print("ANSWERS TO THE 12 BUSINESS QUESTIONS")
print("=" * 60)

# Q1
q1 = len(delivered)
print(f"\nQ1. Delivered orders after cleaning (all 16 weeks): {q1:,}")

# Q2
q2 = sl.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False)
print("\nQ2. Net GMV by city since launch (ranked):")
for rank, (city, val) in enumerate(q2.items(), 1):
    print(f"   {rank}. {city}: INR {val:,.2f}")

# Q3
q3 = (len(sl_night) / len(sl)) * 100
print(f"\nQ3. Share of orders since launch that are night orders: {q3:.2f}% ({len(sl_night):,} / {len(sl):,})")

# Q4
q4_night = sl_night["gmv"].mean()
q4_day = sl_day["gmv"].mean()
print(f"\nQ4. Average Order Value (GMV) since launch:")
print(f"   Night: INR {q4_night:,.2f}")
print(f"   Day:   INR {q4_day:,.2f}")

# Q5
q5_night = (sl_night["delivered_minutes"] <= sl_night["promised_minutes"]).mean() * 100
q5_day = (sl_day["delivered_minutes"] <= sl_day["promised_minutes"]).mean() * 100
print(f"\nQ5. On-time % (delivered <= promised minutes) since launch:")
print(f"   Night: {q5_night:.2f}%")
print(f"   Day:   {q5_day:.2f}%")

# Q6
total_night_cm = sl_night["base_cm"].sum() - total_night_store_cost
q6_night = total_night_cm / len(sl_night)
q6_day = sl_day["base_cm"].mean()
print(f"\nQ6. Contribution margin per order since launch (incl. zero-order store-nights):")
print(f"   Night: INR {q6_night:,.2f} (before store cost: INR {sl_night['base_cm'].mean():,.2f}, store cost/order: INR {total_night_store_cost/len(sl_night):,.2f})")
print(f"   Day:   INR {q6_day:,.2f}")

# Q7: City-level night contribution margin (allocating each city's night-enabled stores * num_nights * 2300)
city_store_counts = night_stores.groupby("city")["store_id"].count().rename("night_store_count")
city_night_stats = sl_night.groupby("city_clean").agg(
    night_orders=("order_id", "count"),
    base_cm_sum=("base_cm", "sum")
).join(city_store_counts, how="left")
city_night_stats["night_store_cost"] = city_night_stats["night_store_count"] * num_nights * night_store_cost_per_night
city_night_stats["total_cm"] = city_night_stats["base_cm_sum"] - city_night_stats["night_store_cost"]
city_night_stats["cm_per_order"] = city_night_stats["total_cm"] / city_night_stats["night_orders"]
city_night_stats = city_night_stats.sort_values("cm_per_order")

print("\nQ7. Night contribution margin per order by city (most negative first):")
for city, row in city_night_stats.iterrows():
    print(f"   {city}: INR {row['cm_per_order']:,.2f} (orders={int(row['night_orders']):,}, stores={int(row['night_store_count'])})")

# Q8
cust_night_counts = sl_night.groupby("customer_id")["order_id"].count()
repeat_cust = (cust_night_counts >= 2).sum()
total_night_cust = len(cust_night_counts)
q8 = (repeat_cust / total_night_cust) * 100
print(f"\nQ8. Night repeat rate (2+ night orders since launch): {q8:.2f}% ({repeat_cust:,} / {total_night_cust:,})")

# Q9
q9_night = (sl_night["refund_gmv_abs"].sum() / sl_night["gmv"].sum()) * 100
q9_day = (sl_day["refund_gmv_abs"].sum() / sl_day["gmv"].sum()) * 100
print(f"\nQ9. Refund rate (refunded GMV as % of GMV) since launch:")
print(f"   Night: {q9_night:.2f}%")
print(f"   Day:   {q9_day:.2f}%")

# Q10
print(f"\nQ10. Duplicate order rows removed: {q10_dups_removed:,}")

# Q11
print(f"\nQ11. Raw rows with timestamps stamped in UTC: {q11_utc_rows:,}")

# Q12
exp_night_counts = sl_night.groupby("customer_id")["order_id"].count().rename("night_orders")
exp_merged = exp.merge(exp_night_counts, on="customer_id", how="left")
exp_merged["night_orders"] = exp_merged["night_orders"].fillna(0)
exp_summary = exp_merged.groupby("experiment_group").agg(
    assigned_users=("customer_id", "count"),
    total_night_orders=("night_orders", "sum"),
    orders_per_user=("night_orders", "mean")
)
fd_opu = exp_summary.loc["free_delivery", "orders_per_user"]
ctrl_opu = exp_summary.loc["control", "orders_per_user"]
pct_lift = ((fd_opu - ctrl_opu) / ctrl_opu) * 100
print("\nQ12. Experiment (night orders per assigned user since launch):")
print(f"   free_delivery: {fd_opu:.4f} ({int(exp_summary.loc['free_delivery', 'total_night_orders']):,} orders / {int(exp_summary.loc['free_delivery', 'assigned_users']):,} users)")
print(f"   control:       {ctrl_opu:.4f} ({int(exp_summary.loc['control', 'total_night_orders']):,} orders / {int(exp_summary.loc['control', 'assigned_users']):,} users)")
print(f"   % lift:        {pct_lift:.2f}%")