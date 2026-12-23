# Zippto Night Owl — Analytics & Free Delivery A/B Test

End-to-end SQL + Python (DuckDB) analysis evaluating Zippto's late-night quick-commerce service (00:00–03:59 IST) and the post-launch **Free Delivery A/B test** launched on `2026-09-28`.

## Headline Finding (M4 Experiment Readout)

**Verdict: Do not ship unconditional ₹0 night delivery.**

Free delivery drove real demand with zero operational breakdown, but flat basket sizes meant the waived ₹25 fee flowed straight out of contribution margin across all four cities.

| Metric | Control (`n = 20,902`) | Free Delivery (`n = 21,098`) | Change | Significance |
| :--- | :---: | :---: | :---: | :--- |
| SRM Split | 49.77% | 50.23% | — | $\chi^2 = 0.9147,\; p = 0.3389$ (Pass) |
| Night orders / assigned user | 0.6501 | 0.7467 | **+14.85%** | $t = 6.3914,\; p < 0.0001$ |
| CM1 / assigned user | ₹38.44 | ₹25.71 | **−₹12.73 (−33.1%)** | $t = -15.4759,\; p < 0.0001$ |
| Aggregate arm CM1 delta | — | — | **−₹261,129.63** | — |
| AOV (gross GMV) | ₹474.54 | ₹475.54 | +₹1.00 | Flat |
| CM1 / night order | ₹59.13 | ₹34.43 | −₹24.70 | Fee waiver |
| On-time delivery % | 80.26% | 80.36% | +0.10 pp | Held steady |
| Refund rate (% GMV) | 2.73% | 2.70% | −0.03 pp | Held steady |
| Daytime orders / user | 3.4213 | 3.4539 | +0.95% | No cannibalization signal* |

*Break-even requirement: **+71.7%** night order volume lift at flat AOV, or **+₹113.64** incremental undiscounted GMV/order (~₹588+ basket) at flat volume.*

Full executive write-up and city-level breakdown: [`docs/cfo_memo.md`](docs/cfo_memo.md).

---

## Business Rules & Cost Constants

* **Dataset horizon:** 16 weeks (`2026-08-03` to `2026-11-22`), with post-launch window beginning `2026-09-28 00:00:00` IST (56 nights).
* **Night window:** IST hours `0, 1, 2, 3` (`00:00–03:59` IST).
* **Cost assumptions (`cost_sheet.json`):**
  * Gross margin on goods: **22%** (`0.22`)
  * Packaging cost: **₹7.00 / order**
  * Fixed night store cost: **₹2,300 / store / night** across 16 night-enabled stores (56 nights = ₹2,060,800; excluded from M4 CM1 comparison because stores are shared across arms)
  * Refund base case: **22% of `refund_gmv`** deducted once; rider and packaging costs remain intact.
* **CM1 formula:** `0.22 * (gmv - discount) + delivery_fee - rider_cost_per_order - 7.0 - 0.22 * refund_gmv`

---

## Data Cleaning Pipeline (`sql/m1_clean.sql`)

Raw CSVs (`orders.csv`, `stores.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`) stay ignored locally via `.gitignore`. `sql/m1_clean.sql` runs a 5-step DuckDB cleaning workflow:

1. **Timezone normalization:** Converts `legacy_pos` UTC timestamps to `Asia/Kolkata` (IST) while preserving `app` timestamps as IST.
2. **City standardization:** Maps casing/aliases (`BLR`/`bangalore` → `Bengaluru`, `Bombay` → `Mumbai`, `Gurgaon` → `Gurugram`, `Hyd` → `Hyderabad`).
3. **Deduplication:** Deduplicates on `(order_id, status)` via `ROW_NUMBER()` after clock and city standardization.
4. **Delivered orders table (`orders_delivered_clean`):** Drops `CANCELLED` and `is_test = TRUE` rows, derives `is_night` and `is_post_launch` flags, and joins hourly rider cost, store flags, and `experiment_group`.
5. **Refunds linkage (`orders_refunds_clean`):** Strips `-R` suffixes from `REFUNDED` rows (`is_test = FALSE`) to join back to parent delivered orders.

---

## Repository Structure

```text
zippto-night-owl-analysis/
├── docs/
│   └── cfo_memo.md                        # Executive decision memo for CFO
├── sql/
│   ├── m1_clean.sql                       # 5-step DuckDB cleaning pipeline
│   └── m3_12_questions.sql                # 12 business & unit-economics queries
├── m4_experiment_readout.ipynb            # Interactive M4 experiment readout (DuckDB + SciPy)
├── .gitignore                             # Excludes raw dataset, .duckdb binaries, .vscode
└── README.md
```

---

## How to Reproduce Locally

1. Place the raw CSV folder at `ziptto_owl_dataset/` inside the repo root (gitignored).
2. Run `sql/m1_clean.sql` against a persistent DuckDB file so tables survive restarts:

```python
import duckdb

con = duckdb.connect("zippto.duckdb")
with open("sql/m1_clean.sql", "r", encoding="utf-8") as f:
    con.execute(f.read())
con.close()
```

3. Run the M4 SRM, ITT volume lift, Welch's t-tests, guardrails, daytime check, and city-level order economics cells in `m4_experiment_readout.ipynb` (requires `duckdb`, `pandas`, `scipy`).

---

## Limitations & Planned Improvements

* **City-level ITT limitation:** `experiment_assignment` contains `(customer_id, experiment_group, assigned_at)` with no `city` column, so city slices report raw order-level economics rather than per-assigned-user lift.
* **Notebook persistence:** In `m4_experiment_readout.ipynb`, calling `db.sql(...)` uses an in-memory DuckDB instance; switching to `con = db.connect("zippto.duckdb")` and adding `CREATE OR REPLACE TABLE` to the cleaning preview cells ensures clean top-to-bottom reproducibility.
* **Next cleanups:**
  * Run Welch's t-test on daytime orders/user (`3.4213` vs. `3.4539`).
  * Extract verified M4 SQL queries from `hemesh.ipynb` into `sql/m4_experiment.sql`.
  * Run `sql/m3_12_questions.sql` and add verified M1/M3 summary counts to the README.
