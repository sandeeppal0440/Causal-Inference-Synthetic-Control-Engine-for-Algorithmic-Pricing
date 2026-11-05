import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# 1. DEFAULT INPUT FILES
# ---------------------------------------------------------

DEFAULT_INPUTS = {
    "context": ("outputs/week4_day2_market_pricing_context.csv"),
    "day3_context": ("outputs/week4_day3_competitor_context_for_diagnostics.csv"),
    "day3_summary": ("outputs/week4_day3_competitor_diagnostic_segment_summary.csv"),
    "day3_checks": ("outputs/week4_day3_competitor_diagnostic_readiness_checks.csv"),
    "day4_summary": ("outputs/week4_day4_market_pricing_segment_summary.csv"),
    "day4_assessment": ("outputs/week4_day4_market_causal_strategy_assessment.csv"),
    "day4_checks": ("outputs/week4_day4_data_quality_checks.csv"),
}


# ---------------------------------------------------------
# 2. COLUMN ALIASES
# ---------------------------------------------------------

ALIASES = {
    "date": [
        "date",
        "transaction_date",
        "pricing_date",
        "business_date",
        "day",
        "period",
    ],
    "product": [
        "product",
        "product_id",
        "product_name",
        "sku",
        "item",
        "item_id",
        "product_code",
    ],
    "region": [
        "region",
        "market",
        "country",
        "geography",
        "territory",
        "sales_region",
        "country_name",
    ],
    "own_price": [
        "own_price",
        "our_price",
        "selling_price",
        "unit_price",
        "price",
        "avg_price",
        "average_price",
        "current_price",
    ],
    "competitor_price": [
        "competitor_price_benchmark",
        "competitor_price",
        "competitor_avg_price",
        "comp_price",
        "market_price",
        "benchmark_price",
        "rival_price",
    ],
    "price_index": [
        "price_index",
        "competitor_price_index",
        "relative_price_index",
        "price_index_median",
    ],
    "price_gap": [
        "price_gap",
        "price_difference",
        "own_competitor_gap",
        "price_gap_median",
    ],
    "price_gap_pct": [
        "price_gap_pct",
        "price_gap_percent",
        "price_gap_percentage",
        "relative_price_gap",
        "price_gap_pct_median",
    ],
    "market_position": [
        "market_position",
        "price_position",
        "competitor_position",
    ],
    "causal_match_type": [
        "causal_match_type",
        "match_status",
        "effect_match_status",
    ],
}


# ---------------------------------------------------------
# 3. GENERAL HELPERS
# ---------------------------------------------------------

def normalize_name(value):
    """Normalize a column name for alias matching."""
    return re.sub(
        r"[^a-z0-9]+",
        "",
        str(value).strip().lower()
    )


def find_column(columns, logical_name):
    """Find the first matching source column for a logical field."""
    normalized_columns = {
        normalize_name(column): column
        for column in columns
    }

    for alias in ALIASES.get(logical_name, []):
        normalized_alias = normalize_name(alias)

        if normalized_alias in normalized_columns:
            return normalized_columns[normalized_alias]

    return None


def read_table(path):
    """Read CSV, Excel or Parquet data."""
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        last_error = None

        for encoding in (
            "utf-8-sig",
            "utf-8",
            "cp1252",
            "latin1",
        ):
            try:
                return pd.read_csv(
                    path,
                    encoding=encoding,
                    low_memory=False
                )
            except UnicodeDecodeError as exc:
                last_error = exc

        raise RuntimeError(
            f"Could not decode CSV file: {path}. "
            f"Last error: {last_error}"
        )

    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(path)

    if suffix == ".parquet":
        return pd.read_parquet(path)

    raise ValueError(
        f"Unsupported input format: {path.suffix}. "
        "Use CSV, XLSX, XLS or Parquet."
    )


def resolve_input(root, explicit_path, default_path):
    """
    Resolve an input path.

    If the file is missing, return None. This allows the script to
    document pending upstream files rather than inventing data.
    """
    value = explicit_path or default_path

    if not value:
        return None

    path = Path(value)

    if not path.is_absolute():
        path = root / path

    path = path.resolve()

    if path.exists() and path.is_file():
        return path

    return None


def numeric(series):
    """Convert a column to numeric values safely."""
    cleaned = (
        series.astype("string")
        .str.replace(",", "", regex=False)
        .str.replace(
            r"[^0-9eE+\-.]",
            "",
            regex=True
        )
    )

    return pd.to_numeric(
        cleaned,
        errors="coerce"
    )


def add_check(
    checks,
    check_name,
    status,
    value,
    detail
):
    """Add one QA check to the report."""
    checks.append({
        "check": check_name,
        "status": status,
        "value": value,
        "detail": detail,
    })


# ---------------------------------------------------------
# 4. NORMALIZE DAY 2 MARKET CONTEXT
# ---------------------------------------------------------

def normalize_market_context(raw):
    """
    Normalize the important market-pricing columns.

    Expected logical fields:
    date, product, region, own_price, competitor_price,
    price_index, price_gap and price_gap_pct.
    """
    logical_fields = [
        "date",
        "product",
        "region",
        "own_price",
        "competitor_price",
        "price_index",
        "price_gap",
        "price_gap_pct",
    ]

    mapping = {
        field: find_column(raw.columns, field)
        for field in logical_fields
    }

    output = pd.DataFrame(index=raw.index)

    for field in ("product", "region"):
        source_column = mapping[field]

        if source_column:
            output[field] = (
                raw[source_column]
                .astype("string")
                .str.strip()
            )
        else:
            output[field] = pd.Series(
                pd.NA,
                index=raw.index,
                dtype="string"
            )

    date_column = mapping["date"]

    if date_column:
        output["date"] = pd.to_datetime(
            raw[date_column],
            errors="coerce"
        )
    else:
        output["date"] = pd.NaT

    for field in (
        "own_price",
        "competitor_price",
        "price_index",
        "price_gap",
        "price_gap_pct",
    ):
        source_column = mapping[field]

        if source_column:
            output[field] = numeric(
                raw[source_column]
            )
        else:
            output[field] = float("nan")

    # Calculate missing price metrics only when possible.
    valid_competitor_price = (
        output["competitor_price"] > 0
    )

    price_ratio = (
        output["own_price"]
        / output["competitor_price"].where(
            valid_competitor_price
        )
    )

    output["price_index"] = output["price_index"].where(
        output["price_index"].notna(),
        price_ratio * 100
    )

    output["price_gap"] = output["price_gap"].where(
        output["price_gap"].notna(),
        output["own_price"]
        - output["competitor_price"]
    )

    output["price_gap_pct"] = (
        output["price_gap_pct"].where(
            output["price_gap_pct"].notna(),
            price_ratio - 1
        )
    )

    return output.reset_index(drop=True), mapping


# ---------------------------------------------------------
# 5. BUILD PRODUCT/REGION MARKET SUMMARY
# ---------------------------------------------------------

def build_market_position_summary(context):
    """
    Produce descriptive summaries by product and region.
    No causal effects are calculated here.
    """
    if context is None or context.empty:
        return pd.DataFrame()

    group_keys = [
        key
        for key in ("product", "region")
        if context[key].notna().any()
    ]

    working = context.copy()

    for key in group_keys:
        working[key] = (
            working[key]
            .astype("string")
            .fillna("UNKNOWN")
        )

    aggregations = {
        "market_rows": ("own_price", "size"),
        "own_price_median": ("own_price", "median"),
        "competitor_benchmark_median": (
            "competitor_price",
            "median"
        ),
        "price_index_median": (
            "price_index",
            "median"
        ),
        "price_gap_median": (
            "price_gap",
            "median"
        ),
        "price_gap_pct_median": (
            "price_gap_pct",
            "median"
        ),
        "missing_own_price_count": (
            "own_price",
            lambda values: int(values.isna().sum())
        ),
        "missing_competitor_price_count": (
            "competitor_price",
            lambda values: int(values.isna().sum())
        ),
    }

    if group_keys:
        summary = (
            working.groupby(
                group_keys,
                dropna=False
            )
            .agg(**aggregations)
            .reset_index()
        )
    else:
        summary = pd.DataFrame([{
            "market_rows": int(len(working)),
            "own_price_median": working["own_price"].median(),
            "competitor_benchmark_median": (
                working["competitor_price"].median()
            ),
            "price_index_median": (
                working["price_index"].median()
            ),
            "price_gap_median": working["price_gap"].median(),
            "price_gap_pct_median": (
                working["price_gap_pct"].median()
            ),
            "missing_own_price_count": int(
                working["own_price"].isna().sum()
            ),
            "missing_competitor_price_count": int(
                working["competitor_price"].isna().sum()
            ),
        }])

    def market_position(index_value):
        if pd.isna(index_value):
            return "UNAVAILABLE"

        if index_value < 98:
            return "BELOW_COMPETITOR_BENCHMARK"

        if index_value > 102:
            return "ABOVE_COMPETITOR_BENCHMARK"

        return "NEAR_COMPETITOR_PARITY"

    summary["market_position"] = (
        summary["price_index_median"]
        .apply(market_position)
    )

    summary["parity_band"] = "98-102"

    return summary


# ---------------------------------------------------------
# 6. SELECT FINAL HANDOFF SOURCE
# ---------------------------------------------------------

def build_final_handoff(
    day4_assessment,
    day4_summary,
    day3_summary,
    normalized_context
):
    """
    Prefer Day 4 assessment, then Day 4 summary, Day 3 summary,
    and finally normalized Day 2 context.
    """
    if (
        day4_assessment is not None
        and not day4_assessment.empty
    ):
        handoff = day4_assessment.copy()
        source_name = "DAY4_CAUSAL_STRATEGY_ASSESSMENT"

    elif (
        day4_summary is not None
        and not day4_summary.empty
    ):
        handoff = day4_summary.copy()
        source_name = "DAY4_MARKET_SEGMENT_SUMMARY"

    elif (
        day3_summary is not None
        and not day3_summary.empty
    ):
        handoff = day3_summary.copy()
        source_name = "DAY3_DIAGNOSTIC_SEGMENT_SUMMARY"

    elif (
        normalized_context is not None
        and not normalized_context.empty
    ):
        handoff = normalized_context.copy()
        source_name = "DAY2_MARKET_CONTEXT"

    else:
        return pd.DataFrame(), "NO_INPUT_AVAILABLE"

    handoff["handoff_source"] = source_name
    handoff["handoff_status"] = (
        "REVIEW_BEFORE_APP_INTEGRATION"
    )
    handoff["member_owner"] = "Sandeep Pal - Member 2"

    handoff["interpretation_guardrail"] = (
        "Competitor price position is descriptive. "
        "Use causal estimates only from the approved project output. "
        "No automatic price action is recommended."
    )

    return handoff, source_name


# ---------------------------------------------------------
# 7. OVERALL MARKET METRICS
# ---------------------------------------------------------

def calculate_market_metrics(context):
    """Calculate descriptive overall metrics for the executive summary."""
    if context is None or context.empty:
        return {
            "row_count": 0,
            "product_count": 0,
            "region_count": 0,
            "date_start": None,
            "date_end": None,
            "own_price_median": None,
            "competitor_price_median": None,
            "price_index_median": None,
            "price_gap_pct_median": None,
            "missing_own_price_count": 0,
            "missing_competitor_price_count": 0,
        }

    date_start = None
    date_end = None

    if context["date"].notna().any():
        date_start = (
            context["date"].min()
            .date()
            .isoformat()
        )

        date_end = (
            context["date"].max()
            .date()
            .isoformat()
        )

    def safe_median(series):
        if not series.notna().any():
            return None

        return round(float(series.median()), 6)

    return {
        "row_count": int(len(context)),
        "product_count": int(
            context["product"].nunique(dropna=True)
        ),
        "region_count": int(
            context["region"].nunique(dropna=True)
        ),
        "date_start": date_start,
        "date_end": date_end,
        "own_price_median": safe_median(
            context["own_price"]
        ),
        "competitor_price_median": safe_median(
            context["competitor_price"]
        ),
        "price_index_median": safe_median(
            context["price_index"]
        ),
        "price_gap_pct_median": safe_median(
            context["price_gap_pct"]
        ),
        "missing_own_price_count": int(
            context["own_price"].isna().sum()
        ),
        "missing_competitor_price_count": int(
            context["competitor_price"].isna().sum()
        ),
    }


# ---------------------------------------------------------
# 8. MAIN EXECUTION
# ---------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description=(
            "Week 4 Day 5 Member 2: "
            "final market-pricing QA and handoff."
        )
    )

    parser.add_argument(
        "--root",
        default=".",
        help="Project root folder."
    )

    parser.add_argument("--context", default=None)
    parser.add_argument("--day3-context", default=None)
    parser.add_argument("--day3-summary", default=None)
    parser.add_argument("--day3-checks", default=None)
    parser.add_argument("--day4-summary", default=None)
    parser.add_argument("--day4-assessment", default=None)
    parser.add_argument("--day4-checks", default=None)

    parser.add_argument(
        "--output",
        default="outputs",
        help="Output folder."
    )

    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(
            f"Project root folder does not exist: {root}"
        )

    explicit_inputs = {
        "context": args.context,
        "day3_context": args.day3_context,
        "day3_summary": args.day3_summary,
        "day3_checks": args.day3_checks,
        "day4_summary": args.day4_summary,
        "day4_assessment": args.day4_assessment,
        "day4_checks": args.day4_checks,
    }

    resolved_paths = {
        key: resolve_input(
            root,
            explicit_inputs[key],
            DEFAULT_INPUTS[key]
        )
        for key in DEFAULT_INPUTS
    }

    output_dir = Path(args.output)

    if not output_dir.is_absolute():
        output_dir = root / output_dir

    output_dir = output_dir.resolve()
    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    loaded_data = {}
    inventory_rows = []
    qa_checks = []

    # -----------------------------------------------------
    # Read available inputs and record inventory
    # -----------------------------------------------------

    for input_key, path in resolved_paths.items():

        if path is None:
            loaded_data[input_key] = None

            inventory_rows.append({
                "input_key": input_key,
                "path": DEFAULT_INPUTS[input_key],
                "exists": False,
                "rows": None,
                "columns": None,
                "status": "NOT FOUND",
            })

            add_check(
                qa_checks,
                f"Input available: {input_key}",
                "REVIEW",
                "NOT FOUND",
                (
                    "The expected file was not found. "
                    "It may be pending from an earlier day."
                )
            )

            continue

        try:
            data = read_table(path)
            loaded_data[input_key] = data

            inventory_rows.append({
                "input_key": input_key,
                "path": str(path),
                "exists": True,
                "rows": int(len(data)),
                "columns": int(len(data.columns)),
                "status": "READ",
            })

            add_check(
                qa_checks,
                f"Input available: {input_key}",
                "PASS",
                str(path),
                (
                    f"Read successfully with {len(data)} rows "
                    f"and {len(data.columns)} columns."
                )
            )

            if data.empty:
                add_check(
                    qa_checks,
                    f"Input has data: {input_key}",
                    "REVIEW",
                    0,
                    "File exists but contains no rows."
                )

        except Exception as exc:
            loaded_data[input_key] = None

            inventory_rows.append({
                "input_key": input_key,
                "path": str(path),
                "exists": True,
                "rows": None,
                "columns": None,
                "status": f"READ ERROR: {exc}",
            })

            add_check(
                qa_checks,
                f"Input readable: {input_key}",
                "FAIL",
                str(path),
                str(exc)
            )

    # -----------------------------------------------------
    # Normalize Day 2 context
    # -----------------------------------------------------

    normalized_context = None
    context_mapping = {}

    raw_context = loaded_data.get("context")

    if raw_context is not None:
        (
            normalized_context,
            context_mapping
        ) = normalize_market_context(raw_context)

        for field in (
            "product",
            "region",
            "own_price",
            "competitor_price",
        ):
            available_count = int(
                normalized_context[field].notna().sum()
            )

            status = (
                "PASS"
                if available_count > 0
                else "REVIEW"
            )

            add_check(
                qa_checks,
                f"Day 2 field mapped: {field}",
                status,
                available_count,
                (
                    "Detected from source columns."
                    if available_count > 0
                    else "Review the source column mapping."
                )
            )

        missing_own = int(
            normalized_context["own_price"].isna().sum()
        )

        missing_competitor = int(
            normalized_context["competitor_price"].isna().sum()
        )

        nonpositive_own = int(
            (
                normalized_context["own_price"].notna()
                & (
                    normalized_context["own_price"] <= 0
                )
            ).sum()
        )

        nonpositive_competitor = int(
            (
                normalized_context["competitor_price"].notna()
                & (
                    normalized_context["competitor_price"] <= 0
                )
            ).sum()
        )

        add_check(
            qa_checks,
            "Missing own-price values",
            "REVIEW" if missing_own else "PASS",
            missing_own,
            "Missing prices are not imputed."
        )

        add_check(
            qa_checks,
            "Missing competitor-price values",
            "REVIEW" if missing_competitor else "PASS",
            missing_competitor,
            "Review competitor benchmark coverage."
        )

        add_check(
            qa_checks,
            "Non-positive own prices",
            "REVIEW" if nonpositive_own else "PASS",
            nonpositive_own,
            "Investigate zero or negative prices."
        )

        add_check(
            qa_checks,
            "Non-positive competitor prices",
            "REVIEW" if nonpositive_competitor else "PASS",
            nonpositive_competitor,
            "A positive benchmark is required for price ratios."
        )

        key_columns = [
            key
            for key in ("date", "product", "region")
            if normalized_context[key].notna().any()
        ]

        if len(key_columns) >= 2:
            duplicate_count = int(
                normalized_context.duplicated(
                    key_columns,
                    keep=False
                ).sum()
            )

            add_check(
                qa_checks,
                "Duplicate market keys",
                "REVIEW" if duplicate_count else "PASS",
                duplicate_count,
                (
                    "Duplicate rows are flagged only. "
                    "No records were automatically removed."
                )
            )

        else:
            add_check(
                qa_checks,
                "Duplicate market keys",
                "REVIEW",
                "NOT CHECKED",
                (
                    "Date/product/region fields were not "
                    "sufficiently available."
                )
            )

    # -----------------------------------------------------
    # Build segment summary and final handoff
    # -----------------------------------------------------

    market_position_summary = (
        build_market_position_summary(
            normalized_context
        )
    )

    day4_assessment = loaded_data.get(
        "day4_assessment"
    )

    day4_summary = loaded_data.get(
        "day4_summary"
    )

    day3_summary = loaded_data.get(
        "day3_summary"
    )

    final_handoff, handoff_source = (
        build_final_handoff(
            day4_assessment,
            day4_summary,
            day3_summary,
            normalized_context
        )
    )

    if day4_assessment is None:
        add_check(
            qa_checks,
            "Day 4 causal assessment available",
            "REVIEW",
            "NOT FOUND",
            (
                "The final report can remain descriptive. "
                "Causal interpretation requires the approved team output."
            )
        )

    else:
        match_column = find_column(
            day4_assessment.columns,
            "causal_match_type"
        )

        if match_column:
            match_values = (
                day4_assessment[match_column]
                .astype("string")
            )

            unmatched_count = int(
                match_values.str.contains(
                    r"NO_|NOT_MAPPED",
                    case=False,
                    na=False
                ).sum()
            )

            add_check(
                qa_checks,
                "Day 4 unmatched causal rows",
                "REVIEW" if unmatched_count else "PASS",
                unmatched_count,
                (
                    "Review unmatched or not-mapped rows "
                    "before making segment-level interpretations."
                )
            )

        else:
            add_check(
                qa_checks,
                "Day 4 causal match status",
                "REVIEW",
                "COLUMN NOT FOUND",
                (
                    "No recognized causal-match-status column "
                    "was found in the Day 4 assessment."
                )
            )

    # -----------------------------------------------------
    # Write output files
    # -----------------------------------------------------

    handoff_path = (
        output_dir
        / "week4_day5_market_pricing_final_handoff.csv"
    )

    market_summary_path = (
        output_dir
        / "week4_day5_market_position_summary.csv"
    )

    inventory_path = (
        output_dir
        / "week4_day5_source_inventory.csv"
    )

    checks_path = (
        output_dir
        / "week4_day5_final_qa_checks.csv"
    )

    metrics_path = (
        output_dir
        / "week4_day5_market_summary_metrics.json"
    )

    report_path = (
        output_dir
        / "week4_day5_market_pricing_executive_summary.md"
    )

    mapping_path = (
        output_dir
        / "week4_day5_source_column_mapping.json"
    )

    final_handoff.to_csv(
        handoff_path,
        index=False,
        encoding="utf-8-sig"
    )

    market_position_summary.to_csv(
        market_summary_path,
        index=False,
        encoding="utf-8-sig"
    )

    pd.DataFrame(
        inventory_rows
    ).to_csv(
        inventory_path,
        index=False,
        encoding="utf-8-sig"
    )

    qa_df = pd.DataFrame(qa_checks)

    qa_df.to_csv(
        checks_path,
        index=False,
        encoding="utf-8-sig"
    )

    market_metrics = calculate_market_metrics(
        normalized_context
    )

    metrics_path.write_text(
        json.dumps(
            market_metrics,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    # -----------------------------------------------------
    # Executive summary
    # -----------------------------------------------------

    fail_count = int(
        (qa_df["status"] == "FAIL").sum()
    )

    review_count = int(
        (qa_df["status"] == "REVIEW").sum()
    )

    missing_inputs = [
        row["input_key"]
        for row in inventory_rows
        if not row["exists"]
    ]

    report = f"""# Week 4 Day 5 — Competitor Pricing Executive Summary

## Market data overview

- Market context rows: {market_metrics["row_count"]}
- Distinct products: {market_metrics["product_count"]}
- Distinct regions: {market_metrics["region_count"]}
- Date coverage: {market_metrics["date_start"] or "Not available"} to {market_metrics["date_end"] or "Not available"}
- Median own price: {market_metrics["own_price_median"]}
- Median competitor benchmark: {market_metrics["competitor_price_median"]}
- Median price index: {market_metrics["price_index_median"]}
- Median price gap percentage: {market_metrics["price_gap_pct_median"]}
- Missing own-price rows: {market_metrics["missing_own_price_count"]}
- Missing competitor-price rows: {market_metrics["missing_competitor_price_count"]}

## Metric interpretation

Price index is:

`own price / competitor benchmark * 100`

A value above 100 indicates own price is higher than the competitor benchmark.
A value below 100 indicates own price is lower than the benchmark.

This is descriptive market positioning and is not, by itself, evidence
of a causal impact or a pricing action.

## Final handoff

- Selected source: {handoff_source}
- Handoff rows: {len(final_handoff)}
- Handoff file: `week4_day5_market_pricing_final_handoff.csv`
- Product/region summary: `week4_day5_market_position_summary.csv`

Review the source mapping and matching keys before integrating the
handoff into the Streamlit/Dash application.

## QA status

- QA checks marked FAIL: {fail_count}
- QA checks marked REVIEW: {review_count}
- Expected inputs not found: {", ".join(missing_inputs) if missing_inputs else "None"}

See `week4_day5_final_qa_checks.csv` and `week4_day5_source_inventory.csv`

"""

    report_path.write_text(
        report,
        encoding="utf-8"
    )

    mapping_payload = {
        "project": (
            "Causal Inference & Synthetic Control Engine "
            "for Algorithmic Pricing"
        ),
        "week": 4,
        "day": 5,
        "owner": "Sandeep Pal - Member 2",
        "resolved_inputs": {
            key: str(path) if path else None
            for key, path in resolved_paths.items()
        },
        "day2_context_mapping": context_mapping,
        "handoff_source": handoff_source,
        "handoff_rows": int(len(final_handoff)),
        "qa_fail_count": fail_count,
        "qa_review_count": review_count,
        "note": (
            "Review source mappings, market grain and approved causal "
            "inputs before final app/report integration."
        ),
    }

    mapping_path.write_text(
        json.dumps(
            mapping_payload,
            indent=2,
            default=str
        ),
        encoding="utf-8"
    )

    # -----------------------------------------------------
    # Console summary
    # -----------------------------------------------------

    print("\nWEEK 4 DAY 5 — MEMBER 2 OUTPUTS CREATED")
    print(f"Project root: {root}")
    print(f"Output folder: {output_dir}")
    print(f"Selected handoff source: {handoff_source}")
    print(f"Handoff rows: {len(final_handoff)}")
    print(
        f"QA FAIL checks: {fail_count}; "
        f"REVIEW checks: {review_count}"
    )

    print("\nGenerated files:")

    for path in (
        handoff_path,
        market_summary_path,
        inventory_path,
        checks_path,
        metrics_path,
        report_path,
        mapping_path,
    ):
        print(f" - {path}")


if __name__ == "__main__":
    try:
        main()

    except Exception as exc:
        print(
            f"\nERROR: {exc}",
            file=sys.stderr
        )

        print(
            "Verify input paths, file formats and column names. "
            "Use the script's optional path arguments if needed.",
            file=sys.stderr
        )

        sys.exit(1)