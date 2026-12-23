# Zippto Night Owl — Reconciled M1, M2 & M3 Report

Reconciled outputs for Mandates **M1** (Data Quality Audit), **M2** (Unit Economics Waterfall), and **M3** (12 Business Questions), produced from `sql/m1_clean.sql`, `sql/m3_12_questions.sql`, and `sql/m4_experiment_readout.ipynb` against dataset v1.1 (`ziptto_owl_dataset/`).

---

## M1 — Data Quality Audit (Before / After Log)

Every cleaning fix was executed in deterministic order: **UTC → IST conversion → city standardization → `(order_id, status)` deduplication → test/cancelled filtering → two-table split (`orders_delivered_clean` & `orders_refunds_clean`)**.

### Pipeline Row Reconciliation

| Pipeline Stage | Row Count | Delta / Notes |
| :--- | ---: | :--- |
| Raw `orders.csv` (`raw_orders`) | **340,249** | 16 weeks starting `2026-08-03` |
| Raw UTC-stamped rows (`source_system = 'legacy_pos'`) | **102,224** | Converted UTC → IST before launch/night bucketing |
| Raw rows with non-canonical city spellings fixed | **102,359** | Mapped casing/alias variants (e.g., `BLR`/`Bangalore`/`bengaluru`, `Gurgaon`/`gurugram`, `Bombay`/`mumbai`) to 4 canonical cities |
| Duplicate rows removed (`(order_id, status)` key) | **−3,702** | **1,133** exact full-row + **2,569** non-exact duplicates |
| Post-deduplication (`orders_deduped`) | **336,547** | `340,249 − 3,702` |
| Excluded: `CANCELLED` (`is_test = False`) | **−8,661** | Undocumented status excluded from delivered/refund tables |
| Excluded: Test orders (`is_test = True`) | **−900** | `870` `DELIVERED` + `30` `CANCELLED` (`0` `REFUNDED`) |
| **Clean Delivered Orders (`orders_delivered_clean`)** | **316,981** | All 16 weeks; **173,726** post-launch (`>= 2026-09-28 00:00 IST`) |
| **Clean Refunds (`orders_refunds_clean`)** | **10,005** | `-R` suffix stripped to join `parent_order_id`, inheriting parent city, launch, and night/day flags (resolves ~6-hour refund timestamp lag) |

### Integrity Verification Checks

* **Zero pre-launch timezone leakage:** `0` delivered orders fall in `00:00–03:59 IST` during Weeks 1–8 (`2026-08-03` to `2026-09-27`).
* **Customer & experiment coverage:** `customers.csv` (`42,000` unique users; canonical cities: Bengaluru `14,374`, Mumbai `12,641`, Gurugram `7,527`, Hyderabad `7,458`) matches `experiment_assignment.csv` **1-to-1 (`42,000 / 42,000`)**.

---

## M2 — Unit Economics Waterfall (Post-Launch: Weeks 9–16)

Cost parameters from `cost_sheet.json` and `cost_rider_by_hour.csv`: **22%** gross margin on `(GMV − Discount)`, **₹7.00** packaging/order, rider payouts of **₹58** (Night 00–03), **₹42** (Shoulder 04–05, 22–23), and **₹34** (Core Day 06–21), plus **₹2,300/store/night** across **16 night-enabled stores × 56 nights = ₹2,060,800** (4 night stores per city, including zero-order store-nights).

### 1. Margin Waterfall by IST Hour Band (Blended Post-Launch)

| Hour Band (IST) | Orders | AOV (GMV) | Avg Disc | Avg Fee | Net Rev | Rider | Pkg | Ref (22%) | CM1 / Ord | Fixed Store / Ord | **CM2 / Ord** |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Night (00–03)** | 29,343 | ₹475.08 | ₹10.84 | ₹11.58 | ₹113.71 | ₹58.00 | ₹7.00 | ₹2.84 | **₹45.87** | ₹70.23 | **−₹24.36** |
| **Shoulder (04–05, 22–23)** | 14,656 | ₹575.48 | ₹11.74 | ₹15.00 | ₹139.02 | ₹42.00 | ₹7.00 | ₹2.34 | **₹87.68** | ₹0.00 | **₹87.68** |
| **Core Day (06–21)** | 129,727 | ₹575.28 | ₹11.73 | ₹15.00 | ₹138.98 | ₹34.00 | ₹7.00 | ₹2.29 | **₹95.70** | ₹0.00 | **₹95.70** |

*Are night orders margin-positive?* **Variable margin (CM1) is positive (+₹45.87/order blended; +₹59.13/order paid control), but full night contribution margin (CM2) is negative (−₹24.36/order blended; −₹34.44 at 100% refund write-off)** once fixed overnight store costs (₹70.23/order) are included.

### 2. Margin by Hour Band × City (Blended Post-Launch)

| Hour Band (IST) | City | Orders | AOV (GMV) | CM1 / Ord | Fixed Store / Ord | **CM2 / Ord (22% Base)** |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Night (00–03) | Bengaluru | 10,070 | ₹477.32 | ₹46.47 | ₹51.16 | **−₹4.69** |
| Night (00–03) | Mumbai | 8,973 | ₹472.94 | ₹45.08 | ₹57.42 | **−₹12.34** |
| Night (00–03) | Gurugram | 5,239 | ₹471.39 | ₹44.85 | ₹98.34 | **−₹53.49** |
| Night (00–03) | Hyderabad | 5,061 | ₹478.21 | ₹47.12 | ₹101.80 | **−₹54.67** |
| Shoulder (04–05, 22–23) | Bengaluru | 4,957 | ₹570.44 | ₹86.48 | ₹0.00 | **₹86.48** |
| Shoulder (04–05, 22–23) | Gurugram | 2,611 | ₹575.90 | ₹88.24 | ₹0.00 | **₹88.24** |
| Shoulder (04–05, 22–23) | Hyderabad | 2,556 | ₹581.59 | ₹89.17 | ₹0.00 | **₹89.17** |
| Shoulder (04–05, 22–23) | Mumbai | 4,532 | ₹577.30 | ₹87.84 | ₹0.00 | **₹87.84** |
| Core Day (06–21) | Bengaluru | 43,722 | ₹574.87 | ₹95.60 | ₹0.00 | **₹95.60** |
| Core Day (06–21) | Gurugram | 23,159 | ₹577.67 | ₹96.15 | ₹0.00 | **₹96.15** |
| Core Day (06–21) | Hyderabad | 23,025 | ₹574.43 | ₹95.55 | ₹0.00 | **₹95.55** |
| Core Day (06–21) | Mumbai | 39,821 | ₹574.83 | ₹95.62 | ₹0.00 | **₹95.62** |

### 3. Pre-Registered Decision-Rule Cut (Section 4.3 — Paid Control Scaled to Full Population)

Because blended results mix paid and ₹0-delivery users, Section 4.3 evaluates **Continue / Modify / Shut Down** on control-arm night orders scaled by `1 / control_share` so 100% of fixed store costs are not loaded onto ~50% of customers:

| Scope (4 Stores/City) | Control Orders | Control Share | Scaled Orders | Paid CM1 / Ord | Scaled Fixed / Ord | Scaled CM2 (22% Base) | Scaled CM2 (100% Ref.) | Section 4.3 Verdict |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| Bengaluru | 4,731 | 0.4953 | 9,552.4 | ₹58.82 | ₹53.93 | **+₹4.88** | −₹5.80 | **Continue** *(Modify @ 100%)* |
| Mumbai | 4,067 | 0.4947 | 8,220.5 | ₹58.96 | ₹62.67 | **−₹3.71** | −₹14.26 | **Modify** |
| Hyderabad | 2,406 | 0.5003 | 4,809.4 | ₹61.10 | ₹107.12 | **−₹46.02** | −₹53.75 | **Modify** |
| Gurugram | 2,385 | 0.5046 | 4,726.7 | ₹58.06 | ₹109.00 | **−₹50.94** | −₹61.65 | **Modify** |
| **Overall (16 Stores)** | **13,589** | **0.4977** | **27,305.4** | **₹59.13** | **₹75.47** | **−₹16.34** | **−₹26.47** | **Modify** |

---

## M3 — The 12 Business Questions (Reconciled Answer Table)

All queries live in `sql/m3_12_questions.sql` (run sequentially after `sql/m1_clean.sql`).

| Q# | Business Question | Reconciled Answer | Query Reference |
| :---: | :--- | :--- | :--- |
| **Q1** | Delivered orders after cleaning (all 16 weeks) | **316,981** delivered orders | `sql/m3_12_questions.sql` — Q1 |
| **Q2** | Net GMV (GMV − refunds) by city since launch (ranked) | **1. Bengaluru:** ₹32,123,771.74 (Gross ₹32,768,928.70 − Ref ₹645,156.96)<br>**2. Mumbai:** ₹29,164,027.49 (Gross ₹29,750,190.00 − Ref ₹586,162.51)<br>**3. Gurugram:** ₹17,017,372.66 (Gross ₹17,351,666.92 − Ref ₹334,294.26)<br>**4. Hyderabad:** ₹16,815,852.52 (Gross ₹17,133,019.82 − Ref ₹317,167.30) | `sql/m3_12_questions.sql` — Q2 |
| **Q3** | Share of orders since launch that are night orders (%) | **16.89%** (`29,343` night / `173,726` total post-launch orders) | `sql/m3_12_questions.sql` — Q3 |
| **Q4** | Average order value (Gross GMV) for night vs. day since launch | **Night:** ₹475.08 (`29,343` orders) \| **Day:** ₹575.30 (`144,383` orders) | `sql/m3_12_questions.sql` — Q4 |
| **Q5** | On-time % (delivered within promised minutes) since launch | **Promised SLA:** Night **80.31%** (15-min promise) vs. Day **66.58%** (10-min promise)<br>**Like-for-like 10-min SLA:** Night **28.35%** vs. Day **66.58%** | `sql/m3_12_questions.sql` — Q5 |
| **Q6** | Contribution margin per order for night vs. day since launch | **Night:** CM1 **+₹45.87** − Fixed **₹70.23** = **CM2 −₹24.36** (22% base) \| **−₹34.44** (100% ref.)<br>**Day:** **+₹94.88** (22% base) \| **+₹86.76** (100% ref.) | `sql/m3_12_questions.sql` — Q6 |
| **Q7** | City with the most negative contribution margin per night order | **Hyderabad (−₹54.67/order)** (22% base; −₹63.64 @ 100% ref.).<br>All 4 cities blended CM2: Hyderabad −₹54.67, Gurugram −₹53.49, Mumbai −₹12.34, Bengaluru −₹4.69 | `sql/m3_12_questions.sql` — Q7 |
| **Q8** | Night repeat rate since launch (% of night customers with ≥2 night orders) | **85.72%** (`7,687` repeat / `8,968` total night customers) | `sql/m3_12_questions.sql` — Q8 |
| **Q9** | Refund rate (refunded GMV as % of gross GMV) since launch | **Night:** **2.72%** \| **Day:** **1.81%** | `sql/m3_12_questions.sql` — Q9 |
| **Q10** | Duplicate order rows removed | **3,702** rows (`1,133` exact full-row + `2,569` non-exact `(order_id, status)` duplicates) | `sql/m3_12_questions.sql` — Q10 |
| **Q11** | Raw rows with timestamps stamped in UTC | **102,224** raw rows (`source_system = 'legacy_pos'`) | `sql/m3_12_questions.sql` — Q11 |
| **Q12** | Night orders per assigned user (Free Delivery vs. Control) & % lift | **Free Delivery:** `0.7467` (`15,754` / `21,098`) vs. **Control:** `0.6501` (`13,589` / `20,902`) → **+14.85% lift** *(note: weekly lift decayed 87.9%, from +36.57% in Wk 9 to −0.03% in Wk 16)* | `sql/m3_12_questions.sql` — Q12 |
