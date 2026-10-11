"""Day 1 - read raw competitor pricing telemetry."""
import pandas as pd


def load_competitor_prices(path):
    return pd.read_csv(path, dtype={"market_id": "string", "competitor": "string"})
