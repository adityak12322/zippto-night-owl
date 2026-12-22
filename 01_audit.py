from pathlib import Path
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 220)
pd.set_option("display.max_rows", 100)

DATA_DIR = Path("data")
OUT_FILE = Path("audit_report.txt")
out = []

def log(title="", content=None):
    if title:
        out.append(f"\n{'='*65}\n{title}\n{'='*65}")
    if content is not None:
        out.append(str(content))

orders = pd.read_csv(DATA_DIR / "orders.csv", low_memory=False)
customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")
exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
rider_cost = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")

# 1. Status vs is_test + Refund negative check
log("1. STATUS vs IS_TEST", pd.crosstab(orders["status"], orders["is_test"], margins=True))
log(
    "1b. STATUS vs GMV SIGN & NULL DELIVERY_MINS",
    orders.assign(
        gmv_neg=orders["gmv"] < 0,
        gmv_zero=orders["gmv"] == 0,
        del_min_null=orders["delivered_minutes"].isna(),
        disc_pos=orders["discount"] > 0,
        fee_pos=orders["delivery_fee"] > 0,
    ).groupby("status")[["gmv_neg", "gmv_zero", "del_min_null", "disc_pos", "fee_pos"]].sum(),
)

# 2. UTC / timestamp check
has_z = orders["created_at"].str.strip().str.endswith("Z").fillna(False).astype(bool)
has_offset = orders["created_at"].str.strip().str.contains(r"[+-]\d{2}:\d{2}$", regex=True, na=False).astype(bool)
has_t = orders["created_at"].str.contains("T", na=False).astype(bool)

log(
    "2. SOURCE_SYSTEM vs ENDS_WITH_Z",
    pd.crosstab(orders["source_system"], has_z, rownames=["source_system"], colnames=["ends_with_Z"], margins=True),
)
log(
    "2b. SOURCE_SYSTEM vs HAS_OFFSET (+xx:xx)",
    pd.crosstab(orders["source_system"], has_offset, rownames=["source_system"], colnames=["has_offset"], margins=True),
)
log(
    "2c. SOURCE_SYSTEM vs HAS_T",
    pd.crosstab(orders["source_system"], has_t, rownames=["source_system"], colnames=["has_T"], margins=True),
)
log(
    "2d. UTC (ends_with_Z) by STATUS and IS_TEST",
    pd.crosstab([orders["status"], orders["is_test"]], has_z, colnames=["ends_with_Z"], margins=True),
)

# Parse timestamps cleanly into naive IST
tz_mask = has_z | has_offset
ist_ts = pd.Series(pd.NaT, index=orders.index, dtype="datetime64[ns]")
if tz_mask.any():
    ist_ts.loc[tz_mask] = (
        pd.to_datetime(orders.loc[tz_mask, "created_at"].str.strip(), format="mixed", utc=True, errors="coerce")
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .astype("datetime64[ns]")
    )
if (~tz_mask).any():
    ist_ts.loc[~tz_mask] = (
        pd.to_datetime(orders.loc[~tz_mask, "created_at"].str.strip(), format="mixed", errors="coerce")
        .astype("datetime64[ns]")
    )

orders["created_at_ist"] = ist_ts
log(
    "2e. TIMESTAMP PARSE CHECK (IST)",
    f"Null parsed timestamps: {ist_ts.isna().sum()}\n"
    f"Min IST: {ist_ts.min()}\nMax IST: {ist_ts.max()}\n"
    f"Unique IST dates count: {ist_ts.dt.date.nunique()}\n"
    f"Min IST date: {ist_ts.dt.date.min()} | Max IST date: {ist_ts.dt.date.max()}",
)

# Day <-> Night flips after UTC -> IST conversion
if has_z.any():
    utc_raw = pd.to_datetime(orders.loc[has_z, "created_at"].str.strip(), format="mixed", utc=True, errors="coerce")
    log(
        "2f. UTC->IST NIGHT WINDOW FLIPS (among Z rows)",
        pd.crosstab(
            utc_raw.dt.hour < 4,
            orders.loc[has_z, "created_at_ist"].dt.hour < 4,
            rownames=["UTC_00_04"],
            colnames=["IST_00_04"],
            margins=True,
        ),
    )

# 3. City standardization & mismatch check
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
orders["city_clean"] = orders["city"].str.strip().str.lower().map(city_map)
log("3. RAW CITY COUNTS", orders["city"].value_counts(dropna=False))
log("3b. UNMAPPED CITIES", f"Unmapped count: {orders['city_clean'].isna().sum()}")
log("3c. CLEAN CITY COUNTS", orders["city_clean"].value_counts(dropna=False))

city_check = (
    orders
    .merge(stores[["store_id", "city"]].rename(columns={"city": "store_city"}), on="store_id", how="left")
    .merge(customers[["customer_id", "city"]].rename(columns={"city": "cust_city"}), on="customer_id", how="left")
)
log(
    "3d. CITY MISMATCH vs STORE/CUSTOMER",
    f"orders.city_clean != store_city: {(city_check['city_clean'] != city_check['store_city']).sum()}\n"
    f"orders.city_clean != cust_city:  {(city_check['city_clean'] != city_check['cust_city']).sum()}\n"
    f"Missing store_id join: {city_check['store_city'].isna().sum()}\n"
    f"Missing customer_id join: {city_check['cust_city'].isna().sum()}",
)

# 4. Duplicates deep-dive
log(
    "4. DUPLICATES AUDIT",
    f"Total raw rows: {len(orders):,}\n"
    f"Unique order_id: {orders['order_id'].nunique():,}\n"
    f"Extra rows beyond unique order_id: {len(orders) - orders['order_id'].nunique():,}\n"
    f"Exact full-row duplicates (raw): {orders.duplicated(keep='first').sum():,}\n"
    f"Duplicates on (order_id, status): {orders.duplicated(subset=['order_id', 'status'], keep='first').sum():,}\n"
    f"Exact duplicates among is_test=True: {orders.loc[orders['is_test']].duplicated(keep='first').sum():,}\n"
    f"(order_id, status) dups among is_test=True: {orders.loc[orders['is_test']].duplicated(subset=['order_id', 'status'], keep='first').sum():,}\n"
    f"(order_id, status) dups among is_test=False: {orders.loc[~orders['is_test']].duplicated(subset=['order_id', 'status'], keep='first').sum():,}",
)

dup_os = orders.loc[orders.duplicated(subset=["order_id", "status"], keep=False)].copy()
key_cols = ["order_id", "status", "created_at_ist", "city_clean", "gmv", "discount", "delivery_fee", "delivered_minutes", "is_test"]
if len(dup_os) > 0:
    dup_diff_rows = len(dup_os) - dup_os.duplicated(subset=key_cols, keep=False).sum()
    log(
        "4b. DO (order_id, status) DUPLICATES DIFFER IN KEY COLUMNS?",
        f"Rows in (order_id, status) dup groups: {len(dup_os):,}\n"
        f"Rows whose key cols differ within same (order_id, status): {dup_diff_rows:,}\n"
        f"Sample:\n{dup_os.sort_values(['order_id', 'status']).head(6).to_string(index=False)}",
    )
    log("4e. DUP GROUPS WITH >1 SOURCE_SYSTEM", f"Count: {(dup_os.groupby(['order_id', 'status'])['source_system'].nunique() > 1).sum()}")
    log("4f. DUP GROUPS WITH >1 RAW CITY SPELLING", f"Count: {(dup_os.groupby(['order_id', 'status'])['city'].nunique() > 1).sum()}")
else:
    log("4b. DO (order_id, status) DUPLICATES DIFFER IN KEY COLUMNS?", "No duplicates found.")

# Fast vectorized status combinations per order_id
st_flags = pd.crosstab(orders["order_id"], orders["status"]) > 0
log("4c. ORDER_ID STATUS COMBINATIONS", st_flags.value_counts())

log(
    "4d. (order_id, status) EXTRA DUPLICATE ROWS BY STATUS",
    orders.loc[orders.duplicated(subset=["order_id", "status"], keep="first"), "status"].value_counts(),
)
log("4g. SAMPLE REFUND ROWS", orders.loc[orders["status"] == "REFUNDED"].head(5).to_string(index=False))

# Refund linkage & ratio check
ref_ids = set(orders.loc[orders["status"] == "REFUNDED", "order_id"])
del_ids = set(orders.loc[orders["status"] == "DELIVERED", "order_id"])
can_ids = set(orders.loc[orders["status"] == "CANCELLED", "order_id"])
log(
    "4h. REFUND ORDER_ID LINKAGE",
    f"Unique REFUNDED order_ids: {len(ref_ids):,}\n"
    f"Matching DELIVERED: {len(ref_ids & del_ids):,}\n"
    f"Matching CANCELLED: {len(ref_ids & can_ids):,}\n"
    f"Orphan REFUNDED: {len(ref_ids - del_ids - can_ids):,}",
)

dedup = orders.drop_duplicates(subset=["order_id", "status"], keep="first")
ref_amt = dedup.loc[dedup["status"] == "REFUNDED", ["order_id", "gmv", "discount", "delivery_fee", "created_at_ist"]].rename(
    columns={"gmv": "ref_gmv", "discount": "ref_disc", "delivery_fee": "ref_fee", "created_at_ist": "ref_ts"}
)
del_amt = dedup.loc[dedup["status"] == "DELIVERED", ["order_id", "gmv", "discount", "delivery_fee", "created_at_ist"]]
rd = ref_amt.merge(del_amt, on="order_id", how="left")
rd["ratio"] = (-rd["ref_gmv"] / rd["gmv"]).round(4)
rd["ts_diff_hrs"] = ((rd["ref_ts"] - rd["created_at_ist"]).dt.total_seconds() / 3600).round(2)
log(
    "4i. REFUND RATIO (-ref_gmv / del_gmv) & TIME DIFF",
    f"Full refund (ratio == 1.0): {(rd['ratio'] == 1.0).sum():,}\n"
    f"Partial refund (ratio < 1.0): {(rd['ratio'] < 1.0).sum():,}\n"
    f"Over refund (ratio > 1.0): {(rd['ratio'] > 1.0).sum():,}\n"
    f"Ratio stats:\n{rd['ratio'].describe().round(4).to_string()}\n\n"
    f"Time diff (ref_ts - del_ts hrs) stats:\n{rd['ts_diff_hrs'].describe().round(2).to_string()}\n"
    f"ref_disc != 0: {(rd['ref_disc'] != 0).sum()} | ref_fee != 0: {(rd['ref_fee'] != 0).sum()}",
)

# 5. Dimension tables
log("5. STORES TABLE (ALL 28 ROWS)", stores.sort_values(["city", "store_id"]).to_string(index=False))
log("5b. NIGHT_ENABLED STORES PER CITY", pd.crosstab(stores["city"], stores["night_enabled"], margins=True))
log("5c. COST RIDER BY HOUR (ALL 24 ROWS)", rider_cost.to_string(index=False))

# 6. Experiment & Promo sanity check
dedup_clean = dedup.loc[(~dedup["is_test"]) & (dedup["status"] == "DELIVERED")].copy()
dedup_clean["is_night"] = dedup_clean["created_at_ist"].dt.hour < 4
dedup_clean["since_launch"] = dedup_clean["created_at_ist"] >= pd.Timestamp("2026-09-28 00:00:00")
log("6. DELIVERED ORDERS: SINCE_LAUNCH vs IS_NIGHT", pd.crosstab(dedup_clean["since_launch"], dedup_clean["is_night"], margins=True))

dedup_clean = dedup_clean.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
log("6b. EXPERIMENT ASSIGNMENT COUNTS (ALL 42k CUSTOMERS)", exp["experiment_group"].value_counts(dropna=False))
log(
    "6c. DELIVERY FEE BY GROUP (SINCE LAUNCH, NIGHT vs DAY)",
    dedup_clean.loc[dedup_clean["since_launch"]].groupby(["is_night", "experiment_group"])["delivery_fee"].agg(["count", "mean", "min", "max"]).round(2),
)
sl = dedup_clean.loc[dedup_clean["since_launch"]]
log(
    "6d. PROMO CODE BREAKDOWN (SINCE LAUNCH)",
    pd.crosstab([sl["is_night"], sl["promo_code"].fillna("NONE")], sl["experiment_group"], margins=True),
)
log(
    "6e. NIGHT ORDERS BY CITY & STORE NIGHT_ENABLED",
    dedup_clean.loc[dedup_clean["since_launch"] & dedup_clean["is_night"]]
    .merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    .groupby(["city_clean", "night_enabled"])["order_id"].count(),
)

# 7. Hidden anomalies check
log(
    "7. ANOMALIES CHECK",
    f"customer_id missing from customers.csv: {(~orders['customer_id'].isin(customers['customer_id'])).sum()}\n"
    f"store_id missing from stores.csv: {(~orders['store_id'].isin(stores['store_id'])).sum()}\n"
    f"rider_id missing from riders.csv: {(~orders['rider_id'].isin(riders['rider_id'])).sum()}\n"
    f"Test order customer_id sample: {orders.loc[orders['is_test'], 'customer_id'].unique()[:5].tolist()}\n"
    f"Delivered orders missing experiment_group: {(~dedup_clean['experiment_group'].notna()).sum()}\n"
    f"Pre-launch night orders (00:00-04:00 before 28 Sep): {((~dedup_clean['since_launch']) & dedup_clean['is_night']).sum()}\n"
    f"delivered_minutes min/max (DELIVERED, non-test): {dedup_clean['delivered_minutes'].min()} / {dedup_clean['delivered_minutes'].max()}\n"
    f"Null delivered_minutes (DELIVERED, non-test): {dedup_clean['delivered_minutes'].isna().sum()}\n"
    f"Negative/zero gmv (DELIVERED, non-test): {(dedup_clean['gmv'] <= 0).sum()}",
)

OUT_FILE.write_text("\n".join(out), encoding="utf-8")
print(f"Done! Report saved to {OUT_FILE.resolve()}")