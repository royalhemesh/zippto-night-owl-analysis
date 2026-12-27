# Zippto Night Owl: should midnight delivery continue?

**Keep night delivery, cut spare night stores, and charge the delivery fee again.**

**Live dashboard:** PASTE-YOUR-STREAMLIT-LINK · [CFO memo](docs/cfo_memo.md) · [Full report](docs/m1_m2_m3_report.md)

## The question

Zippto, a quick-commerce grocery app, added midnight to 4 AM delivery in four cities and waived the delivery fee for half its users. Should night delivery continue, change or stop?

## What the data says

Figures cover 28 September to 22 November 2026.

| Finding | Result |
| :--- | :--- |
| Paid night order, before store cost | +₹59.13 |
| Paid night order, after store cost | −₹16.34 |
| Daytime order, all customers | +₹94.88 |
| Night profit per user, paid vs free delivery | ₹38.44 vs ₹25.71 |
| Extra night orders from free delivery | +14.85% overall, −0.03% by week 16 |
| Night on-time, 15-minute promise vs 10-minute clock | 80.31% vs 28.35% |

## Recommendation

1. **End free night delivery.** It lowered profit at night and across the full day.
2. **Trial 2 night stores instead of 4 in Hyderabad** for four weeks. Stop if on-time delivery drops.
3. **If the trial holds, reduce Gurugram to 2 and Mumbai to 3.** Keep Bengaluru at 4.
4. **Check refund salvage first.** If refunded goods are a total loss, Bengaluru goes from +₹4.88 to −₹5.80 per order.

Store reductions are a scenario: they assume orders move to the remaining stores at the same rider cost.

## Run it

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

## How it was built

DuckDB SQL for cleaning and analysis, Python for the experiment tests, Streamlit for the dashboard.

| Step | File |
| :--- | :--- |
| Cleaning | [`sql/m1_clean.sql`](sql/m1_clean.sql) |
| The 12 business questions | [`sql/m3_12_questions.sql`](sql/m3_12_questions.sql) |
| Experiment analysis | [`sql/m4_experiment_readout.ipynb`](sql/m4_experiment_readout.ipynb) |
| Dashboard | [`dashboard/app.py`](dashboard/app.py) |
| Decision rules, written on day 1 | [`docs/`](docs/) |
| How AI was used and checked | [`docs/ai-judgment-log.md`](docs/ai-judgment-log.md) |

Cleaning took 340,249 raw rows to 316,981 delivered orders and 10,005 refunds. It removed 3,702 duplicates, converted UTC times to IST, standardised city names and excluded test and cancelled orders.

## Limits

- The experiment tested free delivery, not whether night delivery should exist.
- It ran for eight weeks, so longer-term habits are unknown.
- Profit means contribution margin: it excludes costs not listed in the cost sheet.
- The data is the synthetic competition dataset (India AI Open, Round 2).
