# AI Judgment Log — Zippto Night Owl Analytics (M7)

A running audit of where AI-generated assumptions, queries, or drafts fell short—and how my direct data inspection, SQL/Python verification, and pre-registered rules corrected them. Every claim below maps directly to committed code in `sql/`, `dashboard/`, and `docs/`.

---

## Day 1 — Project Setup, Governance & Schema Profiling (2026-12-21)

### 1. Repository Boundaries & Synthetic Dataset Transparency

* **Initial AI Behavior:** Suggested dumping all workspace files—including raw archives and local database binaries—into Git, and later generated conflicting boilerplate claiming the dataset folder was excluded via `.gitignore` while it remained tracked on `main`.
* **What I Caught:** Binary artifacts (`*.duckdb`, `*.duckdb.wal`) and compressed archives (`*.zip`) bloat Git history and break portability. Meanwhile, `ziptto_owl_dataset/` (39.4 MB uncompressed) is a synthetic competition dataset needed by both local notebooks and Streamlit Community Cloud, and a stray copy (`docs/sql_for_data_cleaning.sql`) with hardcoded `D:/` paths had slipped into `docs/`.
* **My Decision & Action:** I deleted `docs/sql_for_data_cleaning.sql`, narrowed `.gitignore` to strictly ignore `*.zip`, `*.duckdb`, `*.duckdb.wal`, and Python/Jupyter cache artifacts, and documented openly in `README.md` that the synthetic CSVs stay tracked (retaining the upstream `ziptto` folder spelling as shipped in `ziptto_owl_dataset.zip`).

### 2. Mixed UTC / IST Timestamps & City Spellings

* **Initial AI Behavior:** Treated raw `orders.csv` timestamps uniformly as local IST time and assumed city labels were clean categorical values.
* **What I Caught:** Timestamps are mixed by `source_system`—specifically, **102,224** raw `legacy_pos` rows are stamped in UTC while `app` rows are already in IST. Converting `legacy_pos` from UTC to IST *before* applying the `2026-09-28 00:00 IST` launch cutoff and `00:00–03:59 IST` night bucket is mandatory; after proper conversion, pre-launch night orders drop to exactly **0** (confirming zero timezone leakage). Raw city labels also contained **102,359** non-canonical spellings/casings (`BLR`, `Bangalore`, `bengaluru`, `Gurgaon`, `Bombay`, etc.).
* **My Decision & Action:** I built explicit `source_system`-gated UTC→IST conversion and canonical city mapping into `sql/m1_clean.sql` before any downstream filtering or aggregation.

---

## Day 2 — Cleaning Pipeline (M1) & 12-Question SQL (M3) (2026-12-22)

### 1. Refund `-R` Suffix & 6-Hour Refund Timestamp Lag

* **Initial AI Behavior:** Joined delivered and refunded rows directly on `order_id` and grouped refunds by their own raw timestamp.
* **What I Caught:** Refund rows carry an `-R` suffix on `order_id` (breaking naive joins) and arrive with a \~6-hour processing lag, pushing refunds for late-night orders onto the next calendar morning or day window.
* **My Decision & Action:** I stripped the `-R` suffix into `parent_order_id` in `orders_refunds_clean` (`sql/m1_clean.sql`) and linked every refund back to `orders_delivered_clean` on `order_id = parent_order_id` (`sql/m3_12_questions.sql`). Because each refund inherits its parent order's city, post-launch flag, and Night/Day window, I resolved the 6-hour timestamp lag structurally without shifting timestamps.

### 2. 2,569 Non-Exact Duplicate Rows Missed by `SELECT DISTINCT *`

* **Initial AI Behavior:** Used `SELECT DISTINCT *` to deduplicate `raw_orders`.
* **What I Caught:** Full-row deduplication only removed **1,133** exact duplicates, leaving behind **2,569** non-exact duplicates sharing the same `(order_id, status)` key with differing secondary fields (**3,702** total duplicate rows).
* **My Decision & Action:** I replaced `SELECT DISTINCT *` with deterministic `(order_id, status)` deduplication in `sql/m1_clean.sql` (preserving distinct `DELIVERED` and `REFUNDED` statuses) and documented the exact vs. non-exact split directly in Q10 of `sql/m3_12_questions.sql`.

### 3. Undocumented `CANCELLED` Rows & Test Orders

* **Initial AI Behavior:** Treated all non-refunded rows as delivered customer orders.
* **What I Caught:** Post-deduplication (`336,547` rows) contained **8,661** non-test `CANCELLED` rows and **900** test rows (`870` delivered + `30` cancelled; `0` refunded), which would silently inflate volume and distort AOV, SLA, and margin denominators.
* **My Decision & Action:** I filtered out test and `CANCELLED` rows and split the pipeline into two reconciled tables: `orders_delivered_clean` (**316,981** rows) and `orders_refunds_clean` (**10,005** rows).

### 4. The 15-Minute vs. 10-Minute On-Time SLA Illusion

* **Initial AI Behavior:** Reported Q5 on-time delivery strictly against `promised_minutes`, framing Night (**80.31%**) as outperforming Day (**66.58%**).
* **What I Caught:** Night carries a **15-minute** SLA promise while Day carries Zippto's core **10-minute** promise—so the comparison is not like-for-like. Evaluated on a uniform 10-minute clock, Night on-time performance drops to **28.35%**.
* **My Decision & Action:** I updated Q5 in `sql/m3_12_questions.sql` to return `avg_promised_minutes`, `on_time_promised_pct`, and `on_time_10m_pct` side by side, and flagged the 10-minute reality as an operational risk under store consolidation in `docs/cfo_memo.md`.

### 5. Refund-Cost Margin Sensitivity (22% Base vs. 100% Write-Off Flip in Bengaluru)

* **Initial AI Behavior:** Modeled refunds solely as a 22% goods-margin reversal (and an earlier log draft misstated this sensitivity as a "spoilage denominator flip" without implementing it in SQL).
* **What I Caught:** If refunded night groceries cannot be resold (100% COGS/spoilage write-off rather than 22% margin loss), blended Night CM2 worsens from **−₹24.36** to **−₹34.44/order**. Under the Section 4.3 control-arm scaled cut, **Bengaluru flips sign** from **+₹4.88 (Continue)** at 22% refund cost to **−₹5.80 (Modify)** at 100%.
* **My Decision & Action:** I added `cm2_per_order_100` alongside `cm2_per_order_22` directly in Q6 and Q7 of `sql/m3_12_questions.sql` and in the Section 4.3 decision table in `sql/m4_experiment_readout.ipynb`, `docs/m1_m2_m3_report.md`, and `docs/cfo_memo.md`.

---

## Day 3 — Experiment Readout (M4), Pre-Registered Rule Audit & Repo Reconciliation (2026-12-23)

### 1. Notebook Persistence, Execution Order & Local Timezone Caveat

* **Initial AI Behavior:** Early exploration ran in an in-memory notebook (`hemesh.ipynb`) with hardcoded `D:/` paths, `SELECT`-only preview cells that never materialized intermediate tables, and out-of-order dependencies.
* **What I Caught:** Restarting the kernel broke the entire notebook. Additionally, DuckDB's `read_csv_auto` inferred `TIMESTAMPTZ` using my local laptop's `+05:30` IST offset—valid locally, but a portability risk if `CAST(created_at AS TIMESTAMP)` runs on a UTC cloud container.
* **My Decision & Action:** I rebuilt the analysis cleanly as `sql/m4_experiment_readout.ipynb` using relative paths (`../ziptto_owl_dataset/`), ordered `CREATE OR REPLACE TABLE` statements, and explicit UTC-portability documentation.

### 2. SRM Verification & Intent-to-Treat (`LEFT JOIN`) Discipline

* **Initial AI Behavior:** Initial template used placeholder `0`/`0` SRM counts and suggested an `INNER JOIN` between `experiment_assignment` and `orders_delivered_clean` ("to keep only active night users").
* **What I Caught:** Dropping zero-order users breaks Intent-to-Treat (ITT) and introduces severe selection bias—and placing `is_post_launch` or `is_night` inside `WHERE` silently converts a `LEFT JOIN` back into an `INNER JOIN`.
* **My Decision & Action:** I pulled exact counts straight from `experiment_assignment` (**20,902** Control / **21,098** Free Delivery; SRM $\chi^2 = 0.9147$, $p = 0.3389$) and kept all **42,000** assigned users via `LEFT JOIN` with post-launch/night filters inside the `ON` clause (verified against Weeks 1–8 pre-launch balance: orders/user $p = 0.8257$, GMV/user $p = 0.5337$).

### 3. Overlooked `customers.csv` Table Blocking Per-City ITT

* **Initial AI Behavior:** Concluded that per-city ITT lift and city-mix balance were impossible because `DESCRIBE experiment_assignment` showed no `city` column.
* **What I Caught:** `customers.csv` was sitting untouched in `ziptto_owl_dataset/` with a **100% 1-to-1 match (`42,000 / 42,000`)** and canonical `city` labels (`Bengaluru 14,374`, `Mumbai 12,641`, `Gurugram 7,527`, `Hyderabad 7,458`).
* **My Decision & Action:** I joined `customers.csv` in `sql/m4_experiment_readout.ipynb`, verifying city-mix randomization balance ($\chi^2 = 2.4062$, $p = 0.4925$) and true per-city ITT: all four cities experienced statistically significant Night CM1/user declines (−₹10.58 to −₹14.85, all $p < 0.0001$), while Hyderabad's order lift (+10.47%) was not even significant at $\alpha = 0.05$ ($p = 0.0558$).

### 4. Tunnel Vision on M4 — Missing the Macro Night CM2 Finding & Pre-Registered Rule

* **Initial AI Behavior:** First draft of `docs/cfo_memo.md` answered only *"should delivery be free?"*, skipped the bigger P&L finding that Night Owl itself loses money after fixed store costs (blended CM2 **−₹24.36**, scaled control CM2 **−₹16.34**), ignored my pre-registered Day 1 Continue / Modify / Shut Down rules (Section 4.3), and wrote *"Every city lost money"* directly above a table of positive CM1/order numbers (`~₹34`).
* **What I Caught:** An executive or evaluator reading that draft would see a contradiction between the prose and the table—and wonder why the Day 1 decision rules were never applied.
* **My Decision & Action:** I rewrote `docs/cfo_memo.md` around Section 4.3: **MODIFY** Night Owl via store consolidation (keeping Bengaluru at 4 stores pending refund audit, trimming Mumbai 4→3 and Hyderabad/Gurugram 4→2) and **SUNSET** ₹0 night delivery, separating positive paid CM1 (`+₹58–₹61`) cleanly from negative CM2 after store overhead.

### 5. 8-Week Averages Masking an 87.9% Novelty Collapse & All-Hours Guardrail Failure

* **Initial AI Behavior:** Early M4 drafts highlighted the 8-week average **+14.85%** night order lift (`0.6501 → 0.7467`), omitted the All-Hours CM1 guardrail and night conversion test, and speculated that ending free delivery might sacrifice sustained demand.
* **What I Caught:** Running the full Section 7.1 protocol exposed three decisive failures of the free-delivery overlay:
  1. **Primary metric failed:** Night CM1/user fell **−₹12.73 (−33.1%)** (`₹38.44 → ₹25.71`, Welch $t = -15.48$, $p < 0.0001$; Welch 95% CI `[−₹14.35, −₹11.12]`, 5,000-resample bootstrap `[−₹14.30, −₹11.15]`, burning **−₹261,129.63** across the treatment arm).
  2. **All-Hours guardrail failed:** Total 24-hour CM1/user fell **−₹7.75** (`₹362.12 → ₹354.37`, $t = -2.46$, $p = 0.0140$; bootstrap CI `[−₹13.92, −₹1.69]`), with flat daytime orders/user (`3.4213 → 3.4539`, $p = 0.2752$).
  3. **Novelty collapsed to zero:** Night conversion never moved (`21.18% → 21.53%`, $p = 0.3773$), and weekly order lift fell **87.9%** from **+36.57% in Week 9** down to **−0.03% in Week 16** (early-vs-late $t = -7.63$, $p < 0.0001$; linear slope $-0.00337$/wk, $p = 0.0018$)—tripping both Section 7.1 novelty flags.
* **My Decision & Action:** I integrated all three failed gates into `docs/cfo_memo.md` and `sql/m4_experiment_readout.ipynb`, shifting the narrative from "giving back demand" to "turning off a spent subsidy."

### 6. Unbacked ₹599 MOV Recommendation

* **Initial AI Behavior:** Recommended testing a **\~₹599 MOV** based solely on average break-even math (`+₹113.64` extra undiscounted GMV at 22% margin → `~₹588+` basket), without checking how many orders actually reach that threshold.
* **What I Caught:** Profiling control night baskets showed a median GMV of **₹428.68**, P75 of **₹582.42** (`₹570.60` net of discount), and only **23.12%** of orders `≥ ₹599` (`29.27% ≥ ₹550`, `36.79% ≥ ₹499`).
* **My Decision & Action:** I demoted MOV waivers to a secondary lever and anchored the CFO recommendation on overnight store consolidation, where the actual fixed-cost leak sits.

---

## Day 4 — Notebook Consolidation, Live Dashboard (M5) & Final Reconciliation (2026-12-27)

### 1. Eliminating Duplicated SQL in M4 Notebook & Catching a `\alpha` Escape Bug

* **Initial AI Behavior:** The earlier `sql/m4_experiment_readout.ipynb` copy-pasted five cells of `sql/m1_clean.sql` verbatim, repeated the same `REPLACE(order_id, '-R', '')` refund CTE across three separate cells, and broke if launched from inside `sql/`. When refactoring the notebook via a Python script, an unescaped `\alpha` string literal was silently parsed as an ASCII bell character (`\u0007lpha`) in two markdown headers.
* **What I Caught:** Duplicated cleaning logic guarantees silent drift whenever `sql/m1_clean.sql` changes, and broken LaTeX characters immediately look sloppy on GitHub.
* **My Decision & Action:** I consolidated `sql/m4_experiment_readout.ipynb` from 13 redundant code cells down to 8 clean cells that auto-detect the repo root, execute `sql/m1_clean.sql` directly into DuckDB, share one `v_refunds_by_order` view, and patch both $\alpha$ headers before running **Restart → Run All**.

### 2. Dashboard Logic Shortcuts, Misaligned Charts & Re-Introduced SLA Illusion (`dashboard/app.py`)

* **Initial AI Behavior:** The first M5 dashboard draft derived `night_stores` from delivered night orders (`SELECT DISTINCT store_id ... FROM orders_delivered_clean`) despite claiming empty store-nights were charged, re-read `experiment_assignment.csv` and `customers.csv` from disk on every widget interaction, sorted the city CM2 bar chart by profit (`sort="-y"`) directly under alphabetically ordered city cards (putting Mumbai's bar beneath Gurugram's `−₹50.94` card), formatted Week 16's `−0.03%` lift as `−0.0%`, and dropped the 10-minute SLA check on the explorer tab.
* **What I Caught:** Visual mismatches between cards and charts confuse non-technical readers instantly, uncached CSV reads lag on cloud deployments, and querying delivered orders for `night_stores` violates my pre-registered Day 1 Section 4.1 rule.
* **My Decision & Action:** I rewrote `load()` to pull `night_stores` directly from `stores WHERE night_enabled = TRUE` and cache `users` inside `@st.cache_data`. I locked sliders, cards, and charts to a single `CITY_ORDER`, surfaced both promised (15m/10m) and like-for-like 10-minute SLA metrics (`28.35%` night vs. `66.58%` day), fixed `−0.03%` formatting, pinned `SET TimeZone = 'Asia/Kolkata'` without `os.chdir()` for UTC cloud containers, and resolved Streamlit Cloud's `ModuleNotFoundError` for `duckdb` with a clean UTF-8 `requirements.txt` (`streamlit>=1.49`, `duckdb`, `pandas`, `altair>=5.0`).

### 3. The ₹8,000 Subsidy-Burn Discrepancy (`₹2.69 lakh` vs. `₹2.61 lakh`)

* **Initial AI Behavior:** Computed the dashboard's free-delivery burn as `(per_user_ctl - per_user_trt) * n_trt` (**₹2.69 lakh** counterfactual), creating a silent ₹7,535 contradiction against the **₹2.61 lakh** (`₹261,129.63`, raw arm difference `control_sum - free_delivery_sum`) reported across `docs/cfo_memo.md`, `README.md`, and `sql/m4_experiment_readout.ipynb` due to the 196-user arm-size difference (`21,098` vs. `20,902`).
* **What I Caught:** Showing two different loss numbers for the same experiment across the memo and dashboard undermines executive trust.
* **My Decision & Action:** I reconciled `dashboard/app.py` to `arm_cm1["control"] - arm_cm1["free_delivery"]` (**₹2.61 lakh**) so every deliverable matches to the rupee.

### 4. Balancing Executive Polish Against Over-Simplification (`dashboard/app.py`)

* **Initial AI Behavior:** Over-corrected for non-technical readability by stripping out standard P&L terms (`CM1`/`CM2`), using casual emoji labels (`✅ Makes money`), and omitting the daytime benchmark and consolidation upside on the landing tab.
* **What I Caught:** An operations or finance manager expects standard unit-economics vocabulary with crisp definitions—not a dumbed-down demo—while still wanting heavy statistical plumbing tucked out of the way.
* **My Decision & Action:** I redesigned the **Executive Decision** tab with an Executive Recommendation banner, bordered scorecards, 1-click store-footprint presets (`16 → 11 stores`, saving **₹6.44 lakh / 8 weeks** and flipping paid night CM2 from **−₹16.34 to +₹7.24/order**), a live **100% spoilage write-off** toggle (flipping Bengaluru **+₹4.88 → −₹5.80**), paired CM1-vs-Fixed-Cost charts, and a collapsed **Statistical Audit & Methodology** expander.

### 5. CFO Memo Precision, Unified Master Report & `README.md` Alignment

* **Initial AI Behavior:** Early CFO memo drafts omitted the daytime profit benchmark (**+₹94.88/order**) and the **₹6.44 lakh** store-consolidation payoff, inaccurately described incremental overnight store overhead as `"rent"` (which is sunk for daytime operations), and left the 1-page CFO memo separated from the M1–M4 report.
* **What I Caught:** Evaluators and finance leaders check both the night-vs-day comparison and whether sunk daytime rent is being conflated with incremental night operating costs.
* **My Decision & Action:** I corrected the wording to overnight store overhead, added the `+₹94.88/order` daytime benchmark and `₹6.44 lakh` payoff, compiled a unified master report PDF (`zippto_night_owl_master_report.pdf`) with the 1-page CFO memo on Page 1, and linked the live Streamlit Community Cloud URL directly in `README.md`.