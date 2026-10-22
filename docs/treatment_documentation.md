\# Treatment and Intervention Documentation



\## 1. Overview



This document describes the treatment definition, treated markets, donor markets, intervention date, and analysis periods used in the Causal Inference and Synthetic Control Engine for Algorithmic Pricing project.



The purpose is to establish a consistent definition of the intervention so that pre-intervention market behavior can be compared with post-intervention behavior.



\## 2. Treated Markets



The following markets are designated as treated markets:



\* R01

\* R04



These markets are analyzed separately to evaluate changes in revenue associated with the pricing intervention.



\## 3. Donor Markets



The eligible donor markets are:



\* R02

\* R03

\* R05

\* R06

\* R07

\* R08



These markets serve as potential comparison markets for constructing synthetic controls.



R01 and R04 are excluded from the donor pool because both are treated markets. A treated market must not be used as a donor for the other treated market in this analysis.



\## 4. Intervention Date



The intervention date is defined as:



\*\*1 July 2026\*\*



The analysis separates observations into pre-intervention and post-intervention periods using this date.



\* Pre-intervention period: 1 January 2026 to 30 June 2026

\* Post-intervention period: 1 July 2026 to 31 August 2026



The intervention date is included in the post-intervention period.



\## 5. Analysis Period



The dataset covers 1 January 2026 to 31 August 2026.



The analysis uses daily market-level revenue to compare treated markets with their potential donor markets.



The pre-intervention period contains 181 calendar days, while the post-intervention period contains 62 calendar days.



\## 6. Treatment Definition



The treatment indicator identifies markets designated to receive the pricing intervention.



\* R01: Treated market

\* R04: Treated market

\* R02, R03, R05, R06, R07, R08: Potential donor markets



The intervention date determines when the post-intervention period begins.



The actual implementation of the pricing intervention should be verified against the project dataset or experiment configuration.



\## 7. Donor-Pool Considerations



Donor eligibility and donor suitability are different.



Eligibility checks establish whether a market has sufficient valid observations for analysis. Donor diagnostics and sensitivity analysis evaluate how well potential donor markets reproduce the treated market's pre-intervention revenue behavior.



The donor pool should be reviewed using pre-intervention fit metrics before selecting a final synthetic control.



\## 8. Limitations



The current treatment definition identifies the markets and dates used in the analysis. It does not, by itself, establish that the intervention caused a change in revenue.



Causal interpretation requires appropriate synthetic control construction, pre-intervention fit assessment, and evaluation of post-intervention outcomes.



\## 9. Summary



This document establishes the treatment configuration for the analysis:



\* Treated markets: R01 and R04

\* Potential donor markets: R02, R03, R05, R06, R07, and R08

\* Intervention date: 1 July 2026

\* Pre-intervention period: 1 January–30 June 2026

\* Post-intervention period: 1 July–31 August 2026



These definitions provide a consistent starting point for the synthetic control and causal impact analysis.



