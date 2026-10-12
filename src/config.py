"""Every tunable in one place (no magic numbers in the logic)."""
DATE_MIN = "2024-01-01"            # transactions outside this window are rejected
DATE_MAX = "2026-12-31"
REVENUE_TOLERANCE_INR = 0.50       # |revenue - price*quantity| allowed (rounding)
USD_TOLERANCE = 0.01               # |price_usd - price_inr/fx| allowed
DISCOUNT_RANGE = (0, 100)          # percent
CHUNKSIZE = 100_000                # rows per chunk: memory stays flat however big the file is

TX_REQUIRED = ["transaction_id", "date", "order_time", "region", "product_id", "product", "channel",
               "payment_method", "customer_id", "list_price_inr", "discount_pct", "price_inr", "quantity",
               "revenue_inr", "fx_inr_per_usd", "price_usd", "revenue_usd"]
COMP_REQUIRED = ["date", "region", "product_id", "competitor", "competitor_price_inr",
                 "competitor_price_usd", "fx_inr_per_usd", "promo_flag", "in_stock_rate"]
MARKET_REQUIRED = ["region", "state", "aliases"]
PRODUCT_REQUIRED = ["product_id", "product", "category"]
