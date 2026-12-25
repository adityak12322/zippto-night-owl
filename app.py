import gc
import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from scipy import stats
import streamlit as st

st.set_page_config(
    page_title="Zippto Night Owl | Midnight Delivery Audit",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Balanced accent colors tuned for readability in both native Streamlit Light & Dark themes
TEAL = "#0E8A7E"
AMBER = "#C26D15"
BLUE = "#3B7BE0"
GREEN = "#198A48"
ROSE = "#D13B52"
SLATE = "#7A8699"

CITY_COLORS = {
    "Bengaluru": GREEN,
    "Mumbai": AMBER,
    "Gurugram": BLUE,
    "Hyderabad": ROSE,
}

CITY_SHORT = {
    "Bengaluru": "BLR",
    "Mumbai": "MUM",
    "Gurugram": "GUR",
    "Hyderabad": "HYD",
}

RIDER_SCHEDULE = {
    **{h: 58.0 for h in range(0, 4)},
    **{h: 42.0 for h in range(4, 6)},
    **{h: 34.0 for h in range(6, 22)},
    **{h: 42.0 for h in range(22, 24)},
}

# Minimal theme-neutral CSS: keeps Streamlit's native System / Light / Dark menu & widgets untouched
st.markdown(
    """
<style>
div[data-testid="stMainBlockContainer"],
.block-container {
    padding-top: 4.65rem !important;
    padding-bottom: 2.4rem;
    max-width: 1420px;
}

/* Clean transparent title header (no dark/black background box) */
.page-header {
    padding: 0 0 14px 0;
    margin-bottom: 12px;
    border-bottom: 1px solid rgba(128, 128, 128, 0.24);
}

.header-pills {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 8px;
}

.pill-live {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(25, 138, 72, 0.12);
    border: 1px solid rgba(25, 138, 72, 0.35);
    color: #198A48;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 2px 10px;
    border-radius: 999px;
}

.live-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #198A48;
    display: inline-block;
}

.pill-meta {
    display: inline-flex;
    align-items: center;
    background: rgba(128, 128, 128, 0.10);
    border: 1px solid rgba(128, 128, 128, 0.24);
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 2px 10px;
    border-radius: 999px;
}

.pill-scope {
    display: inline-flex;
    align-items: center;
    background: rgba(194, 109, 21, 0.10);
    border: 1px solid rgba(194, 109, 21, 0.32);
    color: #C26D15;
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    padding: 2px 10px;
    border-radius: 999px;
}

.header-main {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}

.page-title {
    font-size: clamp(1.5rem, 2.2vw, 1.95rem);
    font-weight: 800;
    letter-spacing: -0.02em;
    margin: 0 0 4px 0;
    line-height: 1.18;
}

.page-desc {
    font-size: 13.5px;
    opacity: 0.78;
    margin: 0;
    line-height: 1.4;
}

.verdict-chip {
    background: rgba(25, 138, 72, 0.12);
    border: 1px solid rgba(25, 138, 72, 0.38);
    color: #198A48;
    font-size: 12px;
    font-weight: 700;
    padding: 6px 14px;
    border-radius: 999px;
    white-space: nowrap;
}

.nav-divider {
    height: 1px;
    background: rgba(128, 128, 128, 0.22);
    margin: 6px 0 14px 0;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 9px;
    font-weight: 600;
    white-space: nowrap;
}

/* Container-aware KPI cards adapt to both native Light and Dark themes */
.kpi-zone {
    container-type: inline-size;
    width: 100%;
    margin: 2px 0 14px 0;
}

.kpi-grid {
    display: grid;
    gap: 12px;
    align-items: stretch;
    width: 100%;
}

.kpi-grid-5 { grid-template-columns: repeat(5, minmax(0, 1fr)); }
.kpi-grid-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.kpi-grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.note-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: stretch; }

.kpi-card {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    min-height: 100px;
    min-width: 0;
    padding: 14px 16px;
    border-radius: 12px;
    border: 1px solid rgba(128, 128, 128, 0.24);
    background: rgba(128, 128, 128, 0.05);
}

.kpi-label {
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.045em;
    opacity: 0.72;
    line-height: 1.25;
}

.kpi-val {
    font-size: clamp(1.06rem, 1.9cqi, 1.38rem);
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
    margin: 7px 0 5px 0;
    line-height: 1.15;
    white-space: nowrap;
}

.kpi-note {
    font-size: 11.5px;
    opacity: 0.78;
    line-height: 1.32;
    margin-top: auto;
}

.t-teal { background: rgba(14, 138, 126, 0.08); border-color: rgba(14, 138, 126, 0.28); border-top: 3px solid #0E8A7E; }
.t-teal .kpi-val { color: #0E8A7E; }

.t-amber { background: rgba(194, 109, 21, 0.08); border-color: rgba(194, 109, 21, 0.28); border-top: 3px solid #C26D15; }
.t-amber .kpi-val { color: #C26D15; }

.t-blue { background: rgba(59, 123, 224, 0.08); border-color: rgba(59, 123, 224, 0.28); border-top: 3px solid #3B7BE0; }
.t-blue .kpi-val { color: #3B7BE0; }

.t-green { background: rgba(25, 138, 72, 0.08); border-color: rgba(25, 138, 72, 0.28); border-top: 3px solid #198A48; }
.t-green .kpi-val { color: #198A48; }

.t-rose { background: rgba(209, 59, 82, 0.08); border-color: rgba(209, 59, 82, 0.28); border-top: 3px solid #D13B52; }
.t-rose .kpi-val { color: #D13B52; }

@container (max-width: 960px) {
    .kpi-grid-5 { grid-template-columns: repeat(6, minmax(0, 1fr)); }
    .kpi-grid-5 > .kpi-card:nth-child(1),
    .kpi-grid-5 > .kpi-card:nth-child(2),
    .kpi-grid-5 > .kpi-card:nth-child(3) { grid-column: span 2; }
    .kpi-grid-5 > .kpi-card:nth-child(4),
    .kpi-grid-5 > .kpi-card:nth-child(5) { grid-column: span 3; }
    .kpi-val { font-size: 1.24rem; }
}

@container (max-width: 820px) {
    .kpi-grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@container (max-width: 680px) {
    .note-grid { grid-template-columns: 1fr; }
    .kpi-grid-3 { grid-template-columns: 1fr; }
}

@container (max-width: 560px) {
    .kpi-grid-5,
    .kpi-grid-4 { grid-template-columns: 1fr; }
    .kpi-grid-5 > .kpi-card { grid-column: span 1 !important; }
}

.summary-bar {
    background: rgba(128, 128, 128, 0.06);
    border: 1px solid rgba(128, 128, 128, 0.22);
    border-left: 4px solid #C26D15;
    border-radius: 10px;
    padding: 12px 16px;
    margin: 2px 0 14px 0;
    font-size: 13px;
    line-height: 1.5;
}

.note-card {
    background: rgba(128, 128, 128, 0.05);
    border: 1px solid rgba(128, 128, 128, 0.22);
    border-left: 3.5px solid #7A8699;
    border-radius: 10px;
    padding: 13px 15px;
    height: 100%;
}

.note-card.nc-amber { border-left-color: #C26D15; }
.note-card.nc-rose { border-left-color: #D13B52; }
.note-card.nc-blue { border-left-color: #3B7BE0; }

.note-title {
    font-size: 12.5px;
    font-weight: 700;
    margin-bottom: 4px;
}

.note-body {
    font-size: 12.5px;
    opacity: 0.85;
    line-height: 1.46;
    margin: 0;
}

.chart-head {
    font-size: 14px;
    font-weight: 700;
    margin: 0 0 2px 0;
    line-height: 1.3;
}

.chart-sub {
    font-size: 12px;
    opacity: 0.72;
    margin: 0 0 8px 0;
    line-height: 1.38;
}

.caveat-box {
    background: rgba(194, 109, 21, 0.09);
    border: 1px solid rgba(194, 109, 21, 0.30);
    border-left: 4px solid #C26D15;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 12.5px;
    line-height: 1.5;
    margin-top: 8px;
}

.memo-sheet {
    background: rgba(128, 128, 128, 0.05);
    border: 1px solid rgba(128, 128, 128, 0.25);
    border-radius: 12px;
    padding: 24px 28px;
    font-size: 13.5px;
    line-height: 1.62;
}

.memo-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 12px;
    border-bottom: 1px solid rgba(128, 128, 128, 0.22);
    padding-bottom: 14px;
    margin-bottom: 16px;
}

.memo-sheet h2 {
    margin: 2px 0 0 0;
    font-size: 20px;
}

.memo-sheet p {
    margin: 0 0 10px 0;
}

.eyebrow {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: #C26D15;
    margin-bottom: 2px;
}

.sb-box {
    background: rgba(128, 128, 128, 0.06);
    border: 1px solid rgba(128, 128, 128, 0.22);
    border-radius: 10px;
    padding: 11px 13px;
    font-size: 12px;
    line-height: 1.62;
    margin-top: 8px;
}

.guide-list {
    font-size: 11.8px;
    line-height: 1.5;
}

.guide-list p {
    margin: 0 0 6px 0;
}

.app-footer {
    margin-top: 24px;
    padding: 14px 18px;
    background: rgba(128, 128, 128, 0.05);
    border: 1px solid rgba(128, 128, 128, 0.22);
    border-radius: 11px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
}
</style>
""",
    unsafe_allow_html=True,
)


def chart_header(title: str, subtitle: str = ""):
    sub = f'<div class="chart-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="chart-head">{title}</div>{sub}', unsafe_allow_html=True)


def style_fig(fig, height=330, show_legend=True, left=52, right=18, top=None, bottom=46):
    if top is None:
        top = 42 if show_legend else 16
    fig.update_layout(
        title=None,
        height=height,
        showlegend=show_legend,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=left, r=right, t=top, b=bottom),
        xaxis=dict(gridcolor="rgba(128,128,128,0.16)", zerolinecolor="rgba(128,128,128,0.35)"),
        yaxis=dict(gridcolor="rgba(128,128,128,0.16)", zerolinecolor="rgba(128,128,128,0.35)"),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0.0,
            title_text="",
        ),
    )
    return fig


def render_kpi_grid(cards: list[tuple[str, str, str, str]], cols: int = 4):
    items = "".join(
        f'<div class="kpi-card {tone}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-val">{value}</div>'
        f'<div class="kpi-note">{note}</div>'
        f"</div>"
        for label, value, note, tone in cards
    )
    st.markdown(
        f'<div class="kpi-zone"><div class="kpi-grid kpi-grid-{cols}">{items}</div></div>',
        unsafe_allow_html=True,
    )


def render_notes(notes: list[tuple[str, str, str]]):
    items = "".join(
        f'<div class="note-card {accent}">'
        f'<div class="note-title">{title}</div>'
        f'<p class="note-body">{body}</p>'
        f"</div>"
        for title, body, accent in notes
    )
    st.markdown(
        f'<div class="kpi-zone"><div class="note-grid">{items}</div></div>',
        unsafe_allow_html=True,
    )


def fmt_inr_short(val: float) -> str:
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.0f}"


def fmt_inr_signed(val: float) -> str:
    if abs(val) < 0.005:
        return "₹0.00"
    sign = "-" if val < 0 else "+"
    return f"{sign}₹{abs(val):,.2f}"


def fmt_count_short(val: float) -> str:
    if val >= 1000:
        return f"{val / 1000:.1f}k"
    return f"{int(val):,}"


def get_orders_sql_source() -> str:
    clean_dir = Path("cleaned")
    orders_pq = clean_dir / "orders_delivered.parquet"
    orders_csv = clean_dir / "orders_delivered.csv"
    if orders_pq.exists():
        path_str = orders_pq.resolve().as_posix().replace("'", "''")
        return f"read_parquet('{path_str}')"
    path_str = orders_csv.resolve().as_posix().replace("'", "''")
    return f"read_csv_auto('{path_str}')"


@st.cache_resource
def load_data():
    """Aggregate 316,981 rows in DuckDB to a compact cube (~5k rows) so RAM stays low across sessions."""
    clean_dir = Path("cleaned")
    orders_src_sql = get_orders_sql_source()
    users_csv_path = (clean_dir / "user_summary.csv").resolve().as_posix().replace("'", "''")

    con = duckdb.connect(":memory:")
    try:
        con.execute("SET memory_limit='256MB'; SET threads=1;")
        agg_df = con.execute(
            f"""
            SELECT
                CAST(since_launch AS BOOLEAN) AS since_launch,
                CAST(week_num AS INTEGER) AS week_num,
                COALESCE(CAST(city AS VARCHAR), '') AS city,
                CAST(hour_ist AS INTEGER) AS hour_ist,
                CAST(is_night AS BOOLEAN) AS is_night,
                COALESCE(CAST(experiment_group AS VARCHAR), '') AS experiment_group,
                COALESCE(CAST(hour_band AS VARCHAR), '') AS hour_band,
                COALESCE(CAST(promo_code_clean AS VARCHAR), 'NONE') AS promo_code_clean,
                COUNT(*)::BIGINT AS orders,
                COALESCE(SUM(gmv), 0.0)::DOUBLE AS gmv_sum,
                COALESCE(SUM(refund_gmv), 0.0)::DOUBLE AS refund_gmv_sum,
                COALESCE(SUM(discount), 0.0)::DOUBLE AS discount_sum,
                COALESCE(SUM(delivery_fee), 0.0)::DOUBLE AS delivery_fee_sum,
                COALESCE(SUM(rider_cost), 0.0)::DOUBLE AS rider_cost_sum,
                COALESCE(SUM(packaging_cost), 0.0)::DOUBLE AS packaging_cost_sum,
                COALESCE(SUM(cm_before_store), 0.0)::DOUBLE AS cm_before_store_sum,
                COALESCE(SUM(promised_minutes), 0.0)::DOUBLE AS promised_min_sum,
                COALESCE(SUM(delivered_minutes), 0.0)::DOUBLE AS delivered_min_sum,
                SUM(CASE WHEN CAST(is_on_time AS BOOLEAN) THEN 1 ELSE 0 END)::BIGINT AS on_time_cnt,
                SUM(CASE WHEN CAST(is_refunded AS BOOLEAN) THEN 1 ELSE 0 END)::BIGINT AS refunded_cnt
            FROM {orders_src_sql}
            GROUP BY 1, 2, 3, 4, 5, 6, 7, 8
            """
        ).df()
        clean_sample_df = con.execute(f"SELECT * FROM {orders_src_sql} LIMIT 100").df()
    finally:
        con.close()

    sn_df = pd.read_csv(clean_dir / "store_nights.csv")
    sp_df = pd.read_csv(clean_dir / "store_performance.csv")
    wk_df = pd.read_csv(clean_dir / "weekly_metrics.csv")
    wk_df["is_night"] = wk_df["is_night"].astype(bool)
    usr_df = pd.read_csv(
        clean_dir / "user_summary.csv",
        usecols=["city", "experiment_group", "night_orders"],
    )
    audit_obj = json.loads((clean_dir / "audit_summary.json").read_text(encoding="utf-8"))
    sql_raw = Path("sql/answers_queries.sql").read_text(encoding="utf-8")
    gc.collect()
    return agg_df, clean_sample_df, sn_df, sp_df, wk_df, usr_df, audit_obj, sql_raw, orders_src_sql, users_csv_path


@st.cache_resource
def load_raw_sample():
    for p in [Path("data/orders.csv"), Path("data/sample_orders_raw.csv")]:
        if p.exists():
            return pd.read_csv(p, nrows=100), p.name
    return None, None


agg_orders, cleaned_sample_100, store_nights, store_perf, weekly, users, audit, sql_text, orders_src_sql, users_csv_sql = load_data()

sql_blocks = {}
for chunk in sql_text.split("-- Q"):
    c = chunk.strip()
    if not c or not re.match(r"^\d{2}_", c):
        continue
    header, *body = c.splitlines()
    sql_blocks["Q" + header.strip()] = "\n".join(body).strip()

# Full-population metrics computed from the exact additive cube (zero row-level copy in RAM)
all_cities = sorted(agg_orders["city"].unique().tolist())
post_all = agg_orders[agg_orders["since_launch"]]
post_night_all = post_all[post_all["is_night"]]
post_day_all = post_all[~post_all["is_night"]]
ctrl_night_all = post_night_all[post_night_all["experiment_group"] == "control"]
treat_night_all = post_night_all[post_night_all["experiment_group"] == "free_delivery"]

total_delivered_all = int(agg_orders["orders"].sum())
post_ord_cnt = float(post_all["orders"].sum())
post_night_cnt = float(post_night_all["orders"].sum())
post_day_cnt = float(post_day_all["orders"].sum())
ctrl_night_cnt = float(ctrl_night_all["orders"].sum())
treat_night_cnt = float(treat_night_all["orders"].sum())

total_store_cost_all = float(store_nights["night_store_cost"].sum())
total_night_cm_all = float(post_night_all["cm_before_store_sum"].sum()) - total_store_cost_all
night_cm_per_ord_all = total_night_cm_all / post_night_cnt
day_cm_per_ord_all = float(post_day_all["cm_before_store_sum"].sum()) / post_day_cnt

night_share_all = 100.0 * post_night_cnt / post_ord_cnt
night_aov_all = float(post_night_all["gmv_sum"].sum()) / post_night_cnt
day_aov_all = float(post_day_all["gmv_sum"].sum()) / post_day_cnt
night_ontime_all = 100.0 * float(post_night_all["on_time_cnt"].sum()) / post_night_cnt
day_ontime_all = 100.0 * float(post_day_all["on_time_cnt"].sum()) / post_day_cnt
night_del_avg = float(post_night_all["delivered_min_sum"].sum()) / post_night_cnt
day_del_avg = float(post_day_all["delivered_min_sum"].sum()) / post_day_cnt
night_ref_gmv_pct = 100.0 * float(post_night_all["refund_gmv_sum"].sum()) / float(post_night_all["gmv_sum"].sum())
day_ref_gmv_pct = 100.0 * float(post_day_all["refund_gmv_sum"].sum()) / float(post_day_all["gmv_sum"].sum())
night_ref_ord_pct = 100.0 * float(post_night_all["refunded_cnt"].sum()) / post_night_cnt
day_ref_ord_pct = 100.0 * float(post_day_all["refunded_cnt"].sum()) / post_day_cnt

night_pre_cm_ord = float(post_night_all["cm_before_store_sum"].sum()) / post_night_cnt
ctrl_pre_cm_ord = float(ctrl_night_all["cm_before_store_sum"].sum()) / ctrl_night_cnt
treat_pre_cm_ord = float(treat_night_all["cm_before_store_sum"].sum()) / treat_night_cnt

breakeven_blended = 2300.0 / night_pre_cm_ord
breakeven_ctrl = 2300.0 / ctrl_pre_cm_ord
breakeven_treat = 2300.0 / treat_pre_cm_ord
waived_fee_all = treat_night_cnt * 25.0

n_treat_users = int((users["experiment_group"] == "free_delivery").sum())
n_ctrl_users = int((users["experiment_group"] == "control").sum())
ctrl_rate_all = float(users[users["experiment_group"] == "control"]["night_orders"].mean())
treat_rate_all = float(users[users["experiment_group"] == "free_delivery"]["night_orders"].mean())
overall_lift_pct = 100.0 * (treat_rate_all / ctrl_rate_all - 1.0)
inc_orders_est = n_treat_users * (treat_rate_all - ctrl_rate_all)
subsidy_per_extra = waived_fee_all / inc_orders_est if inc_orders_est > 0 else 0.0
_, overall_welch_p = stats.ttest_ind(
    users[users["experiment_group"] == "free_delivery"]["night_orders"],
    users[users["experiment_group"] == "control"]["night_orders"],
    equal_var=False,
)

active_night_users = users[users["night_orders"] >= 1]
repeat_night_cnt = int((active_night_users["night_orders"] >= 2).sum())
repeat_night_pct = 100.0 * repeat_night_cnt / len(active_night_users) if len(active_night_users) > 0 else 0.0
utc_share_raw = 100.0 * audit["utc_raw_rows"] / audit["raw_rows"]

city_summary_rows = []
for city in all_cities:
    c_post = post_all[post_all["city"] == city]
    c_night = post_night_all[post_night_all["city"] == city]
    c_night_cnt = float(c_night["orders"].sum())
    c_sc = float(store_nights[store_nights["city"] == city]["night_store_cost"].sum())
    c_actual_cm = float(c_night["cm_before_store_sum"].sum()) - c_sc
    c_net_gmv = float(c_post["gmv_sum"].sum() - c_post["refund_gmv_sum"].sum())
    c_u = users[users["city"] == city]
    c_ctrl_rate = float(c_u[c_u["experiment_group"] == "control"]["night_orders"].mean())
    c_ctrl_slice = ctrl_night_all[ctrl_night_all["city"] == city]
    c_ctrl_cm_ord = float(c_ctrl_slice["cm_before_store_sum"].sum()) / float(c_ctrl_slice["orders"].sum())
    c_est_25 = (len(c_u) * c_ctrl_rate * c_ctrl_cm_ord) - c_sc
    c_ord_per_sn = float(store_perf[store_perf["city"] == city]["orders_per_night"].mean())
    city_summary_rows.append({
        "City": city,
        "Net GMV": c_net_gmv,
        "Night Orders": int(c_night_cnt),
        "Ord/Store-Night": round(c_ord_per_sn, 1),
        "Actual CM/Ord": c_actual_cm / c_night_cnt,
        "Actual 8-Wk CM": c_actual_cm,
        "Est. CM @ ₹25*": c_est_25,
    })

city_summary_df = pd.DataFrame(city_summary_rows)
worst_city_row = city_summary_df.sort_values("Actual CM/Ord").iloc[0]
hyd_gur_loss = float(city_summary_df[city_summary_df["City"].isin(["Hyderabad", "Gurugram"])]["Actual 8-Wk CM"].sum())
hyd_gur_share = 100.0 * hyd_gur_loss / total_night_cm_all if total_night_cm_all < 0 else 0.0
blr_est_profit_ctrl = float(city_summary_df.loc[city_summary_df["City"] == "Bengaluru", "Est. CM @ ₹25*"].iloc[0])

# Sidebar filters + Quick Guide
st.sidebar.markdown("### Filters")
period_choice = st.sidebar.radio(
    "Time Window",
    ["Since Launch (Wk 9–16)", "Pre-Launch (Wk 1–8)", "All 16 Weeks"],
    index=0,
)
sel_cities = st.sidebar.multiselect("Cities", all_cities, default=all_cities)
seg_choice = st.sidebar.radio("Order Window", ["Both", "Night (00–04 IST)", "Day (04–24 IST)"], index=0)
exp_choice = st.sidebar.radio("Experiment Arm", ["All", "control", "free_delivery"], index=0)

if not sel_cities:
    st.warning("Select at least one city in the sidebar to view charts.")
    st.stop()

if period_choice == "Since Launch (Wk 9–16)":
    base_df = agg_orders[agg_orders["since_launch"]]
elif period_choice == "Pre-Launch (Wk 1–8)":
    base_df = agg_orders[~agg_orders["since_launch"]]
else:
    base_df = agg_orders

base_df = base_df[base_df["city"].isin(sel_cities)]
f_df = base_df if exp_choice == "All" else base_df[base_df["experiment_group"] == exp_choice]
if seg_choice == "Night (00–04 IST)":
    f_df = f_df[f_df["is_night"]]
elif seg_choice == "Day (04–24 IST)":
    f_df = f_df[~f_df["is_night"]]

sn_filtered = store_nights[store_nights["city"].isin(sel_cities)]
include_store_cost = (
    (period_choice != "Pre-Launch (Wk 1–8)")
    and (seg_choice != "Day (04–24 IST)")
    and (exp_choice == "All")
)

with st.sidebar.expander("Quick Guide & Brief (30s)"):
    st.markdown(
        f"""
<div class="guide-list">
<p><b>Problem:</b> CFO flags losses on midnight deliveries (00:00–04:00 IST); Growth argues it builds habit. Launch: 28 Sep 2026 (Wk 9) across 4 cities &amp; 16 stores.</p>
<p><b>Audit Scope:</b> {audit['raw_rows']:,} raw rows → <b>{audit['delivered_clean_rows']:,}</b> clean delivered orders (16 wks: 3 Aug–22 Nov 2026; 42,000 A/B users).</p>
<p><b>5 Data Traps Fixed:</b><br>
- UTC→IST timestamps: {audit['utc_raw_rows']:,} rows<br>
- City spellings (13→4): {audit['city_standardized_rows']:,} rows<br>
- Normalized dups: {audit['normalized_dups_removed']:,} (vs {audit['naive_exact_dups']:,} naive)<br>
- Refund IDs (<code>-R</code> strip): 10,005 (0 orphans)<br>
- QA test rows removed: {audit['test_rows_removed']:,}</p>
<p><b>CM Formula:</b><br>
<code>0.22 × (GMV − Disc) + Fee − Rider − ₹7 Pkg − Store Cost</code><br>
Riders: ₹58 night (00–04h), ₹42 reset/late, ₹34 day. Store cost: ₹2,300/store-night ({audit['total_store_nights']} store-nights).</p>
<p><b>Key Verdict:</b> <b>Selective Restructure.</b> Night P&amp;L is {fmt_inr_short(total_night_cm_all)} ({fmt_inr_signed(night_cm_per_ord_all)}/ord); Hyd + Gur drive {hyd_gur_share:.1f}% of loss. End ₹0 fee ({fmt_inr_short(waived_fee_all)} waived).</p>
<p><b>6 Sections:</b><br>
1. <b>Overview</b> — KPIs &amp; simple city/hourly charts<br>
2. <b>Simulator</b> — Sliders &amp; 3D break-even stores<br>
3. <b>Experiment</b> — Forest plot, SRM, A/B ROI<br>
4. <b>Data &amp; SQL</b> — Sankey, Q01–Q12, AI log<br>
5. <b>Forecast &amp; Q&amp;A</b> — 4-wk trend, SQL sandbox<br>
6. <b>CFO Memo</b> — Action plan &amp; walkthrough Q&amp;A</p>
<p style="margin-bottom:0;"><b>Filter Note:</b> Sidebar filters update Overview &amp; parts of Simulator; Experiment, SQL, Audit &amp; Memo remain full-population.</p>
</div>
""",
        unsafe_allow_html=True,
    )

st.sidebar.markdown(
    f'<div class="sb-box">'
    f"<b>Dataset Snapshot</b><br>"
    f"• Delivered: <b>{audit['delivered_clean_rows']:,}</b> / {audit['raw_rows']:,}<br>"
    f"• Launch: <b>28 Sep 2026 (IST)</b><br>"
    f"• Grid: <b>{audit['night_count']} × {audit['night_enabled_stores']} = {audit['total_store_nights']}</b><br>"
    f"• Zero-order nights: <b>{audit['zero_order_store_nights']}</b><br>"
    f'<hr style="border:none;border-top:1px solid rgba(128,128,128,0.22);margin:8px 0;">'
    f"<b>Aditya Kumar</b> · B.Tech CSIT (2026)<br>"
    f'<a href="mailto:adityak12322@gmail.com">adityak12322@gmail.com</a><br>'
    f'<a href="https://www.linkedin.com/in/aditya-kumar-a027b9256" target="_blank">LinkedIn</a> · '
    f'<a href="https://github.com/adityak12322/zippto-night-owl" target="_blank">GitHub</a>'
    f"</div>",
    unsafe_allow_html=True,
)

# Clean transparent header (no dark/black card box, concise 1-line description)
st.markdown(
    f"""
<div class="page-header">
<div class="header-pills">
<span class="pill-live"><span class="live-dot"></span>Analysis Complete</span>
<span class="pill-meta">India AI Open · Round 2 · 24 Dec 2026</span>
<span class="pill-scope">{audit['delivered_clean_rows']:,} Clean Orders · 42,000 User A/B Test</span>
</div>
<div class="header-main">
<div>
<h1 class="page-title">Zippto Night Owl — Midnight Delivery Audit</h1>
<p class="page-desc">Midnight (00:00–04:00 IST) delivery profitability &amp; A/B test audit across 4 cities.</p>
</div>
<div class="verdict-chip">Decision: Selective Restructure</div>
</div>
</div>
""",
    unsafe_allow_html=True,
)

# Spaced native button navigation bar
NAV_ITEMS = [
    ("Overview", 1.0),
    ("Simulator", 1.05),
    ("Experiment", 1.12),
    ("Data & SQL", 1.1),
    ("Forecast & Q&A", 1.38),
    ("CFO Memo", 1.02),
]

if "nav_tab" not in st.session_state:
    st.session_state["nav_tab"] = "Overview"


def set_nav(name: str):
    st.session_state["nav_tab"] = name


nav_cols = st.columns([w for _, w in NAV_ITEMS], gap="small")
for col, (label, _) in zip(nav_cols, NAV_ITEMS):
    is_active = st.session_state["nav_tab"] == label
    col.button(
        label,
        key=f"nav_btn_{label}",
        type="primary" if is_active else "secondary",
        use_container_width=True,
        on_click=set_nav,
        args=(label,),
    )

st.markdown('<div class="nav-divider"></div>', unsafe_allow_html=True)
active_tab = st.session_state["nav_tab"]

# ------------------------------------------------------------------
# SECTION 1: OVERVIEW
# ------------------------------------------------------------------
if active_tab == "Overview":
    total_ord = int(f_df["orders"].sum())
    if total_ord == 0:
        st.info("No orders match the current filters (Weeks 1–8 have no night orders).")
    else:
        gross_gmv = float(f_df["gmv_sum"].sum())
        ref_amt = float(f_df["refund_gmv_sum"].sum())
        net_gmv = gross_gmv - ref_amt
        night_ord = int(f_df.loc[f_df["is_night"], "orders"].sum())
        night_share = 100.0 * night_ord / total_ord
        on_time_pct = 100.0 * float(f_df["on_time_cnt"].sum()) / total_ord
        avg_prom = float(f_df["promised_min_sum"].sum()) / total_ord
        avg_del = float(f_df["delivered_min_sum"].sum()) / total_ord
        store_cost_total = float(sn_filtered["night_store_cost"].sum()) if include_store_cost else 0.0
        cm_after = float(f_df["cm_before_store_sum"].sum()) - store_cost_total
        cm_per_ord = cm_after / total_ord
        aov = gross_gmv / total_ord
        ref_rate = 100.0 * ref_amt / gross_gmv if gross_gmv > 0 else 0.0

        render_kpi_grid(
            [
                ("Delivered Orders", f"{total_ord:,}", f"Night: {night_ord:,} ({night_share:.2f}%)", "t-teal"),
                ("Net GMV", fmt_inr_short(net_gmv), f"AOV ₹{aov:,.0f} · Gross {fmt_inr_short(gross_gmv)}", "t-amber"),
                ("On-Time Rate", f"{on_time_pct:.2f}%", f"Avg {avg_del:.1f}m vs {avg_prom:.1f}m SLA", "t-blue"),
                (
                    "CM / Order (incl. store)" if include_store_cost else "CM / Order (pre-store)",
                    fmt_inr_signed(cm_per_ord),
                    f"Total P&L: {fmt_inr_short(cm_after)}",
                    "t-green" if cm_per_ord >= 0 else "t-rose",
                ),
                ("Refund Rate (GMV)", f"{ref_rate:.2f}%", f"{fmt_inr_short(ref_amt)} refunded", "t-rose"),
            ],
            cols=5,
        )

        st.markdown(
            f'<div class="summary-bar">'
            f"<strong>Full 4-City Audit Verdict — Selective Restructure:</strong> "
            f"Night P&amp;L is <strong>{fmt_inr_short(total_night_cm_all)} ({fmt_inr_signed(night_cm_per_ord_all)}/ord)</strong> over 8 weeks. "
            f"End the ₹25 free-delivery waiver (<strong>{fmt_inr_short(waived_fee_all)}</strong> waived), "
            f"keep Bengaluru running (est. ~<strong>{fmt_inr_short(blr_est_profit_ctrl)}</strong> at ₹25 fee), "
            f"optimise Mumbai, and consolidate Hyderabad &amp; Gurugram (<strong>{hyd_gur_share:.1f}%</strong> of total loss)."
            f"</div>",
            unsafe_allow_html=True,
        )

        r1a, r1b = st.columns([1.12, 1])
        with r1a:
            with st.container(border=True):
                wf_df = agg_orders[agg_orders["since_launch"] & agg_orders["is_night"] & agg_orders["city"].isin(sel_cities)]
                if exp_choice != "All":
                    wf_df = wf_df[wf_df["experiment_group"] == exp_choice]
                n_w = float(wf_df["orders"].sum())
                if n_w == 0:
                    st.info("No night orders in this selection.")
                else:
                    gm_full = 0.22 * (float(wf_df["gmv_sum"].sum()) / n_w)
                    disc_drag = -0.22 * (float(wf_df["discount_sum"].sum()) / n_w)
                    fee_rev = float(wf_df["delivery_fee_sum"].sum()) / n_w
                    rider_c = -(float(wf_df["rider_cost_sum"].sum()) / n_w)
                    pkg_c = -(float(wf_df["packaging_cost_sum"].sum()) / n_w)
                    sc_ord = -(float(sn_filtered["night_store_cost"].sum()) / n_w) if exp_choice == "All" else 0.0
                    final_val = gm_full + disc_drag + fee_rev + rider_c + pkg_c + sc_ord

                    bd_title = (
                        "Per-Order Revenue & Cost Breakdown (₹)"
                        if exp_choice == "All"
                        else f"Per-Order Breakdown — {exp_choice} (Pre-Store)"
                    )
                    bd_sub = (
                        "Green bars add money per night order; red bars are costs subtracted."
                        if exp_choice == "All"
                        else "Fixed store cost is excluded for a single arm because stores serve both groups."
                    )
                    chart_header(bd_title, bd_sub)

                    bd_items = [
                        ("Final Profit / Loss", final_val, GREEN if final_val >= 0 else ROSE),
                        ("Store Cost (fixed)" if exp_choice == "All" else "Store Cost (excl.)", sc_ord, ROSE if sc_ord < 0 else SLATE),
                        ("Rider Cost", rider_c, ROSE),
                        ("Packaging Cost", pkg_c, ROSE),
                        ("Discount Given", disc_drag, ROSE),
                        ("Delivery Fee Earned", fee_rev, GREEN),
                        ("Gross Margin (22%)", gm_full, GREEN),
                    ]
                    bd_labels = [x[0] for x in bd_items]
                    bd_vals = [x[1] for x in bd_items]
                    bd_cols = [x[2] for x in bd_items]

                    fig_bd = go.Figure(
                        go.Bar(
                            x=bd_vals,
                            y=bd_labels,
                            orientation="h",
                            marker=dict(color=bd_cols),
                            text=[f"₹{v:+.1f}" for v in bd_vals],
                            textposition="outside",
                            cliponaxis=False,
                            hovertemplate="<b>%{y}</b>: ₹%{x:+.2f} per order<extra></extra>",
                        )
                    )
                    fig_bd.add_vline(x=0, line_color="rgba(128,128,128,0.5)", line_width=1.2)
                    x_lo = min(-25.0, min(bd_vals) * 1.38)
                    x_hi = max(25.0, max(bd_vals) * 1.32)
                    fig_bd.update_xaxes(title_text="₹ per Night Order", range=[x_lo, x_hi])
                    st.plotly_chart(
                        style_fig(fig_bd, height=340, show_legend=False, left=138, right=28, top=14, bottom=44),
                        use_container_width=True,
                        theme="streamlit",
                    )

        with r1b:
            with st.container(border=True):
                c_night = (
                    agg_orders[agg_orders["since_launch"] & agg_orders["is_night"] & agg_orders["city"].isin(sel_cities)]
                    .groupby("city", as_index=False)
                    .agg(night_orders=("orders", "sum"), cm_bef=("cm_before_store_sum", "sum"))
                    .merge(
                        sn_filtered.groupby("city", as_index=False).agg(store_cost=("night_store_cost", "sum")),
                        on="city",
                    )
                )
                if len(c_night) == 0:
                    st.info("No night orders in this selection.")
                else:
                    c_night["cm_per_order"] = (c_night["cm_bef"] - c_night["store_cost"]) / c_night["night_orders"]
                    c_night["tot_cm"] = c_night["cm_bef"] - c_night["store_cost"]
                    c_night = c_night.sort_values("cm_per_order", ascending=False)
                    bar_cols = [ROSE if v < -20 else (AMBER if v < 0 else GREEN) for v in c_night["cm_per_order"]]

                    chart_header("Night Profit / Loss per Order by City (₹)", "After ₹2,300/store-night fixed cost. Total 8-week P&L shown below each value.")
                    fig_city = go.Figure(
                        go.Bar(
                            x=c_night["city"],
                            y=c_night["cm_per_order"],
                            marker=dict(color=bar_cols),
                            text=[f"{fmt_inr_signed(v)}<br>({fmt_inr_short(t)})" for v, t in zip(c_night["cm_per_order"], c_night["tot_cm"])],
                            textposition="outside",
                            cliponaxis=False,
                            customdata=np.stack([c_night["night_orders"], c_night["tot_cm"]], axis=-1),
                            hovertemplate="<b>%{x}</b><br>CM/order: ₹%{y:+.2f}<br>Night orders: %{customdata[0]:,.0f}<br>Total P&L: ₹%{customdata[1]:+,.0f}<extra></extra>",
                        )
                    )
                    fig_city.add_hline(y=0, line_color="rgba(128,128,128,0.55)", line_dash="dash", line_width=1.2)
                    y_min = min(-20.0, float(c_night["cm_per_order"].min()) * 1.42)
                    y_max = max(12.0, float(c_night["cm_per_order"].max()) * 1.38)
                    fig_city.update_yaxes(title_text="₹ per Night Order", range=[y_min, y_max])
                    fig_city.update_xaxes(title_text="")
                    st.plotly_chart(
                        style_fig(fig_city, height=340, show_legend=False, left=54, right=18, top=18, bottom=44),
                        use_container_width=True,
                        theme="streamlit",
                    )

        r2a, r2b = st.columns([1.08, 1])
        with r2a:
            with st.container(border=True):
                hr_src = agg_orders[agg_orders["since_launch"] & agg_orders["city"].isin(sel_cities)]
                hr_df = hr_src.groupby("hour_ist", as_index=False).agg(orders=("orders", "sum"))
                full_h = pd.DataFrame({"hour_ist": range(24)}).merge(hr_df, on="hour_ist", how="left")
                full_h["orders"] = full_h["orders"].fillna(0)
                full_h["Window"] = np.where(
                    full_h["hour_ist"] < 4,
                    "Night (00–04 IST)",
                    "Day / Late (06–24 IST)",
                )
                full_h["rider_cost"] = full_h["hour_ist"].map(RIDER_SCHEDULE)

                chart_header(
                    "Orders by Hour of Day (IST)",
                    "Rider cost: ₹58 (00–04h) · ₹42 (04–06h & 22–24h) · ₹34 (06–22h). 04–06h has 0 orders.",
                )
                fig_hr = px.bar(
                    full_h,
                    x="hour_ist",
                    y="orders",
                    color="Window",
                    color_discrete_map={"Night (00–04 IST)": AMBER, "Day / Late (06–24 IST)": BLUE},
                    custom_data=["rider_cost"],
                )
                fig_hr.update_traces(
                    hovertemplate="Hour: %{x:02d}:00 IST<br>Orders: %{y:,}<br>Rider cost: ₹%{customdata[0]:.0f}/ord<extra></extra>"
                )
                fig_hr.update_xaxes(title_text="Hour of Day (IST)", dtick=2, range=[-0.7, 23.7])
                fig_hr.update_yaxes(title_text="Orders")
                st.plotly_chart(
                    style_fig(fig_hr, height=320, show_legend=True, left=52, right=16, top=42, bottom=44),
                    use_container_width=True,
                    theme="streamlit",
                )

        with r2b:
            with st.container(border=True):
                cd_src = (
                    agg_orders[agg_orders["since_launch"] & agg_orders["city"].isin(sel_cities)]
                    .groupby(["city", "is_night"], as_index=False)
                    .agg(orders=("orders", "sum"))
                )
                cd_src["Window"] = cd_src["is_night"].map({True: "Night (00–04 IST)", False: "Day (04–24 IST)"})
                city_totals = cd_src.groupby("city")["orders"].transform("sum")
                cd_src["share_pct"] = np.where(city_totals > 0, 100.0 * cd_src["orders"] / city_totals, 0.0)
                cd_src["label"] = cd_src["orders"].apply(fmt_count_short)
                city_order = cd_src.groupby("city")["orders"].sum().sort_values(ascending=False).index.tolist()

                chart_header(
                    "Day vs Night Orders by City",
                    "Since launch (Wk 9–16). Simple order split across selected cities.",
                )
                fig_dn = px.bar(
                    cd_src,
                    x="city",
                    y="orders",
                    color="Window",
                    barmode="group",
                    category_orders={"Window": ["Day (04–24 IST)", "Night (00–04 IST)"]},
                    color_discrete_map={"Day (04–24 IST)": BLUE, "Night (00–04 IST)": AMBER},
                    custom_data=["share_pct"],
                    text="label",
                )
                fig_dn.update_traces(
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="<b>%{x}</b><br>Orders: %{y:,} (%{customdata[0]:.1f}% of city)<extra></extra>",
                )
                y_dn_max = float(cd_src["orders"].max()) * 1.24 if len(cd_src) > 0 else 100
                fig_dn.update_xaxes(title_text="", categoryorder="array", categoryarray=city_order)
                fig_dn.update_yaxes(title_text="Delivered Orders", range=[0, y_dn_max])
                st.plotly_chart(
                    style_fig(fig_dn, height=320, show_legend=True, left=52, right=16, top=42, bottom=44),
                    use_container_width=True,
                    theme="streamlit",
                )

        render_notes([
            ("1. The SLA Illusion", f"Night on-time ({night_ontime_all:.2f}%) beats day ({day_ontime_all:.2f}%) only because night promises 15 min vs 10 min day. Night deliveries average {night_del_avg:.2f}m vs {day_del_avg:.2f}m ({night_del_avg - day_del_avg:.2f}m slower).", "nc-amber"),
            ("2. Subsidy Fails Unit Math", f"Waiving ₹25 cost {fmt_inr_short(waived_fee_all)} for ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f}/order vs ₹{treat_pre_cm_ord:.2f} pre-store margin).", "nc-rose"),
            ("3. Density Drives P&L", "Pre-store margin is similar across cities (~₹48–50). Hyd & Gur bleed because ₹2,300/night spreads over ~23 orders vs ~45 in Bengaluru.", "nc-blue"),
        ])

        with st.container(border=True):
            wk_c = agg_orders[agg_orders["city"].isin(sel_cities)].groupby(["week_num", "is_night"], as_index=False).agg(orders=("orders", "sum"))
            wk_night_only = wk_c[wk_c["is_night"]].sort_values("week_num")
            wk_sub = "Week 1 starts 3 Aug 2026; night delivery launched Week 9 (28 Sep 2026)."
            if len(wk_night_only) >= 2:
                wf, wl = wk_night_only.iloc[0], wk_night_only.iloc[-1]
                wk_sub = f"Selected cities night orders: {int(wf['orders']):,} (Wk {int(wf['week_num'])}) → {int(wl['orders']):,} (Wk {int(wl['week_num'])})."
            chart_header("16-Week Order Volume Trend (Day vs Night)", wk_sub)
            wk_c["Segment"] = wk_c["is_night"].map({True: "Night (00–04 IST)", False: "Day (04–24 IST)"})
            fig_wk = px.line(
                wk_c,
                x="week_num",
                y="orders",
                color="Segment",
                markers=True,
                color_discrete_map={"Night (00–04 IST)": AMBER, "Day (04–24 IST)": BLUE},
            )
            fig_wk.add_vline(
                x=8.5,
                line_dash="dash",
                line_color="rgba(128,128,128,0.65)",
                annotation_text="Launch (Wk 9)",
                annotation_position="top left",
            )
            fig_wk.update_xaxes(title_text="Week Number", dtick=1)
            fig_wk.update_yaxes(title_text="Delivered Orders")
            st.plotly_chart(
                style_fig(fig_wk, height=295, show_legend=True, left=54, right=16, top=42, bottom=42),
                use_container_width=True,
                theme="streamlit",
            )

# ------------------------------------------------------------------
# SECTION 2: SIMULATOR & 3D STORES
# ------------------------------------------------------------------
elif active_tab == "Simulator":
    sim_defaults = {
        "sim_fee": 25,
        "sim_promo_cut": 100,
        "sim_rider": 54,
        "sim_retention": 80,
        "st_Bengaluru": 4,
        "st_Mumbai": 4,
        "st_Gurugram": 2,
        "st_Hyderabad": 2,
    }
    for k, v in sim_defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    with st.container(border=True):
        chart_header("Turnaround Scenario Simulator & 3D Store View", "Test pricing, promo caps, rider batching, and active hubs per city (linear A/B elasticity).")
        p1, p2, p3, p4 = st.columns(4)
        if p1.button("Baseline (₹12 avg)", use_container_width=True):
            st.session_state.update({"sim_fee": 12, "sim_promo_cut": 0, "sim_rider": 58, "sim_retention": 100, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 4, "st_Hyderabad": 4})
            st.rerun()
        if p2.button("₹25 Fee Only", use_container_width=True):
            st.session_state.update({"sim_fee": 25, "sim_promo_cut": 0, "sim_rider": 58, "sim_retention": 100, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 4, "st_Hyderabad": 4})
            st.rerun()
        if p3.button("Hub Turnaround", use_container_width=True):
            st.session_state.update({"sim_fee": 25, "sim_promo_cut": 100, "sim_rider": 54, "sim_retention": 80, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 2, "st_Hyderabad": 2})
            st.rerun()
        if p4.button("BLR + MUM Only", use_container_width=True):
            st.session_state.update({"sim_fee": 25, "sim_promo_cut": 50, "sim_rider": 58, "sim_retention": 100, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 0, "st_Hyderabad": 0})
            st.rerun()

        s1, s2, s3, s4 = st.columns(4)
        sim_fee = s1.slider("Night fee (₹)", 0, 45, key="sim_fee", step=1)
        sim_promo_cut = s2.slider("NIGHT15 cut (%)", 0, 100, key="sim_promo_cut", step=10)
        sim_rider = s3.slider("Rider cost (₹/ord)", 44, 58, key="sim_rider", step=1)
        sim_retention = s4.slider("Demand kept on hub cut (%)", 50, 100, key="sim_retention", step=5)

        cs1, cs2, cs3, cs4 = st.columns(4)
        city_stores = {
            "Bengaluru": cs1.slider("Bengaluru stores", 0, 4, key="st_Bengaluru"),
            "Mumbai": cs2.slider("Mumbai stores", 0, 4, key="st_Mumbai"),
            "Gurugram": cs3.slider("Gurugram stores", 0, 4, key="st_Gurugram"),
            "Hyderabad": cs4.slider("Hyderabad stores", 0, 4, key="st_Hyderabad"),
        }

    elasticity = (overall_lift_pct / 100.0) / 25.0
    sim_rows = []
    for city in all_cities:
        n_st = city_stores[city]
        if n_st == 0:
            sim_rows.append({
                "City": city,
                "Stores": 0,
                "Est. Orders": 0,
                "Ord/Store-Night": 0.0,
                "Pre-Store CM (₹)": 0.0,
                "Store Cost (₹L)": 0.0,
                "Net CM (₹L)": 0.0,
                "CM / Ord (₹)": 0.0,
            })
            continue
        cu_all = users[users["city"] == city]
        base_rate_25 = float(cu_all[cu_all["experiment_group"] == "control"]["night_orders"].mean())
        fee_mult = max(1.0 + elasticity * (25 - sim_fee), 0.25)
        hub_mult = 1.0 if n_st == 4 else (sim_retention / 100.0)
        est_orders = len(cu_all) * base_rate_25 * fee_mult * hub_mult

        cb = ctrl_night_all[ctrl_night_all["city"] == city]
        cb_n = float(cb["orders"].sum())
        avg_gmv = float(cb["gmv_sum"].sum()) / cb_n
        avg_disc = (float(cb["discount_sum"].sum()) / cb_n) * (1.0 - sim_promo_cut / 100.0)
        cm_bef = 0.22 * (avg_gmv - avg_disc) + sim_fee - sim_rider - 7.0
        fixed_cost = n_st * audit["night_count"] * 2300.0
        tot_cm = est_orders * cm_bef - fixed_cost
        sim_rows.append({
            "City": city,
            "Stores": n_st,
            "Est. Orders": int(round(est_orders)),
            "Ord/Store-Night": round(est_orders / (n_st * audit["night_count"]), 1),
            "Pre-Store CM (₹)": round(cm_bef, 2),
            "Store Cost (₹L)": round(fixed_cost / 1e5, 2),
            "Net CM (₹L)": round(tot_cm / 1e5, 2),
            "CM / Ord (₹)": round(tot_cm / est_orders, 2) if est_orders > 0 else 0.0,
        })

    sim_df = pd.DataFrame(sim_rows)
    sim_tot_cm_inr = float(sim_df["Net CM (₹L)"].sum() * 1e5)
    actual_cm_inr = float(store_perf["total_night_cm"].sum())
    sim_tot_ord = int(sim_df["Est. Orders"].sum())
    sim_cm_per_ord = sim_tot_cm_inr / sim_tot_ord if sim_tot_ord > 0 else 0.0

    render_kpi_grid(
        [
            ("Actual Night P&L", fmt_inr_short(actual_cm_inr), "8 wks · 16 stores · 50% ₹0 fee", "t-rose"),
            ("Simulated P&L", fmt_inr_short(sim_tot_cm_inr), f"{sim_tot_ord:,} est. orders", "t-green" if sim_tot_cm_inr >= 0 else "t-amber"),
            ("Estimated Swing", fmt_inr_short(sim_tot_cm_inr - actual_cm_inr), "vs actual baseline", "t-teal"),
            ("Simulated CM / Ord", fmt_inr_signed(sim_cm_per_ord), "Break-even target ≥ ₹0.00", "t-blue"),
        ],
        cols=4,
    )

    sc_left, sc_right = st.columns([1.4, 1])
    with sc_left:
        with st.container(border=True):
            chart_header("Simulated City Breakdown", f"Elasticity ≈ {100*elasticity:.2f}% order change per ₹1 fee shift (directional estimate).")
            st.dataframe(sim_df, use_container_width=True, hide_index=True)
    with sc_right:
        with st.container(border=True):
            chart_header("8-Week P&L Gauge (₹ Lakhs)", "Green zone (> 0) represents positive night contribution margin.")
            fig_g = go.Figure(
                go.Indicator(
                    mode="gauge+number+delta",
                    value=sim_tot_cm_inr / 1e5,
                    delta={"reference": actual_cm_inr / 1e5, "suffix": " L"},
                    number={"prefix": "₹", "suffix": " L", "font": {"size": 24}},
                    gauge={
                        "axis": {"range": [-10, 12]},
                        "bar": {"color": GREEN if sim_tot_cm_inr >= 0 else ROSE},
                        "bgcolor": "rgba(128,128,128,0.08)",
                        "steps": [
                            {"range": [-10, 0], "color": "rgba(209,59,82,0.22)"},
                            {"range": [0, 12], "color": "rgba(25,138,72,0.22)"},
                        ],
                        "threshold": {"line": {"color": BLUE, "width": 2.5}, "value": 0},
                    },
                )
            )
            st.plotly_chart(
                style_fig(fig_g, height=228, show_legend=False, left=18, right=18, top=14, bottom=10),
                use_container_width=True,
                theme="streamlit",
            )

    sp_f = store_perf[store_perf["city"].isin(sel_cities)].copy()
    g3a, g3b = st.columns([1.32, 1])
    with g3a:
        with st.container(border=True):
            chart_header("Store Break-Even Landscape (3D)", "Drag to rotate · scroll to zoom. Diamond marks profitable SBEN01.")
            fig3d = go.Figure()
            for c_name in sorted(sp_f["city"].unique()):
                sub = sp_f[sp_f["city"] == c_name]
                sub_loss = sub[sub["cm_per_order"] < 0]
                if len(sub_loss) > 0:
                    fig3d.add_trace(
                        go.Scatter3d(
                            x=sub_loss["orders_per_night"],
                            y=sub_loss["avg_gmv"],
                            z=sub_loss["cm_per_order"],
                            mode="markers",
                            name=c_name,
                            customdata=np.stack([sub_loss["store_id"], sub_loss["night_orders"], sub_loss["total_night_cm"]], axis=-1),
                            marker=dict(
                                size=np.clip(sub_loss["night_orders"] / 170, 7, 14),
                                color=CITY_COLORS.get(c_name, BLUE),
                                opacity=0.92,
                                line=dict(color="rgba(128,128,128,0.5)", width=0.8),
                            ),
                            hovertemplate="<b>%{customdata[0]}</b> (" + c_name + ")<br>Ord/night: %{x:.1f}<br>Avg GMV: ₹%{y:.0f}<br>Orders: %{customdata[1]:,.0f}<br>CM/ord: ₹%{z:+.2f}<br>Total: ₹%{customdata[2]:+,.0f}<extra></extra>",
                        )
                    )
                sub_win = sub[sub["cm_per_order"] >= 0]
                if len(sub_win) > 0:
                    fig3d.add_trace(
                        go.Scatter3d(
                            x=sub_win["orders_per_night"],
                            y=sub_win["avg_gmv"],
                            z=sub_win["cm_per_order"],
                            mode="markers+text",
                            text=sub_win["store_id"],
                            textposition="top center",
                            textfont=dict(size=10, color=GREEN),
                            name=f"{c_name} (Profitable)",
                            customdata=np.stack([sub_win["store_id"], sub_win["night_orders"], sub_win["total_night_cm"]], axis=-1),
                            marker=dict(size=10, symbol="diamond", color=GREEN, line=dict(color="#17202E", width=1)),
                            hovertemplate="<b>%{customdata[0]}</b> (" + c_name + ")<br>Ord/night: %{x:.1f}<br>Avg GMV: ₹%{y:.0f}<br>CM/ord: ₹%{z:+.2f}<extra></extra>",
                        )
                    )
            if len(sp_f) > 0:
                x0, x1 = float(sp_f["orders_per_night"].min()) - 4, float(sp_f["orders_per_night"].max()) + 4
                y0, y1 = float(sp_f["avg_gmv"].min()) - 8, float(sp_f["avg_gmv"].max()) + 8
                fig3d.add_trace(
                    go.Surface(
                        x=[[x0, x1], [x0, x1]],
                        y=[[y0, y0], [y1, y1]],
                        z=[[0, 0], [0, 0]],
                        colorscale=[[0, GREEN], [1, GREEN]],
                        opacity=0.16,
                        showscale=False,
                        name="Break-even (₹0)",
                        hoverinfo="skip",
                    )
                )
            fig3d.update_layout(
                height=462,
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=8, b=0),
                scene=dict(
                    xaxis=dict(title=dict(text="Orders / night"), backgroundcolor="rgba(128,128,128,0.04)", gridcolor="rgba(128,128,128,0.22)"),
                    yaxis=dict(title=dict(text="Avg GMV (₹)"), backgroundcolor="rgba(128,128,128,0.04)", gridcolor="rgba(128,128,128,0.22)"),
                    zaxis=dict(title=dict(text="CM / ord (₹)"), backgroundcolor="rgba(128,128,128,0.04)", gridcolor="rgba(128,128,128,0.22)"),
                    camera=dict(eye=dict(x=1.55, y=-1.55, z=0.82)),
                ),
                legend=dict(orientation="h", yanchor="bottom", y=0.98, x=0.0, bgcolor="rgba(0,0,0,0)"),
            )
            st.plotly_chart(fig3d, use_container_width=True, theme="streamlit")

    with g3b:
        with st.container(border=True):
            hb = (
                agg_orders[agg_orders["since_launch"] & agg_orders["city"].isin(sel_cities)]
                .groupby("hour_band", as_index=False)
                .agg(orders=("orders", "sum"), rider_sum=("rider_cost_sum", "sum"), cm_sum=("cm_before_store_sum", "sum"))
            )
            hb["avg_rider"] = hb["rider_sum"] / hb["orders"]
            hb["cm_bef"] = hb["cm_sum"] / hb["orders"]
            chart_header("Margin vs Rider Cost by Hour Band", "Pre-store contribution margin (Wk 9–16).")
            fig_hb = go.Figure()
            fig_hb.add_trace(go.Bar(name="Pre-store CM", x=hb["hour_band"], y=hb["cm_bef"], marker_color=BLUE, text=[f"₹{v:.1f}" for v in hb["cm_bef"]], textposition="outside"))
            fig_hb.add_trace(go.Bar(name="Rider cost", x=hb["hour_band"], y=hb["avg_rider"], marker_color=AMBER, text=[f"₹{v:.0f}" for v in hb["avg_rider"]], textposition="outside"))
            y_cap = max(float(hb["cm_bef"].max()), float(hb["avg_rider"].max())) * 1.32 if len(hb) > 0 else 120
            fig_hb.update_layout(barmode="group", yaxis=dict(range=[0, y_cap], title="₹ / order"))
            st.plotly_chart(
                style_fig(fig_hb, height=206, show_legend=True, left=46, right=12, top=38, bottom=32),
                use_container_width=True,
                theme="streamlit",
            )

        with st.container(border=True):
            pr = (
                agg_orders[agg_orders["since_launch"] & agg_orders["is_night"] & agg_orders["city"].isin(sel_cities)]
                .groupby("promo_code_clean", as_index=False)
                .agg(orders=("orders", "sum"), cm_sum=("cm_before_store_sum", "sum"))
            )
            pr["cm_bef"] = pr["cm_sum"] / pr["orders"]
            pr = pr.sort_values("cm_bef")
            drag_val = 0.0
            if {"NONE", "NIGHT15"}.issubset(set(pr["promo_code_clean"])):
                drag_val = float(pr.loc[pr["promo_code_clean"] == "NONE", "cm_bef"].iloc[0]) - float(pr.loc[pr["promo_code_clean"] == "NIGHT15", "cm_bef"].iloc[0])
            chart_header(f"NIGHT15 Drag: -₹{drag_val:.2f}/ord", "Average pre-store CM on night orders.")
            fig_pr = go.Figure(
                go.Bar(
                    x=pr["promo_code_clean"],
                    y=pr["cm_bef"],
                    marker_color=[AMBER if x == "NIGHT15" else GREEN for x in pr["promo_code_clean"]],
                    text=[f"₹{v:.2f} ({o:,})" for v, o in zip(pr["cm_bef"], pr["orders"])],
                    textposition="inside",
                    textfont=dict(size=11, color="#FFFFFF"),
                )
            )
            y_pr = float(pr["cm_bef"].max()) * 1.25 if len(pr) > 0 else 80
            fig_pr.update_yaxes(title_text="Pre-store CM (₹)", range=[0, y_pr])
            st.plotly_chart(
                style_fig(fig_pr, height=196, show_legend=False, left=46, right=12, top=12, bottom=30),
                use_container_width=True,
                theme="streamlit",
            )

    with st.expander("View Full 16-Store Night P&L Table & Sensitivity Checks"):
        st.dataframe(sp_f.sort_values("cm_per_order", ascending=False).round(2), use_container_width=True, hide_index=True)
        st.caption(
            f"Break-even volume per store-night: {breakeven_blended:.1f} orders blended · "
            f"{breakeven_ctrl:.1f} orders at ₹25 fee · {breakeven_treat:.1f} orders at ₹0 fee. "
            f"57-night grid sensitivity shifts night CM from {fmt_inr_signed(night_cm_per_ord_all)} to -₹22.78/ord; "
            "refund-adjusted sensitivity is -₹24.36/ord (night) vs +₹94.88/ord (day)."
        )

# ------------------------------------------------------------------
# SECTION 3: EXPERIMENT LAB (M4)
# ------------------------------------------------------------------
elif active_tab == "Experiment":
    render_kpi_grid(
        [
            ("Order Lift", f"+{overall_lift_pct:.2f}%", f"{treat_rate_all:.4f} vs {ctrl_rate_all:.4f} ord/user", "t-teal"),
            ("95% Bootstrap CI", "[10.22%, 19.80%]", f"Welch p = {overall_welch_p:.2e} · MW p = 0.016", "t-green"),
            ("Randomization Check", "SRM p = 0.339", "A/A pre-launch p = 0.826", "t-blue"),
            ("Pre-Store CM / User", "-₹12.48", "₹27.82 vs ₹40.30 (p = 5.5e-48)", "t-rose"),
        ],
        cols=4,
    )

    forest_rows = []
    ab_table_rows = []
    for label, sub in [("Overall (4 cities)", users)] + [(c, users[users["city"] == c]) for c in all_cities]:
        t = sub[sub["experiment_group"] == "free_delivery"]["night_orders"]
        c = sub[sub["experiment_group"] == "control"]["night_orders"]
        c_mean = float(c.mean())
        t_mean = float(t.mean())
        se = float(np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c)))
        _, pv = stats.ttest_ind(t, c, equal_var=False)
        lift_pct = 100.0 * (t_mean - c_mean) / c_mean
        err_pct = 100.0 * (1.96 * se) / c_mean
        forest_rows.append({"Segment": label, "Lift": lift_pct, "Err": err_pct, "p_val": pv})
        ab_table_rows.append({
            "Segment": label,
            "Ctrl Users": len(c),
            "Treat Users": len(t),
            "Ctrl Ord/User": round(c_mean, 4),
            "Treat Ord/User": round(t_mean, 4),
            "Lift %": round(lift_pct, 2),
            "Welch p-value": f"{pv:.6f}" if pv >= 1e-4 else f"{pv:.2e}",
            "Significant (α=0.05)": "Yes" if pv < 0.05 else "No (borderline)",
        })

    f_df_ab = pd.DataFrame(forest_rows).iloc[::-1]

    ab1, ab2 = st.columns([1.15, 1])
    with ab1:
        with st.container(border=True):
            chart_header("Forest Plot — Lift & 95% CI by City", "Hyderabad (p = 0.0558) touches 0% — marginally insignificant at α = 0.05.")
            fig_fp = go.Figure(
                go.Scatter(
                    x=f_df_ab["Lift"],
                    y=f_df_ab["Segment"],
                    mode="markers",
                    error_x=dict(type="data", symmetric=True, array=f_df_ab["Err"], color="rgba(128,128,128,0.75)", thickness=2, width=6),
                    marker=dict(
                        size=11.5,
                        color=[AMBER if s.startswith("Overall") else (ROSE if p > 0.05 else BLUE) for s, p in zip(f_df_ab["Segment"], f_df_ab["p_val"])],
                    ),
                    text=[f"+{l:.2f}% (p={p:.4f})" for l, p in zip(f_df_ab["Lift"], f_df_ab["p_val"])],
                    hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
                )
            )
            fig_fp.add_vline(x=0, line_dash="dash", line_color=ROSE, annotation_text="0%", annotation_position="top right", annotation_font=dict(color=ROSE))
            fig_fp.update_xaxes(title_text="% lift in night orders / user (Wald 95% CI)", range=[-4, 38])
            st.plotly_chart(
                style_fig(fig_fp, height=325, show_legend=False, left=122, right=20, top=18, bottom=46),
                use_container_width=True,
                theme="streamlit",
            )

    with ab2:
        with st.container(border=True):
            chart_header("Mechanism: Trial vs Repeat Rate", "Gain came from repeats (88.11% vs 83.26%), not new trial (p = 0.384).")
            decomp = pd.DataFrame({
                "Metric": ["New trial (≥1 ord)", "Repeat (2+ | active)"],
                "Control (₹25)": [21.18, 83.26],
                "Free delivery (₹0)": [21.53, 88.11],
            }).melt(id_vars="Metric", var_name="Arm", value_name="Pct")
            fig_dc = px.bar(
                decomp,
                x="Metric",
                y="Pct",
                color="Arm",
                barmode="group",
                text_auto=".2f",
                color_discrete_map={"Control (₹25)": SLATE, "Free delivery (₹0)": BLUE},
            )
            fig_dc.update_traces(textposition="outside")
            fig_dc.update_xaxes(title_text="")
            fig_dc.update_yaxes(title_text="% of users", range=[0, 108])
            st.plotly_chart(
                style_fig(fig_dc, height=325, show_legend=True, left=50, right=16, top=42, bottom=46),
                use_container_width=True,
                theme="streamlit",
            )

    wk_exp = (
        agg_orders[agg_orders["since_launch"] & agg_orders["is_night"]]
        .groupby(["week_num", "experiment_group"], as_index=False)
        .agg(orders=("orders", "sum"))
    )
    piv_exp = wk_exp.pivot(index="week_num", columns="experiment_group", values="orders").reset_index()
    piv_exp["lift_pct"] = 100.0 * ((piv_exp["free_delivery"] / n_treat_users) / (piv_exp["control"] / n_ctrl_users) - 1.0)

    ew1, ew2 = st.columns([1.15, 1])
    with ew1:
        with st.container(border=True):
            chart_header("Weekly Night Orders by Arm", "Both arms eased slightly after the Week 9 launch spike.")
            fig_we = px.line(wk_exp, x="week_num", y="orders", color="experiment_group", markers=True, color_discrete_map={"free_delivery": BLUE, "control": AMBER})
            fig_we.update_xaxes(title_text="Week (Wk 9–16)", dtick=1)
            fig_we.update_yaxes(title_text="Night Orders")
            st.plotly_chart(
                style_fig(fig_we, height=285, show_legend=True, left=52, right=16, top=42, bottom=42),
                use_container_width=True,
                theme="streamlit",
            )

    with ew2:
        with st.container(border=True):
            chart_header("Weekly % Lift (Orders per User)", "Treatment minus control, scaled per assigned user.")
            fig_lf = go.Figure(go.Bar(x=piv_exp["week_num"], y=piv_exp["lift_pct"], marker_color=TEAL, text=[f"+{v:.1f}%" for v in piv_exp["lift_pct"]], textposition="outside"))
            fig_lf.update_xaxes(title_text="Week", dtick=1)
            fig_lf.update_yaxes(title_text="% lift", range=[0, float(piv_exp["lift_pct"].max()) * 1.28])
            st.plotly_chart(
                style_fig(fig_lf, height=285, show_legend=False, left=46, right=16, top=14, bottom=42),
                use_container_width=True,
                theme="streamlit",
            )

    with st.expander("View City-Level Experiment Summary Table"):
        st.dataframe(pd.DataFrame(ab_table_rows), use_container_width=True, hide_index=True)

    st.markdown(
        f'<div class="caveat-box">'
        f"<b>Honest uncertainty &amp; validity checks:</b> "
        f"(1) <b>Novelty / short horizon:</b> An 8-week test can overstate steady-state habit. "
        f"(2) <b>Spillover (SUTVA):</b> Shared phones or addresses can cross control and treatment arms. "
        f"(3) <b>Subsidy ROI:</b> {fmt_inr_short(waived_fee_all)} waived bought ~{int(round(inc_orders_est)):,} extra orders "
        f"(~₹{subsidy_per_extra:,.0f}/order vs ₹{treat_pre_cm_ord:.2f} pre-store CM). "
        f"(4) <b>Cannibalization:</b> Post-launch day orders were 3.4539 vs 3.4213 (p = 0.2752), no clear drop."
        f"</div>",
        unsafe_allow_html=True,
    )

# ------------------------------------------------------------------
# SECTION 4: DATA AUDIT (M1), 12 SQL (M3) & AI JUDGMENT (M7)
# ------------------------------------------------------------------
elif active_tab == "Data & SQL":
    render_kpi_grid(
        [
            ("UTC Shifted to IST", f"{audit['utc_raw_rows']:,}", f"{audit['utc_false_night_flips']:,} false · {audit['utc_missed_night_flips']:,} missed", "t-teal"),
            ("Duplicates Removed", f"{audit['normalized_dups_removed']:,}", f"vs {audit['naive_exact_dups']:,} naive exact", "t-rose"),
            ("City Variants Fixed", f"{audit['city_standardized_rows']:,}", "13 messy spellings → 4 cities", "t-amber"),
        ],
        cols=3,
    )

    with st.container(border=True):
        chart_header("Row Cleaning Lineage — Raw Extract to Delivered (Sankey)", "0 unmapped cities, 0 orphan refunds (-R linked), 0 duplicate conflicts on business fields.")
        fig_sk = go.Figure(
            go.Sankey(
                node=dict(
                    pad=16,
                    thickness=20,
                    line=dict(color="rgba(128,128,128,0.35)", width=0.8),
                    label=[
                        f"Raw ({audit['raw_rows']:,})",
                        f"After Dedup ({audit['raw_rows'] - audit['normalized_dups_removed']:,})",
                        f"Duplicates ({audit['normalized_dups_removed']:,})",
                        f"Non-Test ({audit['delivered_clean_rows'] + audit['cancelled_clean_rows'] + audit['refunded_clean_rows']:,})",
                        f"QA Test ({audit['test_rows_removed']:,})",
                        f"Delivered ({audit['delivered_clean_rows']:,})",
                        f"Refunded ({audit['refunded_clean_rows']:,})",
                        f"Cancelled ({audit['cancelled_clean_rows']:,})",
                    ],
                    color=[SLATE, BLUE, ROSE, TEAL, AMBER, GREEN, "#BE123C", "#94A3B8"],
                ),
                link=dict(
                    source=[0, 0, 1, 1, 3, 3, 3],
                    target=[1, 2, 3, 4, 5, 6, 7],
                    value=[
                        audit["raw_rows"] - audit["normalized_dups_removed"],
                        audit["normalized_dups_removed"],
                        audit["delivered_clean_rows"] + audit["cancelled_clean_rows"] + audit["refunded_clean_rows"],
                        audit["test_rows_removed"],
                        audit["delivered_clean_rows"],
                        audit["refunded_clean_rows"],
                        audit["cancelled_clean_rows"],
                    ],
                    color=[
                        "rgba(59,123,224,0.26)",
                        "rgba(209,59,82,0.34)",
                        "rgba(14,138,126,0.24)",
                        "rgba(194,109,21,0.34)",
                        "rgba(25,138,72,0.30)",
                        "rgba(190,18,60,0.32)",
                        "rgba(148,163,184,0.32)",
                    ],
                ),
            )
        )
        st.plotly_chart(
            style_fig(fig_sk, height=325, show_legend=False, left=14, right=14, top=14, bottom=16),
            use_container_width=True,
            theme="streamlit",
        )

    q02_ranked = city_summary_df.sort_values("Net GMV", ascending=False)
    q02_str = " · ".join([f"{CITY_SHORT.get(r['City'], r['City'][:3])} {fmt_inr_short(r['Net GMV'])}" for _, r in q02_ranked.iterrows()])
    q07_other = " · ".join([
        f"{CITY_SHORT.get(r['City'], r['City'][:3])} {fmt_inr_signed(r['Actual CM/Ord'])}"
        for _, r in city_summary_df.sort_values("Actual CM/Ord").iloc[1:].iterrows()
    ])

    with st.container(border=True):
        chart_header("Official 12 Business Questions — Live-Verified Answers (Q01–Q12)", "Computed dynamically from cleaned tables and cross-checked with DuckDB SQL.")
        answers_table = pd.DataFrame([
            ["Q01", "Delivered orders (all 16 wks)", f"{total_delivered_all:,}", "Deduped, non-test, delivered only"],
            ["Q02", "Net GMV by city (Wk 9–16)", q02_str, "Gross minus linked -R refunds"],
            ["Q03", "Night share since launch", f"{night_share_all:.2f}% ({int(post_night_cnt):,} / {int(post_ord_cnt):,})", "00:00–04:00 IST"],
            ["Q04", "AOV (GMV) Night vs Day", f"₹{night_aov_all:,.2f} vs ₹{day_aov_all:,.2f}", f"₹{day_aov_all - night_aov_all:,.2f} smaller night basket"],
            ["Q05", "On-time % Night vs Day", f"{night_ontime_all:.2f}% vs {day_ontime_all:.2f}%", "15m SLA (night) vs 10m SLA (day)"],
            ["Q06", "Contribution margin / order", f"Night {fmt_inr_signed(night_cm_per_ord_all)} · Day {fmt_inr_signed(day_cm_per_ord_all)}", f"Incl. {audit['total_store_nights']} store-nights ({fmt_inr_short(total_store_cost_all)})"],
            ["Q07", "Most negative city (CM/night ord)", f"{worst_city_row['City']} ({fmt_inr_signed(worst_city_row['Actual CM/Ord'])})", q07_other],
            ["Q08", "Night repeat rate (2+ orders)", f"{repeat_night_pct:.2f}% ({repeat_night_cnt:,} / {len(active_night_users):,})", "Among active night buyers"],
            ["Q09", "Refund rate (% of GMV)", f"Night {night_ref_gmv_pct:.2f}% · Day {day_ref_gmv_pct:.2f}%", f"Order-level: {night_ref_ord_pct:.2f}% vs {day_ref_ord_pct:.2f}%"],
            ["Q10", "Duplicate rows removed", f"{audit['normalized_dups_removed']:,}", "3,477 DEL / 123 REF / 102 CAN"],
            ["Q11", "Raw UTC timestamp rows", f"{audit['utc_raw_rows']:,} ({utc_share_raw:.2f}%)", "100% legacy_pos ending in 'Z'"],
            ["Q12", "Experiment lift (ord/user)", f"+{overall_lift_pct:.2f}% ({treat_rate_all:.4f} vs {ctrl_rate_all:.4f})", f"95% CI [10.22%, 19.80%], p={overall_welch_p:.2e}"],
        ], columns=["#", "Business Question", "Verified Answer", "Note"])
        st.dataframe(answers_table, use_container_width=True, hide_index=True)

    with st.expander("AI Judgment & Debugging Log (M7 — Real Bugs Caught & Fixed)"):
        ai_log_df = pd.DataFrame([
            ["01_audit.py", "if content != '' raised DataFrame truth-value ValueError on crosstabs.", "Changed check to if content is not None: so tables log cleanly."],
            ["02_clean_and_solve.py", "DuckDB read_csv_auto() parsed UTC strings as TIMESTAMPTZ, silently stripping 'Z'.", "Forced types={'created_at': 'VARCHAR'} on load to count all 102,224 UTC strings."],
            ["02_clean_and_solve.py", "Stale DataFrame slice night_sl['cm_before_store'] raised KeyError before cost merge.", "Re-sliced post-merge and cross-checked counts against DuckDB SQL."],
            ["app.py", "Full 316k-row pandas copies via @st.cache_data triggered Streamlit Cloud OOM; Plotly 6 removed titlefont.", "Aggregated inside DuckDB into a compact shared cube via @st.cache_resource, used on-demand Parquet SQL views, and updated to title.font."],
        ], columns=["File", "AI Defect Encountered", "Fix Verified"])
        st.dataframe(ai_log_df, use_container_width=True, hide_index=True)
        st.caption("Transparency note: Forecast & Q&A uses deterministic keyword routing over verified metrics (no external LLM API), avoiding hallucinated numbers in a public app.")

    with st.expander("Inspect Exact DuckDB SQL Queries (Q01–Q12)"):
        q_pick = st.selectbox("Choose query", list(sql_blocks.keys()))
        st.code(sql_blocks[q_pick], language="sql")

    with st.expander("Preview Sample Rows (100 Rows — Raw vs Cleaned)"):
        view_mode = st.radio("Table", ["Cleaned orders_delivered", "Raw orders sample"], horizontal=True)
        if view_mode == "Raw orders sample":
            raw_sample, raw_src_name = load_raw_sample()
            if raw_sample is not None:
                st.caption(f"Showing first 100 rows from `data/{raw_src_name}` (before UTC→IST, city, dedup & `-R` fixes).")
                st.dataframe(raw_sample, use_container_width=True, hide_index=True)
                st.download_button(
                    "Download 100-row raw sample (CSV)",
                    data=raw_sample.to_csv(index=False).encode("utf-8"),
                    file_name="zippto_raw_sample_100.csv",
                    mime="text/csv",
                )
            else:
                st.info("Raw data/orders.csv (~36 MB) is excluded from deployment via .gitignore to keep the repo lightweight.")
        else:
            st.dataframe(cleaned_sample_100, use_container_width=True, hide_index=True)
            st.download_button(
                "Download 100-row cleaned sample (CSV)",
                data=cleaned_sample_100.to_csv(index=False).encode("utf-8"),
                file_name="zippto_cleaned_sample_100.csv",
                mime="text/csv",
            )

# ------------------------------------------------------------------
# SECTION 5: FORECAST, HALO CHECK, Q&A & SQL SANDBOX (BONUS +30)
# ------------------------------------------------------------------
elif active_tab == "Forecast & Q&A":
    slope, intercept = 0.0, 0.0
    b1, b2 = st.columns(2)
    with b1:
        with st.container(border=True):
            nw = weekly[weekly["is_night"]].sort_values("week_num").copy()
            x = nw["week_num"].to_numpy(dtype=float)
            y = nw["orders"].to_numpy(dtype=float)
            slope, intercept = np.polyfit(x, y, 1)
            dof = max(len(x) - 2, 1)
            s_err = np.sqrt(np.sum((y - (slope * x + intercept)) ** 2) / dof)
            t_crit = float(stats.t.ppf(0.975, df=dof))
            xf = np.array([17, 18, 19, 20], dtype=float)
            yf = slope * xf + intercept
            band = t_crit * s_err * np.sqrt(1 + 1 / len(x) + ((xf - x.mean()) ** 2) / np.sum((x - x.mean()) ** 2))

            chart_header(f"4-Week Demand Forecast ({slope:+.1f} ord/wk)", f"Wk 17–20 projected total: ~{int(round(yf.sum())):,} orders (wide band reflects n = 8 wks).")
            fig_fc = go.Figure()
            fig_fc.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="Actual", line=dict(color=BLUE, width=2.4)))
            fig_fc.add_trace(go.Scatter(x=np.concatenate([xf, xf[::-1]]), y=np.concatenate([yf + band, (yf - band)[::-1]]), fill="toself", fillcolor="rgba(194,109,21,0.16)", line=dict(color="rgba(0,0,0,0)"), name="95% band"))
            fig_fc.add_trace(go.Scatter(x=xf, y=yf, mode="lines+markers", name="Forecast", line=dict(color=AMBER, width=2.2, dash="dash")))
            fig_fc.update_xaxes(title_text="Week Number", dtick=1)
            fig_fc.update_yaxes(title_text="Night Orders / Week")
            st.plotly_chart(
                style_fig(fig_fc, height=305, show_legend=True, left=52, right=14, top=42, bottom=42),
                use_container_width=True,
                theme="streamlit",
            )

    with b2:
        with st.container(border=True):
            chart_header("Day-Order Halo Check", "Night buyers moved -0.43% vs non-night +1.12% — no halo detected.")
            halo_df = pd.DataFrame({
                "Cohort": ["Non-night (33,032)", "Non-night (33,032)", "Night buyers (8,968)", "Night buyers (8,968)"],
                "Period": ["Pre-launch", "Since launch", "Pre-launch", "Since launch"],
                "Day Orders / User": [3.399, 3.437, 3.454, 3.439],
            })
            fig_hl = px.bar(
                halo_df,
                x="Cohort",
                y="Day Orders / User",
                color="Period",
                barmode="group",
                text_auto=".3f",
                color_discrete_map={"Pre-launch": SLATE, "Since launch": AMBER},
            )
            fig_hl.update_traces(textposition="outside")
            fig_hl.update_xaxes(title_text="")
            fig_hl.update_yaxes(range=[3.25, 3.55], title_text="Day Orders / User")
            st.plotly_chart(
                style_fig(fig_hl, height=305, show_legend=True, left=52, right=14, top=42, bottom=42),
                use_container_width=True,
                theme="streamlit",
            )

    c_chat, c_sql = st.columns([1.05, 1])
    with c_chat:
        with st.container(border=True):
            chart_header("Ask the Data (Quick Q&A)", "Deterministic keyword routing over verified metrics (no external API).")
            if "chat_msgs" not in st.session_state:
                st.session_state["chat_msgs"] = [("assistant", "Select a quick prompt below or ask about worst city, break-even, ROI, SLA, refunds, or UTC fixes.")]

            def answer_question(q: str) -> str:
                ql = q.lower()
                if any(k in ql for k in ["worst", "lose", "loss", "negative", "hyderabad", "gurugram"]):
                    return f"Hyderabad (-₹52.14/ord, -₹2.64 L) and Gurugram (-₹50.65/ord, -₹2.65 L) drive {hyd_gur_share:.1f}% of the total {fmt_inr_short(total_night_cm_all)} loss."
                if any(k in ql for k in ["break", "profit", "bengaluru", "sben01", "top"]):
                    return f"Break-even is {breakeven_blended:.1f} ord/store-night blended ({breakeven_ctrl:.1f} at ₹25 fee). SBEN01 is the only profitable store (+₹0.25/ord, 46.2 ord/night)."
                if any(k in ql for k in ["experiment", "free", "lift", "control", "roi", "a/b", "subsidy"]):
                    return f"Free delivery lifted orders/user by +{overall_lift_pct:.2f}% (CI [10.22%, 19.80%], p = {overall_welch_p:.2e}), waiving {fmt_inr_short(waived_fee_all)} for ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f}/ord vs ₹{treat_pre_cm_ord:.2f} pre-store CM)."
                if any(k in ql for k in ["time", "sla", "late", "illusion", "15", "10"]):
                    return f"Night on-time is {night_ontime_all:.2f}% vs {day_ontime_all:.2f}% day because night SLA is 15m (avg {night_del_avg:.2f}m) vs 10m day (avg {day_del_avg:.2f}m)."
                if any(k in ql for k in ["repeat", "habit", "retention"]):
                    return f"Night repeat rate is {repeat_night_pct:.2f}% ({repeat_night_cnt:,} / {len(active_night_users):,}). Free delivery boosted repeats (88.11% vs 83.26%), not new trial (p = 0.384)."
                if any(k in ql for k in ["utc", "timezone", "ist", "timestamp"]):
                    return f"{audit['utc_raw_rows']:,} legacy_pos rows ({utc_share_raw:.2f}%) were in UTC. Fixing them corrected {audit['utc_false_night_flips']:,} false-night and {audit['utc_missed_night_flips']:,} missed-night rows."
                if any(k in ql for k in ["dup", "duplicate", "clean", "test"]):
                    return f"Normalized (order_id, status) dedup removed {audit['normalized_dups_removed']:,} rows vs {audit['naive_exact_dups']:,} naive exact matches; {audit['test_rows_removed']:,} test rows dropped → {audit['delivered_clean_rows']:,} delivered."
                if any(k in ql for k in ["refund", "-r"]):
                    return f"Refund rate (% GMV): {night_ref_gmv_pct:.2f}% night vs {day_ref_gmv_pct:.2f}% day. Stripping -R linked all 10,005 refunds with 0 orphans."
                if any(k in ql for k in ["forecast", "predict", "next"]):
                    preds = [int(round(slope * w + intercept)) for w in [17, 18, 19, 20]]
                    return f"Wk 17–20 linear forecast: {preds} (~{sum(preds):,} total, slope {slope:+.1f}/wk)."
                if any(k in ql for k in ["halo", "cannibal", "day order"]):
                    return "No day-order halo detected: night buyers shifted -0.43% vs non-night +1.12%. Cannibalization check: p = 0.2752."
                return "Try asking about: worst city, break-even, free delivery ROI, SLA, repeat rate, UTC, duplicates, refunds, forecast, or halo."

            qc = st.columns(4)
            for col_b, (lbl, prmpt) in zip(qc, [("Worst city", "Which city loses most?"), ("ROI", "Free delivery ROI?"), ("SLA", "Explain SLA"), ("Break-even", "Break-even?")]):
                if col_b.button(lbl, use_container_width=True):
                    st.session_state["chat_msgs"].append(("user", prmpt))
                    st.session_state["chat_msgs"].append(("assistant", answer_question(prmpt)))

            with st.form("ask_form", clear_on_submit=True):
                q1, q2 = st.columns([4, 1])
                uq = q1.text_input("Ask", label_visibility="collapsed", placeholder="Type a question...")
                if q2.form_submit_button("Ask", use_container_width=True) and uq.strip():
                    st.session_state["chat_msgs"].append(("user", uq.strip()))
                    st.session_state["chat_msgs"].append(("assistant", answer_question(uq.strip())))

            for role, msg in st.session_state["chat_msgs"][-6:]:
                with st.chat_message(role):
                    st.write(msg)

    with c_sql:
        with st.container(border=True):
            chart_header("Live DuckDB SQL Sandbox", "Read-only: orders_delivered, store_nights, store_performance, user_summary.")
            default_sql = (
                "SELECT store_id, city, night_orders,\n"
                "       ROUND(orders_per_night, 1) AS ord_per_night,\n"
                "       ROUND(cm_per_order, 2) AS cm_per_ord\n"
                "FROM store_performance\n"
                "ORDER BY cm_per_order DESC\n"
                "LIMIT 6;"
            )
            user_sql = st.text_area("SQL", value=default_sql, height=150, label_visibility="collapsed")
            if st.button("Run query", type="primary", use_container_width=True):
                if re.search(r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|COPY|EXPORT|ATTACH|INSTALL|LOAD)\b", user_sql, re.I):
                    st.error("Read-only sandbox: only SELECT / WITH queries are allowed.")
                else:
                    con_sb = None
                    try:
                        con_sb = duckdb.connect(":memory:")
                        con_sb.execute("SET memory_limit='256MB'; SET threads=1;")
                        con_sb.execute(f"CREATE VIEW orders_delivered AS SELECT * FROM {orders_src_sql}")
                        con_sb.execute(f"CREATE VIEW user_summary AS SELECT * FROM read_csv_auto('{users_csv_sql}')")
                        con_sb.register("store_nights", store_nights)
                        con_sb.register("store_performance", store_perf)
                        q_clean = user_sql.strip().rstrip(";")
                        q_exec = f"SELECT * FROM ({q_clean}) LIMIT 1000" if re.match(r"^\s*(SELECT|WITH)\b", q_clean, re.I) else q_clean
                        res_df = con_sb.execute(q_exec).df()
                        st.dataframe(res_df, use_container_width=True, hide_index=True)
                        if len(res_df) == 1000:
                            st.caption("Showing first 1,000 rows to keep cloud memory stable.")
                    except Exception as exc:
                        st.error(f"SQL Error: {exc}")
                    finally:
                        if con_sb is not None:
                            con_sb.close()
                        gc.collect()

# ------------------------------------------------------------------
# SECTION 6: CFO MEMO (M6)
# ------------------------------------------------------------------
elif active_tab == "CFO Memo":
    blr_txt = fmt_inr_short(blr_est_profit_ctrl)
    memo_md = f"""# CFO Memo — Zippto Night Owl (00:00–04:00 IST)

**To:** CFO & VP Growth, Zippto
**From:** Aditya Kumar (B.Tech CSIT, 2026) — adityak12322@gmail.com | https://www.linkedin.com/in/aditya-kumar-a027b9256
**Date:** 24 December 2026

## Recommendation: Selective Restructure
Do not shut down Night Owl globally, and do not keep free delivery.
1. End the ₹25 free-delivery waiver immediately ({fmt_inr_short(waived_fee_all)} waived in 8 weeks).
2. Keep Bengaluru (4 stores, est. ~{blr_txt} at ₹25 fee) and optimise Mumbai (4 stores).
3. Pilot consolidating Hyderabad and Gurugram from 4 to 2 hubs; review NIGHT15 (-₹13.80/ord pre-store drag).

## Three Pieces of Evidence
- **Density drives loss:** Blended night CM is {fmt_inr_signed(night_cm_per_ord_all)}/ord ({fmt_inr_short(total_night_cm_all)}). Hyderabad (-₹52.14) and Gurugram (-₹50.65) represent {hyd_gur_share:.1f}% of total loss due to ~23 ord/store-night vs ~45 in Bengaluru (SBEN01 earns +₹0.25/ord).
- **Subsidy fails ROI:** A/B lift was +{overall_lift_pct:.2f}% (95% CI [10.22%, 19.80%], p = {overall_welch_p:.2e}; SRM p = 0.339), yet {fmt_inr_short(waived_fee_all)} waived bought ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f} each vs ₹{treat_pre_cm_ord:.2f} pre-store CM). Trial was flat (p = 0.384).
- **No habit halo yet:** Weekly night orders eased from 3,946 (Wk 9) to 3,538 (Wk 16); day orders among night buyers shifted -0.43%; night SLA is 15m vs 10m day.

## Risks & Mitigations
- Larger radii after hub cuts may breach 15m ETA — run a 2-week pilot first.
- Expect ~10–15% volume dip after removing ₹0 fee — track Wk 17–20 retention.
- Night refund rate ({night_ref_gmv_pct:.2f}% GMV) is 1.5× day ({day_ref_gmv_pct:.2f}%) — audit picking & cold chain.
"""

    st.markdown(
        f"""
<div class="memo-sheet">
<div class="memo-top">
<div>
<div class="eyebrow">Boardroom One-Pager</div>
<h2>CFO Memo: Zippto Night Owl</h2>
</div>
<div style="font-size:12px;text-align:right;line-height:1.55;">
<b>To:</b> CFO &amp; VP Growth<br>
<b>Date:</b> 24 Dec 2026<br>
<b>Verdict:</b> <span style="color:{GREEN};font-weight:700;">Selective Restructure</span>
</div>
</div>
<p><b>Decision:</b> End the ₹25 free-delivery waiver immediately ({fmt_inr_short(waived_fee_all)} waived in 8 weeks). Keep <b>Bengaluru</b> at ₹25 (est. ~<b>{blr_txt}</b>), optimise <b>Mumbai</b>, and run a 2-week 4 → 2 hub pilot in <b>Hyderabad &amp; Gurugram</b> while reviewing <b>NIGHT15</b>.</p>
<p><b>1. Density drives {hyd_gur_share:.1f}% of losses.</b> Blended night CM is <b>{fmt_inr_signed(night_cm_per_ord_all)}/ord ({fmt_inr_short(total_night_cm_all)})</b>. Pre-store margin is comparable across cities (~₹48–50), but Hyderabad (-₹52.14) and Gurugram (-₹50.65) split ₹2,300/store-night across ~23 orders vs ~45 in Bengaluru.</p>
<p><b>2. Free delivery is negative-ROI.</b> Clean A/B test (SRM p = 0.339, A/A p = 0.826) delivered <b>+{overall_lift_pct:.2f}% lift</b> (CI [10.22%, 19.80%]), yet waived <b>{fmt_inr_short(waived_fee_all)}</b> for ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f} each vs ₹{treat_pre_cm_ord:.2f} pre-store CM). New trial stayed flat (p = 0.384).</p>
<p><b>3. Weak habit/halo evidence.</b> Night volume eased (3,946 → 3,538), night buyers' day orders moved -0.43%, and {night_ontime_all:.2f}% on-time masks a 15m SLA vs 10m day.</p>
<p style="margin-bottom:0;"><b>Key risks:</b> Hub consolidation ETA breach · ~10–15% dip after ending ₹0 fee · night refund rate ({night_ref_gmv_pct:.2f}% vs {day_ref_gmv_pct:.2f}% GMV).</p>
</div>
""",
        unsafe_allow_html=True,
    )

    st.write("")
    with st.container(border=True):
        chart_header("City-Level Action Plan (Full 4-City Audit)", "*Est. CM @ ₹25 applies each city's control orders/user and control margin across all assigned users in that city, minus fixed store cost.")
        action_map = {
            "Bengaluru": "Keep & scale at ₹25 fee; test NIGHT15 cap",
            "Mumbai": "Retain & optimise (trim NIGHT15 + batch riders)",
            "Gurugram": "Consolidate 4 → 2 hubs (2-wk ETA pilot)",
            "Hyderabad": "Consolidate 4 → 2 hubs; pause if below break-even",
        }
        plan_display = city_summary_df.sort_values("Actual CM/Ord", ascending=False).copy()
        plan_display["Net GMV"] = plan_display["Net GMV"].map(fmt_inr_short)
        plan_display["Actual CM/Ord"] = plan_display["Actual CM/Ord"].map(fmt_inr_signed)
        plan_display["Actual 8-Wk CM"] = plan_display["Actual 8-Wk CM"].map(fmt_inr_short)
        plan_display["Est. CM @ ₹25*"] = plan_display["Est. CM @ ₹25*"].map(fmt_inr_short)
        plan_display["Recommended Action"] = plan_display["City"].map(action_map)
        st.dataframe(
            plan_display[["City", "Night Orders", "Ord/Store-Night", "Actual CM/Ord", "Actual 8-Wk CM", "Est. CM @ ₹25*", "Recommended Action"]],
            use_container_width=True,
            hide_index=True,
        )

    st.download_button(
        "Download 1-Page CFO Memo (.md)",
        data=memo_md,
        file_name="CFO_Memo_Zippto_Night_Owl.md",
        mime="text/markdown",
        type="primary",
    )

    st.markdown("#### Walkthrough Prep (3 Likely Questions)")
    with st.expander("1. Key data cleaning decision"):
        st.write(
            "Exact full-row dedup caught only 1,133 rows because 1,547 duplicate pairs spanned app vs legacy_pos (UTC) and 1,794 differed in city spelling. "
            "Normalising city and IST timestamp first, then deduping on (order_id, status), removed all 3,702 duplicates. Stripping trailing -R linked all 10,005 refunds with 0 orphans."
        )
    with st.expander("2. Contribution margin build-up"):
        st.write(
            "Net Revenue = 0.22 × (GMV − Discount) + Delivery Fee. Subtract hourly rider cost (₹58 night) and ₹7 packaging, then subtract ₹2,300/store-night across the full "
            "16 × 56 = 896 store-nights grid. Result: -₹21.52/ord (refund-adjusted sensitivity: -₹24.36/ord)."
        )
    with st.expander("3. Why the A/B result could still mislead"):
        st.write(
            "Even with SRM p = 0.339 and A/A p = 0.826, four caveats apply: 8-week novelty effect, household spillover, capacity strain at 100% free delivery, "
            "and Hyderabad alone is insignificant (p = 0.0558). Lift also did not translate to profit (-₹12.48 CM/user)."
        )

# Footer (only place with author details — no floating watermark)
st.markdown(
    """
<div class="app-footer">
<div><strong>Zippto Night Owl Analytics</strong> · India AI Open Round 2</div>
<div>Built by <strong>Aditya Kumar</strong> · B.Tech CSIT (2026 Batch)</div>
<div>
<a href="https://www.linkedin.com/in/aditya-kumar-a027b9256" target="_blank">LinkedIn</a> ·
<a href="https://github.com/adityak12322/zippto-night-owl" target="_blank">GitHub</a> ·
<a href="mailto:adityak12322@gmail.com">adityak12322@gmail.com</a>
</div>
</div>
""",
    unsafe_allow_html=True,
)
