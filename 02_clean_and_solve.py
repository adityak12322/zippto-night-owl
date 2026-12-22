import json
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from scipy import stats

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 240)
pd.set_option("display.max_rows", 120)

DATA_DIR = Path("data")
CLEAN_DIR = Path("cleaned")
SQL_DIR = Path("sql")
CLEAN_DIR.mkdir(exist_ok=True)
SQL_DIR.mkdir(exist_ok=True)

OUT_FILE = Path("results_dump.txt")
lines = []


def log(title="", content=None):
    if title:
        lines.append(f"\n{'='*72}\n{title}\n{'='*72}")
    if content is not None:
        lines.append(str(content))


# 1. LOAD RAW DATA
orders_raw = pd.read_csv(DATA_DIR / "orders.csv", low_memory=False)
customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")
exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv")
rider_cost_df = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv")
cost_sheet = json.loads((DATA_DIR / "cost_sheet.json").read_text(encoding="utf-8"))

raw_count = len(orders_raw)
GROSS_MARGIN = float(cost_sheet["gross_margin_on_goods"])
PACKAGING_COST = float(cost_sheet["packaging_cost_per_order"])
NIGHT_STORE_COST = float(cost_sheet["night_store_cost_per_store_per_night_inr"])
DATA_START_TS = pd.Timestamp("2026-08-03 00:00:00")
LAUNCH_TS = pd.Timestamp("2026-09-28 00:00:00")

# 2. CLEAN & NORMALIZE RAW ORDERS
df = orders_raw.copy()

has_z = df["created_at"].str.strip().str.endswith("Z").fillna(False).astype(bool)
utc_raw_count = int(has_z.sum())
df["was_utc"] = has_z

ist_ts = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
if has_z.any():
    ist_ts.loc[has_z] = (
        pd.to_datetime(df.loc[has_z, "created_at"].str.strip(), format="mixed", utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
        .astype("datetime64[ns]")
    )
if (~has_z).any():
    ist_ts.loc[~has_z] = (
        pd.to_datetime(df.loc[~has_z, "created_at"].str.strip(), format="mixed")
        .astype("datetime64[ns]")
    )
df["created_at_ist"] = ist_ts

# Track UTC->IST night window flips (for M1 & M7 report!)
utc_raw_dt = pd.to_datetime(df.loc[has_z, "created_at"].str.strip(), format="mixed", utc=True)
utc_false_night = int(((utc_raw_dt.dt.hour < 4) & (df.loc[has_z, "created_at_ist"].dt.hour >= 4)).sum())
utc_missed_night = int(((utc_raw_dt.dt.hour >= 4) & (df.loc[has_z, "created_at_ist"].dt.hour < 4)).sum())

city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
df["city_raw"] = df["city"]
city_norm = df["city"].str.strip().str.lower().map(city_map)
if city_norm.isna().sum() > 0:
    raise ValueError("Unmapped city spelling detected!")
city_changed_count = int((df["city"] != city_norm).sum())
df["city"] = city_norm

# Strip trailing "-R" so refund rows link to their parent order
df["parent_order_id"] = df["order_id"].str.replace(r"-R$", "", regex=True)

# Verify duplicate rows are identical across all business columns
dup_all_mask = df.duplicated(subset=["order_id", "status"], keep=False)
check_cols = [
    "order_id", "customer_id", "store_id", "rider_id", "city",
    "created_at_ist", "status", "gmv", "discount", "delivery_fee",
    "promo_code", "promised_minutes", "delivered_minutes", "is_test",
]
dup_groups_df = df.loc[dup_all_mask].copy()
dup_groups_df["promo_code"] = dup_groups_df["promo_code"].fillna("NONE")
check_cols_filled = [c for c in check_cols]
dup_mismatch_rows = int(len(dup_groups_df) - dup_groups_df.duplicated(subset=check_cols_filled, keep=False).sum())

raw_test_count = int(df["is_test"].sum())
naive_exact_dups = int(orders_raw.duplicated(keep="first").sum())

# Sort deterministically: prefer 'app' over 'legacy_pos'
df["_sys_rank"] = np.where(df["source_system"] == "app", 0, 1)
df = df.sort_values(["order_id", "status", "_sys_rank"]).drop(columns=["_sys_rank"])

dup_mask = df.duplicated(subset=["order_id", "status"], keep="first")
dups_removed_all = int(dup_mask.sum())
dups_by_status_all = {
    str(k): int(v)
    for k, v in df.loc[dup_mask, "status"].value_counts().to_dict().items()
}
dups_test_count = int(df.loc[df["is_test"]].duplicated(subset=["order_id", "status"], keep="first").sum())
dups_non_test_count = int(df.loc[~df["is_test"]].duplicated(subset=["order_id", "status"], keep="first").sum())

df_dedup = df.drop_duplicates(subset=["order_id", "status"], keep="first").copy()
after_dedup_count = len(df_dedup)

test_rows_removed_after_dedup = int(df_dedup["is_test"].sum())
df_clean = df_dedup.loc[~df_dedup["is_test"]].copy()
after_test_count = len(df_clean)

# Parent order linkage verification
parent_status = pd.crosstab(df_clean["parent_order_id"], df_clean["status"])
both_del_can = int(((parent_status["DELIVERED"] > 0) & (parent_status["CANCELLED"] > 0)).sum())
both_can_ref = int(((parent_status["CANCELLED"] > 0) & (parent_status["REFUNDED"] > 0)).sum())
both_del_ref = int(((parent_status["DELIVERED"] > 0) & (parent_status["REFUNDED"] > 0)).sum())
orphan_ref = int(((parent_status["REFUNDED"] > 0) & (parent_status["DELIVERED"] == 0) & (parent_status["CANCELLED"] == 0)).sum())

log(
    "A. DATA CLEANING WATERFALL (BEFORE -> AFTER)",
    f"Raw rows:                                {raw_count:,}\n"
    f"Naive exact full-row dups (reference):   {naive_exact_dups:,}\n"
    f"Normalized (order_id, status) dups drop: -{dups_removed_all:,}  {dups_by_status_all}\n"
    f"  - among is_test=True:                  {dups_test_count:,}\n"
    f"  - among is_test=False:                 {dups_non_test_count:,}\n"
    f"  - dup rows differing on biz cols:      {dup_mismatch_rows:,}\n"
    f"Rows after dedup:                        {after_dedup_count:,}\n"
    f"Test rows removed (after dedup):         -{test_rows_removed_after_dedup:,} (raw test rows: {raw_test_count:,})\n"
    f"Clean non-test rows:                     {after_test_count:,}\n"
    f"  - DELIVERED:                           {(df_clean['status'] == 'DELIVERED').sum():,}\n"
    f"  - CANCELLED:                           {(df_clean['status'] == 'CANCELLED').sum():,}\n"
    f"  - REFUNDED (negative rows):            {(df_clean['status'] == 'REFUNDED').sum():,}\n"
    f"UTC raw rows (legacy_pos, ends with Z):  {utc_raw_count:,}\n"
    f"  - UTC 00-04 shifted to IST day:        {utc_false_night:,}\n"
    f"  - UTC day shifted to IST 00-04 night:  {utc_missed_night:,}\n"
    f"City spelling rows standardized:         {city_changed_count:,}\n"
    f"Parent Order ID linkage (strip '-R'):\n"
    f"  DEL+CAN={both_del_can} | CAN+REF={both_can_ref} | DEL+REF={both_del_ref:,} | ORPHAN_REF={orphan_ref}",
)

# 3. LINK REFUNDS & ENRICH DELIVERED ORDERS
refunds = (
    df_clean.loc[df_clean["status"] == "REFUNDED", ["parent_order_id", "gmv", "created_at_ist"]]
    .groupby("parent_order_id", as_index=False)
    .agg(refund_gmv=("gmv", lambda s: -s.sum()), refund_ts_ist=("created_at_ist", "min"))
)

delivered = df_clean.loc[df_clean["status"] == "DELIVERED"].copy()
delivered = (
    delivered
    .merge(refunds, on="parent_order_id", how="left")
    .merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    .merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
)
delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
delivered["is_refunded"] = delivered["refund_gmv"] > 0
delivered["refund_ratio"] = np.where(delivered["is_refunded"], delivered["refund_gmv"] / delivered["gmv"], 0.0)
delivered["promo_code_clean"] = delivered["promo_code"].fillna("NONE")

ref_check = delivered.loc[delivered["is_refunded"]].copy()
ref_check["ratio_round"] = ref_check["refund_ratio"].round(4)
ref_check["hrs_after"] = ((ref_check["refund_ts_ist"] - ref_check["created_at_ist"]).dt.total_seconds() / 3600).round(2)
ref_bucket_flip = int(((ref_check["created_at_ist"].dt.hour < 4) != (ref_check["refund_ts_ist"].dt.hour < 4)).sum())
log(
    "B. REFUND LINKAGE CHECK (AFTER STRIPPING '-R')",
    f"Matched refunded delivered orders: {len(ref_check):,}\n"
    f"Full (==1.0) / Partial (<1.0) / Over (>1.0): {(ref_check['ratio_round'] == 1.0).sum():,} / {(ref_check['ratio_round'] < 1.0).sum():,} / {(ref_check['ratio_round'] > 1.0).sum():,}\n"
    f"Ratio min/med/max:                 {ref_check['ratio_round'].min()} / {ref_check['ratio_round'].median()} / {ref_check['ratio_round'].max()}\n"
    f"Refund delay hrs min/med/max:      {ref_check['hrs_after'].min()} / {ref_check['hrs_after'].median()} / {ref_check['hrs_after'].max()}\n"
    f"Refund timestamp flips day/night:  {ref_bucket_flip:,}",
)

# Time features
delivered["hour_ist"] = delivered["created_at_ist"].dt.hour
delivered["order_date_ist"] = delivered["created_at_ist"].dt.strftime("%Y-%m-%d")
delivered["week_num"] = ((delivered["created_at_ist"] - DATA_START_TS).dt.days // 7) + 1
delivered["day_name"] = delivered["created_at_ist"].dt.day_name()
delivered["is_night"] = delivered["hour_ist"] < 4
delivered["since_launch"] = delivered["created_at_ist"] >= LAUNCH_TS
delivered["is_on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]


def hour_band(h):
    if h < 4:
        return "00-04 (Night)"
    if h < 6:
        return "04-06 (Early)"
    if h < 22:
        return "06-22 (Day)"
    return "22-24 (Late)"


delivered["hour_band"] = delivered["hour_ist"].map(hour_band)

# Night date span audit
night_dates_obs = delivered.loc[delivered["since_launch"] & delivered["is_night"]].groupby("order_date_ist")["order_id"].count()
min_night_date = str(night_dates_obs.index.min())
max_night_date = str(night_dates_obs.index.max())
all_night_dates = pd.date_range(min_night_date, max_night_date, freq="D").strftime("%Y-%m-%d").tolist()

log(
    "C. NIGHT DATE BOUNDARY AUDIT",
    f"Unique dates with night orders: {len(night_dates_obs)}\n"
    f"First 5 night dates:\n{night_dates_obs.head(5).to_string()}\n"
    f"Last 5 night dates:\n{night_dates_obs.tail(5).to_string()}\n"
    f"Day orders on 2026-09-28: {((delivered['order_date_ist'] == '2026-09-28') & (~delivered['is_night'])).sum():,}\n"
    f"Day orders on 2026-11-23: {((delivered['order_date_ist'] == '2026-11-23') & (~delivered['is_night'])).sum():,}\n"
    f"Week 17 orders (partial 23 Nov): {(delivered['week_num'] == 17).sum():,}",
)

# Complete store-nights grid (includes 0-order store-nights)
night_enabled_stores = stores.loc[stores["night_enabled"], ["store_id", "city"]].copy()
store_nights = (
    night_enabled_stores.assign(_k=1)
    .merge(pd.DataFrame({"order_date_ist": all_night_dates, "_k": 1}), on="_k")
    .drop(columns=["_k"])
)
sn_orders = (
    delivered.loc[delivered["since_launch"] & delivered["is_night"]]
    .groupby(["store_id", "order_date_ist"], as_index=False)
    .agg(night_orders=("order_id", "count"))
)
store_nights = store_nights.merge(sn_orders, on=["store_id", "order_date_ist"], how="left")
store_nights["night_orders"] = store_nights["night_orders"].fillna(0).astype(int)
store_nights["night_store_cost"] = NIGHT_STORE_COST
store_nights["cost_per_order_alloc"] = np.where(
    store_nights["night_orders"] > 0,
    NIGHT_STORE_COST / store_nights["night_orders"],
    np.nan,
)

zero_sn = int((store_nights["night_orders"] == 0).sum())
total_sn = int(len(store_nights))
total_night_store_cost = float(store_nights["night_store_cost"].sum())

log(
    "C2. STORE-NIGHTS SUMMARY",
    f"Span: {min_night_date} to {max_night_date} ({len(all_night_dates)} nights x {len(night_enabled_stores)} stores = {total_sn} store-nights)\n"
    f"Zero-order store-nights: {zero_sn}\n"
    f"Min/Med/Max orders per store-night: {store_nights['night_orders'].min()} / {store_nights['night_orders'].median()} / {store_nights['night_orders'].max()}\n"
    f"Total night store cost (INR): {total_night_store_cost:,.2f}",
)
if zero_sn > 0:
    log("C3. SAMPLE ZERO-ORDER STORE-NIGHTS", store_nights.loc[store_nights["night_orders"] == 0].head(10).to_string(index=False))

# Rider cost & unit economics
delivered = delivered.merge(
    rider_cost_df.rename(columns={"hour": "hour_ist", "rider_cost_per_order": "rider_cost"}),
    on="hour_ist",
    how="left",
)
delivered["packaging_cost"] = PACKAGING_COST
delivered["net_revenue"] = GROSS_MARGIN * (delivered["gmv"] - delivered["discount"]) + delivered["delivery_fee"]
delivered["cm_before_store"] = delivered["net_revenue"] - delivered["rider_cost"] - delivered["packaging_cost"]

delivered["net_revenue_refund_adj"] = (
    GROSS_MARGIN * (delivered["gmv"] - delivered["discount"] - delivered["refund_gmv"]) + delivered["delivery_fee"]
)
delivered["cm_before_store_refund_adj"] = (
    delivered["net_revenue_refund_adj"] - delivered["rider_cost"] - delivered["packaging_cost"]
)

sn_alloc = store_nights[["store_id", "order_date_ist", "cost_per_order_alloc"]].rename(
    columns={"cost_per_order_alloc": "night_store_cost_alloc"}
)
delivered = delivered.merge(sn_alloc, on=["store_id", "order_date_ist"], how="left")
delivered["night_store_cost_alloc"] = np.where(
    delivered["is_night"] & delivered["since_launch"],
    delivered["night_store_cost_alloc"].fillna(0.0),
    0.0,
)
delivered["cm_after_store_active_only"] = delivered["cm_before_store"] - delivered["night_store_cost_alloc"]

# Save cleaned tables
orders_out_cols = [
    "order_id", "parent_order_id", "customer_id", "store_id", "rider_id", "city",
    "created_at_ist", "order_date_ist", "week_num", "day_name", "hour_ist", "hour_band",
    "source_system", "was_utc", "status", "gmv", "discount", "delivery_fee",
    "promo_code_clean", "promised_minutes", "delivered_minutes", "is_on_time",
    "is_night", "since_launch", "night_enabled", "experiment_group",
    "refund_gmv", "is_refunded", "rider_cost", "packaging_cost", "net_revenue",
    "cm_before_store", "night_store_cost_alloc", "cm_after_store_active_only",
    "cm_before_store_refund_adj",
]
delivered[orders_out_cols].to_csv(CLEAN_DIR / "orders_delivered.csv", index=False)
store_nights.to_csv(CLEAN_DIR / "store_nights.csv", index=False)
df_clean.loc[df_clean["status"] == "CANCELLED"].to_csv(CLEAN_DIR / "orders_cancelled.csv", index=False)
df_clean.loc[df_clean["status"] == "REFUNDED"].to_csv(CLEAN_DIR / "orders_refunded.csv", index=False)

# Save daily, weekly, and store summaries for fast dashboard + forecast
daily_metrics = (
    delivered.groupby(["order_date_ist", "city", "is_night", "since_launch", "experiment_group"], as_index=False)
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        cm_before_store=("cm_before_store", "sum"),
        on_time_orders=("is_on_time", "sum"),
        refunded_orders=("is_refunded", "sum"),
    )
)
daily_metrics.to_csv(CLEAN_DIR / "daily_metrics.csv", index=False)

weekly_metrics = (
    delivered.groupby(["week_num", "is_night"], as_index=False)
    .agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        cm_before_store=("cm_before_store", "sum"),
        avg_gmv=("gmv", "mean"),
        on_time_pct=("is_on_time", lambda s: 100.0 * s.mean()),
    )
)
weekly_metrics.to_csv(CLEAN_DIR / "weekly_metrics.csv", index=False)

night_sl_post = delivered.loc[delivered["since_launch"] & delivered["is_night"]].copy()
store_ord_agg = (
    night_sl_post.groupby(["store_id", "city"], as_index=False)
    .agg(
        night_orders=("order_id", "count"),
        avg_gmv=("gmv", "mean"),
        avg_net_rev=("net_revenue", "mean"),
        cm_before_store_sum=("cm_before_store", "sum"),
        on_time_pct=("is_on_time", lambda s: 100.0 * s.mean()),
    )
)
store_cost_agg = (
    store_nights.groupby(["store_id", "city"], as_index=False)
    .agg(
        store_nights=("order_date_ist", "count"),
        zero_order_nights=("night_orders", lambda s: int((s == 0).sum())),
        total_store_cost=("night_store_cost", "sum"),
    )
)
store_perf = store_cost_agg.merge(store_ord_agg, on=["store_id", "city"], how="left")
store_perf["night_orders"] = store_perf["night_orders"].fillna(0).astype(int)
store_perf["cm_before_store_sum"] = store_perf["cm_before_store_sum"].fillna(0.0)
store_perf["total_night_cm"] = store_perf["cm_before_store_sum"] - store_perf["total_store_cost"]
store_perf["cm_per_order"] = np.where(
    store_perf["night_orders"] > 0,
    store_perf["total_night_cm"] / store_perf["night_orders"],
    np.nan,
)
store_perf["orders_per_night"] = store_perf["night_orders"] / store_perf["store_nights"]
store_perf.sort_values("cm_per_order").to_csv(CLEAN_DIR / "store_performance.csv", index=False)

audit_summary = {
    "raw_rows": int(raw_count),
    "naive_exact_dups": int(naive_exact_dups),
    "normalized_dups_removed": int(dups_removed_all),
    "dups_by_status": dups_by_status_all,
    "dups_test": int(dups_test_count),
    "dups_non_test": int(dups_non_test_count),
    "dup_mismatch_rows": int(dup_mismatch_rows),
    "test_rows_removed": int(test_rows_removed_after_dedup),
    "utc_raw_rows": int(utc_raw_count),
    "utc_false_night_flips": int(utc_false_night),
    "utc_missed_night_flips": int(utc_missed_night),
    "city_standardized_rows": int(city_changed_count),
    "delivered_clean_rows": int(len(delivered)),
    "cancelled_clean_rows": int((df_clean["status"] == "CANCELLED").sum()),
    "refunded_clean_rows": int((df_clean["status"] == "REFUNDED").sum()),
    "night_span_start": min_night_date,
    "night_span_end": max_night_date,
    "night_count": int(len(all_night_dates)),
    "night_enabled_stores": int(len(night_enabled_stores)),
    "total_store_nights": int(total_sn),
    "zero_order_store_nights": int(zero_sn),
    "total_night_store_cost": float(total_night_store_cost),
}
(CLEAN_DIR / "audit_summary.json").write_text(json.dumps(audit_summary, indent=2), encoding="utf-8")

# 4. SOLVE ALL 12 BUSINESS QUESTIONS IN DUCKDB SQL
con = duckdb.connect()
con.execute(
    "CREATE TABLE orders_raw AS "
    "SELECT * FROM read_csv_auto('data/orders.csv', sample_size=-1, types={'created_at': 'VARCHAR'})"
)
con.execute("CREATE TABLE orders_delivered AS SELECT * FROM read_csv_auto('cleaned/orders_delivered.csv', sample_size=-1)")
con.execute("CREATE TABLE store_nights AS SELECT * FROM read_csv_auto('cleaned/store_nights.csv', sample_size=-1)")
con.execute("CREATE TABLE experiment_assignment AS SELECT * FROM read_csv_auto('data/experiment_assignment.csv', sample_size=-1)")

queries = {
    "Q01_delivered_orders_16w": """
        SELECT COUNT(*) AS delivered_orders_all_16w
        FROM orders_delivered;
    """,
    "Q02_net_gmv_by_city_since_launch": """
        SELECT
            ROW_NUMBER() OVER (ORDER BY SUM(gmv - refund_gmv) DESC) AS rank,
            city,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
            ROUND(SUM(gmv - refund_gmv), 2) AS net_gmv
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY city
        ORDER BY net_gmv DESC;
    """,
    "Q03_night_order_share_since_launch": """
        SELECT
            COUNT(*) AS total_orders_since_launch,
            SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
            ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_share_pct
        FROM orders_delivered
        WHERE since_launch = TRUE;
    """,
    "Q04_aov_night_vs_day_since_launch": """
        SELECT
            CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            ROUND(AVG(gmv), 2) AS avg_order_value_gmv
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY is_night
        ORDER BY is_night DESC;
    """,
    "Q05_on_time_pct_since_launch": """
        SELECT
            CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders,
            ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct,
            ROUND(AVG(promised_minutes), 2) AS avg_promised_min,
            ROUND(AVG(delivered_minutes), 2) AS avg_delivered_min
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY is_night
        ORDER BY is_night DESC;
    """,
    "Q06_contribution_margin_per_order_since_launch": """
        WITH night_cost AS (
            SELECT SUM(night_store_cost) AS total_night_store_cost
            FROM store_nights
        )
        SELECT
            CASE WHEN o.is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            ROUND(AVG(o.net_revenue), 2) AS avg_net_revenue,
            ROUND(AVG(o.rider_cost), 2) AS avg_rider_cost,
            ROUND(AVG(o.packaging_cost), 2) AS avg_packaging_cost,
            ROUND(CASE WHEN o.is_night THEN MAX(nc.total_night_store_cost) / COUNT(*) ELSE 0.0 END, 2) AS avg_night_store_cost_incl_zero,
            ROUND((SUM(o.cm_before_store) - CASE WHEN o.is_night THEN MAX(nc.total_night_store_cost) ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order_inr,
            ROUND((SUM(o.cm_before_store_refund_adj) - CASE WHEN o.is_night THEN MAX(nc.total_night_store_cost) ELSE 0.0 END) / COUNT(*), 2) AS cm_per_order_refund_adj_inr
        FROM orders_delivered o
        CROSS JOIN night_cost nc
        WHERE o.since_launch = TRUE
        GROUP BY o.is_night
        ORDER BY o.is_night DESC;
    """,
    "Q07_city_night_contribution_margin": """
        WITH city_store_cost AS (
            SELECT city, SUM(night_store_cost) AS total_night_store_cost
            FROM store_nights
            GROUP BY city
        )
        SELECT
            o.city,
            COUNT(*) AS night_orders,
            ROUND(AVG(o.gmv), 2) AS avg_gmv,
            ROUND(AVG(o.net_revenue), 2) AS avg_net_rev,
            ROUND(AVG(o.rider_cost), 2) AS avg_rider_cost,
            ROUND(AVG(o.packaging_cost), 2) AS avg_pkg_cost,
            ROUND(MAX(c.total_night_store_cost) / COUNT(*), 2) AS avg_store_cost_incl_zero,
            ROUND((SUM(o.cm_before_store) - MAX(c.total_night_store_cost)) / COUNT(*), 2) AS cm_per_night_order_inr,
            ROUND(SUM(o.cm_before_store) - MAX(c.total_night_store_cost), 2) AS total_night_cm_inr
        FROM orders_delivered o
        JOIN city_store_cost c ON o.city = c.city
        WHERE o.since_launch = TRUE AND o.is_night = TRUE
        GROUP BY o.city
        ORDER BY cm_per_night_order_inr ASC;
    """,
    "Q08_night_repeat_rate_since_launch": """
        WITH cust_night AS (
            SELECT customer_id, COUNT(*) AS night_order_count
            FROM orders_delivered
            WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY customer_id
        )
        SELECT
            COUNT(*) AS unique_night_customers,
            SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_customers_2plus,
            ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
        FROM cust_night;
    """,
    "Q09_refund_rate_since_launch": """
        SELECT
            CASE WHEN is_night THEN 'Night (00-04 IST)' ELSE 'Day (04-24 IST)' END AS segment,
            COUNT(*) AS orders,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(SUM(refund_gmv), 2) AS refunded_gmv,
            ROUND(100.0 * SUM(refund_gmv) / SUM(gmv), 2) AS refund_rate_gmv_pct,
            ROUND(100.0 * SUM(CASE WHEN is_refunded THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_rate_orders_pct
        FROM orders_delivered
        WHERE since_launch = TRUE
        GROUP BY is_night
        ORDER BY is_night DESC;
    """,
    "Q10_duplicates_removed_sql_check": """
        WITH norm AS (
            SELECT order_id, status, COUNT(*) AS cnt
            FROM orders_raw
            GROUP BY order_id, status
        )
        SELECT
            SUM(cnt - 1) AS total_duplicate_rows_removed_all_status,
            SUM(CASE WHEN status = 'DELIVERED' THEN cnt - 1 ELSE 0 END) AS delivered_dups,
            SUM(CASE WHEN status = 'REFUNDED' THEN cnt - 1 ELSE 0 END) AS refunded_dups,
            SUM(CASE WHEN status = 'CANCELLED' THEN cnt - 1 ELSE 0 END) AS cancelled_dups
        FROM norm
        WHERE cnt > 1;
    """,
    "Q11_raw_utc_rows": """
        SELECT
            COUNT(*) AS raw_rows_in_utc,
            ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders_raw), 2) AS pct_of_raw_rows
        FROM orders_raw
        WHERE TRIM(created_at) LIKE '%Z';
    """,
    "Q12_experiment_night_orders_per_assigned_user": """
        WITH night_by_user AS (
            SELECT customer_id, COUNT(*) AS night_orders
            FROM orders_delivered
            WHERE since_launch = TRUE AND is_night = TRUE
            GROUP BY customer_id
        ),
        joined AS (
            SELECT
                e.customer_id,
                e.experiment_group,
                COALESCE(n.night_orders, 0) AS night_orders
            FROM experiment_assignment e
            LEFT JOIN night_by_user n ON e.customer_id = n.customer_id
        ),
        agg AS (
            SELECT
                experiment_group,
                COUNT(*) AS assigned_users,
                SUM(night_orders) AS total_night_orders,
                SUM(CASE WHEN night_orders > 0 THEN 1 ELSE 0 END) AS active_night_users,
                SUM(night_orders) * 1.0 / COUNT(*) AS night_orders_per_user
            FROM joined
            GROUP BY experiment_group
        )
        SELECT
            experiment_group,
            assigned_users,
            active_night_users,
            total_night_orders,
            ROUND(night_orders_per_user, 6) AS night_orders_per_assigned_user,
            ROUND(100.0 * (night_orders_per_user / (SELECT night_orders_per_user FROM agg WHERE experiment_group = 'control') - 1), 2) AS lift_pct_vs_control
        FROM agg
        ORDER BY experiment_group DESC;
    """,
}

sql_file_lines = ["-- Zippto Night Owl: DuckDB SQL Queries for the 12 Business Questions\n"]
for qname, sql in queries.items():
    res = con.execute(sql).df()
    log(f"SQL {qname}", res.to_string(index=False))
    sql_file_lines.append(f"-- {qname}\n{sql.strip()}\n\n")
(SQL_DIR / "answers_queries.sql").write_text("\n".join(sql_file_lines), encoding="utf-8")

# 5. DEEP DIAGNOSTICS (HOUR BAND, PROMOS, STORES, WEEKLY, 56 vs 57 NIGHTS)
ue_hour = con.execute("""
    WITH night_cost AS (SELECT SUM(night_store_cost) AS total_store_cost FROM store_nights)
    SELECT
        hour_band,
        COUNT(*) AS orders,
        ROUND(AVG(gmv), 2) AS avg_gmv,
        ROUND(AVG(discount), 2) AS avg_disc,
        ROUND(AVG(delivery_fee), 2) AS avg_fee,
        ROUND(AVG(net_revenue), 2) AS avg_net_rev,
        ROUND(AVG(rider_cost), 2) AS avg_rider,
        ROUND(AVG(packaging_cost), 2) AS avg_pkg,
        ROUND(AVG(cm_before_store), 2) AS cm_before_store,
        ROUND(CASE WHEN hour_band = '00-04 (Night)' THEN MAX(nc.total_store_cost) / COUNT(*) ELSE 0.0 END, 2) AS avg_store_cost,
        ROUND((SUM(cm_before_store) - CASE WHEN hour_band = '00-04 (Night)' THEN MAX(nc.total_store_cost) ELSE 0.0 END) / COUNT(*), 2) AS cm_after_store
    FROM orders_delivered
    CROSS JOIN night_cost nc
    WHERE since_launch = TRUE
    GROUP BY hour_band
    ORDER BY hour_band;
""").df()
log("D1. UNIT ECONOMICS BY HOUR BAND (SINCE LAUNCH)", ue_hour.to_string(index=False))

ue_exp_night = con.execute("""
    SELECT
        experiment_group,
        COUNT(*) AS night_orders,
        ROUND(AVG(gmv), 2) AS avg_gmv,
        ROUND(AVG(discount), 2) AS avg_disc,
        ROUND(AVG(delivery_fee), 2) AS avg_fee,
        ROUND(AVG(net_revenue), 2) AS avg_net_rev,
        ROUND(AVG(cm_before_store), 2) AS cm_before_store,
        ROUND(SUM(cm_before_store), 2) AS total_cm_before_store
    FROM orders_delivered
    WHERE since_launch = TRUE AND is_night = TRUE
    GROUP BY experiment_group
    ORDER BY experiment_group DESC;
""").df()
log("D2. NIGHT UNIT ECONOMICS BY EXPERIMENT GROUP", ue_exp_night.to_string(index=False))

ue_promo_night = con.execute("""
    SELECT
        promo_code_clean,
        COUNT(*) AS night_orders,
        ROUND(AVG(gmv), 2) AS avg_gmv,
        ROUND(AVG(discount), 2) AS avg_disc,
        ROUND(AVG(net_revenue), 2) AS avg_net_rev,
        ROUND(AVG(cm_before_store), 2) AS cm_before_store
    FROM orders_delivered
    WHERE since_launch = TRUE AND is_night = TRUE
    GROUP BY promo_code_clean
    ORDER BY night_orders DESC;
""").df()
log("D3. NIGHT ORDERS BY PROMO CODE (BEFORE STORE COST)", ue_promo_night.to_string(index=False))

log("D4. STORE-LEVEL NIGHT PERFORMANCE (ALL 16 NIGHT STORES)", store_perf.round(2).to_string(index=False))
log("D5. WEEKLY TREND (IS_NIGHT=TRUE & FALSE)", weekly_metrics.round(2).to_string(index=False))

n_orders_night = len(night_sl_post)
cm_bef_sum = float(night_sl_post["cm_before_store"].sum())
log(
    "D6. SENSITIVITY: 56 vs 57 NIGHTS",
    f"Observed active nights: {len(all_night_dates)}\n"
    f"If 56 nights (INR {16*56*2300:,.0f}): store/order = INR {16*56*2300/n_orders_night:.2f} | CM/order = INR {(cm_bef_sum - 16*56*2300)/n_orders_night:.2f}\n"
    f"If 57 nights (INR {16*57*2300:,.0f}): store/order = INR {16*57*2300/n_orders_night:.2f} | CM/order = INR {(cm_bef_sum - 16*57*2300)/n_orders_night:.2f}",
)

# 6. EXPERIMENT RIGOR, BOOTSTRAP CI, CITY LIFT & HABIT/HALO CHECK
user_night = night_sl_post.groupby("customer_id").agg(
    night_orders=("order_id", "count"),
    night_gmv=("gmv", "sum"),
    night_cm_before_store=("cm_before_store", "sum"),
).reset_index()
user_day_post = delivered.loc[delivered["since_launch"] & (~delivered["is_night"])].groupby("customer_id").agg(
    day_orders_post=("order_id", "count"),
    day_gmv_post=("gmv", "sum"),
).reset_index()
user_day_pre = delivered.loc[~delivered["since_launch"]].groupby("customer_id").agg(
    day_orders_pre=("order_id", "count"),
    day_gmv_pre=("gmv", "sum"),
).reset_index()

u = (
    exp[["customer_id", "experiment_group"]]
    .merge(customers[["customer_id", "city"]], on="customer_id", how="left")
    .merge(user_night, on="customer_id", how="left")
    .merge(user_day_post, on="customer_id", how="left")
    .merge(user_day_pre, on="customer_id", how="left")
)
for col in ["night_orders", "night_gmv", "night_cm_before_store", "day_orders_post", "day_gmv_post", "day_orders_pre", "day_gmv_pre"]:
    u[col] = u[col].fillna(0.0)
u["any_night_order"] = (u["night_orders"] > 0).astype(int)
u["repeat_night_user"] = (u["night_orders"] >= 2).astype(int)

treat = u.loc[u["experiment_group"] == "free_delivery"]
ctrl = u.loc[u["experiment_group"] == "control"]

srm_chi2, srm_p = stats.chisquare([len(treat), len(ctrl)], f_exp=[len(u) / 2, len(u) / 2])
t_stat, t_p = stats.ttest_ind(treat["night_orders"], ctrl["night_orders"], equal_var=False)
mw_stat, mw_p = stats.mannwhitneyu(treat["night_orders"], ctrl["night_orders"], alternative="two-sided")

diff_mean = float(treat["night_orders"].mean() - ctrl["night_orders"].mean())
se_diff = float(np.sqrt(treat["night_orders"].var(ddof=1) / len(treat) + ctrl["night_orders"].var(ddof=1) / len(ctrl)))
ci_low, ci_high = diff_mean - 1.96 * se_diff, diff_mean + 1.96 * se_diff
lift_pct = 100.0 * diff_mean / float(ctrl["night_orders"].mean())
lift_ci_low = 100.0 * ci_low / float(ctrl["night_orders"].mean())
lift_ci_high = 100.0 * ci_high / float(ctrl["night_orders"].mean())

# Bootstrap 95% CI on % lift (1,000 resamples)
rng = np.random.default_rng(42)
t_arr = treat["night_orders"].to_numpy()
c_arr = ctrl["night_orders"].to_numpy()
boot_lifts = np.empty(1000)
nt, nc = len(t_arr), len(c_arr)
for i in range(1000):
    tm = t_arr[rng.integers(0, nt, nt)].mean()
    cm = c_arr[rng.integers(0, nc, nc)].mean()
    boot_lifts[i] = 100.0 * (tm / cm - 1.0)
boot_lo, boot_hi = np.percentile(boot_lifts, [2.5, 97.5])

# Conversion & conditional repeat rate
conv_t, conv_c = float(treat["any_night_order"].mean()), float(ctrl["any_night_order"].mean())
ct_conv = [
    [int(treat["any_night_order"].sum()), int(len(treat) - treat["any_night_order"].sum())],
    [int(ctrl["any_night_order"].sum()), int(len(ctrl) - ctrl["any_night_order"].sum())],
]
chi2_conv, p_conv, _, _ = stats.chi2_contingency(ct_conv)

t_act = treat.loc[treat["any_night_order"] == 1]
c_act = ctrl.loc[ctrl["any_night_order"] == 1]
rep_t, rep_c = float(t_act["repeat_night_user"].mean()), float(c_act["repeat_night_user"].mean())
_, p_rep, _, _ = stats.chi2_contingency([
    [int(t_act["repeat_night_user"].sum()), int(len(t_act) - t_act["repeat_night_user"].sum())],
    [int(c_act["repeat_night_user"].sum()), int(len(c_act) - c_act["repeat_night_user"].sum())],
])

# Balance, Cannibalization, Profit per user
pre_t, pre_p = stats.ttest_ind(treat["day_orders_pre"], ctrl["day_orders_pre"], equal_var=False)
day_t, day_p = stats.ttest_ind(treat["day_orders_post"], ctrl["day_orders_post"], equal_var=False)
cm_t_stat, cm_p = stats.ttest_ind(treat["night_cm_before_store"], ctrl["night_cm_before_store"], equal_var=False)

log(
    "E1. EXPERIMENT RIGOR & UNCERTAINTY (FREE DELIVERY vs CONTROL)",
    f"Assigned users: free_delivery={len(treat):,}, control={len(ctrl):,} | SRM chi2={srm_chi2:.4f}, p={srm_p:.4f}\n"
    f"Pre-launch balance (day orders/user): treat={treat['day_orders_pre'].mean():.4f} vs ctrl={ctrl['day_orders_pre'].mean():.4f} (p={pre_p:.4f})\n"
    f"Primary Metric (night orders/assigned user):\n"
    f"  free_delivery: {treat['night_orders'].mean():.5f} (std={treat['night_orders'].std():.4f})\n"
    f"  control:       {ctrl['night_orders'].mean():.5f} (std={ctrl['night_orders'].std():.4f})\n"
    f"  Abs diff:      +{diff_mean:.5f} (95% CI: [{ci_low:.5f}, {ci_high:.5f}])\n"
    f"  % Lift:        +{lift_pct:.2f}% (Wald CI: [{lift_ci_low:.2f}%, {lift_ci_high:.2f}%] | Bootstrap CI: [{boot_lo:.2f}%, {boot_hi:.2f}%])\n"
    f"  Welch t-test:  t={t_stat:.4f}, p={t_p:.4e} | Mann-Whitney U p={mw_p:.4e}\n"
    f"Conversion (>=1 night order): treat={100*conv_t:.2f}% vs ctrl={100*conv_c:.2f}% (chi2={chi2_conv:.2f}, p={p_conv:.4e})\n"
    f"Habit/Repeat (among active night users): treat={100*rep_t:.2f}% vs ctrl={100*rep_c:.2f}% (p={p_rep:.4f})\n"
    f"Cannibalization (day orders/user post): treat={treat['day_orders_post'].mean():.4f} vs ctrl={ctrl['day_orders_post'].mean():.4f} (diff={treat['day_orders_post'].mean()-ctrl['day_orders_post'].mean():+.4f}, p={day_p:.4f})\n"
    f"Night CM before store/assigned user: treat=INR {treat['night_cm_before_store'].mean():.2f} vs ctrl=INR {ctrl['night_cm_before_store'].mean():.2f} (diff=INR {treat['night_cm_before_store'].mean()-ctrl['night_cm_before_store'].mean():+.2f}, p={cm_p:.4e})\n"
    f"Est. incremental night orders: +{diff_mean*len(treat):,.0f} | Total fee waived: INR {25*treat['night_orders'].sum():,.0f}",
)

city_exp_rows = []
for city in sorted(u["city"].unique()):
    ct = treat.loc[treat["city"] == city]
    cc = ctrl.loc[ctrl["city"] == city]
    _, cp = stats.ttest_ind(ct["night_orders"], cc["night_orders"], equal_var=False)
    city_exp_rows.append({
        "city": city,
        "ctrl_users": int(len(cc)),
        "treat_users": int(len(ct)),
        "ctrl_ord_per_user": round(float(cc["night_orders"].mean()), 4),
        "treat_ord_per_user": round(float(ct["night_orders"].mean()), 4),
        "lift_pct": round(100.0 * (float(ct["night_orders"].mean()) / float(cc["night_orders"].mean()) - 1.0), 2),
        "p_value": round(float(cp), 6),
        "ctrl_cm_per_user": round(float(cc["night_cm_before_store"].mean()), 2),
        "treat_cm_per_user": round(float(ct["night_cm_before_store"].mean()), 2),
    })
log("E2. EXPERIMENT BY CITY (WITH P-VALUES & CM/USER)", pd.DataFrame(city_exp_rows).to_string(index=False))

# Bonus: Do night users order more during the day too? (Selection vs Causal!)
u["is_night_user"] = u["night_orders"] > 0
bonus_halo = u.groupby("is_night_user").agg(
    users=("customer_id", "count"),
    day_orders_pre=("day_orders_pre", "mean"),
    day_orders_post=("day_orders_post", "mean"),
    day_gmv_pre=("day_gmv_pre", "mean"),
    day_gmv_post=("day_gmv_post", "mean"),
)
bonus_halo["day_order_growth_pct"] = 100.0 * (bonus_halo["day_orders_post"] / bonus_halo["day_orders_pre"] - 1.0)
bonus_halo["day_gmv_growth_pct"] = 100.0 * (bonus_halo["day_gmv_post"] / bonus_halo["day_gmv_pre"] - 1.0)
log("F. BONUS: DAY ORDERS PRE vs POST (NIGHT USERS vs NON-NIGHT USERS)", bonus_halo.round(3).to_string())

u.to_csv(CLEAN_DIR / "user_summary.csv", index=False)

OUT_FILE.write_text("\n".join(lines), encoding="utf-8")
print(f"SUCCESS! Cleaned files in ./cleaned/, SQL in ./sql/, full results in {OUT_FILE.resolve()}")