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


## 6. Formulas
- Outcome model: Y = g(X) + error. Treatment model: D = m(X) + error.
- DML (partialling out): residuals rY = Y - g_hat(X) and rD = D - m_hat(X), estimated with 5-fold cross-fitting.
- Effect estimate: theta = sum(rD * rY) / sum(rD^2).
- Placebo test: fake treatment starts 2026-04-01 in the pre-treatment data, and theta should be close to 0.

## 7. Input and output files
| File | Role |
|---|---|
| outputs/week2_day5_final_modeling_panel.csv | Input: panel from Member 2 |
| outputs/day3_market_competitor_merged.csv | Input: competitor price (Week 1 merged data) |
| week2_confounders/outputs/dml_feature_matrix.csv | Output: confounder matrix (11,660 rows) |
| week2_confounders/reports/confounder_matrix_validation.csv | Output: Day 3 validation |
| week2_confounders/reports/confounder_balance_pre_period.csv | Output: balance table |
| week2_confounders/reports/dml_diagnostics.csv | Output: Day 4 diagnostics |

## 8. Results
- All matrix validation checks passed: no missing values, no duplicate keys, no forbidden variables, treatment never active before 2026-07-01.
- Missing marketing_spend (60 rows) was filled with the region median and flagged.
- Treated and control regions differ strongly before treatment: region_income_index (SMD about 3.06), demand_index (about 2.33), marketing_spend (about 0.70).
- Placebo test passed for both learners.

## 9. Limitations
1. **Poor overlap:** about 85% of rows have a propensity score outside 0.01 to 0.99, because only 2 regions (R01, R04) are treated and their region-level traits differ from the controls.
2. **Unstable estimate:** the effect differs a lot between ridge (about 3) and random forest (about 74), so DML results should be reported with caution.
3. Competitor price from the Week 2 panel is empty, so the Week 1 merged file was used instead.
4. Inventory pressure and competitor price could react to the treatment, which would break assumptions 2 and 4.
5. These numbers are diagnostics, not the final treatment effect.

