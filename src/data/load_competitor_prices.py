"""Day 1 - read raw competitor pricing telemetry as text."""
import pandas as pd


def load_competitor_prices(path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.insert(0, "_source_row", range(1, len(df) + 1))
    return df
