# Decision Memo: Zippto Night Owl — Free Delivery A/B Test

**To:** Chief Financial Officer, Zippto  
**From:** Ponthala Hemesh Babu  
**Date:** December 23, 2026  
**Subject:** Do Not Ship Flat ₹0 Night Delivery — Test a Minimum-Order Threshold Instead

---

## Executive Decision

**Recommendation: No-Go on flat ₹0 night delivery (00:00–03:59 IST) with no order-value floor.**

Waiving the ₹25 night delivery fee generated a statistically significant **+14.85% lift in night orders per assigned user**, with no degradation in delivery speed or refund rates and no obvious daytime cannibalization signal. However, basket size stayed flat (~₹475 AOV), so the waived fee dropped **CM1 per order by ₹24.70** (₹59.13 to ₹34.43) and **reduced CM1 per assigned user by ₹12.73 (−33.1%)**—burning **₹261,129.63** across the treatment arm during the post-launch window.

To break even on contribution margin without growing basket size, flat free delivery would require **+71.7%** higher order volume—nearly five times the observed lift.

---

## Experiment Integrity & Methodology

* **Population:** 42,000 unique customers randomized in `experiment_assignment` (`customer_id` unique in both arms).
* **Assignment date:** All 42,000 users entered on `2026-09-28` (`min_dt = max_dt = 2026-09-28` for both arms), eliminating staggered-rollout skew.
* **Sample Ratio Mismatch (SRM):** Control **20,902 (49.77%)** vs. Free Delivery **21,098 (50.23%)**; $\chi^2 = 0.9147$, $p = 0.3389$ (passed `p >= 0.01`).
* **Analysis design:** Intent-to-Treat (ITT) using a `LEFT JOIN` from all assigned users to delivered post-launch night orders (`is_post_launch = TRUE`, `is_night = TRUE`, IST hours `0–3`), retaining zero-order users. Group comparisons use Welch's unequal-variance t-test.
* **Metric scope (CM1):** Fixed night store cost (₹2,300/store/night across 16 night-enabled stores) is excluded from the arm-to-arm comparison because stores are shared across both cohorts. Order-level variable contribution margin is defined as:

$$\text{CM1} = 0.22 \times (\text{GMV} - \text{Discount}) + \text{Delivery Fee} - \text{Rider Cost} - ₹7.00 - 0.22 \times \text{Refund GMV}$$

*(Base-case assumption: refunds claw back 22% goods margin once, while rider and packaging costs remain sunk.)*

---

## Overall Readout: Control vs. Free Delivery

| Metric | Control | Free Delivery | Difference | Test Result |
| :--- | :---: | :---: | :---: | :--- |
| Assigned users | 20,902 | 21,098 | +196 | SRM $\chi^2 = 0.9147,\; p = 0.3389$ |
| Post-launch night orders | 13,589 | 15,754 | +2,165 (+15.93% raw) | — |
| **Night orders / assigned user** | **0.6501** | **0.7467** | **+0.0966 (+14.85%)** | $t = 6.3914,\; p < 0.0001$ |
| **CM1 / assigned user** | **₹38.44** | **₹25.71** | **−₹12.73 (−33.1%)** | $t = -15.4759,\; p < 0.0001$ |
| **Aggregate arm CM1 delta** | — | — | **−₹261,129.63** | — |
| Average order value (gross GMV) | ₹474.54 | ₹475.54 | +₹1.00 | Flat |
| Average discount / order | ₹10.97 | ₹10.73 | −₹0.24 | Flat |
| Average delivery fee / order | ₹25.00 | ₹0.00 | −₹25.00 | Primary leak |
| Average night rider cost / order | ₹58.00 | ₹58.00 | ₹0.00 | Flat |
| CM1 / night order | ₹59.13 | ₹34.43 | −₹24.70 (−41.8%) | Fee loss |
| On-time delivery % | 80.26% | 80.36% | +0.10 pp | Guardrail held |
| Refund rate (% of gross GMV) | 2.73% | 2.70% | −0.03 pp | Guardrail held |
| Daytime orders / assigned user | 3.4213 | 3.4539 | +0.0326 (+0.95%) | No cannibalization signal* |
| Total orders / assigned user | 4.0714 | 4.2006 | +0.1292 (+3.17%) | — |

*\*Formal Welch's t-test on daytime orders/user is pending; observed delta is directionally positive rather than cannibalistic.*

---

## City-Level Night Order Economics

No city turned margin-positive or approached its required break-even lift.

| City | Night Orders (Ctl → Trt) | Raw Order Change | AOV (Ctl → Trt) | CM1 / Order (Ctl → Trt) | Break-Even Lift Needed | Est. Arm CM1 Diff* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bengaluru** | 4,731 → 5,339 | +12.85% | ₹473.65 → ₹480.58 | ₹58.82 → ₹35.53 (−₹23.29) | +65.6% | ~−₹88.6k |
| **Gurugram** | 2,385 → 2,854 | +19.66% | ₹470.52 → ₹472.12 | ₹58.06 → ₹33.82 (−₹24.24) | +71.7% | ~−₹42.0k |
| **Hyderabad** | 2,406 → 2,655 | +10.35% | ₹480.80 → ₹475.86 | ₹61.10 → ₹34.46 (−₹26.64) | +77.3% | ~−₹55.5k |
| **Mumbai** | 4,067 → 4,906 | +20.63% | ₹474.24 → ₹471.86 | ₹58.96 → ₹33.57 (−₹25.39) | +75.6% | ~−₹75.1k |

*\*Derived from `night_orders × rounded cm1_per_order` (city sums approximate −₹261.1k vs. exact total −₹261,129.63). Because `experiment_assignment` lacks a `city` column, city cuts reflect raw order-level economics rather than per-assigned-user ITT lift.*

---

## Why It Failed: Break-Even Math

* **Fee subsidy swamped volume growth:** Operations, discounts, and basket sizes stayed virtually unchanged. The entire −₹24.70 CM1/order drop tracks the waived ₹25.00 delivery fee directly. Because Zippto waived ₹25 on *all* treatment orders—including organic orders customers were already placing—incremental goods margin on +14.85% extra orders could not offset the loss.
* **Volume path to break-even:** $\frac{₹59.13}{₹34.43} - 1 = \mathbf{+71.7\%}$ night order lift (vs. **+14.85%** achieved).
* **Basket-size path to break-even:** At 22% goods margin, offsetting a waived ₹25 fee with zero extra volume requires $\frac{₹25}{0.22} = \mathbf{+₹113.64}$ in incremental undiscounted GMV per order—lifting the ~₹475 baseline to **~₹588+**.

---

## Recommended Next Step

Do **not** roll out unconditional ₹0 night delivery. Instead, sunset the flat free-delivery arm and test **conditional pricing mechanics** that protect CM1 per order:

1. **Minimum-order-value (MOV) threshold:** Test ₹0 delivery only on carts above ~₹599 (paired with a smaller fee tier below it) to see whether customers actually stretch baskets enough to fund the subsidy.
2. **Modest fee reduction vs. full waiver:** Test a smaller fee cut (e.g., ₹10–₹15 off instead of ₹25 off) to measure demand elasticity without giving away the entire ₹25 margin cushion.

*(In any follow-up test, log `city` inside `experiment_assignment` at randomization time so per-city ITT lift and significance can be evaluated cleanly.)*

---

## Scope & Limitations

* **Post-launch window only:** The −₹261,129.63 loss reflects the treatment arm during the experiment window (`>= 2026-09-28`, 56-night post-launch structure ending `2026-11-22`). Do not extrapolate this figure to full-platform annual burn without confirming total platform customer count outside the 42,000 assigned users and accounting for repeat/novelty decay.
* **Fixed store economics:** Night-enabled stores carry ₹2,300/store/night in fixed cost (16 stores × 56 nights = ₹2,060,800). Evaluating whether Night Owl *overall* covers fixed store cost is tracked separately from this A/B test.
* **Pending statistical check:** Daytime orders/user (+0.95%) shows no cannibalization directionally, but requires a Welch's t-test before claiming significance or null equivalence.
