# CFO Decision Memo: Zippto Night Owl — Free Delivery A/B Test

**To:** Chief Financial Officer, Zippto | **From:** Ponthala Hemesh Babu | **Date:** December 23, 2026  
**Subject:** No-Go on Flat ₹0 Night Delivery — Test Conditional Pricing Instead

---

## Decision

**Do not ship flat ₹0 night delivery (00:00–03:59 IST) with no minimum order.** Sunset the unconditional free-delivery arm and test a **minimum-order-value (MOV) threshold (~₹599)** or a **partial fee cut (₹10–₹15 off)** instead.

*Scope note: All figures reflect the post-launch experiment window (`>= 2026-09-28`, 56 nights through `2026-11-22`). Variable margin uses `CM1 = 0.22 × (GMV − Discount) + Delivery Fee − Rider Cost − ₹7.00 − 0.22 × Refund GMV`. Shared fixed night store cost (₹2,300/store/night × 16 stores = ₹2,060,800) is excluded from the arm-to-arm comparison.*

---

## Three Pieces of Evidence

1. **The test is valid and drove more orders — but destroyed contribution margin.**  
   All **42,000** assigned users entered on `2026-09-28` with a clean 50/50 split: **20,902** Control (49.77%) vs. **21,098** Free Delivery (50.23%; SRM χ² = 0.9147, p = 0.3389). Using an Intent-to-Treat `LEFT JOIN` (zero-order users retained), night orders/user rose from **0.6501 to 0.7467 (+14.85%**; Welch t = 6.3914, p < 0.0001). Yet CM1/user dropped from **₹38.44 to ₹25.71 (−₹12.73, −33.1%**; t = −15.4759, p < 0.0001), burning **₹261,129.63** across the treatment arm during the window.

2. **Flat basket sizes turned the waived ₹25 fee into pure leakage, while ops held steady.**  
   AOV barely moved (**₹474.54 → ₹475.54**), discounts stayed flat (**₹10.97 → ₹10.73**), night rider cost stayed at **₹58.00**, on-time delivery held (**80.26% → 80.36%**), and refund rate held (**2.73% → 2.70%**). CM1/order fell **₹24.70** (**₹59.13 → ₹34.43**, −41.8%) — tracking the waived **₹25.00** delivery fee given away on every order, including organic demand. At flat AOV, breaking even requires **+71.7%** more night orders (nearly 5× the observed lift); at flat volume and 22% goods margin, it requires **+₹113.64** in extra undiscounted GMV/order (~**₹588+** basket).

3. **Every city lost money, with no clear daytime cannibalization signal.**  
   Order-level night economics deteriorated across all four cities, leaving none close to break-even. Daytime orders/user moved from **3.4213 to 3.4539 (+0.95%)** and total orders/user from **4.0714 to 4.2006 (+3.17%)**, suggesting incremental night demand rather than shifted late-evening orders.

   | City | Night Orders (Ctl → Trt) | Raw Change | AOV (Ctl → Trt) | CM1/Order (Ctl → Trt) | Break-Even Lift | Est. Arm Diff* |
   | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
   | Bengaluru | 4,731 → 5,339 | +12.85% | ₹473.65 → ₹480.58 | ₹58.82 → ₹35.53 (−₹23.29) | +65.6% | ~−₹88.6k |
   | Gurugram | 2,385 → 2,854 | +19.66% | ₹470.52 → ₹472.12 | ₹58.06 → ₹33.82 (−₹24.24) | +71.7% | ~−₹42.0k |
   | Hyderabad | 2,406 → 2,655 | +10.35% | ₹480.80 → ₹475.86 | ₹61.10 → ₹34.46 (−₹26.64) | +77.3% | ~−₹55.5k |
   | Mumbai | 4,067 → 4,906 | +20.63% | ₹474.24 → ₹471.86 | ₹58.96 → ₹33.57 (−₹25.39) | +75.6% | ~−₹75.1k |

   *\*Approximated from `night_orders × rounded CM1/order` (~−₹261.1k total vs. exact −₹261,129.63). Raw order change overall is +15.93% vs. +14.85% user-normalized.*

---

## Risks

* **Business risks of this decision**
  * **Giving back demand:** Ending ₹0 delivery likely forfeits the **+14.85%** incremental night orders (2,165 raw extra orders in the treatment arm during the window).
  * **Competitive pressure & churn:** If rival apps subsidize unconditional ₹0 overnight delivery in the same metros, price-sensitive night customers may defect.
  * **Unmeasured retention upside:** A 56-night window cannot fully capture long-term habit or LTV gains — though funding habit formation at **−₹24.70/order** is unlikely to pay back without major repeat-rate lift.
  * **MOV friction:** A ~₹599 floor risks cart abandonment among small-basket impulse buyers, shifting the drop-off from margin to conversion.
* **Data & scope limits**
  * **No `city` in `experiment_assignment`:** City cuts reflect raw order-level economics rather than per-assigned-user ITT lift.
  * **Pending daytime t-test:** The +0.95% daytime bump has not yet been tested with Welch's t-test, so treat cannibalization as directionally absent rather than statistically proven.
  * **No platform-wide extrapolation:** Do not annualize **−₹261,129.63** without confirming total customer count outside the 42,000 assigned cohort and adjusting for novelty decay.

---

## Next Step

Run a follow-up A/B test comparing **control (₹25 fee)** against **(a) ₹0 delivery at ≥₹599 MOV** (reduced fee below threshold) and **(b) a flat ₹10–₹15 fee cut**, logging `city` directly inside `experiment_assignment` at randomization so per-city ITT lift and significance can be read cleanly.
