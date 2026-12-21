# AI Judgment Log — Zippto Night Owl

**Track:** India AI Open — Round 2 (Data Analyst)\
**Why this file exists:** Keeping honest notes on where AI helped me, how I double-checked it, and where it got things wrong so I had to step in and fix it.

---

## Day 1 — 21 December 2026 (Before touching the data CSVs)

I spent Day 1 just reading the files (`README.md`, `questions.md`, `cost_sheet.json`, `cost_rider_by_hour.csv`) and locking down my rules before writing any code.

### Where AI helped

* It pulled the details from the small docs and cost files into one neat summary so I didn't miss anything.
* It worked out the rough break-even math per order (at 22% margin and ₹0 delivery fee, a night order needs about ₹295 in cart value just to cover rider + packaging, before the ₹2,300/night store cost).
* It pointed out a few sneaky parts in the 12 questions, like converting UTC to IST *before* splitting Night vs. Day, and counting users who placed 0 orders in Q12.

### How I checked it

* I read the AI's plan carefully against `questions.md` and `cost_sheet.json` myself instead of blindly trusting it and jumping straight into Python.

### Where AI was wrong (and what I fixed)

1. **Jumping straight into coding**

   * *What happened:* Right at the start, AI gave me a full tech stack, a 5-day schedule, and a Python script before we had even opened `README.md`.
   * *My fix:* Told it to slow down and actually read the rules and cost sheet first.

2. **A messy cleaning rule for refunds**

   * *What happened:* AI wrote that the clean dataset should have "delivered orders only," and then also said to use negative refund rows from it for Net GMV and Refund Rate. That contradicts itself.
   * *My fix:* Split it into **two clean tables**: one for delivered orders only, and a separate one for valid refund rows linked by `order_id`.

3. **No clear decision rule (and then an unfair one)**

   * *What happened:* At first, AI didn't write down what numbers mean "Continue", "Modify", or "Shut Down". When I pushed it to add rules, it mixed paying users and free-delivery users together, forgot the case where an order loses money before fixed costs *but* could be fixed with a higher fee or minimum basket, and used vague words like "fatal novelty decay."
   * *My fix:* Made clear rules before looking at the data: judge each city using the **control (paying)** group's numbers (scaling volume up \~2x for the 50/50 split so store costs aren't dumped onto half the users), clearly define when a fix is realistic (break-even basket no higher than the 75th percentile of control night baskets — at least a quarter of them are already that large), and only keep free delivery if it actually makes more margin per user without dropping off over the weeks.

4. **Trying to claim too much from the experiment**

   * *What happened:* The experiment only waives the delivery fee—it doesn't block the control group from ordering at night. AI originally blurred the two together, forgot to check if users just pushed evening orders past midnight for free delivery, and added a noisy "loses significance" check for novelty.
   * *My fix:* Picked **one main metric** (night margin per assigned user, including users who ordered nothing), added **total all-hours margin per user** as a safety check for shifted orders, clearly noted that comparing night users vs. day users isn't a real experiment (they chose to order at night), and cleaned up the novelty check so random two-week noise doesn't fool it.

5. **Small missing checks**

   * *What happened:* It didn't write out the exact 56 post-launch nights (28 Sep – 22 Nov 2026) or add a check for any night orders accidentally showing up *before* launch (before 28 Sep).
   * *My fix:* Added both to my checklist before I open the data CSVs tomorrow.

---

<!-- Template for next days:

## Day X — DD December 2026 (What I worked on)

### Where AI helped

### How I checked it

### Where AI was wrong (and what I fixed)

\-->