# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

**India AI Open · Round 2 · Data Analyst (Gen AI) Build**  
**Author:** Aditya Kumar (B.Tech CSIT, 2026 Batch) · [adityak12322@gmail.com](mailto:adityak12322@gmail.com)

> **Live Dashboard:** https://zippto-night-owl-aditya.streamlit.app/  
> **Full Report & CFO Memo (PDF):** https://drive.google.com/file/d/1p9NfxPL0TmO3FI6QThAnliNTZgBYyQGF/view?usp=sharing

---

## 1. The Story (Explained Simply)

Imagine a 10-minute grocery app called **Zippto** (like Blinkit or Zepto).

On **28 September 2026** (Week 9), Zippto started delivering groceries late at night — between **12:00 AM and 4:00 AM IST** — in 4 Indian cities: **Bengaluru, Mumbai, Gurugram, and Hyderabad**.

To test whether free delivery grows night orders, Zippto split all **42,000 customers** into two random groups:
- **Free Delivery group (`21,098` users):** ₹0 night delivery fee
- **Control group (`20,902` users):** Standard ₹25 night delivery fee

Inside Zippto, two teams disagree:
- **CFO (Finance team):** "Night deliveries are burning cash!"
- **Growth team:** "Night deliveries build a loyal habit!"

**My job:** Clean a messy dataset of **340,249 raw order rows**, answer **12 official business questions** with SQL (**DuckDB**), verify the A/B experiment properly, build an interactive **6-tab dashboard**, and give the CFO a clear, evidence-backed decision.

---

## 2. The Short Answer (Final Verdict)

**Do not shut down night delivery globally — and do not keep free delivery either.**

Over 8 post-launch weeks (56 nights), night orders lost **₹6.32 lakh** (**-₹21.52 per order**). That sounds bad at first, until you separate subsidies and store density from actual demand:

1. **Free delivery cost far more than it earned.** Zippto waived **₹3.94 lakh** (`₹3,93,850`) in delivery fees to gain roughly **2,038 extra orders**. That is about **₹193 spent per extra order**, while each free-delivery order earns only **₹37.26** before paying the night store cost.
2. **Two low-volume cities drive 83.8% of the loss.** Pre-store margin is almost identical in every city (`~₹48–₹50/order`). **Hyderabad (-₹52.14/order)** and **Gurugram (-₹50.65/order)** bleed heavily simply because the fixed **₹2,300/store-night** cost spreads over only **~23 orders** instead of **~45** in Bengaluru.
3. **One store is already profitable.** **`SBEN01`** in Bengaluru earned **+₹0.25/order** even while half its users paid ₹0 delivery fee. At standard ₹25 pricing (assuming control demand rate holds), Bengaluru flips to roughly **+₹75.4k** net profit over 8 weeks.

**Recommended Action Plan:**
- End the **₹25 free-delivery waiver** immediately across all cities.
- Keep **Bengaluru** running at the normal ₹25 fee and tighten **Mumbai** operations.
- Consolidate **Hyderabad and Gurugram** from 4 open night stores to **2 central hub stores** each (starting with a 2-week ETA pilot).
- Review the **`NIGHT15`** promo code, which cuts pre-store margin by another **₹13.80/order** (`₹37.41` vs `₹51.21`).

---

## 3. Quick Glossary (No Heavy Jargon)

If you are new to data analytics, here is every term used in this project in plain English:

- **GMV (Gross Merchandise Value):** Total value of groceries ordered before subtracting refunds.
- **Net Revenue:** Money Zippto actually keeps per order: `22% × (GMV − Discount) + Delivery Fee`.
- **Contribution Margin (CM):** Profit or loss left after paying the rider (`₹58` at night), packaging bag (`₹7`), and fixed cost to keep each night store open (`₹2,300/store-night`).
- **A/B Test (Experiment):** Randomly splitting users into two equal halves, giving Group A free delivery (`₹0`) and Group B normal pricing (`₹25`), and checking if Group A buys more.
- **p-value & Confidence Interval (CI):** Math checks showing whether a result is real or could be luck. A p-value below `0.05` usually signals strong evidence.
- **SRM (Sample Ratio Mismatch):** A fairness check proving the 50/50 random split did not break (`p = 0.339` means the split looks clean).
- **SLA (Service Level Agreement):** The delivery time promised inside the app (`15 min` at night vs `10 min` during the day).
- **DuckDB:** A super-fast SQL database that runs right inside Python (no separate MySQL/Postgres server needed).
- **Parquet:** A compact file format that stores the same table as CSV in much less space so the dashboard loads quickly.

---

## 4. Quick Feature Locator (Where Is Everything?)

Looking for a specific feature like **Ask the Data**, **DuckDB**, the **3D store chart**, or the **raw data preview**? Use this map:

| Feature / Tool | Exact Location in Dashboard (`app.py`) | Code / File Behind It |
| :--- | :--- | :--- |
| **Ask the Data (Q&A Chat)** | **Tab 5 (`Forecast & Chat`)** → bottom-left panel | `app.py` (keyword-routed Q&A, no API key needed) |
| **Live DuckDB SQL Sandbox** | **Tab 5 (`Forecast & Chat`)** → bottom-right panel | `app.py` (read-only in-memory DuckDB on 4 tables) |
| **Official DuckDB SQL Queries (Q01–Q12)** | **Tab 4 (`Data & 12 SQL`)** → `Inspect Exact DuckDB SQL Queries (Q01–Q12)` expander | `sql/answers_queries.sql` (generated by `02_clean_and_solve.py`) |
| **Raw vs Cleaned Data Sample (100 rows)** | **Tab 4 (`Data & 12 SQL`)** → `Sample Data Inspector` expander | `data/orders.csv` (local only) & `cleaned/orders_delivered.parquet` |
| **3D Store Break-Even Chart** | **Tab 2 (`3D & Simulator`)** → left chart below simulator | `cleaned/store_performance.csv` |
| **Turnaround What-If Simulator & Gauge** | **Tab 2 (`3D & Simulator`)** → top presets, sliders & gauge | `cleaned/user_summary.csv` & `cleaned/orders_delivered.parquet` |
| **Sankey Data Cleaning Flow** | **Tab 4 (`Data & 12 SQL`)** → top diagram | `cleaned/audit_summary.json` |
| **A/B Forest Plot & Lift Breakdown** | **Tab 3 (`Experiment Lab`)** | `cleaned/user_summary.csv` & `cleaned/orders_delivered.parquet` |
| **4-Week Demand Forecast & Day Halo** | **Tab 5 (`Forecast & Chat`)** → top row charts | `cleaned/weekly_metrics.csv` |
| **Downloadable 1-Page CFO Memo** | **Tab 6 (`CFO Memo`)** → `Download 1-Page CFO Memo (.md)` | Generated dynamically in `app.py` |
| **Walkthrough Interview Prep (3 Q&As)** | **Tab 6 (`CFO Memo`)** → bottom 3 expanders | `app.py` |
| **Global Filters & 30s Quick Guide** | **Left Sidebar (`Night Owl Control`)** | Applies to `Overview` & selected `3D & Simulator` visuals |

---

## 5. Tab-by-Tab Walkthrough of the Dashboard (`app.py`)

The dashboard uses a dark **Midnight Owl** theme with 3D lift/tilt hover cards, evenly spaced glowing pill tabs, plain-English chart subtitles, a website-style footer, and a compact bottom-right author watermark (`Aditya Kumar · adityak12322@gmail.com`).

### Left Sidebar — `Night Owl Control`
Controls that sit beside every tab:
- **Time Window:** `Since Launch (Wk 9–16)` (default), `Pre-Launch (Wk 1–8)`, or `All 16 Weeks`.
- **Cities:** Multi-select filter for `Bengaluru`, `Gurugram`, `Hyderabad`, and `Mumbai`.
- **Order Window:** `Both`, `Night (00–04 IST)`, or `Day (04–24 IST)`.
- **Experiment Group:** `All`, `control`, or `free_delivery`.
- **Quick Guide (30s):** Collapsible cheat sheet summarizing the problem, margin formula, and data pipeline.
- **Dataset Snapshot & Author Card:** Headline counts (`316,981` clean delivered, `340,249` raw audited, `896` store-nights) plus author info (`Aditya Kumar · B.Tech CSIT · 2026 Batch`).

*(Note: Sidebar filters dynamically update **Overview** and selected **3D & Simulator** charts. Official audit, experiment, and SQL tabs stay on the full cleaned dataset so official answers never shift by accident.)*

### Tab 1 — `Overview` (Executive Pulse)
Answers "What happened?" at a glance:
- **5 Top KPI Cards:** `Delivered Orders`, `Net GMV` (with AOV & gross GMV), `On-Time %` (with average delivered vs promised SLA), `CM / Order` (switches label cleanly between incl.-store and pre-store depending on filters), and `Refund Rate (GMV)`.
- **Executive Verdict Strip:** One-box summary of the `Selective Restructure` recommendation.
- **Night Order Margin Waterfall:** Visualizes step by step how one average night order goes from `22%` gross margin → discount drag → delivery fee → `₹58` rider cost → `₹7` packaging → fixed store cost → final **`-₹21.52/order`**. (Automatically excludes fixed store cost when filtering a single experiment arm, since stores serve both arms.)
- **City-Wise Night Contribution Margin:** Horizontal bar chart showing per-order and total rupee P&L across the 4 cities (`Hyderabad` and `Gurugram` deep red; `Bengaluru` near break-even).
- **24-Hour Demand vs Rider Cost Schedule (IST):** Dual-axis chart showing orders alongside actual hourly rider costs (`₹58` at `00–04`, `₹42` at `04–06` and `22–24`, `₹34` at `06–22`). Hours `04:00–06:00` accurately show `0` orders with `₹42` rider rate (no false drop to `₹0`).
- **Thermal Demand Heatmap (City × Hour):** Shows peak order bands across cities with a dashed line marking the `04:00 IST` night cutoff.
- **3 Key Insight Cards:** Highlights the **On-Time % SLA illusion**, **free-delivery subsidy math**, and **store volume vs profitability**.
- **16-Week Order Volume Trajectory:** Area chart showing Week 1–16 orders and highlighting the Week 9 night launch (`3,946` night orders cooling to `3,538` by Week 16).

### Tab 2 — `3D & Simulator` (Turnaround Lab)
Answers "What would make night delivery profitable?"
- **4 One-Click Strategy Presets:** `As-Run (₹12 avg)`, `₹25 All Stores`, `Hub Turnaround`, and `BLR + MUM Only`.
- **Interactive Sliders:** Test `Night Delivery Fee (₹0–₹45)`, `Cut NIGHT15 Discount (0–100%)`, `Night Rider Cost (₹44–₹58/ord)`, `Demand Kept on Hub Cut (50–100%)`, and **active night stores per city (`0–4` each)** — setting a city to `0` pauses night operations there.
- **Live Output KPIs, Table & Gauge:** Instantly compares `Actual Night P&L` vs `Simulated Night P&L`, rupee swing, and CM/order using a simple linear elasticity estimated from the A/B test (`~0.594%` volume change per `₹1` fee change). Includes an explicit note that extreme pricing/promo changes could behave non-linearly.
- **3D Night Store Break-Even Landscape:** Draggable, zoomable 3D plot of all 16 night-enabled stores (`Orders/Night × Avg GMV × CM/Order`) with a glowing green `₹0` break-even sheet. Hover any sphere for exact store metrics; the emerald diamond marks **`SBEN01`**, the only store above break-even today.
- **Hour-Band Unit Economics & Promo Drag Charts:** Compares pre-store margin vs rider cost across `00–04`, `06–22`, and `22–24`, and shows **`NIGHT15`** reducing pre-store CM by **`₹13.80/order`**.
- **Expandable Store P&L Table:** Full row-by-row P&L table for all 16 night-enabled stores.

### Tab 3 — `Experiment Lab` (Causal A/B Test)
Answers "Did free delivery truly work?"
- **4 Experiment KPI Cards:** `Night Orders Lift (+14.85%)`, `95% Bootstrap CI ([10.2%, 19.8%])`, `Randomization Check (SRM p = 0.339, A/A p = 0.826)`, and `Pre-Store CM / User (-₹12.48)`.
- **Forest Plot (Lift & 95% CI by City):** Plots overall and per-city lifts with 95% Wald confidence intervals against the red `0%` no-effect line. Hyderabad (`p = 0.0558`) is colored red because it touches `0%` (marginally not statistically significant).
- **Lift Mechanism Bar Chart:** Proves free delivery mostly boosted repeat orders (`88.11%` vs `83.26%`), not first-time trial (`21.53%` vs `21.18%`, `p = 0.384`).
- **Weekly Night Orders & Weekly % Lift Charts:** Tracks both arms from Week 9 to Week 16 to show whether the lift stays steady or fluctuates.
- **Honest Uncertainty Box:** Lists the 4 main reasons the experiment could still mislead (short 8-week horizon / novelty, household spillover, subsidy ROI math, and cannibalization check `p = 0.2752`).

### Tab 4 — `Data & 12 SQL` (Data Lineage & Official Answers)
Answers "Can I trust the numbers?"
- **Sankey Cleaning Flow:** Visual ribbon diagram tracing all **`340,249` raw rows** into `316,981` delivered, `10,005` refunded (`-R`), `8,661` cancelled, `3,702` normalized duplicates, and `900` QA test orders.
- **3 Data Audit KPI Cards:** `UTC Rows Shifted → IST (102,224)`, `Normalized Dups Dropped (3,702 vs 1,133 naive exact)`, and `City Strings Fixed (102,359)`.
- **Official 12 Business Questions Table:** Clean Q01–Q12 summary table with exact verified numbers and notes.
- **Inspect Exact DuckDB SQL Queries (Q01–Q12):** Dropdown box showing the real SQL query behind every single answer from `sql/answers_queries.sql`.
- **Sample Data Inspector (100 Rows):** Toggle between `Cleaned orders_delivered` (with a 1-click **CSV sample download button**) and `Raw orders.csv (local only)`. On cloud deployments where the 36 MB raw CSV is excluded via `.gitignore`, it shows a clear info message without crashing.

### Tab 5 — `Forecast & Chat` (Bonus Hub)
Houses all 3 bonus extensions in one place:
- **4-Week Night Demand Forecast:** Linear trend on Weeks 9–16 (`~-51.6` orders/week) projecting Weeks 17–20 (`~13,433` orders total, roughly `3,281–3,436/week`) with a 95% t-distribution prediction band reflecting the small sample (`n = 8` weeks).
- **Day-Order Halo Check:** Compares daytime orders before vs after launch for night users (`-0.43%`) vs non-night users (`+1.12%`) — showing no day-order halo.
- **Ask the Data (Keyword-Routed Q&A):** Bottom-left interactive helper with 4 quick-prompt chips (`Worst city`, `ROI`, `SLA trap`, `Break-even`) and a text input box. Matches questions directly to verified project figures without needing an external LLM API key (zero hallucinations, zero API downtime).
- **Live DuckDB SQL Sandbox:** Bottom-right read-only SQL editor (`SELECT` / `WITH` only; write/drop commands blocked). Query all 4 live tables directly inside the browser: `orders_delivered`, `store_nights`, `store_performance`, and `user_summary`.

### Tab 6 — `CFO Memo` (Boardroom Summary & Prep)
Ready-to-submit executive brief:
- **Styled 1-Page Executive Memo:** Final decision (`Selective Restructure`), 3 data-backed pieces of evidence, and top risks + mitigations.
- **1-Click Download Button:** Exports `CFO_Memo_Zippto_Night_Owl.md`.
- **Walkthrough Prep (3 Expandable Cards):** Crisp answers for the 3 expected evaluator questions (key cleaning decision, contribution margin math, and why the A/B experiment could still be wrong).

---

## 6. Messy Data Traps Caught & Cleaned

Real-world data breaks naive scripts. Before answering any question, `01_audit.py` and `02_clean_and_solve.py` caught and fixed **5 planted traps**:

| Trap in Raw Data | Simple Explanation | Rows Affected | Fix Applied |
| :--- | :--- | :---: | :--- |
| **UTC vs IST Clocks** | Like confusing London time with India time (+5:30), every `legacy_pos` timestamp ended in `Z` (UTC). | **102,224** (`30.04%`) | Converted all `Z` timestamps to IST first. Without this, **7,504** morning rows looked like night and **10,206** real night rows flipped to day. |
| **Hidden Duplicates** | Two systems (`app` and `legacy_pos`) logged the same order twice with different city spellings or clock formats. | **3,702** | Naive exact-row dedup caught only **1,133**. Normalizing city + IST first and deduping on `(order_id, status)` caught all **3,702** (`3,477` delivered, `123` refunded, `102` cancelled). |
| **Messy City Names** | Same city appeared as `BLR`, `Bangalore`, `bengaluru ` (trailing space), `Bombay`, `Gurgaon`, `Hyd`. | **102,359** | Trimmed spaces and mapped all **13 variants** to 4 standard names (`0` unmapped, `0` store mismatches). |
| **Refund ID Suffix (`-R`)** | Negative refund rows carried `-R` at the end of `order_id` (e.g. `O0306630-R`), breaking plain joins. | **10,005** | Stripped trailing `-R` to link every refund row back to its parent delivered order (`0` orphans; `66` full, `9,939` partial). |
| **QA Test Orders** | Internal test account rows (`C_TEST_QA`) were mixed into real orders. | **900** (`917` raw) | Removed all test rows after deduplication (`17` test rows were duplicates too). |

**Row Reconciliation Check:** `340,249` raw − `3,702` duplicates − `900` test − `8,661` cancelled − `10,005` refund rows = **`316,981` clean delivered orders**.

---

## 7. Official Answers to All 12 Business Questions

All DuckDB queries live in [`sql/answers_queries.sql`](sql/answers_queries.sql) and inside **Tab 4**.

| # | Question | Verified Answer | Context |
| :-: | :--- | :--- | :--- |
| **1** | Delivered orders (all 16 weeks) | **316,981** | Cleaned, deduplicated, non-test |
| **2** | Net GMV by city since launch (ranked) | **1. Bengaluru:** ₹3.21 Cr (`₹32,123,771.74`)<br>**2. Mumbai:** ₹2.92 Cr (`₹29,164,027.49`)<br>**3. Gurugram:** ₹1.70 Cr (`₹17,017,372.66`)<br>**4. Hyderabad:** ₹1.68 Cr (`₹16,815,852.52`) | Gross GMV minus linked `-R` refunds |
| **3** | Share of night orders since launch | **16.89%** (`16.8904%`) | `29,343 / 173,726` delivered orders |
| **4** | Average Order Value (GMV) | Night **₹475.08** \| Day **₹575.30** | Night basket is `₹100.22` smaller |
| **5** | On-time % (within promised time) | Night **80.31%** \| Day **66.58%** | SLA illusion: `15 min` (Night, avg `12.51m`) vs `10 min` (Day, avg `9.12m`) |
| **6** | Contribution margin per order | Night **-₹21.52** \| Day **+₹97.17** | Includes all `896` store-nights (`56 × 16`, `₹20.61 L`); refund-adj: `-₹24.36` / `+₹94.88` |
| **7** | Worst city (CM per night order) | **Hyderabad (-₹52.14/order)** | Gurugram `-₹50.65`, Mumbai `-₹9.41`, Bengaluru `-₹1.77` |
| **8** | Night repeat rate (2+ night orders) | **85.72%** | `7,687 / 8,968` night buyers ordered 2+ times |
| **9** | Refund rate (% of GMV) | Night **2.72%** \| Day **1.81%** | Order-level: `4.62%` (Night) vs `2.99%` (Day) |
| **10** | Duplicate order rows removed | **3,702** | `3,477` delivered, `123` refunded, `102` cancelled |
| **11** | Raw rows stamped in UTC | **102,224** (`30.04%`) | Every `legacy_pos` row ended in `Z` |
| **12** | Experiment night orders/user & % lift | **+14.85%** (`0.746706` vs `0.650129`) | 95% bootstrap CI `[10.22%, 19.80%]`, Welch `p = 1.66e-10` |

---

## 8. Key Insights Beyond the 12 Questions

- **The "80% On-Time" Mirage:** On paper, night delivery beats day (`80.31%` vs `66.58%`). In reality, night orders take **3.39 minutes longer** on average — the promised SLA is simply 5 minutes looser (`15 min` vs `10 min`).
- **A/B Test Sanity & City Split:** SRM (`p = 0.339`) and pre-launch A/A (`p = 0.826`) checks look balanced. Lift holds strongly in **Gurugram** (`+21.88%`, `p = 0.0001`), **Mumbai** (`+18.12%`, `p < 0.0001`), and **Bengaluru** (`+10.74%`, `p = 0.0057`), while **Hyderabad** (`+10.47%`, `p = 0.0558`) is marginally above `0.05`.
- **Break-Even Volume:** At blended pricing, each night store needs roughly **47.2 orders/night** to break even (`₹2,300 ÷ ₹48.71`). At standard ₹25 pricing (control), break-even drops to roughly **37.1 orders/night** (`₹2,300 ÷ ₹61.99`).
- **Store Cost Grid Sensitivity:** Active night data runs from `2026-09-28` to `2026-11-22` (`56` nights × `16` stores = `896` store-nights, `0` zero-order store-nights). If counted as `57` nights instead (`₹20.98 L`), night CM shifts slightly to `-₹22.78/order`.
- **Refund Timing Trap:** Every refund occurred exactly `6` hours after order placement — so `4,303` refund rows land in a different day/night bucket if classified by refund timestamp instead of parent order timestamp.

---

## 9. How the Files Fit Together

```text
data/ (9 raw files) ──► 02_clean_and_solve.py ──► cleaned/ + sql/ ──► app.py (6-Tab Dashboard)
```

```text
zippto-night-owl/
├── .streamlit/config.toml         # Dark theme defaults
├── cleaned/                       # Ready-to-query tables
│   ├── orders_delivered.parquet   # 316,981 cleaned delivered orders (compressed)
│   ├── store_nights.csv           # 896 store-nights (56 nights × 16 night stores)
│   ├── store_performance.csv      # P&L summary for all 16 night-enabled stores
│   ├── weekly_metrics.csv         # Weekly day vs night totals (Wk 1–16)
│   ├── user_summary.csv           # 42,000 users (pre/post orders + A/B group)
│   └── audit_summary.json         # Exact before/after cleaning counts
├── sql/
│   └── answers_queries.sql        # DuckDB SQL queries for Q01–Q12
├── inspect_data.py                # Profiles schemas, nulls, and sample values
├── 01_audit.py                    # Forensic audit exposing hidden data traps
├── 02_clean_and_solve.py          # Full cleaning + DuckDB SQL + stats tests
├── 03_prepare_repo.py             # Converts CSV → Parquet & creates repo files
├── app.py                         # Interactive 6-tab Streamlit dashboard
├── requirements.txt               # Python packages needed to run
└── README.md                      # You are reading this
```

> Raw `data/` files (~36 MB) and heavy intermediate CSVs are ignored via `.gitignore` to keep the repository fast and lightweight.

---

## 10. How to Run This Locally

**Prerequisite:** Python 3.10+ installed.

```powershell
# 1. Clone the repository and open the folder
git clone [https://github.com/adityak12322/zippto-night-owl.git](https://github.com/adityak12322/zippto-night-owl.git)
cd zippto-night-owl

# 2. Create and activate a virtual environment (Windows PowerShell)
python -m venv .venv
.venv\Scripts\activate

# 3. Install required packages
pip install -r requirements.txt

# 4. Launch the dashboard
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

**To rebuild everything from scratch:** place the 9 original Zippto Night Owl v1.1 dataset files inside a `data/` folder, then run:
```powershell
python inspect_data.py
python 01_audit.py
python 02_clean_and_solve.py
python 03_prepare_repo.py
```

---

## 11. Honest AI Usage & Verification Notes

I used an AI coding assistant to accelerate Python scripting, DuckDB SQL drafting, and Streamlit UI layout. Every headline figure was checked against raw audit dumps and SQL outputs, and several genuine AI mistakes had to be caught and fixed manually:

1. **DataFrame truth-value crash (`01_audit.py`):** AI wrote `if content != "":` inside the logger helper, triggering `ValueError: The truth value of a DataFrame is ambiguous` when logging a pandas crosstab. Fixed to `if content is not None:`.
2. **DuckDB silent timestamp trap (`02_clean_and_solve.py`):** `read_csv_auto()` auto-parsed `created_at` as a timestamp instead of text, dropping the trailing `Z` and failing `TRIM()`. Fixed with `types={'created_at': 'VARCHAR'}` so Q11 counts raw UTC strings accurately.
3. **Stale slice `KeyError` (`02_clean_and_solve.py`):** AI referenced `night_sl["cm_before_store"]` from a slice created *before* cost columns were merged. Fixed by re-slicing after cost enrichment (`night_sl_post`).
4. **UI & copy defects (`app.py`):** Early drafts showed Plotly legends colliding with chart titles, a missing rider-cost schedule dip (`₹0` instead of `₹42` at `04:00–06:00 IST`), overlapping 3D labels, default Streamlit top bar clutter, and stray Hinglish text inside an English dashboard. Each was spotted visually and fixed.

Also note: **Ask the Data** in Tab 5 is transparently labelled as a **keyword-routed Q&A helper** backed by verified metrics rather than an external LLM, so it stays reliable with zero API keys or fabricated numbers.

---

## Author

**Aditya Kumar**  
B.Tech CSIT · 2026 Batch  
- Email: [adityak12322@gmail.com](mailto:adityak12322@gmail.com)
- GitHub: [github.com/adityak12322](https://github.com/adityak12322)
- LinkedIn: [linkedin.com/in/aditya-kumar-a027b9256](https://www.linkedin.com/in/aditya-kumar-a027b9256)