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

if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "light"


def toggle_theme():
    st.session_state["theme_mode"] = (
        "dark" if st.session_state["theme_mode"] == "light" else "light"
    )


is_dark = st.session_state["theme_mode"] == "dark"

# Theme-aware palette tokens: Warm Ivory + Midnight Slate (Light) | Obsidian Slate + Copper (Dark)
if is_dark:
    BG = "#0C131F"
    SURFACE = "#131C2B"
    SURFACE_ALT = "#1A2538"
    SIDEBAR_BG = "#101826"
    BORDER = "#243247"
    BORDER_STRONG = "#334663"
    INK = "#F1F5F9"
    BODY = "#CBD5E1"
    MUTED = "#94A3B8"

    NAVY = "#5B8EC9"
    NAVY_SOFT = "#7AA4D6"
    COPPER = "#E08446"
    COBALT = "#6096DC"
    EMERALD = "#36B37E"
    BURGUNDY = "#E05A73"
    STONE = "#7E8C9E"

    HERO_BG = "linear-gradient(135deg, #132238 0%, #1B2E4B 58%, #213757 100%)"
    HERO_BORDER = "#2D4466"
    HERO_SHADOW = "0 10px 28px rgba(0, 0, 0, 0.42)"
    VERDICT_BG = "#142B22"
    VERDICT_BORDER = "#2F7557"
    VERDICT_TEXT = "#A7F3D0"

    BTN_BG = "#1A2538"
    BTN_BORDER = "#32435E"
    BTN_TEXT = "#E2E8F0"
    BTN_HOVER_BG = "#23324A"
    BTN_HOVER_BORDER = "#E08446"
    BTN_HOVER_TEXT = "#FCD5B5"
    BTN_PRI_BG = "#C25E28"
    BTN_PRI_BORDER = "#D97736"
    BTN_PRI_HOVER = "#D97736"

    RADIO_RING = "#64748B"
    RADIO_FILL = "#E08446"
    RADIO_HOVER_BG = "#1A2538"
    TAG_BG = "#24344D"
    TAG_BORDER = "#3A5275"
    TAG_TEXT = "#E2E8F0"
    LINK_COLOR = "#F0A16A"

    KPI_TINTS = {
        "t-navy": ("#162235", "#273B59", "#6096DC", "#E2E8F0"),
        "t-copper": ("#271B15", "#523523", "#E08446", "#F8CBA6"),
        "t-cobalt": ("#152338", "#264066", "#6EA3E6", "#BFDBFE"),
        "t-emerald": ("#13261F", "#254C3D", "#36B37E", "#A7F3D0"),
        "t-burgundy": ("#28171E", "#522A38", "#E05A73", "#FECDD3"),
    }

    CAVEAT_BG = "#241B14"
    CAVEAT_BORDER = "#5A3A22"
    CAVEAT_TEXT = "#F5D0B0"
    CAVEAT_BOLD = "#FDE6D2"
    CODE_BG = "#1E293B"
    CODE_TEXT = "#E2E8F0"
    WM_BG = "rgba(19, 28, 43, 0.92)"
    WM_BORDER = "#334663"
    WM_TEXT = "#CBD5E1"
    WM_LINK = "#F0A16A"

    CHART_GRID = "#1F2C40"
    CHART_ZERO = "#3A4E6C"
    HOVER_BG = "#1A2538"
    HOVER_BORDER = "#3A4E6C"
    HEAT_SCALE = [[0, "#131C2B"], [0.28, "#1F3552"], [0.58, "#8F5028"], [0.84, "#D97736"], [1, "#F8C291"]]
    GAUGE_BG = "#1A2538"
    GAUGE_LOSS_STEP = "rgba(224, 90, 115, 0.24)"
    GAUGE_GAIN_STEP = "rgba(54, 179, 126, 0.24)"
    SCENE_BG = "#101826"
    SCENE_GRID = "#26354C"
    LEGEND_SCENE_BG = "rgba(19, 28, 43, 0.88)"
    WF_TOTAL_NEG = "#E05A73"
    WF_TOTAL_POS = "#36B37E"
    HR_BAR_COLOR = "rgba(96, 150, 220, 0.72)"
    HR_BAND_COLOR = "rgba(224, 132, 70, 0.12)"
    CONTROL_BAR_COLOR = "#64748B"
    SANKEY_LINE = "#243247"
    COLOR_SCHEME = "dark"
else:
    BG = "#F6F4EF"
    SURFACE = "#FFFFFF"
    SURFACE_ALT = "#F8F6F2"
    SIDEBAR_BG = "#FFFEFC"
    BORDER = "#E5E0D7"
    BORDER_STRONG = "#D8D2C7"
    INK = "#17202E"
    BODY = "#374151"
    MUTED = "#64707D"

    NAVY = "#16263B"
    NAVY_SOFT = "#2B4363"
    COPPER = "#C25E28"
    COBALT = "#2E5B94"
    EMERALD = "#1B6B4A"
    BURGUNDY = "#A3263E"
    STONE = "#7C8794"

    HERO_BG = "linear-gradient(135deg, #16263B 0%, #1F3552 60%, #243C5A 100%)"
    HERO_BORDER = "#16263B"
    HERO_SHADOW = "0 10px 26px rgba(22, 38, 59, 0.14)"
    VERDICT_BG = "#FFFFFF"
    VERDICT_BORDER = "#C8E6D7"
    VERDICT_TEXT = "#145338"

    BTN_BG = "#FFFFFF"
    BTN_BORDER = "#D8D2C7"
    BTN_TEXT = "#1F2D3D"
    BTN_HOVER_BG = "#FDF4EC"
    BTN_HOVER_BORDER = "#C25E28"
    BTN_HOVER_TEXT = "#9A4316"
    BTN_PRI_BG = "#16263B"
    BTN_PRI_BORDER = "#16263B"
    BTN_PRI_HOVER = "#1F3552"

    RADIO_RING = "#94A3B8"
    RADIO_FILL = "#16263B"
    RADIO_HOVER_BG = "#F3EFE8"
    TAG_BG = "#16263B"
    TAG_BORDER = "#16263B"
    TAG_TEXT = "#FFFFFF"
    LINK_COLOR = "#16263B"

    KPI_TINTS = {
        "t-navy": ("#EFF3F8", "#D2DCE8", "#16263B", "#16263B"),
        "t-copper": ("#FDF4EC", "#F0D4BC", "#C25E28", "#9A4316"),
        "t-cobalt": ("#EEF3FA", "#CEDBF0", "#2E5B94", "#204473"),
        "t-emerald": ("#ECF6F1", "#C2E2D2", "#1B6B4A", "#145338"),
        "t-burgundy": ("#FBF0F2", "#EBCAD1", "#A3263E", "#7F1D30"),
    }

    CAVEAT_BG = "#FDF4EC"
    CAVEAT_BORDER = "#F0D4BC"
    CAVEAT_TEXT = "#7C3511"
    CAVEAT_BOLD = "#5E260A"
    CODE_BG = "#F1ECE4"
    CODE_TEXT = "#16263B"
    WM_BG = "rgba(255, 255, 255, 0.94)"
    WM_BORDER = "#D8D2C7"
    WM_TEXT = "#334155"
    WM_LINK = "#C25E28"

    CHART_GRID = "#F1EDE7"
    CHART_ZERO = "#CBD5E1"
    HOVER_BG = "#FFFFFF"
    HOVER_BORDER = "#D8D2C7"
    HEAT_SCALE = [[0, "#FAF8F5"], [0.22, "#F2DEC9"], [0.5, "#D98A4E"], [0.78, "#2B4363"], [1, "#16263B"]]
    GAUGE_BG = "#FAF8F5"
    GAUGE_LOSS_STEP = "#F5D9DF"
    GAUGE_GAIN_STEP = "#D4EBE0"
    SCENE_BG = "#FAF8F5"
    SCENE_GRID = "#E5E0D7"
    LEGEND_SCENE_BG = "rgba(255, 255, 255, 0.88)"
    WF_TOTAL_NEG = "#7F1D30"
    WF_TOTAL_POS = "#16263B"
    HR_BAR_COLOR = "rgba(22, 38, 59, 0.78)"
    HR_BAND_COLOR = "rgba(194, 94, 40, 0.08)"
    CONTROL_BAR_COLOR = "#9CA3AF"
    SANKEY_LINE = "#CBD5E1"
    COLOR_SCHEME = "light"

CITY_COLORS = {
    "Bengaluru": EMERALD,
    "Mumbai": COPPER,
    "Gurugram": COBALT,
    "Hyderabad": BURGUNDY,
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

kpi_css_rules = "\n".join(
    f".{cls} {{ background: {bg}; border-color: {bd}; border-top: 3px solid {top}; }}\n"
    f".{cls} .kpi-val {{ color: {val_c}; }}"
    for cls, (bg, bd, top, val_c) in KPI_TINTS.items()
)

# Unified native widget styling applied in BOTH Light and Dark modes
# (keeps sidebar, radios, multiselect, tags, inputs, dropdowns, and expanders crisp even if config.toml is stale)
unified_widget_css = f"""
/* Sidebar container & text colors */
section[data-testid="stSidebar"] {{
    color-scheme: {COLOR_SCHEME};
}}

section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] span,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] label p,
section[data-testid="stSidebar"] label span,
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] h3,
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] p,
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] li,
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] b,
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] strong {{
    color: {INK} !important;
}}

section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button,
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] svg,
header[data-testid="stHeader"] button,
header[data-testid="stHeader"] svg {{
    color: {INK} !important;
    fill: {INK} !important;
}}

/* Radio buttons (explicit outer ring, inner dot, and labels across Streamlit versions) */
div[data-testid="stRadio"] [data-testid="stWidgetLabel"] p {{
    color: {INK} !important;
    font-weight: 600 !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label {{
    background: transparent !important;
    border-radius: 7px !important;
    padding: 3px 6px 3px 2px !important;
    margin-bottom: 1px !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label:hover {{
    background: {RADIO_HOVER_BG} !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label p,
div[data-testid="stRadio"] div[role="radiogroup"] label span,
div[data-testid="stRadio"] div[role="radiogroup"] label > div:last-child,
div[data-testid="stRadio"] div[role="radiogroup"] label > div:last-child * {{
    color: {BODY} !important;
    -webkit-text-fill-color: {BODY} !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p,
div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) > div:last-child,
div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) > div:last-child * {{
    color: {INK} !important;
    -webkit-text-fill-color: {INK} !important;
    font-weight: 600 !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {{
    background: {SURFACE} !important;
    background-color: {SURFACE} !important;
    border: 2px solid {RADIO_RING} !important;
    box-shadow: none !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child > div {{
    background: transparent !important;
    background-color: transparent !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) > div:first-child,
div[data-testid="stRadio"] div[role="radiogroup"] label[aria-checked="true"] > div:first-child {{
    background: {RADIO_FILL} !important;
    background-color: {RADIO_FILL} !important;
    border: 2px solid {RADIO_FILL} !important;
}}

div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) > div:first-child > div,
div[data-testid="stRadio"] div[role="radiogroup"] label[aria-checked="true"] > div:first-child > div {{
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    width: 6px !important;
    height: 6px !important;
}}

/* Form wrapper (Ask the Data form card) */
div[data-testid="stForm"] {{
    background: {SURFACE} !important;
    background-color: {SURFACE} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 11px !important;
}}

/* TextArea (DuckDB SQL Sandbox), TextInput (Quick Q&A), Multiselect & Selectbox */
div[data-testid="stWidgetLabel"] p,
div[data-testid="stWidgetLabel"] label {{
    color: {INK} !important;
}}

div[data-testid="stTextArea"] [data-testid="stTextAreaRootElement"],
div[data-testid="stTextArea"] div[data-baseweb="textarea"],
div[data-testid="stTextArea"] div[data-baseweb="base-input"],
div[data-testid="stTextArea"] textarea,
div[data-testid="stTextInput"] [data-testid="stTextInputRootElement"],
div[data-testid="stTextInput"] div[data-baseweb="input"],
div[data-testid="stTextInput"] div[data-baseweb="base-input"],
div[data-testid="stTextInput"] input,
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
.stApp textarea,
.stApp input[type="text"] {{
    background: {SURFACE_ALT} !important;
    background-color: {SURFACE_ALT} !important;
    color: {INK} !important;
    -webkit-text-fill-color: {INK} !important;
    caret-color: {INK} !important;
}}

div[data-testid="stTextArea"] [data-testid="stTextAreaRootElement"],
div[data-testid="stTextInput"] [data-testid="stTextInputRootElement"],
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div {{
    border: 1px solid {BORDER_STRONG} !important;
    border-radius: 9px !important;
}}

div[data-testid="stTextArea"] [data-testid="stTextAreaRootElement"]:focus-within,
div[data-testid="stTextInput"] [data-testid="stTextInputRootElement"]:focus-within,
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div:focus-within,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within {{
    border-color: {COPPER} !important;
    box-shadow: 0 0 0 1px {COPPER} !important;
}}

/* Clear any nested white inner wrapper inside BaseWeb select/input/textarea */
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div div,
div[data-testid="stSelectbox"] div[data-baseweb="select"] > div div {{
    background: transparent !important;
    background-color: transparent !important;
    color: {INK} !important;
    -webkit-text-fill-color: {INK} !important;
}}

div[data-testid="stTextArea"] textarea {{
    font-family: 'IBM Plex Mono', monospace !important;
    font-size: 12.5px !important;
    line-height: 1.55 !important;
    border: none !important;
}}

div[data-testid="stTextInput"] input {{
    border: none !important;
}}

div[data-testid="stTextArea"] textarea::placeholder,
div[data-testid="stTextInput"] input::placeholder,
div[data-testid="stMultiSelect"] input::placeholder {{
    color: {MUTED} !important;
    -webkit-text-fill-color: {MUTED} !important;
    opacity: 1 !important;
}}

div[data-testid="stTextArea"] textarea::selection,
div[data-testid="stTextInput"] input::selection {{
    background-color: {COPPER} !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}

div[data-testid="InputInstructions"],
div[data-testid="InputInstructions"] span {{
    background: transparent !important;
    color: {MUTED} !important;
    -webkit-text-fill-color: {MUTED} !important;
}}

div[data-baseweb="select"] input,
div[data-baseweb="select"] div[value],
div[data-baseweb="select"] [aria-selected] {{
    color: {INK} !important;
    -webkit-text-fill-color: {INK} !important;
}}

div[data-baseweb="select"] svg {{
    fill: {MUTED} !important;
    color: {MUTED} !important;
}}

/* Multiselect tags */
span[data-baseweb="tag"] {{
    background-color: {TAG_BG} !important;
    border: 1px solid {TAG_BORDER} !important;
    border-radius: 7px !important;
    color: {TAG_TEXT} !important;
}}

span[data-baseweb="tag"] span,
span[data-baseweb="tag"] > span {{
    color: {TAG_TEXT} !important;
    -webkit-text-fill-color: {TAG_TEXT} !important;
}}

span[data-baseweb="tag"] svg {{
    fill: {TAG_TEXT} !important;
    color: {TAG_TEXT} !important;
}}

/* Dropdown popovers */
div[data-baseweb="popover"],
div[data-baseweb="popover"] > div,
div[data-baseweb="popover"] ul[role="listbox"],
ul[data-baseweb="menu"] {{
    background-color: {SURFACE} !important;
    border: 1px solid {BORDER_STRONG} !important;
    color: {INK} !important;
}}

div[data-baseweb="popover"] li[role="option"],
ul[data-baseweb="menu"] li {{
    background-color: {SURFACE} !important;
    color: {INK} !important;
}}

div[data-baseweb="popover"] li[role="option"]:hover,
div[data-baseweb="popover"] li[role="option"][aria-selected="true"],
ul[data-baseweb="menu"] li:hover {{
    background-color: {SURFACE_ALT} !important;
    color: {INK} !important;
}}

/* Form Submit Button ("Ask" inside Quick Q&A) */
div[data-testid="stFormSubmitButton"] button,
button[data-testid="stBaseButton-secondaryFormSubmit"],
button[data-testid="baseButton-secondaryFormSubmit"] {{
    border-radius: 9px !important;
    border: 1px solid {BTN_BORDER} !important;
    background: {BTN_BG} !important;
    background-color: {BTN_BG} !important;
    color: {BTN_TEXT} !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    transition: all 0.15s ease !important;
}}

div[data-testid="stFormSubmitButton"] button p,
button[data-testid="stBaseButton-secondaryFormSubmit"] p,
button[data-testid="baseButton-secondaryFormSubmit"] p {{
    color: {BTN_TEXT} !important;
    -webkit-text-fill-color: {BTN_TEXT} !important;
}}

div[data-testid="stFormSubmitButton"] button:hover,
button[data-testid="stBaseButton-secondaryFormSubmit"]:hover,
button[data-testid="baseButton-secondaryFormSubmit"]:hover {{
    border-color: {BTN_HOVER_BORDER} !important;
    background: {BTN_HOVER_BG} !important;
    background-color: {BTN_HOVER_BG} !important;
    color: {BTN_HOVER_TEXT} !important;
}}

div[data-testid="stFormSubmitButton"] button:hover p,
button[data-testid="stBaseButton-secondaryFormSubmit"]:hover p,
button[data-testid="baseButton-secondaryFormSubmit"]:hover p {{
    color: {BTN_HOVER_TEXT} !important;
    -webkit-text-fill-color: {BTN_HOVER_TEXT} !important;
}}

/* Sliders, captions, expanders, markdown body, alerts, chat messages */
div[data-testid="stSlider"] label p,
div[data-testid="stSlider"] div[data-testid="stTickBarMin"],
div[data-testid="stSlider"] div[data-testid="stTickBarMax"],
div[data-testid="stSlider"] [data-testid="stThumbValue"] {{
    color: {BODY} !important;
}}

div[data-testid="stCaptionContainer"] p {{
    color: {MUTED} !important;
}}

div[data-testid="stMarkdownContainer"] code {{
    background-color: {CODE_BG} !important;
    color: {CODE_TEXT} !important;
}}

div[data-testid="stExpander"] summary,
div[data-testid="stExpander"] summary span,
div[data-testid="stExpander"] summary p,
div[data-testid="stExpander"] summary svg {{
    color: {INK} !important;
    fill: {INK} !important;
}}

div[data-testid="stExpander"] [data-testid="stExpanderDetails"] p,
div[data-testid="stExpander"] [data-testid="stExpanderDetails"] li {{
    color: {BODY} !important;
}}

div[data-testid="stMarkdownContainer"] h2,
div[data-testid="stMarkdownContainer"] h3,
div[data-testid="stMarkdownContainer"] h4 {{
    color: {INK};
}}

div[data-testid="stMarkdownContainer"] p,
div[data-testid="stMarkdownContainer"] li {{
    color: {BODY};
}}

div[data-testid="stChatMessage"] {{
    background-color: {SURFACE_ALT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
}}

div[data-testid="stChatMessage"] p {{
    color: {INK} !important;
}}

[data-testid="stAlert"] {{
    background-color: {SURFACE_ALT} !important;
    border: 1px solid {BORDER_STRONG} !important;
    color: {INK} !important;
}}

[data-testid="stAlert"] p {{
    color: {INK} !important;
}}

div[data-testid="stCode"] pre {{
    background-color: {CODE_BG} !important;
    color: {CODE_TEXT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 8px !important;
}}
"""
st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@500;600;700&display=swap');

html, body, [class*="css"] {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}}

.stApp {{
    background-color: {BG};
    color: {INK};
    color-scheme: {COLOR_SCHEME};
}}

.block-container {{
    padding-top: 0.9rem;
    padding-bottom: 3.6rem;
    max-width: 1420px;
}}

header[data-testid="stHeader"] {{
    background: transparent !important;
    border-bottom: none !important;
    box-shadow: none !important;
    height: 2.1rem !important;
}}

footer,
[data-testid="stDecoration"],
[data-testid="stAppDeployButton"],
.stAppDeployButton,
[data-testid="stToolbarActions"],
[data-testid="stMainMenu"],
[data-testid="stStatusWidget"],
#MainMenu {{
    display: none !important;
    visibility: hidden !important;
}}

section[data-testid="stSidebar"] {{
    background-color: {SIDEBAR_BG} !important;
    border-right: 1px solid {BORDER} !important;
}}

section[data-testid="stSidebar"] [data-testid="stExpander"] {{
    background: {SURFACE_ALT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
    margin: 8px 0 !important;
}}

[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {SURFACE};
    border: 1px solid {BORDER} !important;
    border-radius: 13px !important;
    padding: 15px 18px 10px 18px !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.045);
}}

[data-testid="stExpander"] {{
    background: {SURFACE} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 10px !important;
}}

[data-testid="stExpander"] summary {{
    color: {INK} !important;
    font-weight: 600 !important;
}}

.topbar-meta {{
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.045em;
    text-transform: uppercase;
    color: {MUTED};
    padding-top: 9px;
}}

/* High-specificity hero banner rules (stays crisp white on dark slate in BOTH themes) */
.hero-card {{
    position: relative;
    overflow: hidden;
    background: {HERO_BG};
    border: 1px solid {HERO_BORDER};
    border-radius: 16px;
    padding: 20px 26px 18px 26px;
    margin-top: 2px;
    margin-bottom: 14px;
    box-shadow: {HERO_SHADOW};
}}

.hero-card::before {{
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3.5px;
    background: linear-gradient(90deg, #D97736 0%, #E7A064 45%, #3E8E72 100%);
}}

.hero-pills {{
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 11px;
}}

.hero-card .pill-live {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(27, 107, 74, 0.36);
    border: 1px solid rgba(110, 231, 183, 0.50);
    color: #A7F3D0 !important;
    -webkit-text-fill-color: #A7F3D0 !important;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 999px;
}}

.live-dot {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #34D399;
    display: inline-block;
}}

.hero-card .pill-meta {{
    display: inline-flex;
    align-items: center;
    background: rgba(255, 255, 255, 0.13);
    border: 1px solid rgba(255, 255, 255, 0.25);
    color: #E2E8F0 !important;
    -webkit-text-fill-color: #E2E8F0 !important;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 999px;
}}

.hero-card .pill-scope {{
    display: inline-flex;
    align-items: center;
    background: rgba(217, 119, 54, 0.24);
    border: 1px solid rgba(235, 162, 108, 0.52);
    color: #FCD5B5 !important;
    -webkit-text-fill-color: #FCD5B5 !important;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    padding: 3px 10px;
    border-radius: 999px;
}}

.hero-card a.pill-author,
.hero-card a.pill-author:link,
.hero-card a.pill-author:visited,
section.main div[data-testid="stMarkdownContainer"] .hero-card a.pill-author,
div[data-testid="stMarkdownContainer"] .hero-card a.pill-author,
div[data-testid="stMarkdownContainer"] .hero-card a.pill-author * {{
    display: inline-flex;
    align-items: center;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.34);
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    font-size: 10.5px;
    font-weight: 600;
    padding: 3px 11px;
    border-radius: 999px;
    text-decoration: none !important;
    transition: background 0.15s ease;
}}

.hero-card a.pill-author:hover,
div[data-testid="stMarkdownContainer"] .hero-card a.pill-author:hover {{
    background: rgba(255, 255, 255, 0.26);
    color: #FFFFFF !important;
}}

.hero-main {{
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    flex-wrap: wrap;
    gap: 14px;
}}

section.main div[data-testid="stMarkdownContainer"] .hero-card h1.hero-title,
div[data-testid="stMarkdownContainer"] .hero-card h1.hero-title,
.hero-card h1.hero-title,
.hero-card h1.hero-title * {{
    font-size: clamp(1.45rem, 2.15vw, 1.88rem) !important;
    font-weight: 800 !important;
    letter-spacing: -0.025em !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    margin: 0 0 6px 0 !important;
    padding: 0 !important;
    line-height: 1.18 !important;
}}

section.main div[data-testid="stMarkdownContainer"] .hero-card p.hero-desc,
div[data-testid="stMarkdownContainer"] .hero-card p.hero-desc,
.hero-card p.hero-desc {{
    font-size: 13.5px !important;
    color: #DCE5F0 !important;
    -webkit-text-fill-color: #DCE5F0 !important;
    margin: 0 !important;
    max-width: 820px;
    line-height: 1.48 !important;
}}

.hero-card .verdict-chip {{
    background: {VERDICT_BG};
    border: 1px solid {VERDICT_BORDER};
    color: {VERDICT_TEXT} !important;
    -webkit-text-fill-color: {VERDICT_TEXT} !important;
    font-size: 12px;
    font-weight: 700;
    padding: 7px 14px;
    border-radius: 999px;
    white-space: nowrap;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.16);
}}

/* Spaced native buttons (nav bar + controls across Streamlit versions) */
.stButton > button,
.stDownloadButton > button,
button[data-testid="stBaseButton-secondary"],
button[data-testid="baseButton-secondary"] {{
    border-radius: 10px;
    border: 1px solid {BTN_BORDER};
    background-color: {BTN_BG};
    color: {BTN_TEXT};
    font-weight: 600;
    font-size: 13px;
    padding: 0.46rem 0.72rem;
    white-space: nowrap;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
    transition: all 0.15s ease;
}}

.stButton > button p,
.stDownloadButton > button p,
button[data-testid="stBaseButton-secondary"] p,
button[data-testid="baseButton-secondary"] p {{
    color: {BTN_TEXT} !important;
    -webkit-text-fill-color: {BTN_TEXT} !important;
}}

.stButton > button:hover,
.stDownloadButton > button:hover,
button[data-testid="stBaseButton-secondary"]:hover,
button[data-testid="baseButton-secondary"]:hover {{
    border-color: {BTN_HOVER_BORDER};
    color: {BTN_HOVER_TEXT};
    background-color: {BTN_HOVER_BG};
    transform: translateY(-1px);
}}

.stButton > button:hover p,
.stDownloadButton > button:hover p,
button[data-testid="stBaseButton-secondary"]:hover p,
button[data-testid="baseButton-secondary"]:hover p {{
    color: {BTN_HOVER_TEXT} !important;
    -webkit-text-fill-color: {BTN_HOVER_TEXT} !important;
}}

.stButton > button[kind="primary"],
.stDownloadButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"],
button[data-testid="baseButton-primary"] {{
    background-color: {BTN_PRI_BG} !important;
    border-color: {BTN_PRI_BORDER} !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(22, 38, 59, 0.24) !important;
}}

.stButton > button[kind="primary"] p,
.stDownloadButton > button[kind="primary"] p,
button[data-testid="stBaseButton-primary"] p,
button[data-testid="baseButton-primary"] p {{
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}

.stButton > button[kind="primary"]:hover,
.stDownloadButton > button[kind="primary"]:hover,
button[data-testid="stBaseButton-primary"]:hover,
button[data-testid="baseButton-primary"]:hover {{
    background-color: {BTN_PRI_HOVER} !important;
    border-color: #D97736 !important;
    color: #FFFFFF !important;
}}

.stButton > button[kind="primary"]:hover p,
.stDownloadButton > button[kind="primary"]:hover p,
button[data-testid="stBaseButton-primary"]:hover p,
button[data-testid="baseButton-primary"]:hover p {{
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}}

.nav-divider {{
    height: 1px;
    background: {BORDER};
    margin: 4px 0 14px 0;
}}

/* Container-aware KPI grids respond smoothly to sidebar resize */
.kpi-zone {{
    container-type: inline-size;
    width: 100%;
    margin: 2px 0 14px 0;
}}

.kpi-grid {{
    display: grid;
    gap: 12px;
    align-items: stretch;
    width: 100%;
}}

.kpi-grid-5 {{ grid-template-columns: repeat(5, minmax(0, 1fr)); }}
.kpi-grid-4 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
.kpi-grid-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
.note-grid {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; align-items: stretch; }}

.kpi-card {{
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: 100%;
    min-height: 102px;
    min-width: 0;
    padding: 14px 16px;
    border-radius: 13px;
    border: 1px solid {BORDER};
    background: {SURFACE};
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.045);
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}}

.kpi-card:hover {{
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.10);
}}

.kpi-label {{
    font-size: 10.5px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.045em;
    color: {MUTED};
    line-height: 1.25;
}}

.kpi-val {{
    font-family: 'IBM Plex Mono', monospace;
    font-size: clamp(1.04rem, 1.9cqi, 1.38rem);
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.025em;
    margin: 7px 0 5px 0;
    line-height: 1.15;
    white-space: nowrap;
}}

.kpi-note {{
    font-size: 11.5px;
    color: {BODY};
    line-height: 1.32;
    margin-top: auto;
}}

{kpi_css_rules}

@container (max-width: 960px) {{
    .kpi-grid-5 {{ grid-template-columns: repeat(6, minmax(0, 1fr)); }}
    .kpi-grid-5 > .kpi-card:nth-child(1),
    .kpi-grid-5 > .kpi-card:nth-child(2),
    .kpi-grid-5 > .kpi-card:nth-child(3) {{ grid-column: span 2; }}
    .kpi-grid-5 > .kpi-card:nth-child(4),
    .kpi-grid-5 > .kpi-card:nth-child(5) {{ grid-column: span 3; }}
    .kpi-val {{ font-size: 1.24rem; }}
}}

@container (max-width: 820px) {{
    .kpi-grid-4 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}

@container (max-width: 680px) {{
    .note-grid {{ grid-template-columns: 1fr; }}
    .kpi-grid-3 {{ grid-template-columns: 1fr; }}
}}

@container (max-width: 560px) {{
    .kpi-grid-5,
    .kpi-grid-4 {{ grid-template-columns: 1fr; }}
    .kpi-grid-5 > .kpi-card {{ grid-column: span 1 !important; }}
}}

.summary-bar {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-left: 4px solid {COPPER};
    border-radius: 11px;
    padding: 12px 16px;
    margin: 2px 0 14px 0;
    font-size: 13px;
    color: {BODY};
    line-height: 1.5;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}}

.summary-bar strong {{ color: {INK}; }}

.note-card {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-left: 3.5px solid {STONE};
    border-radius: 11px;
    padding: 13px 15px;
    height: 100%;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.035);
}}

.note-card.nc-copper {{ border-left-color: {COPPER}; }}
.note-card.nc-burgundy {{ border-left-color: {BURGUNDY}; }}
.note-card.nc-navy {{ border-left-color: {NAVY}; }}

.note-title {{
    font-size: 12.5px;
    font-weight: 700;
    color: {INK};
    margin-bottom: 4px;
}}

.note-body {{
    font-size: 12.5px;
    color: {BODY};
    line-height: 1.46;
    margin: 0;
}}

.chart-head {{
    font-size: 14px;
    font-weight: 700;
    color: {INK};
    margin: 0 0 2px 0;
    line-height: 1.3;
}}

.chart-sub {{
    font-size: 12px;
    color: {MUTED};
    margin: 0 0 8px 0;
    line-height: 1.38;
}}

.caveat-box {{
    background: {CAVEAT_BG};
    border: 1px solid {CAVEAT_BORDER};
    border-left: 4px solid {COPPER};
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 12.5px;
    color: {CAVEAT_TEXT};
    line-height: 1.5;
    margin-top: 8px;
}}

.caveat-box b {{ color: {CAVEAT_BOLD}; }}

.memo-sheet {{
    background: {SURFACE};
    border: 1px solid {BORDER_STRONG};
    border-radius: 14px;
    padding: 26px 30px;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.055);
    color: {BODY};
    font-size: 13.5px;
    line-height: 1.62;
}}

.memo-top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 12px;
    border-bottom: 1px solid {BORDER};
    padding-bottom: 14px;
    margin-bottom: 16px;
}}

.memo-sheet h2,
div[data-testid="stMarkdownContainer"] .memo-sheet h2 {{
    margin: 2px 0 0 0 !important;
    font-size: 20px !important;
    color: {INK} !important;
    letter-spacing: -0.02em;
}}

.memo-sheet p,
div[data-testid="stMarkdownContainer"] .memo-sheet p {{
    margin: 0 0 10px 0 !important;
    color: {BODY} !important;
}}

.memo-sheet b {{ color: {INK}; }}

.eyebrow {{
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    text-transform: uppercase;
    color: {COPPER};
    margin-bottom: 2px;
}}

section[data-testid="stSidebar"] .sb-box,
.sb-box {{
    background: {SURFACE_ALT};
    border: 1px solid {BORDER};
    border-radius: 11px;
    padding: 11px 13px;
    font-size: 12px;
    color: {BODY} !important;
    line-height: 1.62;
    margin-top: 8px;
}}

section[data-testid="stSidebar"] .sb-box b,
.sb-box b {{ color: {INK} !important; }}

section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] .sb-box a,
.sb-box a {{
    color: {LINK_COLOR} !important;
    -webkit-text-fill-color: {LINK_COLOR} !important;
    text-decoration: none;
    font-weight: 700;
}}

section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] .sb-box a:hover,
.sb-box a:hover {{
    color: {COPPER} !important;
    -webkit-text-fill-color: {COPPER} !important;
    text-decoration: underline;
}}

.guide-list {{
    font-size: 11.8px;
    color: {BODY};
    line-height: 1.5;
}}

section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] .guide-list p,
.guide-list p {{
    margin: 0 0 6px 0;
    color: {BODY} !important;
}}

section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] .guide-list b,
.guide-list b {{ color: {INK} !important; }}

.guide-list code {{
    background: {CODE_BG} !important;
    color: {CODE_TEXT} !important;
    padding: 1px 4px;
    border-radius: 4px;
    font-size: 10.8px;
}}

.app-footer {{
    margin-top: 26px;
    padding: 16px 20px;
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 10px;
    font-size: 12px;
    color: {MUTED};
}}

.app-footer strong {{ color: {INK}; }}

.app-footer a {{
    color: {LINK_COLOR} !important;
    text-decoration: none;
    font-weight: 600;
}}

.app-footer a:hover {{
    color: {COPPER} !important;
    text-decoration: underline;
}}

.corner-watermark {{
    position: fixed;
    right: 170px;
    bottom: 8px;
    z-index: 9998;
    background: {WM_BG};
    border: 1px solid {WM_BORDER};
    color: {WM_TEXT};
    padding: 2.5px 11px;
    border-radius: 999px;
    font-size: 10px;
    font-family: 'IBM Plex Mono', monospace;
    backdrop-filter: blur(6px);
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.14);
    white-space: nowrap;
}}

.corner-watermark a {{
    color: {WM_LINK} !important;
    text-decoration: none;
    font-weight: 600;
}}

.corner-watermark a:hover {{
    text-decoration: underline;
}}

{unified_widget_css}

@media (max-width: 900px) {{
    .corner-watermark {{ display: none; }}
}}

@media print {{
    .stApp {{ background: #FFFFFF; }}
    .corner-watermark {{ display: none; }}
}}
</style>
""",
    unsafe_allow_html=True,
)


def chart_header(title: str, subtitle: str = ""):
    sub = f'<div class="chart-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(f'<div class="chart-head">{title}</div>{sub}', unsafe_allow_html=True)


def style_fig(fig, height=330, show_legend=True, left=52, right=18, top=None, bottom=46):
    if top is None:
        top = 42 if show_legend else 14
    fig.update_layout(
        title=None,
        height=height,
        showlegend=show_legend,
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(color=BODY, family="Plus Jakarta Sans, sans-serif", size=11.5),
        margin=dict(l=left, r=right, t=top, b=bottom),
        xaxis=dict(
            gridcolor=CHART_GRID,
            zerolinecolor=CHART_ZERO,
            tickfont=dict(color=MUTED),
            title_font=dict(color=BODY, size=11.5),
        ),
        yaxis=dict(
            gridcolor=CHART_GRID,
            zerolinecolor=CHART_ZERO,
            tickfont=dict(color=MUTED),
            title_font=dict(color=BODY, size=11.5),
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            x=0.0,
            title_text="",
            font=dict(size=11.5, color=BODY),
        ),
        hoverlabel=dict(
            bgcolor=HOVER_BG,
            bordercolor=HOVER_BORDER,
            font_color=INK,
            font_size=12,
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


@st.cache_data
def load_data():
    clean_dir = Path("cleaned")
    orders_pq = clean_dir / "orders_delivered.parquet"
    orders_df = (
        pd.read_parquet(orders_pq)
        if orders_pq.exists()
        else pd.read_csv(clean_dir / "orders_delivered.csv")
    )
    for col in ["is_night", "since_launch", "is_on_time", "is_refunded"]:
        orders_df[col] = orders_df[col].astype(bool)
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

sql_blocks = {}
for chunk in sql_text.split("-- Q"):
    c = chunk.strip()
    if not c or not re.match(r"^\d{2}_", c):
        continue
    header, *body = c.splitlines()
    sql_blocks["Q" + header.strip()] = "\n".join(body).strip()

# Full-population metrics computed directly from cleaned tables
all_cities = sorted(orders["city"].unique().tolist())
post_all = orders[orders["since_launch"]]
post_night_all = post_all[post_all["is_night"]]
post_day_all = post_all[~post_all["is_night"]]
ctrl_night_all = post_night_all[post_night_all["experiment_group"] == "control"]
treat_night_all = post_night_all[post_night_all["experiment_group"] == "free_delivery"]

total_store_cost_all = float(store_nights["night_store_cost"].sum())
total_night_cm_all = float(post_night_all["cm_before_store"].sum()) - total_store_cost_all
night_cm_per_ord_all = total_night_cm_all / len(post_night_all)
day_cm_per_ord_all = float(post_day_all["cm_before_store"].mean())

night_share_all = 100.0 * len(post_night_all) / len(post_all)
night_aov_all = float(post_night_all["gmv"].mean())
day_aov_all = float(post_day_all["gmv"].mean())
night_ontime_all = 100.0 * float(post_night_all["is_on_time"].mean())
day_ontime_all = 100.0 * float(post_day_all["is_on_time"].mean())
night_del_avg = float(post_night_all["delivered_minutes"].mean())
day_del_avg = float(post_day_all["delivered_minutes"].mean())
night_ref_gmv_pct = 100.0 * float(post_night_all["refund_gmv"].sum()) / float(post_night_all["gmv"].sum())
day_ref_gmv_pct = 100.0 * float(post_day_all["refund_gmv"].sum()) / float(post_day_all["gmv"].sum())
night_ref_ord_pct = 100.0 * float(post_night_all["is_refunded"].mean())
day_ref_ord_pct = 100.0 * float(post_day_all["is_refunded"].mean())

breakeven_blended = 2300.0 / float(post_night_all["cm_before_store"].mean())
breakeven_ctrl = 2300.0 / float(ctrl_night_all["cm_before_store"].mean())
breakeven_treat = 2300.0 / float(treat_night_all["cm_before_store"].mean())
waived_fee_all = len(treat_night_all) * 25.0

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
    c_sc = float(store_nights[store_nights["city"] == city]["night_store_cost"].sum())
    c_actual_cm = float(c_night["cm_before_store"].sum()) - c_sc
    c_net_gmv = float((c_post["gmv"] - c_post["refund_gmv"]).sum())
    c_u = users[users["city"] == city]
    c_ctrl_rate = float(c_u[c_u["experiment_group"] == "control"]["night_orders"].mean())
    c_ctrl_cm_ord = float(ctrl_night_all[ctrl_night_all["city"] == city]["cm_before_store"].mean())
    c_est_25 = (len(c_u) * c_ctrl_rate * c_ctrl_cm_ord) - c_sc
    c_ord_per_sn = float(store_perf[store_perf["city"] == city]["orders_per_night"].mean())
    city_summary_rows.append({
        "City": city,
        "Net GMV": c_net_gmv,
        "Night Orders": len(c_night),
        "Ord/Store-Night": round(c_ord_per_sn, 1),
        "Actual CM/Ord": c_actual_cm / len(c_night),
        "Actual 8-Wk CM": c_actual_cm,
        "Est. CM @ ₹25*": c_est_25,
    })

city_summary_df = pd.DataFrame(city_summary_rows)
worst_city_row = city_summary_df.sort_values("Actual CM/Ord").iloc[0]
hyd_gur_loss = float(city_summary_df[city_summary_df["City"].isin(["Hyderabad", "Gurugram"])]["Actual 8-Wk CM"].sum())
hyd_gur_share = 100.0 * hyd_gur_loss / total_night_cm_all if total_night_cm_all < 0 else 0.0
blr_est_profit_ctrl = float(city_summary_df.loc[city_summary_df["City"] == "Bengaluru", "Est. CM @ ₹25*"].iloc[0])

# Sidebar filters + full 30s guide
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
• UTC→IST timestamps: {audit['utc_raw_rows']:,} rows<br>
• City spellings (13→4): {audit['city_standardized_rows']:,} rows<br>
• Normalized dups: {audit['normalized_dups_removed']:,} (vs {audit['naive_exact_dups']:,} naive)<br>
• Refund IDs (<code>-R</code> strip): 10,005 (0 orphans)<br>
• QA test rows removed: {audit['test_rows_removed']:,}</p>
<p><b>CM Formula:</b><br>
<code>0.22 × (GMV − Disc) + Fee − Rider − ₹7 Pkg − Store Cost</code><br>
Riders: ₹58 night (00–04h), ₹42 reset/late, ₹34 day. Store cost: ₹2,300/store-night ({audit['total_store_nights']} store-nights).</p>
<p><b>Key Verdict:</b> <b>Selective Restructure.</b> Night P&amp;L is {fmt_inr_short(total_night_cm_all)} ({fmt_inr_signed(night_cm_per_ord_all)}/ord); Hyd + Gur drive {hyd_gur_share:.1f}% of loss. End ₹0 fee ({fmt_inr_short(waived_fee_all)} waived).</p>
<p><b>6 Sections:</b><br>
1. <b>Overview</b> — KPIs, waterfall, city P&amp;L, heatmap<br>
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
    f'<hr style="border:none;border-top:1px solid {BORDER};margin:8px 0;">'
    f"<b>Aditya Kumar</b> · B.Tech CSIT (2026)<br>"
    f'<a href="mailto:adityak12322@gmail.com">adityak12322@gmail.com</a><br>'
    f'<a href="https://www.linkedin.com/in/aditya-kumar-a027b9256" target="_blank">LinkedIn</a> · '
    f'<a href="https://github.com/adityak12322/zippto-night-owl" target="_blank">GitHub</a>'
    f"</div>",
    unsafe_allow_html=True,
)

# Top-right corner theme switcher button
top_l, top_r = st.columns([5.8, 1.35])
with top_l:
    st.markdown('<div class="topbar-meta">Zippto Night Owl · Round 2 Analytics · 24 Dec 2026</div>', unsafe_allow_html=True)
with top_r:
    st.button(
        "☀ Light theme" if is_dark else "☾ Dark theme",
        key="theme_toggle_btn",
        use_container_width=True,
        on_click=toggle_theme,
    )

# Executive Hero Banner
st.markdown(
    f"""
<div class="hero-card">
<div class="hero-pills">
<span class="pill-live"><span class="live-dot"></span>Analysis Complete</span>
<span class="pill-meta">India AI Open · Round 2 · Build</span>
<span class="pill-scope">{audit['delivered_clean_rows']:,} Clean Orders · 42,000 User A/B Test</span>
<a class="pill-author" href="https://www.linkedin.com/in/aditya-kumar-a027b9256" target="_blank">Built by Aditya Kumar · LinkedIn ↗</a>
</div>
<div class="hero-main">
<div>
<h1 class="hero-title">Zippto Night Owl — Midnight Delivery Audit</h1>
<p class="hero-desc">Are 00:00–04:00 IST grocery deliveries burning cash or building habit? Data quality audit, city unit economics, causal A/B test, turnaround simulator, and CFO recommendation across Bengaluru, Mumbai, Gurugram, and Hyderabad.</p>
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
    if len(f_df) == 0:
        st.info("No orders match the current filters (Weeks 1–8 have no night orders).")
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

        render_kpi_grid(
            [
                ("Delivered Orders", f"{total_ord:,}", f"Night: {night_ord:,} ({night_share:.2f}%)", "t-navy"),
                ("Net GMV", fmt_inr_short(net_gmv), f"AOV ₹{aov:,.0f} · Gross {fmt_inr_short(gross_gmv)}", "t-copper"),
                ("On-Time Rate", f"{on_time_pct:.2f}%", f"Avg {avg_del:.1f}m vs {avg_prom:.1f}m SLA", "t-cobalt"),
                (
                    "CM / Order (incl. store)" if include_store_cost else "CM / Order (pre-store)",
                    fmt_inr_signed(cm_per_ord),
                    f"Total P&L: {fmt_inr_short(cm_after)}",
                    "t-emerald" if cm_per_ord >= 0 else "t-burgundy",
                ),
                ("Refund Rate (GMV)", f"{ref_rate:.2f}%", f"{fmt_inr_short(ref_amt)} refunded", "t-burgundy"),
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
                wf_df = orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(sel_cities)]
                if exp_choice != "All":
                    wf_df = wf_df[wf_df["experiment_group"] == exp_choice]
                n_w = len(wf_df)
                if n_w == 0:
                    st.info("No night orders in this selection.")
                else:
                    gm_full = 0.22 * float(wf_df["gmv"].mean())
                    disc_drag = -0.22 * float(wf_df["discount"].mean())
                    fee_rev = float(wf_df["delivery_fee"].mean())
                    rider_c = -float(wf_df["rider_cost"].mean())
                    pkg_c = -float(wf_df["packaging_cost"].mean())
                    sc_ord = -(float(sn_filtered["night_store_cost"].sum()) / n_w) if exp_choice == "All" else 0.0
                    final_val = gm_full + disc_drag + fee_rev + rider_c + pkg_c + sc_ord

                    wf_title = (
                        "Night Order Margin Waterfall (Since Launch)"
                        if exp_choice == "All"
                        else f"Night Order Margin Waterfall — {exp_choice} (Pre-Store)"
                    )
                    wf_sub = (
                        "Per-order bridge from 22% gross margin to contribution margin (₹)."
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
                            x=[
                                "Gross<br>Margin",
                                "Discount<br>Drag",
                                "Delivery<br>Fee",
                                "Rider<br>Cost",
                                "Pack-<br>aging",
                                "Store<br>Cost" if exp_choice == "All" else "Store<br>(excl.)",
                                "CM /<br>Order",
                            ],
                            y=[gm_full, disc_drag, fee_rev, rider_c, pkg_c, sc_ord, final_val],
                            text=[f"₹{v:+.1f}" for v in [gm_full, disc_drag, fee_rev, rider_c, pkg_c, sc_ord, final_val]],
                            textposition="outside",
                            textfont=dict(size=10.5, color=INK),
                            increasing=dict(marker=dict(color=EMERALD)),
                            decreasing=dict(marker=dict(color=BURGUNDY)),
                            totals=dict(marker=dict(color=WF_TOTAL_POS if final_val >= 0 else WF_TOTAL_NEG)),
                            connector=dict(line=dict(color=MUTED, width=1.1)),
                        )
                    )
                    fig_wf.update_yaxes(title_text="₹ per Night Order", range=[y_lo, y_hi])
                    st.plotly_chart(style_fig(fig_wf, height=348, show_legend=False, left=54, right=14, top=14, bottom=58), use_container_width=True)

        with r1b:
            with st.container(border=True):
                c_night = (
                    orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(sel_cities)]
                    .groupby("city", as_index=False)
                    .agg(night_orders=("order_id", "count"), cm_bef=("cm_before_store", "sum"))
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
                    c_night = c_night.sort_values("cm_per_order")
                    bar_cols = [BURGUNDY if v < -20 else (COPPER if v < 0 else EMERALD) for v in c_night["cm_per_order"]]

                    chart_header("Night Contribution Margin by City", "Per-order P&L after ₹2,300/store-night fixed cost.")
                    fig_city = go.Figure(
                        go.Bar(
                            x=c_night["cm_per_order"],
                            y=c_night["city"],
                            orientation="h",
                            marker=dict(color=bar_cols),
                            text=[f"{fmt_inr_signed(v)} ({fmt_inr_short(t)})" for v, t in zip(c_night["cm_per_order"], c_night["tot_cm"])],
                            textposition="outside",
                            textfont=dict(size=10.5, color=BODY),
                            cliponaxis=False,
                        )
                    )
                    fig_city.add_vline(x=0, line_color=MUTED, line_dash="dash", line_width=1.2)
                    x_min = min(-92.0, float(c_night["cm_per_order"].min()) * 1.72)
                    x_max = max(20.0, float(c_night["cm_per_order"].max()) * 1.45 + 14)
                    fig_city.update_xaxes(title_text="CM per Night Order (₹)", range=[x_min, x_max])
                    st.plotly_chart(style_fig(fig_city, height=348, show_legend=False, left=86, right=18, top=14, bottom=58), use_container_width=True)

        r2a, r2b = st.columns([1.08, 1])
        with r2a:
            with st.container(border=True):
                hr_src = orders[orders["since_launch"] & orders["city"].isin(sel_cities)]
                hr_df = hr_src.groupby("hour_ist", as_index=False).agg(orders=("order_id", "count"))
                full_h = pd.DataFrame({"hour_ist": range(24)}).merge(hr_df, on="hour_ist", how="left")
                full_h["orders"] = full_h["orders"].fillna(0)
                full_h["rider_cost"] = full_h["hour_ist"].map(RIDER_SCHEDULE)

                chart_header("24-Hour Demand vs Rider Cost (IST)", "Night riders cost ₹58 vs ₹34 daytime; 04:00–06:00 has 0 orders.")
                fig_hr = go.Figure()
                fig_hr.add_vrect(x0=-0.5, x1=3.5, fillcolor=HR_BAND_COLOR, line_width=0)
                fig_hr.add_trace(go.Bar(x=full_h["hour_ist"], y=full_h["orders"], name="Orders", marker_color=HR_BAR_COLOR, yaxis="y"))
                fig_hr.add_trace(go.Scatter(x=full_h["hour_ist"], y=full_h["rider_cost"], name="Rider cost (₹)", mode="lines+markers", line=dict(color=COPPER, width=2.4), marker=dict(size=5.5), yaxis="y2"))
                fig_hr.update_layout(
                    xaxis=dict(title="Hour (IST)", dtick=2, range=[-0.7, 23.7]),
                    yaxis=dict(title="Orders"),
                    yaxis2=dict(
                        title="Rider ₹/ord",
                        overlaying="y",
                        side="right",
                        showgrid=False,
                        range=[20, 68],
                        tickfont=dict(color=MUTED),
                        title_font=dict(color=BODY, size=11.5),
                    ),
                )
                st.plotly_chart(style_fig(fig_hr, height=318, show_legend=True, left=52, right=52, top=42, bottom=44), use_container_width=True)

        with r2b:
            with st.container(border=True):
                hm_src = hr_src.groupby(["city", "hour_ist"], as_index=False).agg(orders=("order_id", "count"))
                hm_piv = hm_src.pivot(index="city", columns="hour_ist", values="orders").reindex(columns=range(24), fill_value=0).fillna(0)
                chart_header("Orders Heatmap — City × Hour (IST)", "Dotted line marks the 04:00 IST night cutoff.")
                fig_hm = go.Figure(
                    go.Heatmap(
                        z=hm_piv.to_numpy(),
                        x=[f"{h:02d}" for h in range(24)],
                        y=hm_piv.index.tolist(),
                        colorscale=HEAT_SCALE,
                        hovertemplate="City: %{y}<br>Hour: %{x}:00 IST<br>Orders: %{z:,}<extra></extra>",
                        colorbar=dict(tickfont=dict(color=MUTED), thickness=12),
                    )
                )
                fig_hm.add_vline(x=3.5, line_color=INK, line_dash="dot", line_width=1.4)
                fig_hm.update_xaxes(title_text="Hour (IST)", dtick=2)
                st.plotly_chart(style_fig(fig_hm, height=318, show_legend=False, left=86, right=16, top=14, bottom=44), use_container_width=True)

        render_notes([
            ("1. The SLA Illusion", f"Night on-time ({night_ontime_all:.2f}%) beats day ({day_ontime_all:.2f}%) only because night promises 15 min vs 10 min day. Night deliveries average {night_del_avg:.2f}m vs {day_del_avg:.2f}m ({night_del_avg - day_del_avg:.2f}m slower).", "nc-copper"),
            ("2. Subsidy Fails Unit Math", f"Waiving ₹25 cost {fmt_inr_short(waived_fee_all)} for ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f}/order vs ₹{float(treat_night_all['cm_before_store'].mean()):.2f} pre-store margin).", "nc-burgundy"),
            ("3. Density Drives P&L", "Pre-store margin is similar across cities (~₹48–50). Hyd & Gur bleed because ₹2,300/night spreads over ~23 orders vs ~45 in Bengaluru.", "nc-navy"),
        ])

        with st.container(border=True):
            wk_c = orders[orders["city"].isin(sel_cities)].groupby(["week_num", "is_night"], as_index=False).agg(orders=("order_id", "count"))
            wk_night_only = wk_c[wk_c["is_night"]].sort_values("week_num")
            wk_sub = "Week 1 starts 3 Aug 2026; night delivery launched Week 9 (28 Sep 2026)."
            if len(wk_night_only) >= 2:
                wf, wl = wk_night_only.iloc[0], wk_night_only.iloc[-1]
                wk_sub = f"Selected cities night orders: {int(wf['orders']):,} (Wk {int(wf['week_num'])}) → {int(wl['orders']):,} (Wk {int(wl['week_num'])})."
            chart_header("16-Week Order Volume (Day vs Night)", wk_sub)
            wk_c["Segment"] = wk_c["is_night"].map({True: "Night (00–04 IST)", False: "Day (04–24 IST)"})
            fig_wk = px.area(
                wk_c,
                x="week_num",
                y="orders",
                color="Segment",
                color_discrete_map={"Night (00–04 IST)": COPPER, "Day (04–24 IST)": NAVY_SOFT},
            )
            fig_wk.add_vline(
                x=8.5,
                line_dash="dash",
                line_color=MUTED,
                annotation_text="Launch (Wk 9)",
                annotation_position="top left",
                annotation_font=dict(color=BODY, size=11),
            )
            fig_wk.update_xaxes(title_text="Week Number", dtick=1)
            fig_wk.update_yaxes(title_text="Delivered Orders")
            st.plotly_chart(style_fig(fig_wk, height=295, show_legend=True, left=54, right=16, top=42, bottom=42), use_container_width=True)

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
        avg_gmv = float(cb["gmv"].mean())
        avg_disc = float(cb["discount"].mean()) * (1.0 - sim_promo_cut / 100.0)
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
            ("Actual Night P&L", fmt_inr_short(actual_cm_inr), "8 wks · 16 stores · 50% ₹0 fee", "t-burgundy"),
            ("Simulated P&L", fmt_inr_short(sim_tot_cm_inr), f"{sim_tot_ord:,} est. orders", "t-emerald" if sim_tot_cm_inr >= 0 else "t-copper"),
            ("Estimated Swing", fmt_inr_short(sim_tot_cm_inr - actual_cm_inr), "vs actual baseline", "t-navy"),
            ("Simulated CM / Ord", fmt_inr_signed(sim_cm_per_ord), "Break-even target ≥ ₹0.00", "t-cobalt"),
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
                    delta={"reference": actual_cm_inr / 1e5, "suffix": " L", "font": {"color": BODY, "size": 14}},
                    number={"prefix": "₹", "suffix": " L", "font": {"color": INK, "size": 24}},
                    gauge={
                        "axis": {"range": [-10, 12], "tickcolor": MUTED},
                        "bar": {"color": EMERALD if sim_tot_cm_inr >= 0 else BURGUNDY},
                        "bgcolor": GAUGE_BG,
                        "steps": [
                            {"range": [-10, 0], "color": GAUGE_LOSS_STEP},
                            {"range": [0, 12], "color": GAUGE_GAIN_STEP},
                        ],
                        "threshold": {"line": {"color": INK, "width": 2.5}, "value": 0},
                    },
                )
            )
            st.plotly_chart(style_fig(fig_g, height=228, show_legend=False, left=18, right=18, top=14, bottom=10), use_container_width=True)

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
                                color=CITY_COLORS.get(c_name, NAVY),
                                opacity=0.92,
                                line=dict(color=INK if is_dark else "#FFFFFF", width=0.8),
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
                            textfont=dict(size=10, color=EMERALD),
                            name=f"{c_name} (Profitable)",
                            customdata=np.stack([sub_win["store_id"], sub_win["night_orders"], sub_win["total_night_cm"]], axis=-1),
                            marker=dict(size=10, symbol="diamond", color=EMERALD, line=dict(color=INK, width=1)),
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
                        colorscale=[[0, EMERALD], [1, EMERALD]],
                        opacity=0.16,
                        showscale=False,
                        name="Break-even (₹0)",
                        hoverinfo="skip",
                    )
                )
            fig3d.update_layout(
                height=462,
                paper_bgcolor=SURFACE,
                margin=dict(l=0, r=0, t=8, b=0),
                scene=dict(
                    xaxis=dict(title="Orders / night", backgroundcolor=SCENE_BG, gridcolor=SCENE_GRID, tickfont=dict(color=MUTED), titlefont=dict(color=BODY)),
                    yaxis=dict(title="Avg GMV (₹)", backgroundcolor=SCENE_BG, gridcolor=SCENE_GRID, tickfont=dict(color=MUTED), titlefont=dict(color=BODY)),
                    zaxis=dict(title="CM / ord (₹)", backgroundcolor=SCENE_BG, gridcolor=SCENE_GRID, tickfont=dict(color=MUTED), titlefont=dict(color=BODY)),
                    camera=dict(eye=dict(x=1.55, y=-1.55, z=0.82)),
                ),
                legend=dict(orientation="h", yanchor="bottom", y=0.98, x=0.0, font=dict(color=BODY, size=11), bgcolor=LEGEND_SCENE_BG),
            )
            st.plotly_chart(fig3d, use_container_width=True)

    with g3b:
        with st.container(border=True):
            hb = orders[orders["since_launch"] & orders["city"].isin(sel_cities)].groupby("hour_band", as_index=False).agg(avg_rider=("rider_cost", "mean"), cm_bef=("cm_before_store", "mean"))
            chart_header("Margin vs Rider Cost by Hour Band", "Pre-store contribution margin (Wk 9–16).")
            fig_hb = go.Figure()
            fig_hb.add_trace(go.Bar(name="Pre-store CM", x=hb["hour_band"], y=hb["cm_bef"], marker_color=NAVY, text=[f"₹{v:.1f}" for v in hb["cm_bef"]], textposition="outside", textfont=dict(color=BODY)))
            fig_hb.add_trace(go.Bar(name="Rider cost", x=hb["hour_band"], y=hb["avg_rider"], marker_color=COPPER, text=[f"₹{v:.0f}" for v in hb["avg_rider"]], textposition="outside", textfont=dict(color=BODY)))
            y_cap = max(float(hb["cm_bef"].max()), float(hb["avg_rider"].max())) * 1.32 if len(hb) > 0 else 120
            fig_hb.update_layout(barmode="group", yaxis=dict(range=[0, y_cap], title="₹ / order"))
            st.plotly_chart(style_fig(fig_hb, height=206, show_legend=True, left=46, right=12, top=38, bottom=32), use_container_width=True)

        with st.container(border=True):
            pr = orders[orders["since_launch"] & orders["is_night"] & orders["city"].isin(sel_cities)].groupby("promo_code_clean", as_index=False).agg(orders=("order_id", "count"), cm_bef=("cm_before_store", "mean")).sort_values("cm_bef")
            drag_val = 0.0
            if {"NONE", "NIGHT15"}.issubset(set(pr["promo_code_clean"])):
                drag_val = float(pr.loc[pr["promo_code_clean"] == "NONE", "cm_bef"].iloc[0]) - float(pr.loc[pr["promo_code_clean"] == "NIGHT15", "cm_bef"].iloc[0])
            chart_header(f"NIGHT15 Drag: -₹{drag_val:.2f}/ord", "Average pre-store CM on night orders.")
            fig_pr = go.Figure(
                go.Bar(
                    x=pr["promo_code_clean"],
                    y=pr["cm_bef"],
                    marker_color=[COPPER if x == "NIGHT15" else EMERALD for x in pr["promo_code_clean"]],
                    text=[f"₹{v:.2f} ({o:,})" for v, o in zip(pr["cm_bef"], pr["orders"])],
                    textposition="inside",
                    textfont=dict(size=11, color="#FFFFFF"),
                )
            )
            y_pr = float(pr["cm_bef"].max()) * 1.25 if len(pr) > 0 else 80
            fig_pr.update_yaxes(title_text="Pre-store CM (₹)", range=[0, y_pr])
            st.plotly_chart(style_fig(fig_pr, height=196, show_legend=False, left=46, right=12, top=12, bottom=30), use_container_width=True)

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
            ("Order Lift", f"+{overall_lift_pct:.2f}%", f"{treat_rate_all:.4f} vs {ctrl_rate_all:.4f} ord/user", "t-navy"),
            ("95% Bootstrap CI", "[10.22%, 19.80%]", f"Welch p = {overall_welch_p:.2e} · MW p = 0.016", "t-emerald"),
            ("Randomization Check", "SRM p = 0.339", "A/A pre-launch p = 0.826", "t-cobalt"),
            ("Pre-Store CM / User", "-₹12.48", "₹27.82 vs ₹40.30 (p = 5.5e-48)", "t-burgundy"),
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
                    error_x=dict(type="data", symmetric=True, array=f_df_ab["Err"], color=MUTED, thickness=2, width=6),
                    marker=dict(
                        size=11.5,
                        color=[COPPER if s.startswith("Overall") else (BURGUNDY if p > 0.05 else NAVY) for s, p in zip(f_df_ab["Segment"], f_df_ab["p_val"])],
                        line=dict(color=SURFACE, width=1.1),
                    ),
                    text=[f"+{l:.2f}% (p={p:.4f})" for l, p in zip(f_df_ab["Lift"], f_df_ab["p_val"])],
                    hovertemplate="<b>%{y}</b><br>%{text}<extra></extra>",
                )
            )
            fig_fp.add_vline(x=0, line_dash="dash", line_color=BURGUNDY, annotation_text="0%", annotation_position="top right", annotation_font=dict(color=BURGUNDY))
            fig_fp.update_xaxes(title_text="% lift in night orders / user (Wald 95% CI)", range=[-4, 38])
            st.plotly_chart(style_fig(fig_fp, height=325, show_legend=False, left=122, right=20, top=18, bottom=46), use_container_width=True)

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
                color_discrete_map={"Control (₹25)": CONTROL_BAR_COLOR, "Free delivery (₹0)": NAVY},
            )
            fig_dc.update_traces(textposition="outside", textfont=dict(size=10.5, color=BODY))
            fig_dc.update_xaxes(title_text="")
            fig_dc.update_yaxes(title_text="% of users", range=[0, 108])
            st.plotly_chart(style_fig(fig_dc, height=325, show_legend=True, left=50, right=16, top=42, bottom=46), use_container_width=True)

    wk_exp = orders[orders["since_launch"] & orders["is_night"]].groupby(["week_num", "experiment_group"], as_index=False).agg(orders=("order_id", "count"))
    piv_exp = wk_exp.pivot(index="week_num", columns="experiment_group", values="orders").reset_index()
    piv_exp["lift_pct"] = 100.0 * ((piv_exp["free_delivery"] / n_treat_users) / (piv_exp["control"] / n_ctrl_users) - 1.0)

    ew1, ew2 = st.columns([1.15, 1])
    with ew1:
        with st.container(border=True):
            chart_header("Weekly Night Orders by Arm", "Both arms eased slightly after the Week 9 launch spike.")
            fig_we = px.line(wk_exp, x="week_num", y="orders", color="experiment_group", markers=True, color_discrete_map={"free_delivery": NAVY, "control": COPPER})
            fig_we.update_xaxes(title_text="Week (Wk 9–16)", dtick=1)
            fig_we.update_yaxes(title_text="Night Orders")
            st.plotly_chart(style_fig(fig_we, height=285, show_legend=True, left=52, right=16, top=42, bottom=42), use_container_width=True)

    with ew2:
        with st.container(border=True):
            chart_header("Weekly % Lift (Orders per User)", "Treatment minus control, scaled per assigned user.")
            fig_lf = go.Figure(go.Bar(x=piv_exp["week_num"], y=piv_exp["lift_pct"], marker_color=COBALT, text=[f"+{v:.1f}%" for v in piv_exp["lift_pct"]], textposition="outside", textfont=dict(size=10, color=BODY)))
            fig_lf.update_xaxes(title_text="Week", dtick=1)
            fig_lf.update_yaxes(title_text="% lift", range=[0, float(piv_exp["lift_pct"].max()) * 1.28])
            st.plotly_chart(style_fig(fig_lf, height=285, show_legend=False, left=46, right=16, top=14, bottom=42), use_container_width=True)

    with st.expander("View City-Level Experiment Summary Table"):
        st.dataframe(pd.DataFrame(ab_table_rows), use_container_width=True, hide_index=True)

    st.markdown(
        f'<div class="caveat-box">'
        f"<b>Honest uncertainty &amp; validity checks:</b> "
        f"(1) <b>Novelty / short horizon:</b> An 8-week test can overstate steady-state habit. "
        f"(2) <b>Spillover (SUTVA):</b> Shared phones or addresses can cross control and treatment arms. "
        f"(3) <b>Subsidy ROI:</b> {fmt_inr_short(waived_fee_all)} waived bought ~{int(round(inc_orders_est)):,} extra orders "
        f"(~₹{subsidy_per_extra:,.0f}/order vs ₹{float(treat_night_all['cm_before_store'].mean()):.2f} pre-store CM). "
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
            ("UTC Shifted to IST", f"{audit['utc_raw_rows']:,}", f"{audit['utc_false_night_flips']:,} false · {audit['utc_missed_night_flips']:,} missed", "t-navy"),
            ("Duplicates Removed", f"{audit['normalized_dups_removed']:,}", f"vs {audit['naive_exact_dups']:,} naive exact", "t-burgundy"),
            ("City Variants Fixed", f"{audit['city_standardized_rows']:,}", "13 messy spellings → 4 cities", "t-copper"),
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
                    line=dict(color=SANKEY_LINE, width=0.8),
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
                    color=[NAVY, COBALT, BURGUNDY, NAVY_SOFT, COPPER, EMERALD, "#BE123C", STONE],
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
                        "rgba(46,91,148,0.28)",
                        "rgba(163,38,62,0.36)",
                        "rgba(91,142,201,0.24)" if is_dark else "rgba(22,38,59,0.18)",
                        "rgba(194,94,40,0.36)",
                        "rgba(27,107,74,0.30)",
                        "rgba(190,18,60,0.32)",
                        "rgba(124,135,148,0.34)",
                    ],
                ),
                textfont=dict(color=INK, size=11.5, family="Plus Jakarta Sans, sans-serif"),
            )
        )
        st.plotly_chart(style_fig(fig_sk, height=325, show_legend=False, left=14, right=14, top=14, bottom=16), use_container_width=True)

    q02_ranked = city_summary_df.sort_values("Net GMV", ascending=False)
    q02_str = " · ".join([f"{CITY_SHORT.get(r['City'], r['City'][:3])} {fmt_inr_short(r['Net GMV'])}" for _, r in q02_ranked.iterrows()])
    q07_other = " · ".join([
        f"{CITY_SHORT.get(r['City'], r['City'][:3])} {fmt_inr_signed(r['Actual CM/Ord'])}"
        for _, r in city_summary_df.sort_values("Actual CM/Ord").iloc[1:].iterrows()
    ])

    with st.container(border=True):
        chart_header("Official 12 Business Questions — Live-Verified Answers (Q01–Q12)", "Computed dynamically from cleaned tables and cross-checked with DuckDB SQL.")
        answers_table = pd.DataFrame([
            ["Q01", "Delivered orders (all 16 wks)", f"{len(orders):,}", "Deduped, non-test, delivered only"],
            ["Q02", "Net GMV by city (Wk 9–16)", q02_str, "Gross minus linked -R refunds"],
            ["Q03", "Night share since launch", f"{night_share_all:.2f}% ({len(post_night_all):,} / {len(post_all):,})", "00:00–04:00 IST"],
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
            ["app.py", "Dark config.toml leaked white text into light sidebar; squished st.tabs & hero contrast bugs.", "Explicitly styled native widgets for both Light/Dark modes, built spaced button nav, locked hero contrast."],
        ], columns=["File", "AI Defect Encountered", "Fix Verified"])
        st.dataframe(ai_log_df, use_container_width=True, hide_index=True)
        st.caption("Transparency note: Forecast & Q&A uses deterministic keyword routing over verified metrics (no external LLM API), avoiding hallucinated numbers in a public app.")

    with st.expander("Inspect Exact DuckDB SQL Queries (Q01–Q12)"):
        q_pick = st.selectbox("Choose query", list(sql_blocks.keys()))
        st.code(sql_blocks[q_pick], language="sql")

    with st.expander("Preview Sample Rows (100 Rows — Raw vs Cleaned)"):
        view_mode = st.radio("Table", ["Cleaned orders_delivered", "Raw orders.csv (local only)"], horizontal=True)
        if view_mode == "Raw orders.csv (local only)":
            raw_sample = load_raw_sample()
            if raw_sample is not None:
                st.dataframe(raw_sample, use_container_width=True, hide_index=True)
            else:
                st.info("Raw data/orders.csv (~36 MB) is excluded from deployment via .gitignore to keep the repo lightweight.")
        else:
            cleaned_sample = orders.head(100)
            st.dataframe(cleaned_sample, use_container_width=True, hide_index=True)
            st.download_button(
                "Download 100-row sample (CSV)",
                data=cleaned_sample.to_csv(index=False).encode("utf-8"),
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
            fig_fc.add_trace(go.Scatter(x=x, y=y, mode="lines+markers", name="Actual", line=dict(color=NAVY, width=2.4)))
            fig_fc.add_trace(go.Scatter(x=np.concatenate([xf, xf[::-1]]), y=np.concatenate([yf + band, (yf - band)[::-1]]), fill="toself", fillcolor="rgba(224,132,70,0.18)" if is_dark else "rgba(194,94,40,0.14)", line=dict(color="rgba(0,0,0,0)"), name="95% band"))
            fig_fc.add_trace(go.Scatter(x=xf, y=yf, mode="lines+markers", name="Forecast", line=dict(color=COPPER, width=2.2, dash="dash")))
            fig_fc.update_xaxes(title_text="Week Number", dtick=1)
            fig_fc.update_yaxes(title_text="Night Orders / Week")
            st.plotly_chart(style_fig(fig_fc, height=305, show_legend=True, left=52, right=14, top=42, bottom=42), use_container_width=True)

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
                color_discrete_map={"Pre-launch": CONTROL_BAR_COLOR, "Since launch": COPPER},
            )
            fig_hl.update_traces(textposition="outside", textfont=dict(size=10.5, color=BODY))
            fig_hl.update_xaxes(title_text="")
            fig_hl.update_yaxes(range=[3.25, 3.55], title_text="Day Orders / User")
            st.plotly_chart(style_fig(fig_hl, height=305, show_legend=True, left=52, right=14, top=42, bottom=42), use_container_width=True)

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
                    return f"Free delivery lifted orders/user by +{overall_lift_pct:.2f}% (CI [10.22%, 19.80%], p = {overall_welch_p:.2e}), waiving {fmt_inr_short(waived_fee_all)} for ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f}/ord vs ₹{float(treat_night_all['cm_before_store'].mean()):.2f} pre-store CM)."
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
- **Subsidy fails ROI:** A/B lift was +{overall_lift_pct:.2f}% (95% CI [10.22%, 19.80%], p = {overall_welch_p:.2e}; SRM p = 0.339), yet {fmt_inr_short(waived_fee_all)} waived bought ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f} each vs ₹{float(treat_night_all['cm_before_store'].mean()):.2f} pre-store CM). Trial was flat (p = 0.384).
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
<div style="font-size:12px;color:{MUTED};text-align:right;line-height:1.55;">
<b>To:</b> CFO &amp; VP Growth<br>
<b>Date:</b> 24 Dec 2026<br>
<b>Verdict:</b> <span style="color:{EMERALD};font-weight:700;">Selective Restructure</span>
</div>
</div>
<p><b>Decision:</b> End the ₹25 free-delivery waiver immediately ({fmt_inr_short(waived_fee_all)} waived in 8 weeks). Keep <b>Bengaluru</b> at ₹25 (est. ~<b>{blr_txt}</b>), optimise <b>Mumbai</b>, and run a 2-week 4 → 2 hub pilot in <b>Hyderabad &amp; Gurugram</b> while reviewing <b>NIGHT15</b>.</p>
<p><b>1. Density drives {hyd_gur_share:.1f}% of losses.</b> Blended night CM is <b>{fmt_inr_signed(night_cm_per_ord_all)}/ord ({fmt_inr_short(total_night_cm_all)})</b>. Pre-store margin is comparable across cities (~₹48–50), but Hyderabad (-₹52.14) and Gurugram (-₹50.65) split ₹2,300/store-night across ~23 orders vs ~45 in Bengaluru.</p>
<p><b>2. Free delivery is negative-ROI.</b> Clean A/B test (SRM p = 0.339, A/A p = 0.826) delivered <b>+{overall_lift_pct:.2f}% lift</b> (CI [10.22%, 19.80%]), yet waived <b>{fmt_inr_short(waived_fee_all)}</b> for ~{int(round(inc_orders_est)):,} extra orders (~₹{subsidy_per_extra:,.0f} each vs ₹{float(treat_night_all['cm_before_store'].mean()):.2f} pre-store CM). New trial stayed flat (p = 0.384).</p>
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

# Footer + subtle corner watermark with LinkedIn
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
<div class="corner-watermark">
Aditya Kumar · <a href="https://www.linkedin.com/in/aditya-kumar-a027b9256" target="_blank">linkedin.com/in/aditya-kumar-a027b9256</a>
</div>
""",
    unsafe_allow_html=True,
)