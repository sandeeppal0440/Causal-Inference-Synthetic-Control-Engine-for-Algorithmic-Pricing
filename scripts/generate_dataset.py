from pathlib import Path

import numpy as np
import pandas as pd


# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Output location
OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "raw" / "regional_transactions.csv"
)

# Fixed seed makes the dataset reproducible
rng = np.random.default_rng(42)

NUM_TRANSACTIONS = 5000

regions = {
    "Mangalore": 1.00,
    "Bangalore": 1.12,
    "Mysore": 0.95,
    "Hubli": 0.90,
    "Chennai": 1.15,
    "Hyderabad": 1.10,
}

products = {
    "P001": 100.00,
    "P002": 250.00,
    "P003": 500.00,
    "P004": 750.00,
    "P005": 1200.00,
}

region_names = list(regions)
product_names = list(products)

dates = pd.date_range(
    start="2025-01-01",
    end="2025-06-30",
    freq="D",
)

records = []

for i in range(1, NUM_TRANSACTIONS + 1):
    region = rng.choice(region_names)
    product = rng.choice(product_names)
    date = rng.choice(dates)

    base_price = products[product] * regions[region]

    # Simulate small variations in selling prices.
    price = round(
        base_price * rng.uniform(0.95, 1.05),
        2,
    )

    # Simulate competitor pricing.
    competitor_price = round(
        base_price * rng.uniform(0.92, 1.08),
        2,
    )

    # Simulate demand and quantity sold.
    quantity = int(rng.integers(1, 21))

    # Revenue is calculated from price and quantity.
    revenue = round(price * quantity, 2)

    records.append(
        {
            "transaction_id": f"TXN{i:06d}",
            "date": pd.Timestamp(date).strftime("%Y-%m-%d"),
            "region": region,
            "product": product,
            "price": price,
            "quantity": quantity,
            "revenue": revenue,
            "competitor_price": competitor_price,
        }
    )


df = pd.DataFrame(records)

# Ensure output directory exists.
OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True,
)

df.to_csv(
    OUTPUT_FILE,
    index=False,
)

print("Dataset generated successfully.")
print(f"Output: {OUTPUT_FILE}")
print(f"Total records: {len(df)}")
print("\nSample records:")
print(df.head())

print("\nColumns:")
print(df.columns.tolist())