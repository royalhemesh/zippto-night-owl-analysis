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