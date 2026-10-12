# Data schema - Day 1 (regional transaction ingestion)

All money is stored in BOTH currencies. **INR is the source of truth** (the local currency of the markets);
USD is derived with the daily rate in `fx_rates.csv`:  `price_usd = price_inr / fx_inr_per_usd`.
The USD columns exist for easier understanding / reporting. The causal analysis should use INR.
FX path is simulated (about 84 INR/USD in Oct 2024 rising to about 96.5 by mid-2026), not official rates.

## transactions.csv (raw, one row per order line, 709,864 rows)
| column | example | meaning / rule |
|---|---|---|
| transaction_id | TXN000012345 | required, unique (first occurrence kept) |
| date | 2025-03-14 | ISO yyyy-mm-dd. A few rows use dd/mm/yyyy (repaired). Must be 2024-01-01 .. 2026-12-31 |
| order_time | 13:22:41 | HH:MM:SS |
| region | Mangaluru | city market. Raw file has aliases / case / spaces (Mangalore, " BENGALURU ") -> standardised |
| product_id, product | P003, Tea Powder 500g | must exist in product_master |
| channel | app / web / store_pickup | |
| payment_method | UPI / Card / COD / Wallet / NetBanking | |
| customer_id | C00-01234 | pseudonymous customer |
| list_price_inr | 260 | price before discount (whole rupees) |
| discount_pct | 10 | 0-100 |
| price_inr | 234.00 | unit price actually paid = list x (1 - discount). >= 0 (0 = free sample, kept with a warning) |
| quantity | 2 | integer > 0 |
| revenue_inr | 468.00 | = price_inr x quantity (already the line total, do NOT multiply again) |
| fx_inr_per_usd | 86.3100 | INR per 1 USD on that date |
| price_usd | 2.7108 | = price_inr / fx |
| revenue_usd | 5.42 | = revenue_inr / fx |

## competitor_prices.csv (raw, weekly Monday, 60,024 rows)
date, region, product_id, competitor (A/B/C), competitor_price_inr, competitor_price_usd, fx_inr_per_usd, promo_flag, in_stock_rate.
Gaps in price (~1%) and stock rate (~0.4%) are real scraper gaps: KEPT as missing, never invented.
Key (date, region, product_id, competitor) must be unique; price must be > 0 when present.

## Reference tables
market_master.csv (region, state, zone, tier, population, income_index, urbanization_pct, competitor_density, aliases),
product_master.csv (product_id, product, category, reference_price_inr), fx_rates.csv (date, inr_per_usd).

## Project files used LATER (not by Day 1)
treatment_config.csv: which regions are treated (5), launch date 2026-04-01, neighbours (4) -> Day 3.
validation/ground_truth_validation_only.csv: expected counterfactual revenue -> Week 3 validation ONLY, never a feature.
validation/data_quality_issues_key.csv: which rows were corrupted and the expected action -> tests only.

## What the pipeline does with a row
| Action | Reasons |
|---|---|
| REPAIR (row kept, change recorded in `data_quality_flags`) | region_name (alias/case/space -> canonical), date_format (dd/mm/yyyy), price_format ("Rs. 1,299.00"), missing_price (= revenue / quantity) |
| REJECT (row goes to rejected_*.csv with reason) | invalid_date, date_out_of_range, missing_region, unknown_region, unknown_product, invalid_quantity, invalid_price, missing_price_and_revenue, invalid_discount, invalid_fx_rate, revenue_mismatch, usd_inr_mismatch, duplicate_transaction_id |
| KEEP + WARN | zero_price_kept (free sample), competitor price / stock-rate gaps |

Output `validated_transactions.csv` adds: state, category, data_quality_flags, _source_row (row number in raw file).
