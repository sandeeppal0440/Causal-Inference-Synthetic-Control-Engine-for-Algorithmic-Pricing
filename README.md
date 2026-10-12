# Regional transaction ingestion (Day 1) - feature/data-ingestion

Loads regional transactions and competitor price telemetry (INR + USD), repairs what is safely repairable,
quarantines what is not, and writes clean data plus a report. Chunked: memory stays flat for big files.

## Run (PowerShell, from the folder that contains `src\`)
```powershell
pip install -r requirements.txt
python -m src.pipeline                       # reads data\raw, writes data\processed
python -m src.pipeline --strict              # stop with an error on the first bad row
python -m src.pipeline --raw-dir data\sample\raw --out-dir data\sample\processed   # tiny sample, runs in a second
python -m pytest -q tests                    # 14 tests
```
Outputs in `data\processed\`: validated_transactions.csv, rejected_transactions.csv, validated_competitor_prices.csv,
rejected_competitor_prices.csv, ingestion_report.json.

Docs: `docs\data_schema.md` (columns and rules), `docs\week1_plan.md` (structure and plan).
Regenerate the dataset: `python tools\generate_day1_dataset.py data\raw`  (then copy ground_truth / answer key to data\validation).
