# Data ingestion - Day 1 (branch: feature/data-ingestion)

Loads regional transactions and competitor price telemetry, validates them, and saves clean data.

## Run
```powershell
pip install -r requirements.txt
python -m src.pipeline            # reads data/raw, writes data/processed
python -m src.pipeline --strict   # stop with an error on the first invalid row
python -m pytest -q tests
```
Put the raw files in `data/raw/`: `transactions.csv`, `competitor_prices.csv`, `market_attributes.csv`.

## Outputs (`data/processed/`)
validated_transactions.csv, validated_competitor_prices.csv, rejected_*.csv (bad rows + reason), validation_report.json

Details: `docs/data_schema.md`
