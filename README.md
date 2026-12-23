# Zippto Night Owl — Unit Economics & Free-Delivery Experiment Analysis

End-to-end operational analytics, unit-economics modeling, and Intent-to-Treat (ITT) A/B experiment readout evaluating Zippto's midnight-to-4:00 AM (**00:00–03:59 IST**) delivery program across four Indian metros (**Bengaluru, Mumbai, Gurugram, Hyderabad**).

---

## Executive Verdict

Applying our pre-registered Day 1 decision framework (**Continue / Modify / Shut Down** + **Free-Delivery Overlay**):

1. **Night Owl Program (00:00–03:59 IST) — MODIFY (Consolidate Stores, Do Not Shut Down):**  
   Paid night orders generate healthy variable margin (**+₹59.13 CM1/order**; **+₹45.87** blended), ruling out a shutdown. Losses come from fixed overnight store overhead (**16 night stores × 56 nights × ₹2,300 = ₹2,060,800**), which drags blended Night CM2 to **−₹24.36/order** (`−₹34.44` at 100% refund write-off) and scaled paid-control CM2 to **−₹16.34/order** (`−₹26.47` at 100%).  
   * **Action:** Keep **Bengaluru** at 4 stores (pending refund-salvage audit), trim **Mumbai** (4 → 3), and pilot **4 → 2 night stores in Hyderabad** for 4 weeks with a 15-minute SLA guardrail before consolidating **Gurugram** (4 → 2).
2. **Unconditional ₹0 Night Delivery — SUNSET Immediately (Revert to ₹25 Fee):**  
   Free delivery failed all three pre-registered overlay gates: Night CM1/user dropped **−33.1%**, the All-Hours CM1/user guardrail turned negative, and the headline +14.85% order lift **decayed 87.9% to zero by Week 16**.

---

## Key Verified Metrics (Post-Launch: Weeks 9–16, `2026-09-28` to `2026-11-22`)

| Dimension | Metric | Verified Result |
| :--- | :--- | :--- |
| **Data Audit (M1)** | Raw → Clean Delivered / Refunds | `340,249` raw → `3,702` duplicates removed (`1,133` exact + `2,569` non-exact) → **`316,981`** delivered, **`10,005`** refunds (`8,661` cancelled & `900` test excluded; `102,224` UTC rows fixed; `0` pre-launch night orders) |
| **Night Economics (M2/M3)** | Blended Night CM1 vs. CM2 | CM1 **+₹45.87/order** − Fixed **₹70.23/order** = **CM2 −₹24.36/order** (`−₹34.44` @ 100% refund write-off; all 4 cities blended CM2 negative) |
| **Scaled Control CM2 (§4.3)** | City-Level Viability (22% Base / 100% Ref.) | **Bengaluru** +₹4.88 / −₹5.80 *(Continue\*)* · **Mumbai** −₹3.71 / −₹14.26 *(Modify)* · **Hyderabad** −₹46.02 / −₹53.75 *(Modify)* · **Gurugram** −₹50.94 / −₹61.65 *(Modify)* |
| **SLA Reality (Q5)** | Promised vs. Like-for-Like 10-Min On-Time | Promised: Night **80.31%** (15m) vs. Day **66.58%** (10m) · Like-for-like 10m: Night **28.35%** vs. Day **66.58%** |
| **Experiment Integrity (M4)** | 42,000 Assigned Users (`20,902` Ctl / `21,098` Trt) | SRM $\chi^2 = 0.9147$ ($p = 0.3389$); Weeks 1–8 balance clean (orders $p = 0.8257$, GMV $p = 0.5337$, city mix $p = 0.4925$) |
| **Primary Metric (M4)** | Night CM1 / Assigned User (ITT) | **₹38.44 → ₹25.71 (−₹12.73, −33.1%)**, $p < 0.0001$, Welch 95% CI `[−₹14.35, −₹11.12]`, 5k bootstrap `[−₹14.30, −₹11.15]` (**−₹261,129.63** arm burn) |
| **Guardrail (M4)** | All-Hours CM1 / Assigned User (ITT) | **₹362.12 → ₹354.37 (−₹7.75)**, $p = 0.0140$, Welch 95% CI `[−₹13.93, −₹1.57]`, bootstrap `[−₹13.92, −₹1.69]` (daytime orders flat, $p = 0.2752$) |
| **Demand & Novelty (M4)** | Night Orders / User & Weekly Decay | 8-week lift **0.6501 → 0.7467 (+14.85%**, $p < 0.0001$); conversion flat (**21.18% → 21.53%**, $p = 0.3773$); weekly lift decayed **87.9%** from **+36.57% (Wk 9)** to **−0.03% (Wk 16)** ($p < 0.0001$) |
| **Basket Distribution** | Control Night GMV Percentiles | Median **₹428.68**, P75 **₹582.42** (`₹570.60` net of discount); only **23.12%** of orders `≥ ₹599` (`36.79% ≥ ₹499`) |

---

## Repository Structure

```text
zippto-night-owl-analysis/
├── README.md
├── .gitignore
├── docs/
│   ├── Zippto_Night_Owl_Day1_Findings-v3.docx  # Pre-registered Day 1 spec & decision rules
│   ├── m1_m2_m3_report.md                      # Reconciled M1 audit, M2 waterfall & M3 12-Q answer table
│   ├── cfo_memo.md                             # M6: One-page executive decision memo
│   └── ai-judgment-log.md                      # M7: Continuous AI verification & error log
├── sql/
│   ├── m1_clean.sql                            # M1: Deterministic DuckDB cleaning pipeline
│   ├── m3_12_questions.sql                     # M3: 12 business queries (+ 10m SLA & 100% refund sensitivity)
│   └── m4_experiment_readout.ipynb             # M4: Full ITT readout, CIs, novelty decay & basket percentiles
└── ziptto_owl_dataset/                         # Synthetic competition CSVs (v1.1, 39.4 MB uncompressed)
