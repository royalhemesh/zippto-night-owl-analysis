# AI Judgment Log — Zippto Owl Analytics

A running log of where AI-generated assumptions, queries, or interpretations fell short, and how manual data verification and domain judgment corrected them.

---

## Day 1 — Project Setup & Initial Data Exploration

### 1. Raw Dataset Hygiene & Repository Boundaries

* **AI Suggestion / Default Behavior:** Suggested loading and committing data files directly into the workspace without strict boundaries.
* **What We Caught:** Raw CSVs, zip archives (`ziptto_owl_dataset.zip`), and local binary databases (`*.duckdb`) should never be tracked in Git.
* **Action Taken:** Added raw data directories, zip files, and `*.duckdb` / `*.duckdb.wal` to `.gitignore` so only reproducible SQL scripts and documentation are version-controlled.

### 2. Timestamp & City Normalization Assumptions

* **AI Suggestion / Default Behavior:** Treated raw timestamps as local time and assumed city names were clean categorical values.
* **What We Caught:** Raw timestamps are stored in UTC and must be converted to IST (`UTC+05:30`) for accurate Indian business-hour and daily cohort analysis. City names also contained inconsistent spellings/casing.
* **Action Taken:** Built explicit UTC→IST conversion and standardized city spelling mappings into Step 1 and Step 2 of `sql/m1_clean.sql`.

---

## Day 2 — Cleaning Pipeline (M1) & 12-Question Business SQL (M3)

### 1. Refund Order ID `-R` Suffix

* **AI Suggestion / Default Behavior:** Attempted to join delivered orders and refund rows directly on `order_id`.
* **What We Caught:** Refund records carry an `-R` suffix on their `order_id`, causing naive joins to drop matches and undercount linked refunds.
* **Action Taken:** Stripped/normalized the `-R` suffix when linking refund records back to parent orders in the cleaning and analysis queries.

### 2. 6-Hour Refund Lag

* **AI Suggestion / Default Behavior:** Grouped orders and refunds strictly by the same calendar date/hour without accounting for processing delay.
* **What We Caught:** Refunds exhibit a \~6-hour lag after delivery, meaning late-night orders often have refunds timestamped on the following calendar day.
* **Action Taken:** Accounted for the 6-hour lag when evaluating refund rates and cohorts so late-evening orders are not misattributed.

### 3. 2,569 Non-Exact Duplicate Rows

* **AI Suggestion / Default Behavior:** Used `SELECT DISTINCT *` to deduplicate the raw orders table.
* **What We Caught:** `SELECT DISTINCT *` missed **2,569 non-exact duplicates**—rows sharing the same `(order_id, status)` key but differing in secondary columns.
* **Action Taken:** Replaced full-row deduplication with deterministic deduplication keyed on `(order_id, status)` in `sql/m1_clean.sql`.

### 4. Undocumented `CANCELLED` Rows & Test Orders

* **AI Suggestion / Default Behavior:** Assumed all non-refund rows represented valid delivered orders.
* **What We Caught:** The dataset contained undocumented `CANCELLED` status rows alongside test orders, which would have silently inflated delivery volume and distorted on-time and refund KPIs.
* **Action Taken:** Explicitly filtered out test orders and `CANCELLED` rows, splitting the cleaned output into two verified tables:
  * `orders_delivered_clean`: **316,981** rows
  * `orders_refunds_clean`: **10,005** rows

### 5. Bengaluru Spoilage / Refund Rate Flip (22% vs. 100%)

* **AI Suggestion / Default Behavior:** Reported an overall refund/spoilage figure for Bengaluru without checking the denominator or segment breakdown.
* **What We Caught:** Depending on whether the metric is scoped to all delivered orders vs. the specific affected/refunded cohort, Bengaluru's figure flips dramatically from **22%** to **100%**.
* **Action Taken:** Documented the exact denominator and cohort definition in `sql/m3_12_questions.sql` so stakeholders don't misread a conditional rate as a city-wide rate.

### 6. The 15-Minute vs. 10-Minute On-Time Illusion

* **AI Suggestion / Default Behavior:** Evaluated "on-time delivery" using a 15-minute threshold, which made SLA performance look healthy.
* **What We Caught:** Switching to the actual 10-minute quick-commerce promise exposes a major drop in true on-time performance—the 15-minute window masked systemic late deliveries.
* **Action Taken:** Explicitly separated and reported both the 10-minute and 15-minute SLA benchmarks in the Q1–Q12 analysis so the gap is visible.


## Day 3 — 2026-12-23 (M4 Experiment Readout, Docs & Repo Audit)

* **Notebook persistence & cleaning order (`hemesh.ipynb`)**
  * **Initial:** Recovery plan assumed only the local `zippto.duckdb` file was missing and pointed to running `sql/m1_clean.sql`.
  * **Catch:** Inspecting `hemesh.ipynb` showed `db.sql(...)` ran in memory (dropped on kernel restart), three cleaning cells (`orders_standardized`, `orders_deduped`, `orders_refunds_clean`) were `SELECT`-only previews, `orders_delivered_clean` appeared before `orders_deduped`, and CSV paths were hardcoded to `D:/github/...`.
  * **Resolution:** Rebuilt the notebook as `m4_experiment_readout.ipynb` (20 cells: 7 Markdown headings, 13 code cells) with relative `ziptto_owl_dataset/` paths, `CREATE OR REPLACE TABLE` statements in dependency order, and the duplicate preview cell removed. Static JSON, Python AST, and SQL dependency-order checks passed; local **Restart → Run All** is still pending because DuckDB was unavailable in the sandbox.

* **Local-timezone parsing quirk**
  * **Initial:** `read_csv_auto` appeared to normalize `legacy_pos` UTC timestamps cleanly.
  * **Catch:** Cell output showed `created_at` auto-parsed as `TIMESTAMPTZ` using the laptop's `+05:30` (IST) offset for both source systems. Local results held (6-hour refund lag `13:52:18 → 19:52:18`), but `CAST(created_at AS TIMESTAMP)` on `app` rows could shift by 5.5 hours on a machine set to UTC.
  * **Resolution:** Documented as a portability caveat before sharing or rerunning the notebook in a UTC environment.

* **Step 1 SRM check — unverified confirmation & `0/0` template**
  * **Initial:** Verbal confirmation stated both arms had unique values without row counts, and the first SciPy run used `0`/`0` placeholders (`p-value: nan`).
  * **Catch:** Declined to assume or fabricate counts from verbal confirmation alone; hardcoded placeholders bypassed the actual DuckDB table.
  * **Resolution:** Pulled `COUNT(*)` straight from `experiment_assignment` into `scipy.stats.chisquare`, confirming `total_rows == unique_users` in both arms and verifying SRM pass: Control **20,902 (49.77%)** vs. Free Delivery **21,098 (50.23%)** (χ² = 0.9147, p = 0.3389).

* **Step 2 volume lift — `INNER JOIN` trap**
  * **Initial:** Proposed an `INNER JOIN` ("to display only the users we need").
  * **Catch:** Dropping zero-order users introduces selection bias and breaks Intent-to-Treat (ITT), which can distort or flip per-user lift. Putting `is_post_launch` and `is_night` inside `WHERE` also silently turns a `LEFT JOIN` back into an `INNER JOIN`.
  * **Resolution:** Used a `LEFT JOIN` from all 42,000 assigned users with both filters inside the `ON` clause. Sample sizes stayed locked at `n = 20,902` and `n = 21,098`; night orders/user rose `0.6501 → 0.7467` (**+14.85%**, Welch `t = 6.3914`, `p < 0.0001`).

* **Step 3–4 CM1 driver & AOV hypothesis**
  * **Initial:** Initial intuition blamed a "processing fee" and expected AOV to rise under free delivery, while the AI counter-hypothesis predicted AOV would fall (small-basket effect).
  * **Catch:** Both AOV guesses missed, and "processing fee" mislabeled the real unit-economics lines (waived ₹25.00 delivery fee, ₹58.00 night rider cost, ₹7.00 packaging; shared ₹2,300/store/night fixed cost excluded from arm-to-arm CM1).
  * **Resolution:** Verified directly in DuckDB: AOV stayed nearly flat (`₹474.54 → ₹475.54`), discounts flat (`₹10.97 → ₹10.73`), rider cost flat (`₹58.00`), on-time % (`80.26% → 80.36%`) and refund rate (`2.73% → 2.70%`) steady, and CM1/order fell **₹24.70** (`₹59.13 → ₹34.43`)—matching the waived ₹25.00 delivery fee. CM1/user dropped `₹38.44 → ₹25.71` (**−₹12.73**, **−33.1%**, Welch `t = -15.4759`, `p < 0.0001`), burning **₹261,129.63** across the treatment arm.

* **Step 5 city split — missing `city` column in assignment table**
  * **Initial:** Planned to compute per-assigned-user ITT lift by city.
  * **Catch:** `DESCRIBE experiment_assignment` returned only `customer_id`, `experiment_group`, and `assigned_at`—no `city` column. Grouping `orders_delivered_clean` by `city_clean` for orders/user would have silently reintroduced the `INNER JOIN` trap.
  * **Resolution:** Restricted city cuts to **order-level unit economics** (`night_orders`, `aov_gmv`, `cm1_per_order`), verified uniform `2026-09-28` assignment dates across both arms, and explicitly labeled raw order changes (`+10.35%` to `+20.63%`, `+15.93%` raw overall vs. `+14.85%` user-normalized) and estimated arm CM1 sums (`~−₹261.1k` vs. exact `−₹261,129.63`).

* **Documentation honesty & scope discipline (`docs/cfo_memo.md`, `README.md`)**
  * **Initial:** Shortcut options included reusing un-rerun M1/M3 row counts from earlier notes, annualizing treatment-arm burn, or calling the daytime change "statistically insignificant."
  * **Catch:** None of those claims were verified in today's session outputs—daytime `+0.95%` (`3.4213 → 3.4539`) had no Welch t-test yet, total platform users outside the 42,000 experiment cohort were unconfirmed, and M1/M3 SQL files were not rerun today.
  * **Resolution:** Omitted un-rerun M1/M3 counts, flagged the daytime t-test as pending, scoped `−₹261,129.63` strictly to the post-launch treatment arm, and anchored the No-Go verdict on break-even math (**+71.7%** volume lift at flat AOV, or **+₹113.64** incremental undiscounted GMV/order at 22% goods margin for a `~₹588+` basket).
