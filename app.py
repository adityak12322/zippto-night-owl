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
    page_title="Zippto Night Owl | Executive Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------
# MIDNIGHT OWL THEME, 3D HOVER CARDS, SPACED PILL TABS & FOOTER CSS
# ------------------------------------------------------------------
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .stApp {
        background:
            radial-gradient(ellipse 65% 45% at 10% 0%, rgba(0, 229, 255, 0.14) 0%, transparent 60%),
            radial-gradient(ellipse 55% 45% at 92% 8%, rgba(139, 92, 246, 0.16) 0%, transparent 60%),
            radial-gradient(ellipse 45% 40% at 50% 95%, rgba(255, 176, 32, 0.08) 0%, transparent 60%),
            linear-gradient(180deg, #040812 0%, #070E1F 55%, #04070E 100%);
        color: #F1F5F9;
    }

    footer { visibility: hidden; }
    .block-container { padding-top: 1.4rem; padding-bottom: 2.2rem; max-width: 1460px; }

    /* Remove top black strip, Deploy button, and 3-dots menu (keep sidebar toggle intact) */
    header[data-testid="stHeader"] {
        background: transparent !important;
        box-shadow: none !important;
        border-bottom: none !important;
        height: 2.2rem !important;
    }
    [data-testid="stDecoration"],
    [data-testid="stAppDeployButton"],
    .stAppDeployButton,
    [data-testid="stToolbarActions"],
    [data-testid="stMainMenu"],
    [data-testid="stStatusWidget"],
    #MainMenu {
        display: none !important;
        visibility: hidden !important;
    }

    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(8, 15, 32, 0.98) 0%, rgba(5, 10, 22, 0.99) 100%);
        border-right: 1px solid rgba(0, 229, 255, 0.18);
    }
    section[data-testid="stSidebar"] [data-testid="stExpander"] {
        background: rgba(15, 23, 42, 0.68);
        border: 1px solid rgba(0, 229, 255, 0.24);
        border-radius: 10px;
        margin: 10px 0;
    }

    @keyframes shimmer {
        0% { background-position: -200% 0; }
        100% { background-position: 200% 0; }
    }
    @keyframes pulseDot {
        0%, 100% { transform: scale(1); opacity: 1; box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7); }
        50% { transform: scale(1.15); opacity: 0.85; box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
    }
    @keyframes fadeSlide {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .hero-wrap {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, rgba(13, 25, 50, 0.90) 0%, rgba(20, 18, 48, 0.88) 55%, rgba(24, 18, 36, 0.88) 100%);
        border: 1px solid rgba(0, 229, 255, 0.28);
        border-radius: 18px;
        padding: 20px 26px;
        margin-bottom: 16px;
        box-shadow: 0 12px 36px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        animation: fadeSlide 0.5s ease-out;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .hero-wrap:hover {
        box-shadow: 0 16px 42px rgba(0, 229, 255, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    }
    .hero-wrap::before {
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0; height: 3px;
        background: linear-gradient(90deg, #00E5FF, #8B5CF6, #FF4D6D, #FFB020, #00E5FF);
        background-size: 200% 100%;
        animation: shimmer 6s linear infinite;
    }
    .hero-top { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
    .pill-live {
        display: inline-flex; align-items: center; gap: 6px;
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(16, 185, 129, 0.45);
        color: #6EE7B7; padding: 3px 10px; border-radius: 999px;
        font-size: 10.5px; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase;
    }
    .live-dot { width: 7px; height: 7px; border-radius: 50%; background: #10B981; animation: pulseDot 2s infinite; }
    .pill-tag {
        background: rgba(0, 229, 255, 0.12); border: 1px solid rgba(0, 229, 255, 0.35);
        color: #7CEEFF; padding: 3px 10px; border-radius: 999px;
        font-size: 10.5px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
    }
    .pill-author {
        background: rgba(255, 176, 32, 0.12); border: 1px solid rgba(255, 176, 32, 0.38);
        color: #FCD34D; padding: 3px 10px; border-radius: 999px;
        font-size: 10.5px; font-weight: 700; letter-spacing: 0.04em;
    }
    .hero-title {
        font-size: 29px; font-weight: 800; margin: 0 0 5px 0; letter-spacing: -0.025em;
        background: linear-gradient(90deg, #FFFFFF 0%, #BAE6FD 52%, #DDD6FE 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .hero-sub { color: #94A3B8; font-size: 13.5px; margin: 0; line-height: 1.5; }

    /* Separate, evenly spaced glowing pill tabs */
    div[data-testid="stTabs"] div[role="tablist"],
    div[data-baseweb="tab-list"] {
        display: flex !important;
        flex-wrap: wrap !important;
        gap: 14px !important;
        row-gap: 10px !important;
        border-bottom: none !important;
        margin-bottom: 18px !important;
        padding: 4px 0 !important;
    }
    div[data-testid="stTabs"] button[role="tab"],
    button[data-baseweb="tab"] {
        background: rgba(15, 23, 42, 0.84) !important;
        border: 1px solid rgba(148, 163, 184, 0.28) !important;
        border-radius: 12px !important;
        padding: 9px 18px !important;
        margin: 0 !important;
        height: auto !important;
        color: #CBD5E1 !important;
        white-space: nowrap !important;
        transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease !important;
    }
    div[data-testid="stTabs"] button[role="tab"] p,
    button[data-baseweb="tab"] p {
        margin: 0 !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        color: inherit !important;
    }
    div[data-testid="stTabs"] button[role="tab"]:hover,
    button[data-baseweb="tab"]:hover {
        border-color: rgba(0, 229, 255, 0.70) !important;
        background: rgba(20, 34, 62, 0.94) !important;
        color: #FFFFFF !important;
        transform: translateY(-2px);
        box-shadow: 0 6px 18px rgba(0, 229, 255, 0.18) !important;
    }
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"],
    button[data-baseweb="tab"][aria-selected="true"] {
        background: linear-gradient(90deg, rgba(0, 229, 255, 0.25), rgba(139, 92, 246, 0.25)) !important;
        border: 1px solid #00E5FF !important;
        color: #FFFFFF !important;
        box-shadow: 0 0 16px rgba(0, 229, 255, 0.30) !important;
    }
    div[data-baseweb="tab-highlight"],
    div[data-baseweb="tab-border"] {
        display: none !important;
    }

    /* Interactive 3D lift + tilt cards */
    .kpi-card {
        background: linear-gradient(155deg, rgba(15, 23, 42, 0.86) 0%, rgba(9, 14, 28, 0.94) 100%);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 15px;
        padding: 15px 17px;
        height: 100%;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.38);
        transform-style: preserve-3d;
        will-change: transform;
        cursor: pointer;
        transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.24s ease, box-shadow 0.24s ease;
        animation: fadeSlide 0.45s ease-out;
    }
    .kpi-card:hover {
        transform: perspective(850px) translateY(-7px) rotateX(4deg) rotateY(-2deg) scale(1.025);
        border-color: rgba(0, 229, 255, 0.72);
        box-shadow: 0 18px 34px rgba(0, 229, 255, 0.20), 0 0 18px rgba(139, 92, 246, 0.16);
    }
    .kpi-label {
        font-size: 10.5px; font-weight: 700; color: #94A3B8;
        text-transform: uppercase; letter-spacing: 0.06em;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 22px; font-weight: 800; margin: 6px 0 4px 0;
        letter-spacing: -0.02em;
    }
    .kpi-delta { font-size: 11.5px; color: #CBD5E1; line-height: 1.35; }
    .c-cyan { border-top: 3px solid #00E5FF; }
    .c-amber { border-top: 3px solid #FFB020; }
    .c-coral { border-top: 3px solid #FF4D6D; }
    .c-green { border-top: 3px solid #10B981; }
    .c-violet { border-top: 3px solid #8B5CF6; }

    /* Dedicated HTML chart titles so text wraps cleanly and stays clear of Plotly legends */
    .chart-head { font-size: 14.5px; font-weight: 700; color: #F8FAFC; margin: 10px 0 2px 2px; line-height: 1.32; }
    .chart-sub { font-size: 12px; color: #94A3B8; margin: 0 0 6px 2px; line-height: 1.4; }

    .verdict-strip {
        background: linear-gradient(90deg, rgba(16, 185, 129, 0.13) 0%, rgba(0, 229, 255, 0.09) 55%, rgba(139, 92, 246, 0.10) 100%);
        border: 1px solid rgba(16, 185, 129, 0.34);
        border-left: 5px solid #10B981;
        border-radius: 12px;
        padding: 13px 18px;
        margin: 14px 0 12px 0;
        font-size: 13px; color: #E2E8F0; line-height: 1.55;
        transition: transform 0.22s ease, border-color 0.22s ease;
    }
    .verdict-strip:hover {
        transform: translateY(-2px);
        border-color: rgba(16, 185, 129, 0.65);
    }

    .insight-card {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(148, 163, 184, 0.20);
        border-radius: 14px;
        padding: 15px 17px;
        height: 100%;
        will-change: transform;
        transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.24s ease, box-shadow 0.24s ease;
    }
    .insight-card:hover {
        transform: perspective(850px) translateY(-5px) rotateX(3deg) scale(1.015);
        border-color: rgba(0, 229, 255, 0.58);
        box-shadow: 0 14px 28px rgba(0, 229, 255, 0.14);
    }
    .insight-title { font-size: 13px; font-weight: 700; color: #00E5FF; margin-bottom: 5px; }
    .insight-body { font-size: 12.5px; color: #CBD5E1; line-height: 1.5; margin: 0; }

    .memo-paper {
        background: linear-gradient(180deg, rgba(13, 22, 42, 0.94) 0%, rgba(9, 15, 30, 0.96) 100%);
        border: 1px solid rgba(0, 229, 255, 0.28);
        border-radius: 16px;
        padding: 24px 30px;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.44);
        line-height: 1.65;
        color: #E2E8F0;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .memo-paper:hover {
        transform: translateY(-4px);
        box-shadow: 0 20px 44px rgba(0, 229, 255, 0.12);
    }
    .memo-header {
        display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap;
        border-bottom: 1px solid rgba(148, 163, 184, 0.22);
        padding-bottom: 12px; margin-bottom: 16px; gap: 12px;
    }

    .sidebar-stat {
        background: rgba(15, 23, 42, 0.78);
        border: 1px solid rgba(0, 229, 255, 0.20);
        border-radius: 12px;
        padding: 11px 13px;
        font-size: 12px;
        color: #CBD5E1;
        line-height: 1.55;
        margin-bottom: 10px;
    }
    .sidebar-author {
        background: linear-gradient(135deg, rgba(0, 229, 255, 0.10), rgba(139, 92, 246, 0.12));
        border: 1px solid rgba(0, 229, 255, 0.28);
        border-radius: 12px;
        padding: 11px 13px;
        font-size: 11.5px;
        color: #E2E8F0;
        line-height: 1.5;
    }
    .sidebar-author a { color: #7CEEFF; text-decoration: none; font-weight: 600; }

    .owl-footer {
        margin-top: 34px;
        margin-bottom: 36px;
        padding: 18px 24px;
        border-top: 1px solid rgba(0, 229, 255, 0.28);
        background: linear-gradient(90deg, rgba(13, 21, 40, 0.92), rgba(19, 17, 42, 0.92));
        border-radius: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        font-size: 12.5px;
        color: #94A3B8;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.35);
    }
    .owl-footer .owl-brand { color: #F8FAFC; font-weight: 700; font-size: 13.5px; }
    .owl-footer .owl-accent { color: #00E5FF; font-weight: 700; }
    .owl-footer .owl-meta { color: #CBD5E1; font-size: 12px; }
    .owl-footer a { color: #7CEEFF; text-decoration: none; font-weight: 600; }
    .owl-footer a:hover { text-decoration: underline; }

    .owl-watermark {
        position: fixed;
        right: 14px;
        bottom: 8px;
        z-index: 9999;
        background: rgba(6, 11, 22, 0.74);
        border: 1px solid rgba(0, 229, 255, 0.28);
        color: rgba(226, 232, 240, 0.82);
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 10.5px;
        font-family: 'JetBrains Mono', monospace;
        letter-spacing: 0.02em;
        pointer-events: none;
        backdrop-filter: blur(6px);
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.35);
    }
</style>
""",
    unsafe_allow_html=True,
)

# Color tokens & documented hourly rider schedule (cost_rider_by_hour.csv)
CYAN, AMBER, CORAL, EMERALD, VIOLET, SLATE = "#00E5FF", "#FFB020", "#FF4D6D", "#10B981", "#8B5CF6", "#64748B"
CITY_COLORS = {"Bengaluru": CYAN, "Mumbai": AMBER, "Gurugram": VIOLET, "Hyderabad": CORAL}
RIDER_SCHEDULE = {**{h: 58.0 for h in range(0, 4)}, **{h: 42.0 for h in range(4, 6)}, **{h: 34.0 for h in range(6, 22)}, **{h: 42.0 for h in range(22, 24)}}


def chart_header(title: str, subtitle: str = ""):
    sub_html = f'<div class="chart-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="chart-head">{title}</div>{sub_html}', unsafe_allow_html=True)


def style_fig(fig, height=340, show_legend=True, left=48, right=20, top=None, bottom=48):
    if top is None:
        top = 50 if show_legend else 18
    fig.update_layout(
        title=None,
        height=height,
        showlegend=show_legend,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(10,17,34,0.45)",
        font=dict(color="#CBD5E1", family="Inter, sans-serif", size=11.5),
        margin=dict(l=left, r=right, t=top, b=bottom),
        xaxis=dict(gridcolor="rgba(148,163,184,0.10)", zerolinecolor="rgba(148,163,184,0.20)"),
        yaxis=dict(gridcolor="rgba(148,163,184,0.10)", zerolinecolor="rgba(148,163,184,0.20)"),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.03,
            x=0.0,
            title_text="",
            font=dict(size=11.5, color="#E2E8F0"),
        ),
        hoverlabel=dict(bgcolor="#0B1325", bordercolor=CYAN, font_color="#F8FAFC", font_size=12),
    )
    return fig


def kpi_card(label, value, delta, accent="c-cyan", val_color="#F8FAFC"):
    return (
        f'<div class="kpi-card {accent}">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value" style="color:{val_color};">{value}</div>'
        f'<div class="kpi-delta">{delta}</div>'
        f"</div>"
    )


def fmt_inr_short(val: float) -> str:
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1e7:
        return f"{sign}₹{av / 1e7:.2f} Cr"
    if av >= 1e5:
        return f"{sign}₹{av / 1e5:.2f} L"
    return f"{sign}₹{av:,.0f}"


@st.cache_data
def load_data():
    clean_dir = Path("cleaned")
    orders_pq = clean_dir / "orders_delivered.parquet"
    orders_df = pd.read_parquet(orders_pq) if orders_pq.exists() else pd.read_csv(clean_dir / "orders_delivered.csv")
    for bcol in ["is_night", "since_launch", "is_on_time", "is_refunded"]:
        orders_df[bcol] = orders_df[bcol].astype(bool)
    sn_df = pd.read_csv(clean_dir / "store_nights.csv")
    sp_df = pd.read_csv(clean_dir / "store_performance.csv")
    wk_df = pd.read_csv(clean_dir / "weekly_metrics.csv")
    wk_df["is_night"] = wk_df["is_night"].astype(bool)
    usr_df = pd.read_csv(clean_dir / "user_summary.csv")
    audit_obj = json.loads((clean_dir / "audit_summary.json").read_text(encoding="utf-8"))
    sql_raw = Path("sql/answers_queries.sql").read_text(encoding="utf-8")
    return orders_df, sn_df, sp_df, wk_df, usr_df, audit_obj, sql_raw


@st.cache_data
def load_raw_sample():
    raw_p = Path("data/orders.csv")
    if raw_p.exists():
        return pd.read_csv(raw_p, nrows=100)
    return None


orders, store_nights, store_perf, weekly, users, audit, sql_text = load_data()

# Parse Q01-Q12 SQL blocks
sql_blocks = {}
for chunk in sql_text.split("-- Q"):
    c = chunk.strip()
    if not c or not re.match(r"^\d{2}_", c):
        continue
    header, *body = c.splitlines()
    sql_blocks["Q" + header.strip()] = "\n".join(body).strip()

# Global figures computed dynamically from cleaned tables
post_night_all = orders[orders["since_launch"] & orders["is_night"]]
post_day_all = orders[orders["since_launch"] & (~orders["is_night"])]
total_night_cm_all = float(post_night_all["cm_before_store"].sum() - store_nights["night_store_cost"].sum())
ctrl_night_all = post_night_all[post_night_all["experiment_group"] == "control"]
breakeven_blended = 2300.0 / float(post_night_all["cm_before_store"].mean())
breakeven_ctrl = 2300.0 / float(ctrl_night_all["cm_before_store"].mean())
n_treat_users = int((users["experiment_group"] == "free_delivery").sum())
n_ctrl_users = int((users["experiment_group"] == "control").sum())

blr_users = users[users["city"] == "Bengaluru"]
blr_ctrl_rate = float(blr_users[blr_users["experiment_group"] == "control"]["night_orders"].mean())
blr_ctrl_cm_ord = float(ctrl_night_all[ctrl_night_all["city"] == "Bengaluru"]["cm_before_store"].mean())
blr_est_profit_ctrl = (len(blr_users) * blr_ctrl_rate * blr_ctrl_cm_ord) - float(
    store_nights[store_nights["city"] == "Bengaluru"]["night_store_cost"].sum()
)

# ------------------------------------------------------------------
# SIDEBAR: FILTERS, BRIEF 30s GUIDE, SNAPSHOT & AUTHOR CARD
# ------------------------------------------------------------------
st.sidebar.markdown("## 🦉 Night Owl Control")
st.sidebar.caption("Filters update Overview and selected Simulator charts. Official audit, experiment, and SQL tabs stay full-population.")

period_choice = st.sidebar.radio(
    "Time Window",
    ["Since Launch (Wk 9–16)", "Pre-Launch (Wk 1–8)", "All 16 Weeks"],
    index=0,
)
all_cities = sorted(orders["city"].unique().tolist())
sel_cities = st.sidebar.multiselect("Cities", all_cities, default=all_cities)
seg_choice = st.sidebar.radio("Order Window", ["Both", "Night (00–04 IST)", "Day (04–24 IST)"], index=0)
exp_choice = st.sidebar.radio("Experiment Group", ["All", "control", "free_delivery"], index=0)

if not sel_cities:
    st.warning("Please select at least one city from the sidebar.")
    st.stop()

if period_choice == "Since Launch (Wk 9–16)":
    base_df = orders[orders["since_launch"]]
elif period_choice == "Pre-Launch (Wk 1–8)":
    base_df = orders[~orders["since_launch"]]
else:
    base_df = orders

base_df = base_df[base_df["city"].isin(sel_cities)]
f_df = base_df if exp_choice == "All" else base_df[base_df["experiment_group"] == exp_choice]
if seg_choice == "Night (00–04 IST)":
    f_df = f_df[f_df["is_night"]]
elif seg_choice == "Day (04–24 IST)":
    f_df = f_df[~f_df["is_night"]]

sn_filtered = store_nights[store_nights["city"].isin(sel_cities)]
include_store_cost = (period_choice != "Pre-Launch (Wk 1–8)") and (seg_choice != "Day (04–24 IST)") and (exp_choice == "All")

with st.sidebar.expander("Quick Guide (30s)"):
    st.markdown(
        "• **Goal:** Are 00:00–04:00 IST orders making or losing cash (CFO vs Growth)?\n"
        "• **CM Formula:** `22% × (GMV − Disc) + Fee − Rider − ₹7 Pkg − Store Cost`\n"
        "• **Flow:** Raw `data/` → `02_clean_and_solve.py` → `cleaned/` + `sql/` → UI."
    )

st.sidebar.markdown(
    f'<div class="sidebar-stat">'
    f'<b>Dataset Snapshot</b><br>'
    f'• Clean delivered: <b>{audit["delivered_clean_rows"]:,}</b><br>'
    f'• Raw rows audited: <b>{audit["raw_rows"]:,}</b><br>'
    f'• Launch: <b>28 Sep 2026 (00:00 IST)</b><br>'
    f'• Store-nights: <b>{audit["night_count"]} × {audit["night_enabled_stores"]} = {audit["total_store_nights"]}</b><br>'
    f'• Zero-order nights: <b>{audit["zero_order_store_nights"]}</b>'
    f'</div>'
    f'<div class="sidebar-author">'
    f'<b>Built by Aditya Kumar</b><br>'
    f'B.Tech CSIT · 2026 Batch<br>'
    f'<a href="mailto:adityak12322@gmail.com">adityak12322@gmail.com</a>'
    f'</div>',
    unsafe_allow_html=True,
)

# ------------------------------------------------------------------
# HERO HEADER
# ------------------------------------------------------------------
st.markdown(
    """
<div class="hero-wrap">
    <div class="hero-top">
        <span class="pill-live"><span class="live-dot"></span>Analysis Complete</span>
        <span class="pill-tag">India AI Open · Round 2 · Build</span>
        <span class="pill-tag">316,981 Clean Orders · 42,000 User A/B Test</span>
        <span class="pill-author">Built by Aditya Kumar · B.Tech CSIT (2026 Batch)</span>
    </div>
    <div class="hero-title">Zippto Night Owl — Executive Intelligence Hub</div>
    <p class="hero-sub">Are midnight-to-4 AM grocery deliveries burning cash or building habit? Forensic audit, city unit economics, causal A/B test, turnaround simulator, and CFO decision.</p>
</div>
""",
    unsafe_allow_html=True,
)

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Overview",
    "3D & Simulator",
    "Experiment Lab",
    "Data & 12 SQL",
    "Forecast & Chat",
    "CFO Memo",
])

# ------------------------------------------------------------------
# TAB 1: OVERVIEW
# ------------------------------------------------------------------
with tab1:
    if len(f_df) == 0:
        st.info("No orders match this filter combination (for example, Pre-Launch Weeks 1–8 have no night orders). Adjust sidebar filters.")
    else:
        total_ord = len(f_df)
        gross_gmv = float(f_df["gmv"].sum())
        net_gmv = float((f_df["gmv"] - f_df["refund_gmv"]).sum())
        night_ord = int(f_df["is_night"].sum())
        night_share = 100.0 * night_ord / total_ord
        on_time_pct = 100.0 * float(f_df["is_on_time"].mean())
        avg_prom = float(f_df["promised_minutes"].mean())
        avg_del = float(f_df["delivered_minutes"].mean())
        store_cost_total = float(sn_filtered["night_store_cost"].sum()) if include_store_cost else 0.0
        cm_after = float(f_df["cm_before_store"].sum()) - store_cost_total
        cm_per_ord = cm_after / total_ord
        aov = gross_gmv / total_ord
        ref_amt = float(f_df["refund_gmv"].sum())
        ref_rate = 100.0 * ref_amt / gross_gmv if gross_gmv > 0 else 0.0

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.markdown(kpi_card("Delivered Orders", f"{total_ord:,}", f"Night: {night_ord:,} ({night_share:.2f}%)", "c-cyan", CYAN), unsafe_allow_html=True)
        k2.markdown(kpi_card("Net GMV", fmt_inr_short(net_gmv), f"AOV ₹{aov:,.0f} · Gross {fmt_inr_short(gross_gmv)}", "c-amber", AMBER), unsafe_allow_html=True)
        k3.markdown(kpi_card("On-Time %", f"{on_time_pct:.2f}%", f"Avg {avg_del:.1f}m vs {avg_prom:.1f}m SLA", "c-violet", "#C4B5FD"), unsafe_allow_html=True)
        cm_title = "CM / Order (incl. store)" if include_store_cost else "CM / Order (pre-store)"
        k4.markdown(
            kpi_card(
                cm_title,
                f"₹{cm_per_ord:+,.2f}",
                f"Total P&L: {fmt_inr_short(cm_after)}",
                "c-green" if cm_per_ord >= 0 else "c-coral",
                EMERALD if cm_per_ord >= 0 else CORAL,
            ),
            unsafe_allow_html=True,
        )
        k5.markdown(kpi_card("Refund Rate (GMV)", f"{ref_rate:.2f}%", f"{fmt_inr_short(ref_amt)} refunded", "c-coral", "#FDA4AF"), unsafe_allow_html=True)

        st.markdown(
            f'<div class="verdict-strip">'
            f'<b>Executive Verdict — Selective Restructure (Do Not Shut Down Globally, Do Not Keep Free Delivery):</b> '
            f'Headline night P&amp;L is <b>-₹6.32 L (-₹21.52/order)</b> over 8 weeks. However, the real drag comes from the '
            f'<b>₹25 free-delivery waiver (₹3.94 L waived)</b> and <b>low store density in Hyderabad (-₹52.14/ord) &amp; Gurugram (-₹50.65/ord)</b>, '
            f'which together explain <b>83.8%</b> of total loss. <b>Recommended move:</b> end free delivery immediately, keep Bengaluru running '
            f'(estimated ~<b>{fmt_inr_short(blr_est_profit_ctrl)}</b> at standard ₹25 fee), optimise Mumbai, and consolidate Hyderabad/Gurugram hubs.'
            f'</div>',
            unsafe_allow_html=True,
        )

        # Row 1: Waterfall + City Night CM
        r1a, r1b = st.columns([1.15, 1])
        with r1a:
            wf_df = orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(sel_cities)]
            if exp_choice != "All":
                wf_df = wf_df[wf_df["experiment_group"] == exp_choice]
            n_w = len(wf_df)
            gm_full = 0.22 * float(wf_df["gmv"].mean())
            disc_drag = -0.22 * float(wf_df["discount"].mean())
            fee_rev = float(wf_df["delivery_fee"].mean())
            rider_c = -float(wf_df["rider_cost"].mean())
            pkg_c = -float(wf_df["packaging_cost"].mean())
            sc_ord = -(float(sn_filtered["night_store_cost"].sum()) / n_w) if exp_choice == "All" else 0.0
            final_val = gm_full + disc_drag + fee_rev + rider_c + pkg_c + sc_ord

            wf_title = "Night Order Margin Waterfall (Since Launch)" if exp_choice == "All" else f"Night Order Margin Waterfall — {exp_choice} (Pre-Store*)"
            wf_sub = (
                "How one average night order moves from 22% gross margin down to net contribution margin (₹)."
                if exp_choice == "All"
                else "Fixed store cost is excluded for a single arm because stores serve both groups."
            )
            chart_header(wf_title, wf_sub)

            running = np.cumsum([gm_full, disc_drag, fee_rev, rider_c, pkg_c, sc_ord])
            y_hi = max(float(running.max()), gm_full, final_val) * 1.24 + 10
            y_lo = min(0.0, float(running.min()), final_val) - 24
            fig_wf = go.Figure(
                go.Waterfall(
                    orientation="v",
                    measure=["relative", "relative", "relative", "relative", "relative", "relative", "total"],
                    x=["Gross<br>Margin", "Discount<br>Drag", "Delivery<br>Fee", "Rider<br>Cost", "Pack-<br>aging", "Store<br>Cost" if exp_choice == "All" else "Store<br>(excl.*)", "CM /<br>Order"],
                    y=[gm_full, disc_drag, fee_rev, rider_c, pkg_c, sc_ord, final_val],
                    text=[f"₹{v:+.1f}" for v in [gm_full, disc_drag, fee_rev, rider_c, pkg_c, sc_ord, final_val]],
                    textposition="outside",
                    textfont=dict(size=11, color="#F8FAFC"),
                    increasing=dict(marker=dict(color=EMERALD)),
                    decreasing=dict(marker=dict(color=CORAL)),
                    totals=dict(marker=dict(color=CYAN if final_val >= 0 else "#F43F5E")),
                    connector=dict(line=dict(color="rgba(148,163,184,0.35)", width=1.2)),
                )
            )
            fig_wf.update_xaxes(tickangle=0)
            fig_wf.update_yaxes(title_text="₹ per Night Order", range=[y_lo, y_hi])
            st.plotly_chart(style_fig(fig_wf, height=390, show_legend=False, left=56, right=18, top=18, bottom=64), use_container_width=True)

        with r1b:
            c_night = (
                orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(sel_cities)]
                .groupby("city", as_index=False)
                .agg(night_orders=("order_id", "count"), cm_bef=("cm_before_store", "sum"))
                .merge(sn_filtered.groupby("city", as_index=False).agg(store_cost=("night_store_cost", "sum")), on="city")
            )
            c_night["cm_per_order"] = (c_night["cm_bef"] - c_night["store_cost"]) / c_night["night_orders"]
            c_night["tot_cm"] = c_night["cm_bef"] - c_night["store_cost"]
            c_night = c_night.sort_values("cm_per_order")
            bar_cols = [CORAL if v < -20 else (AMBER if v < 0 else EMERALD) for v in c_night["cm_per_order"]]

            chart_header("City-Wise Night Contribution Margin (All Groups)", "Per-order night P&L after ₹2,300/store-night fixed cost. Total rupee loss in brackets.")
            fig_city = go.Figure(
                go.Bar(
                    x=c_night["cm_per_order"],
                    y=c_night["city"],
                    orientation="h",
                    marker=dict(color=bar_cols, line=dict(color="rgba(255,255,255,0.22)", width=1)),
                    text=[f"₹{v:+.2f} ({fmt_inr_short(t)})" for v, t in zip(c_night["cm_per_order"], c_night["tot_cm"])],
                    textposition="auto",
                    textfont=dict(size=11),
                )
            )
            fig_city.add_vline(x=0, line_color="#CBD5E1", line_dash="dash")
            fig_city.update_xaxes(title_text="CM per Night Order (₹)", range=[min(-68.0, float(c_night["cm_per_order"].min()) * 1.4), max(12.0, float(c_night["cm_per_order"].max()) * 1.3 + 6)])
            st.plotly_chart(style_fig(fig_city, height=390, show_legend=False, left=86, right=22, top=18, bottom=64), use_container_width=True)

        # Row 2: 24-Hour Dual-Axis + Heatmap
        r2a, r2b = st.columns([1.08, 1])
        with r2a:
            hr_src = orders[orders["since_launch"] & orders["city"].isin(sel_cities)]
            hr_df = hr_src.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"))
            full_h = pd.DataFrame({"hour_ist": range(24)}).merge(hr_df, on="hour_ist", how="left")
            full_h["orders"] = full_h["orders"].fillna(0)
            full_h["rider_cost"] = full_h["hour_ist"].map(RIDER_SCHEDULE)

            chart_header("24-Hour Demand vs Rider Cost Schedule (IST)", "Rider cost jumps from ₹34 (day) to ₹58 (00:00–04:00 IST). Hours 04:00–06:00 have 0 orders.")
            fig_hr = go.Figure()
            fig_hr.add_vrect(x0=-0.5, x1=3.5, fillcolor="rgba(0,229,255,0.09)", line_width=0)
            fig_hr.add_trace(go.Bar(x=full_h["hour_ist"], y=full_h["orders"], name="Delivered Orders", marker_color="rgba(0,229,255,0.58)", yaxis="y"))
            fig_hr.add_trace(go.Scatter(x=full_h["hour_ist"], y=full_h["rider_cost"], name="Rider Cost (₹/ord)", mode="lines+markers", line=dict(color=CORAL, width=2.6), yaxis="y2"))
            fig_hr.update_layout(
                xaxis=dict(title="Hour of Day (IST)", dtick=2, range=[-0.7, 23.7]),
                yaxis=dict(title="Orders (Wk 9–16)"),
                yaxis2=dict(title="Rider Cost (₹/ord)", overlaying="y", side="right", showgrid=False, range=[20, 68]),
            )
            st.plotly_chart(style_fig(fig_hr, height=345, show_legend=True, left=54, right=54, top=50, bottom=48), use_container_width=True)

        with r2b:
            hm_src = hr_src.groupby(["city", "hour_ist"], as_index=False).agg(orders=("order_id", "count"))
            hm_piv = hm_src.pivot(index="city", columns="hour_ist", values="orders").reindex(columns=range(24), fill_value=0).fillna(0)
            chart_header("Thermal Demand Heatmap — City × Hour (IST)", "Brighter bands mark peak demand hours; dashed line marks the 04:00 IST night cutoff.")
            fig_hm = go.Figure(
                go.Heatmap(
                    z=hm_piv.to_numpy(),
                    x=[f"{h:02d}h" for h in range(24)],
                    y=hm_piv.index.tolist(),
                    colorscale=[[0, "#091124"], [0.25, "#312E81"], [0.55, "#06B6D4"], [0.85, "#FFB020"], [1, "#FF4D6D"]],
                    hovertemplate="City: %{y}<br>Hour: %{x}<br>Orders: %{z:,}<extra></extra>",
                )
            )
            fig_hm.add_vline(x=3.5, line_color="#FFFFFF", line_dash="dot", line_width=1.4)
            fig_hm.update_xaxes(title_text="Hour of Day (IST)", tickangle=-35, dtick=2)
            st.plotly_chart(style_fig(fig_hm, height=345, show_legend=False, left=86, right=20, top=18, bottom=58), use_container_width=True)

        # Row 3: 3D Hover Insight Cards
        i1, i2, i3 = st.columns(3)
        i1.markdown(
            '<div class="insight-card"><div class="insight-title">1. The On-Time % SLA Illusion</div>'
            '<p class="insight-body">Night on-time <b>80.31%</b> looks higher than Day <b>66.58%</b> only because Night has a looser <b>15-min SLA</b> (avg 12.51m) vs Day <b>10-min SLA</b> (avg 9.12m). Night orders are actually <b>3.39 min slower</b>.</p></div>',
            unsafe_allow_html=True,
        )
        i2.markdown(
            '<div class="insight-card"><div class="insight-title">2. Free-Delivery Subsidy Fails Unit Math</div>'
            '<p class="insight-body">Waiving the ₹25 fee cost <b>₹3.94 L</b> to generate roughly <b>2,038</b> extra orders (~<b>₹193 subsidy per extra order</b>), whereas each order earns only <b>₹37.26</b> before fixed store cost.</p></div>',
            unsafe_allow_html=True,
        )
        i3.markdown(
            '<div class="insight-card"><div class="insight-title">3. Store Volume Drives Profitability</div>'
            '<p class="insight-body">All 4 cities share almost identical basket size (~<b>₹471–₹478</b>) and pre-store margin (~₹48–50). Hyderabad and Gurugram bleed because ₹2,300/night spreads over ~<b>23 orders vs ~45</b> in Bengaluru.</p></div>',
            unsafe_allow_html=True,
        )

        # Row 4: 16-week area chart
        wk_c = orders[orders["city"].isin(sel_cities)].groupby(["week_num", "is_night"], as_index=False).agg(orders=("order_id", "count"))
        wk_night_only = wk_c[wk_c["is_night"]].sort_values("week_num")
        wk_sub = "Week 1 starts 3 Aug 2026; Night delivery launched in Week 9 (28 Sep 2026)."
        if len(wk_night_only) >= 2:
            w_first, w_last = wk_night_only.iloc[0], wk_night_only.iloc[-1]
            wk_sub = f"Selected cities night orders moved from {int(w_first['orders']):,} (Wk {int(w_first['week_num'])}) to {int(w_last['orders']):,} (Wk {int(w_last['week_num'])})."
        chart_header("16-Week Order Volume Trajectory (Day vs Night)", wk_sub)
        wk_c["Segment"] = wk_c["is_night"].map({True: "Night (00–04 IST)", False: "Day (04–24 IST)"})
        fig_wk = px.area(wk_c, x="week_num", y="orders", color="Segment", color_discrete_map={"Night (00–04 IST)": CYAN, "Day (04–24 IST)": AMBER})
        fig_wk.add_vline(x=8.5, line_dash="dash", line_color=VIOLET, annotation_text="Night Launch (Wk 9)", annotation_position="top left")
        fig_wk.update_xaxes(title_text="Week Number (Wk 1 = 3 Aug 2026)", dtick=1)
        fig_wk.update_yaxes(title_text="Delivered Orders")
        st.plotly_chart(style_fig(fig_wk, height=320, show_legend=True, left=56, right=20, top=50, bottom=48), use_container_width=True)

# ------------------------------------------------------------------
# TAB 2: 3D STORE LANDSCAPE & TURNAROUND SIMULATOR
# ------------------------------------------------------------------
with tab2:
    st.markdown("### Interactive City-by-City Turnaround Simulator")
    st.caption(
        "Test fee changes, promo cuts, rider batching, and active night stores per city. "
        "Uses an illustrative linear elasticity derived from the A/B test (~0.594% order change per ₹1 fee change)."
    )

    sim_defaults = {
        "sim_fee": 25, "sim_promo_cut": 100, "sim_rider": 54, "sim_retention": 80,
        "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 2, "st_Hyderabad": 2,
    }
    for k, v in sim_defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    p1, p2, p3, p4 = st.columns(4)
    if p1.button("As-Run (₹12 avg)", use_container_width=True):
        st.session_state.update({"sim_fee": 12, "sim_promo_cut": 0, "sim_rider": 58, "sim_retention": 100, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 4, "st_Hyderabad": 4})
        st.rerun()
    if p2.button("₹25 All Stores", use_container_width=True):
        st.session_state.update({"sim_fee": 25, "sim_promo_cut": 0, "sim_rider": 58, "sim_retention": 100, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 4, "st_Hyderabad": 4})
        st.rerun()
    if p3.button("Hub Turnaround", use_container_width=True):
        st.session_state.update({"sim_fee": 25, "sim_promo_cut": 100, "sim_rider": 54, "sim_retention": 80, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 2, "st_Hyderabad": 2})
        st.rerun()
    if p4.button("BLR + MUM Only", use_container_width=True):
        st.session_state.update({"sim_fee": 25, "sim_promo_cut": 50, "sim_rider": 58, "sim_retention": 100, "st_Bengaluru": 4, "st_Mumbai": 4, "st_Gurugram": 0, "st_Hyderabad": 0})
        st.rerun()

    s1, s2, s3, s4 = st.columns(4)
    sim_fee = s1.slider("Night Delivery Fee (₹)", 0, 45, key="sim_fee", step=1)
    sim_promo_cut = s2.slider("Cut NIGHT15 Discount (%)", 0, 100, key="sim_promo_cut", step=10)
    sim_rider = s3.slider("Night Rider Cost (₹/ord)", 44, 58, key="sim_rider", step=1)
    sim_retention = s4.slider("Demand Kept on Hub Cut (%)", 50, 100, key="sim_retention", step=5)

    st.markdown("**Active Night Stores per City (set 0 to pause night operations):**")
    cs1, cs2, cs3, cs4 = st.columns(4)
    city_stores = {
        "Bengaluru": cs1.slider("Bengaluru Stores", 0, 4, key="st_Bengaluru"),
        "Mumbai": cs2.slider("Mumbai Stores", 0, 4, key="st_Mumbai"),
        "Gurugram": cs3.slider("Gurugram Stores", 0, 4, key="st_Gurugram"),
        "Hyderabad": cs4.slider("Hyderabad Stores", 0, 4, key="st_Hyderabad"),
    }

    elasticity = 0.1485 / 25.0
    sim_rows = []
    for city in all_cities:
        n_st = city_stores[city]
        if n_st == 0:
            sim_rows.append({"City": city, "Active Stores": 0, "Est. Orders": 0, "Ord/Store-Night": 0.0, "CM Pre-Store (₹)": 0.0, "Store Cost (₹L)": 0.0, "Est. Net CM (₹L)": 0.0, "CM / Order (₹)": 0.0})
            continue
        cu_all = users[users["city"] == city]
        base_rate_25 = float(cu_all[cu_all["experiment_group"] == "control"]["night_orders"].mean())
        fee_mult = max(1.0 + elasticity * (25 - sim_fee), 0.25)
        hub_mult = 1.0 if n_st == 4 else (sim_retention / 100.0)
        est_orders = len(cu_all) * base_rate_25 * fee_mult * hub_mult

        cb = ctrl_night_all[ctrl_night_all["city"] == city]
        avg_gmv = float(cb["gmv"].mean())
        avg_disc = float(cb["discount"].mean()) * (1.0 - sim_promo_cut / 100.0)
        net_rev = 0.22 * (avg_gmv - avg_disc) + sim_fee
        cm_bef = net_rev - sim_rider - 7.0
        fixed_cost = n_st * audit["night_count"] * 2300.0
        tot_cm = est_orders * cm_bef - fixed_cost
        sim_rows.append({
            "City": city,
            "Active Stores": n_st,
            "Est. Orders": int(round(est_orders)),
            "Ord/Store-Night": round(est_orders / (n_st * audit["night_count"]), 1),
            "CM Pre-Store (₹)": round(cm_bef, 2),
            "Store Cost (₹L)": round(fixed_cost / 1e5, 2),
            "Est. Net CM (₹L)": round(tot_cm / 1e5, 2),
            "CM / Order (₹)": round(tot_cm / est_orders, 2) if est_orders > 0 else 0.0,
        })

    sim_df = pd.DataFrame(sim_rows)
    sim_tot_cm_inr = float(sim_df["Est. Net CM (₹L)"].sum() * 1e5)
    actual_cm_inr = float(store_perf["total_night_cm"].sum())
    sim_tot_ord = int(sim_df["Est. Orders"].sum())
    sim_cm_per_ord = sim_tot_cm_inr / sim_tot_ord if sim_tot_ord > 0 else 0.0

    m1, m2, m3, m4 = st.columns(4)
    m1.markdown(kpi_card("Actual Night P&L", fmt_inr_short(actual_cm_inr), "8 wks · 16 stores · 50% ₹0 fee", "c-coral", CORAL), unsafe_allow_html=True)
    m2.markdown(kpi_card("Simulated Night P&L", fmt_inr_short(sim_tot_cm_inr), f"{sim_tot_ord:,} est. orders", "c-green" if sim_tot_cm_inr >= 0 else "c-amber", EMERALD if sim_tot_cm_inr >= 0 else AMBER), unsafe_allow_html=True)
    m3.markdown(kpi_card("Estimated Swing", fmt_inr_short(sim_tot_cm_inr - actual_cm_inr), "vs actual baseline", "c-cyan", CYAN), unsafe_allow_html=True)
    m4.markdown(kpi_card("Simulated CM / Order", f"₹{sim_cm_per_ord:+.2f}", "Break-even target ≥ ₹0.00", "c-violet", "#C4B5FD"), unsafe_allow_html=True)

    sc_left, sc_right = st.columns([1.35, 1])
    with sc_left:
        st.dataframe(sim_df, use_container_width=True, hide_index=True)
        st.caption("Directional scenario estimate: large fee hikes or promo removals likely trigger non-linear churn beyond this simple linear model.")
    with sc_right:
        chart_header("8-Week Night P&L Gauge (Lakhs)", "Green zone (> ₹0 L) represents positive night contribution margin.")
        fig_g = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=sim_tot_cm_inr / 1e5,
                delta={"reference": actual_cm_inr / 1e5, "suffix": " L"},
                number={"prefix": "₹", "suffix": " L", "font": {"color": "#F8FAFC", "size": 26}},
                gauge={
                    "axis": {"range": [-10, 12], "tickcolor": "#94A3B8"},
                    "bar": {"color": EMERALD if sim_tot_cm_inr >= 0 else CORAL},
                    "bgcolor": "rgba(15,23,42,0.7)",
                    "steps": [{"range": [-10, 0], "color": "rgba(255,77,109,0.22)"}, {"range": [0, 12], "color": "rgba(16,185,129,0.22)"}],
                    "threshold": {"line": {"color": "#FFFFFF", "width": 3}, "value": 0},
                },
            )
        )
        st.plotly_chart(style_fig(fig_g, height=235, show_legend=False, left=20, right=20, top=18, bottom=14), use_container_width=True)

    st.markdown("---")
    sp_f = store_perf[store_perf["city"].isin(sel_cities)].copy()
    g3a, g3b = st.columns([1.32, 1])
    with g3a:
        chart_header("3D Night Store Break-Even Landscape", "Drag to rotate · scroll to zoom · hover any sphere for store P&L. Diamond = profitable SBEN01.")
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
                        marker=dict(size=np.clip(sub_loss["night_orders"] / 170, 7, 15), color=CITY_COLORS.get(c_name, CYAN), opacity=0.92, line=dict(color="#FFFFFF", width=0.8)),
                        hovertemplate="<b>%{customdata[0]}</b> (" + c_name + ")<br>Orders/Night: %{x:.1f}<br>Avg GMV: ₹%{y:.0f}<br>Night Orders: %{customdata[1]:,.0f}<br>CM/Order: ₹%{z:+.2f}<br>Total CM: ₹%{customdata[2]:+,.0f}<extra></extra>",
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
                        textfont=dict(size=10, color=EMERALD),
                        name=f"{c_name} (Profitable)",
                        customdata=np.stack([sub_win["store_id"], sub_win["night_orders"], sub_win["total_night_cm"]], axis=-1),
                        marker=dict(size=11, symbol="diamond", color=EMERALD, line=dict(color="#FFFFFF", width=1.2)),
                        hovertemplate="<b>%{customdata[0]}</b> (" + c_name + " — Profitable)<br>Orders/Night: %{x:.1f}<br>Avg GMV: ₹%{y:.0f}<br>Night Orders: %{customdata[1]:,.0f}<br>CM/Order: ₹%{z:+.2f}<br>Total CM: ₹%{customdata[2]:+,.0f}<extra></extra>",
                    )
                )
        x0, x1 = float(sp_f["orders_per_night"].min()) - 4, float(sp_f["orders_per_night"].max()) + 4
        y0, y1 = float(sp_f["avg_gmv"].min()) - 8, float(sp_f["avg_gmv"].max()) + 8
        fig3d.add_trace(
            go.Surface(x=[[x0, x1], [x0, x1]], y=[[y0, y0], [y1, y1]], z=[[0, 0], [0, 0]], colorscale=[[0, EMERALD], [1, EMERALD]], opacity=0.22, showscale=False, name="Break-Even (₹0)", hoverinfo="skip")
        )
        fig3d.update_layout(
            height=485,
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=12, b=0),
            scene=dict(
                xaxis=dict(title="Orders / Store-Night", backgroundcolor="rgba(10,17,34,0.65)", gridcolor="rgba(148,163,184,0.2)"),
                yaxis=dict(title="Avg GMV (₹)", backgroundcolor="rgba(10,17,34,0.65)", gridcolor="rgba(148,163,184,0.2)"),
                zaxis=dict(title="CM / Order (₹)", backgroundcolor="rgba(10,17,34,0.65)", gridcolor="rgba(148,163,184,0.2)"),
                camera=dict(eye=dict(x=1.55, y=-1.55, z=0.82)),
            ),
            legend=dict(orientation="h", yanchor="bottom", y=0.98, x=0.0, font=dict(color="#E2E8F0", size=11), bgcolor="rgba(15,23,42,0.55)"),
        )
        st.plotly_chart(fig3d, use_container_width=True)

    with g3b:
        hb = orders[orders["since_launch"] & orders["city"].isin(sel_cities)].groupby("hour_band", as_index=False).agg(avg_rider=("rider_cost", "mean"), cm_bef=("cm_before_store", "mean"))
        chart_header("Unit Economics by Hour Band (Pre-Store Cost)", "Night rider cost jumps while pre-store margin roughly halves vs daytime.")
        fig_hb = go.Figure()
        fig_hb.add_trace(go.Bar(name="Pre-Store CM (₹/ord)", x=hb["hour_band"], y=hb["cm_bef"], marker_color=CYAN, text=[f"₹{v:.1f}" for v in hb["cm_bef"]], textposition="outside"))
        fig_hb.add_trace(go.Bar(name="Rider Cost (₹/ord)", x=hb["hour_band"], y=hb["avg_rider"], marker_color=CORAL, text=[f"₹{v:.0f}" for v in hb["avg_rider"]], textposition="outside"))
        fig_hb.update_layout(barmode="group", yaxis=dict(range=[0, max(float(hb["cm_bef"].max()), float(hb["avg_rider"].max())) * 1.28], title="₹ per Order"))
        st.plotly_chart(style_fig(fig_hb, height=230, show_legend=True, left=48, right=16, top=48, bottom=36), use_container_width=True)

        pr = orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(sel_cities)].groupby("promo_code_clean", as_index=False).agg(orders=("order_id", "count"), cm_bef=("cm_before_store", "mean")).sort_values("cm_bef")
        drag_val = 0.0
        if {"NONE", "NIGHT15"}.issubset(set(pr["promo_code_clean"])):
            drag_val = float(pr.loc[pr["promo_code_clean"] == "NONE", "cm_bef"].iloc[0]) - float(pr.loc[pr["promo_code_clean"] == "NIGHT15", "cm_bef"].iloc[0])
        chart_header(f"Promo Impact: NIGHT15 Cuts Pre-Store Margin by ₹{drag_val:.2f}/ord", "Average pre-store contribution margin on night orders.")
        fig_pr = go.Figure(
            go.Bar(
                x=pr["promo_code_clean"],
                y=pr["cm_bef"],
                marker_color=[AMBER if x == "NIGHT15" else EMERALD for x in pr["promo_code_clean"]],
                text=[f"₹{v:.2f}/ord<br>({o:,} ord)" for v, o in zip(pr["cm_bef"], pr["orders"])],
                textposition="inside",
                textfont=dict(size=11.5, color="#060B16"),
            )
        )
        fig_pr.update_yaxes(title_text="Pre-Store CM (₹/ord)", range=[0, float(pr["cm_bef"].max()) * 1.25])
        st.plotly_chart(style_fig(fig_pr, height=225, show_legend=False, left=48, right=16, top=14, bottom=34), use_container_width=True)

    with st.expander("Inspect Full Store-Level Night P&L Table (16 Night-Enabled Stores)"):
        st.dataframe(sp_f.sort_values("cm_per_order", ascending=False).round(2), use_container_width=True, hide_index=True)

# ------------------------------------------------------------------
# TAB 3: EXPERIMENT LAB (CAUSAL A/B TEST)
# ------------------------------------------------------------------
with tab3:
    e1, e2, e3, e4 = st.columns(4)
    e1.markdown(kpi_card("Night Orders Lift", "+14.85%", "0.7467 vs 0.6501 ord/user", "c-cyan", CYAN), unsafe_allow_html=True)
    e2.markdown(kpi_card("95% Bootstrap CI", "[10.2%, 19.8%]", "Welch p = 1.66e-10 · MW p = 0.016", "c-green", EMERALD), unsafe_allow_html=True)
    e3.markdown(kpi_card("Randomization Check", "SRM p = 0.339", "A/A Pre-Launch p = 0.826 (balanced)", "c-violet", "#C4B5FD"), unsafe_allow_html=True)
    e4.markdown(kpi_card("Pre-Store CM / User", "-₹12.48", "₹27.82 vs ₹40.30 (p = 5.5e-48)", "c-coral", CORAL), unsafe_allow_html=True)
    st.caption("Plain-English check: SRM p = 0.339 indicates a clean 50/50 split; A/A p = 0.826 indicates both arms behaved alike before launch.")

    forest_rows = []
    for label, sub in [("OVERALL (4 Cities)", users)] + [(c, users[users["city"] == c]) for c in all_cities]:
        t = sub[sub["experiment_group"] == "free_delivery"]["night_orders"]
        c = sub[sub["experiment_group"] == "control"]["night_orders"]
        cm_mean = float(c.mean())
        se = float(np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c)))
        _, pv = stats.ttest_ind(t, c, equal_var=False)
        forest_rows.append({"Segment": label, "Lift": 100.0 * float(t.mean() - c.mean()) / cm_mean, "Err": 100.0 * (1.96 * se) / cm_mean, "p_val": pv})
    f_df_ab = pd.DataFrame(forest_rows).iloc[::-1]

    ab1, ab2 = st.columns([1.15, 1])
    with ab1:
        chart_header("Forest Plot — Experiment Lift & 95% CI by City", "Red dot (Hyderabad, p = 0.0558) touches the 0% line — marginally not statistically significant.")
        fig_fp = go.Figure(
            go.Scatter(
                x=f_df_ab["Lift"],
                y=f_df_ab["Segment"],
                mode="markers",
                error_x=dict(type="data", symmetric=True, array=f_df_ab["Err"], color=CYAN, thickness=2.4, width=7),
                marker=dict(size=12, color=[AMBER if s.startswith("OVERALL") else (CORAL if p > 0.05 else CYAN) for s, p in zip(f_df_ab["Segment"], f_df_ab["p_val"])], line=dict(color="#FFF", width=1)),
                text=[f"+{l:.2f}% (p={p:.4f})" for l, p in zip(f_df_ab["Lift"], f_df_ab["p_val"])],
                hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
            )
        )
        fig_fp.add_vline(x=0, line_dash="dash", line_color=CORAL, annotation_text="0% No Effect", annotation_position="top right")
        fig_fp.update_xaxes(title_text="% Lift in Night Orders / User (95% Wald CI)", range=[-4, 38])
        st.plotly_chart(style_fig(fig_fp, height=350, show_legend=False, left=118, right=28, top=22, bottom=52), use_container_width=True)

    with ab2:
        chart_header("Lift Mechanism: Repeat Rate Up, New-User Trial Flat", "Free delivery lifted repeats (88.11% vs 83.26%), not first-time trial (p = 0.384).")
        decomp = pd.DataFrame({
            "Metric": ["New Night Trial<br>(≥1 order)", "Repeat Rate<br>(2+ | active user)"],
            "Control (₹25 Fee)": [21.18, 83.26],
            "Free Delivery (₹0)": [21.53, 88.11],
        }).melt(id_vars="Metric", var_name="Arm", value_name="Pct")
        fig_dc = px.bar(decomp, x="Metric", y="Pct", color="Arm", barmode="group", text_auto=".2f", color_discrete_map={"Control (₹25 Fee)": AMBER, "Free Delivery (₹0)": CYAN})
        fig_dc.update_traces(textposition="outside", textfont=dict(size=11))
        fig_dc.update_xaxes(title_text="", tickangle=0)
        fig_dc.update_yaxes(title_text="% of Users", range=[0, 108])
        st.plotly_chart(style_fig(fig_dc, height=350, show_legend=True, left=52, right=20, top=50, bottom=48), use_container_width=True)

    wk_exp = orders[orders["since_launch"] & orders["is_night"]].groupby(["week_num", "experiment_group"], as_index=False).agg(orders=("order_id", "count"))
    piv_exp = wk_exp.pivot(index="week_num", columns="experiment_group", values="orders").reset_index()
    piv_exp["lift_pct"] = 100.0 * ((piv_exp["free_delivery"] / n_treat_users) / (piv_exp["control"] / n_ctrl_users) - 1.0)

    ew1, ew2 = st.columns([1.15, 1])
    with ew1:
        chart_header("Weekly Night Orders by Experiment Arm", "Both arms cooled slightly after the Week 9 launch spike.")
        fig_we = px.line(wk_exp, x="week_num", y="orders", color="experiment_group", markers=True, color_discrete_map={"free_delivery": CYAN, "control": AMBER})
        fig_we.update_xaxes(title_text="Week Number (Wk 9–16)", dtick=1)
        fig_we.update_yaxes(title_text="Night Orders / Week")
        st.plotly_chart(style_fig(fig_we, height=310, show_legend=True, left=54, right=20, top=50, bottom=48), use_container_width=True)

    with ew2:
        chart_header("Weekly % Lift (Orders per Assigned User)", "Remains positive across weeks, with visible week-to-week variance.")
        fig_lf = go.Figure(go.Bar(x=piv_exp["week_num"], y=piv_exp["lift_pct"], marker_color=VIOLET, text=[f"+{v:.1f}%" for v in piv_exp["lift_pct"]], textposition="outside", textfont=dict(size=10.5)))
        fig_lf.update_xaxes(title_text="Week Number", dtick=1)
        fig_lf.update_yaxes(title_text="Weekly % Lift", range=[0, float(piv_exp["lift_pct"].max()) * 1.28])
        st.plotly_chart(style_fig(fig_lf, height=310, show_legend=False, left=48, right=20, top=18, bottom=48), use_container_width=True)

    st.info(
        "**Honest Uncertainty — Why Could This Result Still Mislead?** "
        "1) **Short horizon / novelty:** An 8-week test can overstate long-term habit once novelty fades. "
        "2) **Household spillover:** Shared addresses or devices may cross control and treatment arms. "
        "3) **Subsidy economics:** Statistical lift does not equal profit — ₹3,93,850 in waived fees bought ~2,038 extra orders "
        "(~₹193 waived/order vs ₹37.26 pre-store margin). "
        "4) **Cannibalization check:** Post-launch day orders were 3.4539 vs 3.4213 (p = 0.2752), showing no clear cannibalization signal."
    )

# ------------------------------------------------------------------
# TAB 4: DATA LINEAGE SANKEY, 12 SQL & SAFE RAW/CLEANED PREVIEW
# ------------------------------------------------------------------
with tab4:
    chart_header("Data Cleaning Lineage — Raw Extract to Production (Sankey Flow)", "Every raw row accounted for: 0 unmapped cities, 0 orphan refunds, and 0 duplicate conflicts on business columns.")
    fig_sk = go.Figure(
        go.Sankey(
            node=dict(
                pad=18, thickness=22,
                line=dict(color="rgba(255,255,255,0.22)", width=0.8),
                label=[
                    f"Raw orders.csv\n({audit['raw_rows']:,})",
                    f"After Dedup\n({audit['raw_rows'] - audit['normalized_dups_removed']:,})",
                    f"Normalized Dups\n({audit['normalized_dups_removed']:,})",
                    f"Clean Non-Test\n({audit['delivered_clean_rows'] + audit['cancelled_clean_rows'] + audit['refunded_clean_rows']:,})",
                    f"QA Test Orders\n({audit['test_rows_removed']:,})",
                    f"DELIVERED\n({audit['delivered_clean_rows']:,})",
                    f"REFUNDED (-R)\n({audit['refunded_clean_rows']:,})",
                    f"CANCELLED\n({audit['cancelled_clean_rows']:,})",
                ],
                color=[VIOLET, CYAN, CORAL, "#38BDF8", AMBER, EMERALD, "#FB7185", SLATE],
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
                color=["rgba(0,229,255,0.30)", "rgba(255,77,109,0.45)", "rgba(56,189,248,0.35)", "rgba(255,176,32,0.48)", "rgba(16,185,129,0.40)", "rgba(251,113,133,0.45)", "rgba(100,116,139,0.45)"],
            ),
        )
    )
    st.plotly_chart(style_fig(fig_sk, height=345, show_legend=False, left=16, right=16, top=16, bottom=20), use_container_width=True)

    d1, d2, d3 = st.columns(3)
    d1.markdown(kpi_card("UTC Rows Shifted → IST", f"{audit['utc_raw_rows']:,}", f"{audit['utc_false_night_flips']:,} false-night · {audit['utc_missed_night_flips']:,} missed-night", "c-cyan", CYAN), unsafe_allow_html=True)
    d2.markdown(kpi_card("Normalized Dups Dropped", f"{audit['normalized_dups_removed']:,}", f"vs {audit['naive_exact_dups']:,} naive exact full-row dups", "c-coral", CORAL), unsafe_allow_html=True)
    d3.markdown(kpi_card("City Strings Fixed", f"{audit['city_standardized_rows']:,}", "13 messy variants → 4 clean cities", "c-amber", AMBER), unsafe_allow_html=True)

    st.markdown("### Official 12 Business Questions — Verified Answer Table")
    answers_table = pd.DataFrame([
        ["Q01", "Delivered orders (all 16 weeks)", "316,981", "Deduplicated, non-test, delivered only"],
        ["Q02", "Net GMV by city since launch (ranked)", "1. Blr ₹3.21 Cr | 2. Mum ₹2.92 Cr | 3. Gur ₹1.70 Cr | 4. Hyd ₹1.68 Cr", "Gross GMV minus linked -R refunds"],
        ["Q03", "Night order share since launch", "16.89% (29,343 / 173,726)", "00:00–04:00 IST"],
        ["Q04", "AOV (GMV) Night vs Day", "Night ₹475.08 | Day ₹575.30", "Night basket ₹100.22 smaller"],
        ["Q05", "On-time % Night vs Day", "Night 80.31% | Day 66.58%", "SLA 15 min (Night) vs 10 min (Day)"],
        ["Q06", "Contribution margin / order", "Night -₹21.52 | Day +₹97.17", "Incl. 896 store-nights (₹20.61 L); refund-adj -₹24.36"],
        ["Q07", "Most negative city (CM/night order)", "Hyderabad (-₹52.14/ord)", "Gur -₹50.65, Mum -₹9.41, Blr -₹1.77"],
        ["Q08", "Night repeat rate (2+ orders)", "85.72% (7,687 / 8,968)", "Customers with ≥1 night order since launch"],
        ["Q09", "Refund rate (% of GMV)", "Night 2.72% | Day 1.81%", "Order-level: 4.62% vs 2.99%"],
        ["Q10", "Duplicate order rows removed", "3,702", "3,477 DEL / 123 REF / 102 CAN"],
        ["Q11", "Raw rows with UTC timestamps", "102,224 (30.04%)", "100% legacy_pos ending in 'Z'"],
        ["Q12", "Experiment night ord/user & % lift", "0.7467 vs 0.6501 (+14.85%)", "95% Bootstrap CI [10.22%, 19.80%], p=1.66e-10"],
    ], columns=["#", "Business Question", "Exact Answer", "Context / Note"])
    st.dataframe(answers_table, use_container_width=True, hide_index=True)

    with st.expander("Inspect Exact DuckDB SQL Queries (Q01–Q12)"):
        q_pick = st.selectbox("Choose query", list(sql_blocks.keys()))
        st.code(sql_blocks[q_pick], language="sql")

    with st.expander("Sample Data Inspector (Raw vs Cleaned Preview — 100 Rows)"):
        view_mode = st.radio("Preview Table", ["Cleaned orders_delivered", "Raw orders.csv (local only)"], horizontal=True)
        if view_mode == "Raw orders.csv (local only)":
            raw_sample = load_raw_sample()
            if raw_sample is not None:
                st.caption("Showing first 100 rows directly from `data/orders.csv` (notice mixed `legacy_pos` UTC `Z` timestamps and city spellings).")
                st.dataframe(raw_sample, use_container_width=True, hide_index=True)
            else:
                st.info("Raw `data/orders.csv` (~36 MB) is excluded from deployment via `.gitignore` to keep the repo fast and lightweight. Switch to **Cleaned orders_delivered** to inspect live rows.")
        else:
            cleaned_sample = orders.head(100)
            st.caption("Showing first 100 rows from `cleaned/orders_delivered` with IST timestamps, linked refunds, and computed unit economics.")
            st.dataframe(cleaned_sample, use_container_width=True, hide_index=True)
            st.download_button(
                "⬇️ Download Cleaned Sample (100 rows CSV)",
                data=cleaned_sample.to_csv(index=False).encode("utf-8"),
                file_name="zippto_cleaned_sample_100.csv",
                mime="text/csv",
            )

# ------------------------------------------------------------------
# TAB 5: BONUS — FORECAST, HALO, Q&A & LIVE SQL SANDBOX
# ------------------------------------------------------------------
with tab5:
    b1, b2 = st.columns(2)
    with b1:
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

        chart_header(f"Bonus: 4-Week Night Demand Forecast ({slope:+.1f} ord/wk)", f"Projected Wk 17–20 total: ~{int(round(yf.sum())):,} orders. Wide shaded band reflects small sample (n = 8 weeks).")
        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="Actual", line=dict(color=CYAN, width=2.8)))
        fig_fc.add_trace(go.Scatter(x=np.concatenate([xf, xf[::-1]]), y=np.concatenate([yf + band, (yf - band)[::-1]]), fill="toself", fillcolor="rgba(139,92,246,0.22)", line=dict(color="rgba(0,0,0,0)"), name="95% Band"))
        fig_fc.add_trace(go.Scatter(x=xf, y=yf, mode="lines+markers", name="Forecast", line=dict(color=VIOLET, width=2.4, dash="dash")))
        fig_fc.update_xaxes(title_text="Week Number", dtick=1)
        fig_fc.update_yaxes(title_text="Night Orders / Week")
        st.plotly_chart(style_fig(fig_fc, height=330, show_legend=True, left=54, right=18, top=50, bottom=48), use_container_width=True)

    with b2:
        chart_header("Bonus: Do Night Users Order More During the Day Too?", "Night users' day orders shifted -0.43% vs non-night +1.12% — no day-order halo detected.")
        halo_df = pd.DataFrame({
            "Cohort": ["Non-Night Users<br>(n = 33,032)", "Non-Night Users<br>(n = 33,032)", "Night Users<br>(n = 8,968)", "Night Users<br>(n = 8,968)"],
            "Period": ["Pre-Launch (Wk 1–8)", "Since Launch (Wk 9–16)", "Pre-Launch (Wk 1–8)", "Since Launch (Wk 9–16)"],
            "Day Orders / User": [3.399, 3.437, 3.454, 3.439],
        })
        fig_hl = px.bar(halo_df, x="Cohort", y="Day Orders / User", color="Period", barmode="group", text_auto=".3f", color_discrete_map={"Pre-Launch (Wk 1–8)": SLATE, "Since Launch (Wk 9–16)": AMBER})
        fig_hl.update_traces(textposition="outside", textfont=dict(size=11))
        fig_hl.update_xaxes(title_text="", tickangle=0)
        fig_hl.update_yaxes(range=[3.25, 3.55], title_text="Avg Day Orders / User")
        st.plotly_chart(style_fig(fig_hl, height=330, show_legend=True, left=54, right=18, top=50, bottom=48), use_container_width=True)

    st.markdown("---")
    c_chat, c_sql = st.columns([1.05, 1])

    with c_chat:
        st.markdown("#### Ask the Data (Keyword-Routed Q&A)")
        st.caption("No external API key needed — routes questions directly to verified DuckDB metrics.")
        if "chat_msgs" not in st.session_state:
            st.session_state["chat_msgs"] = [("assistant", "Click a quick prompt below or type a question to retrieve verified metrics from the cleaned dataset.")]

        def answer_question(q: str) -> str:
            ql = q.lower()
            if any(k in ql for k in ["worst", "lose", "loss", "negative", "hyderabad", "gurugram"]):
                return "**Hyderabad** has the worst per-order night CM at **`-₹52.14/order`** (`-₹2.64 L` total). **Gurugram** is right behind at **`-₹50.65/order`** (`-₹2.65 L` total). Together they explain **83.8%** of total `-₹6.32 L` losses."
            if any(k in ql for k in ["break", "profit", "bengaluru", "sben01", "top"]):
                return f"Blended break-even is **`{breakeven_blended:.1f}`** orders/store-night (`₹2,300 ÷ ₹48.71`). At ₹25 fee (control), it drops to **`{breakeven_ctrl:.1f}`**. Only **SBEN01** (`46.2` ord/night) is profitable today at **`+₹0.25/order`**."
            if any(k in ql for k in ["experiment", "free", "lift", "control", "roi", "a/b", "subsidy"]):
                return "Free delivery lifted night orders/user by **`+14.85%`** (`0.7467` vs `0.6501`; 95% bootstrap CI `[10.22%, 19.80%]`, `p = 1.66e-10`). **ROI check:** ₹3,93,850 waived for ~2,038 extra orders = **~₹193 subsidy/order** vs ₹37.26 pre-store margin."
            if any(k in ql for k in ["time", "sla", "late", "illusion", "15", "10"]):
                return "Night on-time is **`80.31%`** vs Day **`66.58%`** — an **SLA illusion**. Night promised SLA is **15 min** (avg `12.51m`), while Day SLA is **10 min** (avg `9.12m`). Night is **3.39 min slower**."
            if any(k in ql for k in ["repeat", "habit", "retention"]):
                return "Overall night repeat rate is **`85.72%`** (`7,687 / 8,968`). Free delivery boosted repeat (`88.11% vs 83.26%`) rather than new-user trial (`21.53% vs 21.18%, p = 0.384`)."
            if any(k in ql for k in ["utc", "timezone", "ist", "timestamp"]):
                return "**`102,224`** raw rows (`30.04%`, all `legacy_pos`) were stamped in UTC (`Z`). Without conversion, **`7,504`** morning rows looked like night and **`10,206`** real night rows flipped to day."
            if any(k in ql for k in ["dup", "duplicate", "clean", "test"]):
                return "Normalized `(order_id, status)` deduplication removed **`3,702`** rows (`3,477` DEL, `123` REF, `102` CAN) vs `1,133` naive exact-row dups. Plus **`900`** test rows removed → **`316,981`** clean delivered orders."
            if any(k in ql for k in ["refund", "-r"]):
                return "Refund rate (% GMV): **`2.72%`** Night vs **`1.81%`** Day (order-level `4.62%` vs `2.99%`). Stripping trailing `-R` matched all **`10,005`** refund rows with `0` orphans."
            if any(k in ql for k in ["forecast", "predict", "next"]):
                preds = [int(round(slope * w + intercept)) for w in [17, 18, 19, 20]]
                return f"4-week linear forecast (Wk 17–20): **`{preds}`** orders/week (total ~`{sum(preds):,}`), trend **`{slope:+.1f}`** ord/week."
            if any(k in ql for k in ["halo", "cannibal", "day order"]):
                return "No day-order halo detected: night users' day orders shifted **`-0.43%`** post-launch vs non-night **`+1.12%`**. Experiment cannibalization check: `p = 0.2752`."
            return "Try asking about: **worst city**, **break-even**, **free delivery ROI**, **SLA illusion**, **repeat rate**, **UTC rows**, **duplicates**, **refunds**, **forecast**, or **halo effect**."

        qc_btns = st.columns(4)
        for col_b, (label_b, prompt_b) in zip(qc_btns, [("Worst city", "Which city loses the most?"), ("ROI", "Free delivery ROI?"), ("SLA trap", "Explain SLA illusion"), ("Break-even", "What is break-even?")]):
            if col_b.button(label_b, use_container_width=True):
                st.session_state["chat_msgs"].append(("user", prompt_b))
                st.session_state["chat_msgs"].append(("assistant", answer_question(prompt_b)))

        with st.form("ask_form", clear_on_submit=True):
            q1, q2 = st.columns([4, 1])
            uq = q1.text_input("Question", label_visibility="collapsed", placeholder="Ask anything about Zippto Night Owl...")
            if q2.form_submit_button("Ask →", use_container_width=True) and uq.strip():
                st.session_state["chat_msgs"].append(("user", uq.strip()))
                st.session_state["chat_msgs"].append(("assistant", answer_question(uq.strip())))

        for role, msg in st.session_state["chat_msgs"][-6:]:
            with st.chat_message(role, avatar="🧑‍💼" if role == "user" else "🦉"):
                st.markdown(msg)

    with c_sql:
        st.markdown("#### Live DuckDB SQL Sandbox")
        st.caption("Read-only mode (`SELECT` / `WITH`). Tables: `orders_delivered`, `store_nights`, `store_performance`, `user_summary`.")
        default_sql = (
            "SELECT store_id, city, night_orders,\n"
            "       ROUND(orders_per_night, 1) AS ord_per_night,\n"
            "       ROUND(cm_per_order, 2) AS cm_per_ord\n"
            "FROM store_performance\n"
            "ORDER BY cm_per_order DESC\n"
            "LIMIT 6;"
        )
        user_sql = st.text_area("SQL Query", value=default_sql, height=150, label_visibility="collapsed")
        if st.button("▶ Run SQL Query", type="primary", use_container_width=True):
            if re.search(r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|CREATE|COPY|EXPORT|ATTACH|INSTALL|LOAD)\b", user_sql, re.I):
                st.error("Read-only sandbox: only SELECT / WITH queries are permitted.")
            else:
                try:
                    con_sb = duckdb.connect(":memory:")
                    con_sb.register("orders_delivered", orders)
                    con_sb.register("store_nights", store_nights)
                    con_sb.register("store_performance", store_perf)
                    con_sb.register("user_summary", users)
                    st.dataframe(con_sb.execute(user_sql).df(), use_container_width=True, hide_index=True)
                    con_sb.close()
                except Exception as exc:
                    st.error(f"SQL Error: {exc}")

# ------------------------------------------------------------------
# TAB 6: CFO MEMO & WALKTHROUGH PREP
# ------------------------------------------------------------------
with tab6:
    blr_txt = fmt_inr_short(blr_est_profit_ctrl)
    memo_md = f"""# EXECUTIVE MEMO — Zippto Night Owl (00:00–04:00 IST)

**To:** CFO & VP Growth, Zippto
**From:** Aditya Kumar (B.Tech CSIT, 2026 Batch) — adityak12322@gmail.com
**Date:** 23 December 2026
**Subject:** Decision on Midnight Grocery Delivery — End Subsidy, Restructure Low-Density Cities

## Decision: SELECTIVE RESTRUCTURE (Neither Full Shutdown nor Status Quo)
Do **not** shut down Night Owl globally, and do **not** continue the free-delivery subsidy.
1. **End the ₹25 free-delivery waiver immediately** across all cities (saves **₹3.94 L / 8 wks**).
2. **Retain Bengaluru (4 stores)** and **optimise Mumbai (4 stores)** — Bengaluru estimates roughly **{blr_txt}** 8-week net CM at standard ₹25 control pricing.
3. **Consolidate Hyderabad & Gurugram** (test 4 → 2 hub stores each, or pause weakest dark stores) and review **NIGHT15** promo leakage (₹13.80/ord pre-store drag).

## Three Pieces of Evidence
1. **Density and subsidies drive 83.8% of losses:** Blended night CM is **-₹21.52/order** (-₹6.32 L total). Hyderabad (**-₹52.14/ord**, -₹2.64 L) and Gurugram (**-₹50.65/ord**, -₹2.65 L) bleed because fixed ₹2,300/store-night cost splits over ~23 orders vs ~45 in Bengaluru (SBEN01 is already profitable at **+₹0.25/ord**).
2. **Free delivery buys expensive repeats, not new habits:** The A/B test lifted night orders/user by **+14.85%** (95% bootstrap CI `[10.22%, 19.80%]`, `p = 1.66e-10`, SRM `p = 0.339`). However, **₹3,93,850** in waived fees bought ~**2,038** incremental orders (**~₹193 subsidy/order** vs ₹37.26 pre-store margin), and new-user trial stayed flat (`21.53%` vs `21.18%`, `p = 0.384`).
3. **No day-order halo & cooling volume:** Weekly night orders eased from **3,946 (Wk 9)** to **3,538 (Wk 16)**, and night buyers' day orders moved **-0.43%** post-launch (vs +1.12% non-night). Night SLA looks better (`80.31%` vs `66.58%`) only because night promises **15 min** vs day **10 min**.

## Key Risks & Mitigations
- **Consolidation ETA risk:** Shrinking Hyderabad/Gurugram from 4 → 2 stores may push delivery time past 15 min → run a 2-week catchment pilot first.
- **Demand dip after removing ₹0 fee:** Expect roughly 10–15% drop among previously subsidized users → monitor retention closely in Wk 17–20.
- **Refund leakage:** Night refund rate (**2.72% of GMV**) is 1.5x day (**1.81%**) → audit cold-chain and picking errors on late shifts.
"""

    st.markdown(
        f"""
<div class="memo-paper">
    <div class="memo-header">
        <div>
            <div style="font-size:11px; color:#00E5FF; font-weight:700; letter-spacing:0.1em; text-transform:uppercase;">Boardroom One-Pager · Decision Ready</div>
            <h2 style="margin:4px 0 0 0; color:#F8FAFC;">CFO Memo: Zippto Night Owl</h2>
        </div>
        <div style="text-align:right; font-size:12px; color:#94A3B8;">
            <b>To:</b> CFO &amp; VP Growth<br>
            <b>Date:</b> 23 Dec 2026<br>
            <b>Verdict:</b> <span style="color:#10B981; font-weight:700;">Selective Restructure</span>
        </div>
    </div>
    <p><b>Recommendation:</b> End the ₹25 free-delivery waiver immediately (saves <b>₹3.94 L</b> over 8 weeks). Keep <b>Bengaluru</b> running at standard ₹25 fee (estimated ~<b>{blr_txt}</b> profit), tighten <b>Mumbai</b>, and consolidate <b>Hyderabad &amp; Gurugram</b> (4 → 2 hub stores) while capping <b>NIGHT15</b> promo leakage.</p>
    <p><b>1. Density + Subsidy Explains 83.8% of Loss:</b> Overall night P&amp;L is <b>-₹6.32 L (-₹21.52/order)</b>. Pre-store unit margins are comparable across all 4 cities (~₹48–50/order), yet Hyderabad (-₹52.14/ord) and Gurugram (-₹50.65/ord) bleed because ₹2,300/store-night spreads over ~23 orders vs ~45 in Bengaluru.</p>
    <p><b>2. Free Delivery Is Negative-ROI:</b> Clean A/B test (SRM p = 0.339, A/A p = 0.826) shows <b>+14.85% lift</b> (95% CI [10.22%, 19.80%]), but waived <b>₹3,93,850</b> for ~2,038 extra orders (~<b>₹193/incremental order</b> vs ₹37.26 pre-store CM). New-user trial stayed flat (21.53% vs 21.18%, p = 0.384).</p>
    <p><b>3. Growth's "Habit/Halo" Claim Lacks Proof Today:</b> Weekly night orders cooled (3,946 → 3,538), night buyers' day orders moved -0.43% post-launch, and night's higher on-time % (80.31% vs 66.58%) masks a looser 15-min SLA vs 10-min day SLA.</p>
    <p style="margin-bottom:0;"><b>Top Risks:</b> ETA breach after hub consolidation · ~10–15% volume dip after removing free delivery · higher night refund rate (2.72% vs 1.81% GMV).</p>
</div>
""",
        unsafe_allow_html=True,
    )

    st.write("")
    st.download_button("⬇️ Download 1-Page CFO Memo (.md)", data=memo_md, file_name="CFO_Memo_Zippto_Night_Owl.md", mime="text/markdown", type="primary")

    st.markdown("### Walkthrough Prep (3 Likely Evaluator Questions)")
    with st.expander("1. Describe one key data cleaning decision"):
        st.write(
            "Exact full-row deduplication caught only **1,133** duplicates because **1,547** duplicate pairs arrived from different "
            "`source_system` formats (`app` vs `legacy_pos` UTC) and **1,794** carried different city spellings. Normalising city + IST timestamp "
            "first and deduplicating on `(order_id, status)` caught all **3,702** duplicates while preserving all **10,005** refund rows "
            "(linked after stripping trailing `-R`)."
        )
    with st.expander("2. How did you compute contribution margin?"):
        st.write(
            "`Net Revenue = 0.22 × (GMV − Discount) + Delivery Fee`. Subtract hourly `Rider Cost` (`₹58` at 00–04 IST) and `Packaging` (`₹7`). "
            "Then subtract fixed `Night Store Cost` (`₹2,300/store-night` across a complete Cartesian grid of `16 stores × 56 nights = 896 store-nights`, "
            "so hypothetical 0-order store-nights are never dropped). Result: **`-₹21.52/order`** (refund-adjusted sensitivity: **`-₹24.36/order`**)."
        )
    with st.expander("3. Why could the A/B experiment result be wrong?"):
        st.write(
            "Even with clean randomisation (SRM `p = 0.339`, A/A `p = 0.826`), four risks remain: **(a)** 8-week novelty effect "
            "(lift may decay), **(b)** household/device spillover across arms, **(c)** rider capacity strain under 100% free delivery, "
            "and **(d)** Hyderabad alone is marginally insignificant (`p = 0.0558`). Statistical lift also differs from profitability (`-₹12.48` CM/user)."
        )

# ------------------------------------------------------------------
# CLEAN WEBSITE-STYLE FOOTER & COMPACT CORNER WATERMARK
# ------------------------------------------------------------------
st.markdown(
    """
<div class="owl-footer">
    <div>
        <span class="owl-brand">🦉 Zippto Night Owl Analytics</span><br>
        <span class="owl-meta">India AI Open · Round 2 · Data Analyst (Gen AI) Build</span>
    </div>
    <div style="text-align:center;">
        Designed &amp; built by <span class="owl-accent">Aditya Kumar</span><br>
        <span class="owl-meta">B.Tech CSIT · 2026 Batch</span>
    </div>
    <div style="text-align:right;">
        <a href="mailto:adityak12322@gmail.com">adityak12322@gmail.com</a><br>
        <span class="owl-meta">© 2026 Aditya Kumar · All rights reserved</span>
    </div>
</div>
<div class="owl-watermark">Aditya Kumar · adityak12322@gmail.com</div>
""",
    unsafe_allow_html=True,
)