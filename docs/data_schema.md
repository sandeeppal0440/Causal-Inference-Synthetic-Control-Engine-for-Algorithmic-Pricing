# Data schema (Day 1)

## transactions.csv (raw)
| column | type | rule |
|---|---|---|
| order_id | text | required, unique (first occurrence kept) |
| order_timestamp | datetime | must parse |
| market_id | text | required, must exist in market_attributes |
| category | text | required (this is the "product") |
| channel | text | app / web / partner |
| units | integer | > 0 |
| order_value_usd | number | >= 0 (0 allowed: free/promo order). Already the order total, do NOT multiply by units |
| discount_rate | number | between 0 and 1 |

## competitor_prices.csv (raw)
market_id, week_start, competitor, competitor_price_usd (> 0, missing allowed and kept), promo_flag, in_stock_rate (0-1 or missing).
Key (market_id, week_start, competitor) must be unique.

## market_attributes.csv (raw)
Needed for region and the list of valid market IDs.

## Added by the pipeline
region (from attributes), product (= category), date, week_start (Monday of the week), revenue_usd (= order_value_usd).

## Rejection reasons
missing_order_id, invalid_date, missing_market, missing_product, invalid_units, invalid_order_value,
invalid_discount, unknown_market, duplicate_order_id, non_positive_price, invalid_stock_rate, duplicate_key.

## Policy
Default: bad rows go to rejected_*.csv with the reason and the run continues. `--strict`: stop with an error.

## Known limits
transactions.csv is a 0.55% sample of all orders, so totals from it are estimates. Competitor gaps (~0.8%) are kept as missing, not filled.
