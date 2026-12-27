# Zippto Night Owl: should midnight delivery continue?

**Keep night delivery, cut spare night stores, and charge the delivery fee again.**

[Live dashboard](https://zippto-night-owl-analysis-4qcbluatrba2rzef4s5tqh.streamlit.app/) · [CFO memo](docs/cfo_memo.md) · [Full report](docs/Zippto Night Owl  Executive & Technical Report.pdf)

## The question

Zippto, a quick-commerce grocery app, added midnight to 4 AM delivery in four cities and waived the delivery fee for half its users. Should night delivery continue, change, or stop?

## What the data says

Figures cover post-launch Weeks 9–16 (28 September to 22 November 2026). Paid night figures scale control-arm volume to full population so 100% of fixed store overhead isn't loaded onto half the user base.

| Finding | Result |
| :--- | :--- |
| Paid night order, before store cost (CM1) | +₹59.13 *(+₹45.87 blended)* |
| Paid night order, after store cost (CM2) | −₹16.34 *(−₹24.36 blended)* |
| Daytime order, all customers | +₹94.88 |
| Night profit per user, paid vs. free delivery | ₹38.44 vs. ₹25.71 *(−33.1%)* |
| All-hours profit per user, free vs. paid | −₹7.75 *(p = 0.014)* |
| Extra night orders from free delivery | +14.85% overall, −0.03% by Week 16 |
| Night on-time, 15-minute promise vs. 10-minute clock | 80.31% vs. 28.35% |

## Recommendation

1. **End free night delivery.** It burned **₹2.61 lakh** at night, lowered full-day profit per user (−₹7.75), failed to attract new night shoppers, and lost all order lift by Week 16.
2. **Trial 2 night stores instead of 4 in Hyderabad** for four weeks. Stop the trial if 15-minute on-time delivery drops.
3. **If the trial holds, reduce Gurugram to 2 and Mumbai to 3** (keeping Bengaluru at 4). Moving from 16 to 11 night stores saves **₹6.44 lakh** over 8 weeks and flips scaled night profit from **−₹16.34 to +₹7.24/order**.
4. **Check refund salvage first.** If refunded goods are a 100% write-off (instead of 22% margin loss), Bengaluru flips from +₹4.88 to −₹5.80 per order.

*Store reductions are a scenario: they assume orders shift to remaining city stores at the same ₹58 rider cost.*

## Run it

**Dashboard:**

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

**SQL pipeline (DuckDB, from repo root):**

```bash
duckdb zippto.duckdb < sql/m1_clean.sql
duckdb zippto.duckdb < sql/m3_12_questions.sql
```

## How it was built

DuckDB SQL for cleaning and analysis, Python (SciPy/pandas) for experiment tests, and Streamlit for the live dashboard.

| Step | File |
| :--- | :--- |
| Cleaning pipeline | [`sql/m1_clean.sql`](sql/m1_clean.sql) |
| The 12 business questions | [`sql/m3_12_questions.sql`](sql/m3_12_questions.sql) |
| Experiment analysis & CIs | [`sql/m4_experiment_readout.ipynb`](sql/m4_experiment_readout.ipynb) |
| Interactive dashboard | [`dashboard/app.py`](dashboard/app.py) |
| Decision rules (written Day 1) | [`docs/`](docs/) |
| How AI was used and checked | [`docs/ai-judgment-log.md`](docs/ai-judgment-log.md) |

Cleaning took 340,249 raw rows to 316,981 delivered orders and 10,005 refunds—removing 3,702 duplicates (1,133 exact, 2,569 non-exact), converting 102,224 UTC `legacy_pos` timestamps to IST, standardising city spellings, and excluding test and cancelled orders.

## Limits

* The experiment tested free delivery, not whether night delivery should exist.
* It ran for eight weeks, so longer-term habits are unknown.
* Profit means contribution margin: it excludes costs not listed in the cost sheet.
* The data is the synthetic competition dataset (India AI Open, Round 2); `ziptto_owl_dataset/` keeps the upstream archive spelling so relative paths stay consistent.
