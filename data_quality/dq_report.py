from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = Path(__file__).resolve().parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)

# Dataset settings: file, ID column, date column, numeric columns to check
DATASETS = {
    "regional_transactions": {
        "file": "regional_transactions.csv",
        "id": "transaction_id",
        "date": "transaction_date",
        "positive": ["units", "selling_price", "list_price", "revenue"],
        "outliers": ["units", "selling_price", "revenue"],
    },
    "competitor_pricing": {
        "file": "competitor_pricing.csv",
        "id": "quote_id",
        "date": "quote_date",
        "positive": ["competitor_price"],
        "outliers": ["competitor_price"],
    },
}


def count_outliers_iqr(series):
    """Outliers using the IQR rule: below Q1-1.5*IQR or above Q3+1.5*IQR."""
    s = pd.to_numeric(series, errors="coerce").dropna()
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    return int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())


def build_report(name, cfg):
    df = pd.read_csv(ROOT / cfg["file"])
    rows = len(df)
    result = []

    def add(check, column, count):
        pct = round(count / rows * 100, 2) if rows else 0
        result.append({"dataset": name, "check": check, "column": column,
                       "count": int(count), "percent": pct})

    # 1. Missing values (count and %) for every column that has any
    for col, n in df.isna().sum().items():
        if n > 0:
            add("missing_values", col, n)

    # 2. Duplicates
    add("duplicate_rows", "ALL", df.duplicated().sum())
    add("duplicate_ids", cfg["id"], df[cfg["id"]].duplicated().sum())

    # 3. Invalid values
    dates = pd.to_datetime(df[cfg["date"]], errors="coerce")
    add("invalid_dates", cfg["date"], dates.isna().sum())
    for col in cfg["positive"]:
        vals = pd.to_numeric(df[col], errors="coerce")
        add("zero_or_negative", col, (vals <= 0).sum())

    # 4. Outliers
    for col in cfg["outliers"]:
        add("outliers_iqr", col, count_outliers_iqr(df[col]))

    return rows, result


if __name__ == "__main__":
    all_results, summary = [], []
    for name, cfg in DATASETS.items():
        rows, res = build_report(name, cfg)
        all_results += res
        summary.append((name, rows))

    report = pd.DataFrame(all_results)
    report.to_csv(REPORT_DIR / "dq_report.csv", index=False)

    with open(REPORT_DIR / "dq_report.md", "w", encoding="utf-8") as f:
        f.write("# Data Quality Report - Week 1\n\n")
        for name, rows in summary:
            f.write(f"## {name} ({rows:,} rows)\n\n")
            f.write("| Check | Column | Count | Percent |\n|---|---|---|---|\n")
            for r in report[report.dataset == name].itertuples():
                f.write(f"| {r.check} | {r.column} | {r.count} | {r.percent}% |\n")
            f.write("\n")

    print(report.to_string(index=False))
    print("\nSaved: data_quality/reports/dq_report.csv and dq_report.md")