\# DAG and Confounder Selection (Week 2, Member 3)



\## 1. Causal question

What is the effect of the \*\*Adaptive Dynamic Pricing v1\*\* treatment on \*\*revenue\*\*?



\- Outcome Y: `total\_revenue`

\- Treatment D: `treatment\_active` (treated region and inside 2026-07-01 to 2026-08-31)

\- Treated regions: R01, R04. Control candidates: R02, R03, R05, R06, R07, R08.



\## 2. Assumed DAG



```mermaid

flowchart LR

&#x20; Region\["Region traits (income, baseline demand)"] --> D\["Pricing treatment active"]

&#x20; Region --> Y\["Revenue"]

&#x20; Time\["Season, holiday, weekend, local event, weather"] --> D

&#x20; Time --> Y

&#x20; Mkt\["Marketing spend"] --> D

&#x20; Mkt --> Y

&#x20; Comp\["Competitor price"] --> D

&#x20; Comp --> Y

&#x20; Inv\["Inventory pressure"] --> D

&#x20; Inv --> Y

&#x20; Cat\["Product category"] --> Y

&#x20; D --> Price\["Own selling price"]

&#x20; Price --> Y

&#x20; D --> Y

```



\## 3. Variables to control for (confounders)



| Variable | Why it is a confounder |

|---|---|

| region\_income\_index | Treated regions were chosen differently and income drives revenue |

| demand\_index | Baseline demand differs between treated and control regions |

| marketing\_spend | Affects revenue and may differ by region |

| seasonality\_index, holiday\_flag, weekend\_flag | Calendar effects overlap with the treatment window |

| local\_event\_flag, weather\_index | Short-term demand shocks |

| competitor\_avg\_price | Dynamic pricing reacts to competitors, and competitors affect revenue |

| inventory\_pressure | Pricing reacts to stock, and stock affects sales (borderline, see limitations) |

| category (dummies) | Demand differs by product category |



\## 4. Variables NOT to control for



| Variable | Reason |

|---|---|

| average\_selling\_price, price\_gap\_vs\_competitor, relative\_price\_index | Mediators: the treatment works through price |

| treatment\_intensity | The treatment dose itself |

| network\_exposure | Spillover from treatment, so it is post-treatment |

| total\_units, transaction\_count, average\_revenue, treated\_revenue, control\_revenue, outcome | Built from the outcome, so they leak Y |



\## 5. Assumptions

1\. No unmeasured confounding after controlling for the variables in section 3.

2\. Confounders are measured before or independent of the treatment.

3\. Treated and control units overlap enough on confounders (checked on Day 4).

4\. Competitor price is not changed by the treatment (no competitor reaction).

5\. Control regions are not affected by treatment spillover.

