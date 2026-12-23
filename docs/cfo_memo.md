# CFO Decision Memo: Zippto Night Owl & Free Delivery

**To:** Chief Financial Officer, Zippto | **From:** Ponthala Hemesh Babu | **Date:** December 23, 2026  
**Recommendation:** **MODIFY** Night Owl (consolidate stores) and **END** ₹0 night delivery immediately.

---

## The Decision

Applying our pre-agreed **Continue / Modify / Shut Down** framework: **keep Night Owl running, but fix the store footprint—and bring back the ₹25 night delivery fee.**

1. **Night Owl Program (12 AM – 4 AM): MODIFY, do not shut down.** Every paid night order makes healthy money before rent (~₹59/order), so the business model isn't broken. What's bleeding cash is keeping **16 dark stores** open overnight (**₹20.6 lakh** in fixed store costs over 8 weeks) when two cities have half the order volume. Keep **Bengaluru** at 4 stores, trim **Mumbai** (4 → 3), and consolidate **Hyderabad & Gurugram** (4 → 2 each).
2. **Free Night Delivery: STOP.** Waiving the ₹25 fee lost **₹2.61 lakh** in 8 weeks, dragged down full-day profit per customer, failed to attract new night shoppers, and saw its order boost fade to **zero by Week 16**.

---

## Three Facts That Settle the Debate

### 1. Night delivery loses money after store costs—because stores are half-empty, not because orders are unprofitable
Across all 29,343 night orders since launch, Zippto earns **+₹45.87/order** after rider, packaging, and refund costs—but **₹70.23/order** in overnight store overhead drags net night profit to **−₹24.36/order** (every city is negative on a blended basis). Looking strictly at **paid orders** (scaled to full customer volume so store costs aren't double-counted), the gap is purely store density:

| City (4 Night Stores Each) | Paid Margin / Order (Before Store Cost) | Store Cost / Order (At Paid Volume) | Net Night Profit / Order (Base) | Net Profit If Refunds Are 100% Loss | Action |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Bengaluru** | +₹58.82 | ₹53.93 | **+₹4.88** | −₹5.80 | **Continue*** |
| **Mumbai** | +₹58.96 | ₹62.67 | **−₹3.71** | −₹14.26 | **Modify** (4 → 3 stores) |
| **Hyderabad** | +₹61.10 | ₹107.12 | **−₹46.02** | −₹53.75 | **Modify** (4 → 2 stores) |
| **Gurugram** | +₹58.06 | ₹109.00 | **−₹50.94** | −₹61.65 | **Modify** (4 → 2 stores) |
| **Overall (16 Stores)** | **+₹59.13** | **₹75.47** | **−₹16.34** | **−₹26.47** | **Modify** |

*\*Bengaluru breaks even if refunded items cost us only our 22% margin, but turns negative if spoiled/refunded goods are a 100% write-off.*

### 2. Free delivery lost money both at night and across the full 24-hour day
In our 8-week test across 42,000 customers, basket sizes barely moved (₹475 vs. ₹476), so waiving the ₹25 delivery fee came straight out of per-order profit (**₹59.13 → ₹34.43**).
* **Night profit per customer** fell **33%** (**₹38.44 → ₹25.71**, down **₹12.73**; 95% confidence range: −₹14.35 to −₹11.12), dropping in all four cities and burning **₹2.61 lakh** in the free-delivery group.
* **Total 24-hour profit per customer** also fell (**₹362.12 → ₹354.37**, down **₹7.75**; 95% confidence range: −₹13.93 to −₹1.57). Daytime ordering did not grow enough to pay back the night subsidy.

### 3. Growth's "habit formation" lift vanished within 8 weeks—and an MOV promo won't fix it
Over 8 weeks, free-delivery users placed **+14.85%** more night orders, but **didn't bring in new night buyers** (21.5% vs. 21.2% tried night delivery—statistically flat). Worse, the extra orders were pure launch-week hype: weekly lift dropped **88%**, from **+37% in Week 9** down to **0% in Week 16** (failing our novelty check).  
Adding a minimum-order threshold isn't a silver bullet either: covering a ₹25 waiver needs ~**₹588+** baskets, yet half of paid night orders sit below **₹429** and only **23%** reach ₹599+. Cutting excess overnight store burn fixes far more than another promo.

---

## Key Risks & Next Step

* **Delivery speed when cutting stores:** Night looks faster than Day (**80% vs. 67% on-time**) only because Night promises **15 minutes** while Day promises **10 minutes**—on a 10-minute clock, Night is just **28%**. Closing 2 of 4 night stores in Hyderabad and Gurugram stretches rider distances and risks missing the 15-minute promise. **Pilot 4 → 2 stores in Hyderabad first for 4 weeks** with a strict 15-minute SLA stop-loss before rolling out to Gurugram and Mumbai.
* **Refund write-off check:** Night refunds run higher than Day (**2.7% vs. 1.8%**). Finance should verify actual salvage value on night refunds before keeping all 4 Bengaluru stores open.
* **Low churn risk from ending ₹0 delivery:** Because the promo's lift had already faded to zero by Week 16, turning off ₹0 delivery risks very little organic demand—though competitor promos could still pull price-sensitive users. Note that this test measured *free delivery*, not *shutting down night access*.

---
*Audit note: Randomization passed all pre-launch balance and 50/50 split checks (0 pre-launch night orders; city, order, and GMV balance all p > 0.49). Primary night profit, all-hours profit guardrail, and novelty decay are all statistically significant at α = 0.05 (confirmed via Welch t-tests and 5,000-resample bootstrap CIs in `sql/m4_experiment_readout.ipynb`).*
