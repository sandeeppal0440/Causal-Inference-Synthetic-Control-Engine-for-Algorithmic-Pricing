from pathlib import Path
import os
import re
import sys
import pandas as pd


# --------------------------------------------------
# 1. PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

input_file = os.getenv(
    "INPUT_FILE",
    "outputs/week2_day2_pre_post_panel.csv"
)

INPUT_PATH = Path(input_file)

if not INPUT_PATH.is_absolute():
    INPUT_PATH = ROOT / INPUT_PATH

OUTPUT_DIR = ROOT / "outputs"
REPORT_DIR = ROOT / "reports"


# --------------------------------------------------
# 2. STANDARDIZE COLUMN NAMES
# --------------------------------------------------

def normalize_column(name):
    name = str(name).strip().lower()
    return re.sub(r"[^a-z0-9]+", "_", name).strip("_")


def standardize_columns(df):
    df.columns = [normalize_column(col) for col in df.columns]

    aliases = {
        "date": [
            "transaction_date",
            "quote_date",
            "event_date",
            "timestamp"
        ],
        "market_id": [
            "region_id",
            "market",
            "region",
            "region_name",
            "market_name"
        ],
        "product_id": [
            "product",
            "sku",
            "sku_id"
        ],
        "outcome": [
            "outcome_value",
            "revenue",
            "sales",
            "demand",
            "trip_count",
            "trips",
            "orders",
            "units_sold"
        ]
    }

    overrides = {
        "date": "DATE_COLUMN",
        "market_id": "MARKET_COLUMN",
        "product_id": "PRODUCT_COLUMN",
        "outcome": "OUTCOME_COLUMN"
    }

    for target, candidates in aliases.items():
        if target in df.columns:
            continue

        override = os.getenv(overrides[target])
        if override:
            candidates = [normalize_column(override)] + candidates

        for candidate in candidates:
            if candidate in df.columns:
                df = df.rename(columns={candidate: target})
                break

    return df


# --------------------------------------------------
# 3. LOAD THE DAY 2 MODELING PANEL
# --------------------------------------------------

def main():

    if not INPUT_PATH.exists():
        print(f"ERROR: Input file not found: {INPUT_PATH}")
        print("Run the Day 2 script first or set INPUT_FILE.")
        sys.exit(1)

    df = pd.read_csv(INPUT_PATH)

    if df.empty:
        print("ERROR: The input dataset contains no rows.")
        sys.exit(1)

    df = standardize_columns(df).reset_index(drop=True)

    required_columns = ["date", "market_id", "outcome"]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        print("ERROR: Required columns are missing:")
        print(missing_columns)
        print("Available columns:", list(df.columns))
        print(
            "If needed, configure DATE_COLUMN, MARKET_COLUMN "
            "or OUTCOME_COLUMN."
        )
        sys.exit(1)

    # Preserve the original CSV row number for issue investigation.
    df["source_row_number"] = df.index + 2

    # Record the original input-column profile.
    profile_rows = []

    for col in df.columns:
        if col == "source_row_number":
            continue

        profile_rows.append({
            "column_name": col,
            "data_type": str(df[col].dtype),
            "row_count": len(df),
            "missing_count": int(df[col].isna().sum()),
            "missing_pct": round(
                df[col].isna().mean() * 100, 2
            ),
            "unique_values": int(df[col].nunique(dropna=True))
        })

    input_profile = pd.DataFrame(profile_rows)


    # --------------------------------------------------
    # 4. VALIDATE DATES, MARKETS AND OUTCOME
    # --------------------------------------------------

    raw_date = df["date"].copy()
    date_text = raw_date.astype("string").str.strip()

    missing_date = raw_date.isna() | date_text.eq("")

    parsed_date = pd.to_datetime(
        raw_date,
        errors="coerce"
    )

    invalid_date = (~missing_date) & parsed_date.isna()

    # The panel is validated at daily date grain.
    df["date"] = parsed_date.dt.normalize()

    # Standardize market and product identifiers.
    for col in ["market_id", "product_id"]:
        if col in df.columns:
            df[col] = (
                df[col]
                .astype("string")
                .str.strip()
                .replace("", pd.NA)
            )

    missing_market = df["market_id"].isna()

    if "product_id" in df.columns:
        missing_product = df["product_id"].isna()
    else:
        missing_product = pd.Series(False, index=df.index)

    # Check whether the outcome is present and numeric.
    raw_outcome = df["outcome"].copy()
    outcome_text = raw_outcome.astype("string").str.strip()

    missing_outcome = (
        raw_outcome.isna() | outcome_text.eq("")
    )

    numeric_outcome = pd.to_numeric(
        raw_outcome,
        errors="coerce"
    )

    nonnumeric_outcome = (
        (~missing_outcome) & numeric_outcome.isna()
    )

    df["outcome"] = numeric_outcome


    # --------------------------------------------------
    # 5. RECORD DATA-QUALITY ISSUES
    # --------------------------------------------------

    issue_map = {
        idx: [] for idx in df.index
    }

    issue_records = []

    def add_issue(mask, code, description):

        mask = mask.fillna(False).astype(bool)

        for idx in df.index[mask]:

            issue_map[idx].append(code)

            record = {
                "source_row_number": int(
                    df.loc[idx, "source_row_number"]
                ),
                "issue_code": code,
                "issue_detail": description,
                "date": df.loc[idx, "date"],
                "market_id": df.loc[idx, "market_id"]
            }

            if "product_id" in df.columns:
                record["product_id"] = df.loc[idx, "product_id"]

            issue_records.append(record)

    add_issue(
        missing_date,
        "missing_date",
        "Date is missing."
    )

    add_issue(
        invalid_date,
        "invalid_date",
        "Date could not be parsed."
    )

    add_issue(
        missing_market,
        "missing_market_id",
        "Market or region ID is missing."
    )

    if "product_id" in df.columns:
        add_issue(
            missing_product,
            "missing_product_id",
            "Product ID is missing."
        )

    add_issue(
        missing_outcome,
        "missing_outcome",
        "Outcome value is missing."
    )

    add_issue(
        nonnumeric_outcome,
        "nonnumeric_outcome",
        "Outcome value is not numeric."
    )


    # --------------------------------------------------
    # 6. CHECK PRE/POST-TREATMENT PERIODS
    # --------------------------------------------------

    unassigned_period = pd.Series(
        False, index=df.index
    )

    if "period" in df.columns:

        df["period"] = (
            df["period"]
            .astype("string")
            .str.strip()
            .str.upper()
            .replace({
                "PRE_TREATMENT": "PRE",
                "POST_TREATMENT": "POST",
                "PRE-TREATMENT": "PRE",
                "POST-TREATMENT": "POST"
            })
        )

        valid_periods = {
            "PRE", "POST", "TREATMENT", "UNASSIGNED"
        }

        invalid_period = (
            df["period"].notna()
            & ~df["period"].isin(valid_periods)
        )

        unassigned_period = df["period"].eq("UNASSIGNED")

        add_issue(
            invalid_period,
            "invalid_period",
            "Unexpected treatment-period label."
        )

        add_issue(
            unassigned_period,
            "unassigned_period",
            "Confirm the approved intervention date and rerun Day 2."
        )

        if "days_from_intervention" in df.columns:

            days = pd.to_numeric(
                df["days_from_intervention"],
                errors="coerce"
            )

            bad_pre = (
                df["period"].eq("PRE")
                & days.notna()
                & days.ge(0)
            )

            bad_post = (
                df["period"].eq("POST")
                & days.notna()
                & days.lt(0)
            )

            add_issue(
                bad_pre,
                "pre_period_date_mismatch",
                "PRE row has days_from_intervention >= 0."
            )

            add_issue(
                bad_post,
                "post_period_date_mismatch",
                "POST row has days_from_intervention < 0."
            )


    # --------------------------------------------------
    # 7. DETECT DUPLICATE PANEL KEYS
    # --------------------------------------------------

    # Expected daily panel grain:
    # date + market_id + product_id, when product_id exists.

    key_columns = ["date", "market_id"]

    if "product_id" in df.columns:
        key_columns.append("product_id")

    complete_key = df[key_columns].notna().all(axis=1)

    duplicate_mask = pd.Series(
        False, index=df.index
    )

    duplicate_mask.loc[complete_key] = (
        df.loc[complete_key]
        .duplicated(
            subset=key_columns,
            keep=False
        )
    )

    add_issue(
        duplicate_mask,
        "duplicate_panel_key",
        "Duplicate date/market/product panel key."
    )


    # --------------------------------------------------
    # 8. VALIDATE THE TREATMENT FLAG
    # --------------------------------------------------

    def binary_values(series):

        text_values = (
            series.astype("string")
            .str.strip()
            .str.lower()
        )

        mapped = text_values.map({
            "true": 1,
            "false": 0,
            "yes": 1,
            "no": 0,
            "y": 1,
            "n": 0,
            "1": 1,
            "0": 0
        })

        numeric = pd.to_numeric(
            series,
            errors="coerce"
        )

        numeric = numeric.where(
            numeric.isin([0, 1])
        )

        return numeric.fillna(mapped)

    if all(
        col in df.columns
        for col in [
            "is_treated_market",
            "post_treatment",
            "treatment"
        ]
    ):

        treated = binary_values(
            df["is_treated_market"]
        )

        post = binary_values(
            df["post_treatment"]
        )

        treatment = binary_values(
            df["treatment"]
        )

        checkable = (
            treated.notna()
            & post.notna()
            & treatment.notna()
        )

        mismatch = (
            checkable
            & (treatment != treated * post)
        )

        add_issue(
            mismatch,
            "treatment_flag_mismatch",
            "Treatment should equal treated-market flag "
            "multiplied by post-treatment flag."
        )


    # --------------------------------------------------
    # 9. ADD QUALITY STATUS TO EACH ROW
    # --------------------------------------------------

    df["quality_issues"] = [
        "; ".join(issue_map[idx])
        for idx in df.index
    ]

    df["quality_status"] = [
        "REVIEW" if issue_map[idx] else "PASS"
        for idx in df.index
    ]

    issue_columns = [
        "source_row_number",
        "issue_code",
        "issue_detail",
        "date",
        "market_id"
    ]

    if "product_id" in df.columns:
        issue_columns.append("product_id")

    issues_df = pd.DataFrame(
        issue_records,
        columns=issue_columns
    )

    duplicate_df = df.loc[duplicate_mask].copy()


    # --------------------------------------------------
    # 10. MARKET AND DATE COVERAGE REPORT
    # --------------------------------------------------

    coverage = (
        df.groupby("market_id", dropna=False)
        .agg(
            row_count=("market_id", "size"),
            first_date=("date", "min"),
            last_date=("date", "max"),
            unique_dates=("date", "nunique"),
            missing_outcome_rows=(
                "outcome",
                lambda values: int(values.isna().sum())
            )
        )
        .reset_index()
    )

    if "period" in df.columns:

        period_coverage = (
            df.groupby("market_id", dropna=False)["period"]
            .agg(
                lambda values: ", ".join(
                    sorted(set(values.dropna().astype(str)))
                )
            )
            .reset_index(name="period_values")
        )

        coverage = coverage.merge(
            period_coverage,
            on="market_id",
            how="left"
        )


    # --------------------------------------------------
    # 11. OUTCOME SUMMARY
    # --------------------------------------------------

    group_columns = [
        col for col in [
            "period",
            "is_treated_market",
            "treatment"
        ]
        if col in df.columns
    ]

    if group_columns:

        outcome_summary = (
            df.groupby(
                group_columns,
                dropna=False
            )["outcome"]
            .agg(
                observations="count",
                mean="mean",
                median="median",
                std="std",
                minimum="min",
                maximum="max"
            )
            .reset_index()
        )

    else:

        outcome_summary = pd.DataFrame([{
            "observations": int(df["outcome"].count()),
            "mean": df["outcome"].mean(),
            "median": df["outcome"].median(),
            "std": df["outcome"].std(),
            "minimum": df["outcome"].min(),
            "maximum": df["outcome"].max()
        }])


    # --------------------------------------------------
    # 12. CREATE THE QUALITY SUMMARY
    # --------------------------------------------------

    unassigned_count = (
        int(unassigned_period.sum())
        if "period" in df.columns
        else 0
    )

    rows_with_issues = int(
        (df["quality_status"] == "REVIEW").sum()
    )

    summary_rows = [
        ("input_file", str(INPUT_PATH)),
        ("total_rows", len(df)),
        ("total_input_columns", len(input_profile)),
        ("rows_with_issues", rows_with_issues),
        ("total_issue_records", len(issues_df)),
        ("missing_date_rows", int(missing_date.sum())),
        ("invalid_date_rows", int(invalid_date.sum())),
        ("missing_market_id_rows", int(df["market_id"].isna().sum())),
        ("missing_outcome_rows", int(missing_outcome.sum())),
        ("nonnumeric_outcome_rows", int(nonnumeric_outcome.sum())),
        ("duplicate_panel_rows", int(duplicate_mask.sum())),
        ("unassigned_period_rows", unassigned_count),
        (
            "overall_status",
            "PASS" if len(issues_df) == 0 else "REVIEW REQUIRED"
        )
    ]

    quality_summary = pd.DataFrame(
        summary_rows,
        columns=["metric", "value"]
    )


    # --------------------------------------------------
    # 13. SAVE OUTPUTS AND REPORTS
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Row-level files: review locally; do not automatically delete rows.
    df.to_csv(
        OUTPUT_DIR / "week2_day3_modeling_panel_quality_audited.csv",
        index=False
    )

    issues_df.to_csv(
        OUTPUT_DIR / "week2_day3_panel_quality_issues.csv",
        index=False
    )

    duplicate_df.to_csv(
        OUTPUT_DIR / "week2_day3_duplicate_panel_keys.csv",
        index=False
    )

    # Summary reports.
    quality_summary.to_csv(
        REPORT_DIR / "week2_day3_panel_quality_summary.csv",
        index=False
    )

    input_profile.to_csv(
        REPORT_DIR / "week2_day3_input_column_profile.csv",
        index=False
    )

    coverage.to_csv(
        REPORT_DIR / "week2_day3_market_date_coverage.csv",
        index=False
    )

    outcome_summary.to_csv(
        REPORT_DIR / "week2_day3_outcome_summary.csv",
        index=False
    )

    # Create a readable Markdown report.
    report_lines = [
        "# Week 2 Day 3 — Modeling Panel Quality Report",
        "",
        "- **Member:** Sandeep Pal (Member 2)",
        f"- **Input:** `{INPUT_PATH}`",
        f"- **Total rows:** {len(df)}",
        f"- **Rows requiring review:** {rows_with_issues}",
        f"- **Duplicate panel rows:** {int(duplicate_mask.sum())}",
        f"- **Overall status:** "
        f"{'PASS' if len(issues_df) == 0 else 'REVIEW REQUIRED'}",
        "",
        "## Quality summary",
        "",
        "| Metric | Value |",
        "|---|---:|"
    ]

    for metric, value in summary_rows:
        report_lines.append(f"| {metric} | {value} |")

    report_lines.extend([
        "",
        "## Notes",
        "",
        "- Duplicate records are reported, not automatically deleted.",
        "- Review row-level issues before causal modeling.",
        "- If periods are UNASSIGNED, confirm treatment configuration "
        "with the team, rerun Day 2, and rerun this audit.",
        "- Do not commit row-level data files unless the team approves.",
        ""
    ])

    report_path = (
        REPORT_DIR / "week2_day3_panel_quality_report.md"
    )

    report_path.write_text(
        "\n".join(report_lines),
        encoding="utf-8"
    )

    print("\nDay 3 panel-quality audit completed.")
    print("Rows checked:", len(df))
    print("Rows requiring review:", rows_with_issues)
    print("Duplicate panel rows:", int(duplicate_mask.sum()))
    print(
        "Overall status:",
        "PASS" if len(issues_df) == 0 else "REVIEW REQUIRED"
    )
    print("Read the report:", report_path)


if __name__ == "__main__":
    main()