import argparse
import json
import re
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# WEEK 4 - DAY 1 | MEMBER 2: SANDEEP PAL
# Competitor pricing data readiness and scenario contract
# ---------------------------------------------------------

ALIASES = {
    "date": [
        "date", "transaction_date", "business_date",
        "report_date", "price_date", "period"
    ],
    "product": [
        "product_id", "product", "product_name",
        "sku", "item_id", "product_code"
    ],
    "region": [
        "region", "market", "country", "geography",
        "territory", "market_name"
    ],
    "own_price": [
        "own_price", "selling_price", "sell_price",
        "our_price", "unit_price", "avg_price",
        "average_price", "price"
    ],
    "competitor_price": [
        "competitor_price", "competitor_avg_price",
        "comp_price", "market_price", "benchmark_price",
        "rival_price"
    ],
    "revenue": [
        "revenue", "sales_revenue", "net_revenue",
        "gross_revenue", "sales", "total_sales"
    ],
    "units": [
        "units", "quantity", "qty", "units_sold",
        "sales_volume", "volume"
    ],
    "promotion": [
        "promotion", "promo", "promotion_flag",
        "is_promotion", "discount_flag", "promo_flag"
    ],
    "currency": [
        "currency", "currency_code", "price_currency"
    ],
}


def normalize(text):
    """Normalize column names for matching."""
    return re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_")


def find_files(root):
    """Find supported source datasets, excluding generated outputs."""
    supported = {".csv", ".xlsx", ".xls", ".parquet"}
    ignored = {".git", ".venv", "venv", "__pycache__", "node_modules"}

    files = []
    for path in root.rglob("*"):
        if any(part in ignored for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in supported:
            continue
        if "week4_day1_" in str(path).lower():
            continue
        files.append(path)

    return sorted(files)


def select_file(files, role, explicit_path=None):
    """Select a panel or competitor file."""
    if explicit_path:
        path = Path(explicit_path)
        if not path.is_absolute():
            path = Path.cwd() / path
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        return path

    if not files:
        return None

    if role == "panel":
        exact_name = "regional_product_daily_aggregated_new"
        for path in files:
            if normalize(path.stem) == exact_name:
                return path

        keywords = ["regional", "product", "daily", "aggregate", "panel"]
    else:
        keywords = ["competitor", "pricing", "price", "benchmark"]

    scored = []
    for path in files:
        name = normalize(path.stem)
        score = sum(word in name for word in keywords)
        scored.append((score, path))

    scored.sort(key=lambda item: item[0], reverse=True)

    if scored[0][0] > 0:
        return scored[0][1]

    return files[0] if role == "panel" else None


def read_dataset(path, sample_limit=100000):
    """Read a supported dataset for profiling."""
    suffix = path.suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(
            path,
            nrows=sample_limit,
            low_memory=False
        )

    if suffix in [".xlsx", ".xls"]:
        return pd.read_excel(path, nrows=sample_limit)

    if suffix == ".parquet":
        return pd.read_parquet(path).head(sample_limit)

    raise ValueError(f"Unsupported file type: {suffix}")


def map_columns(df, overrides=None):
    """Map common source column names to business concepts."""
    overrides = overrides or {}
    normalized_columns = {
        normalize(column): column for column in df.columns
    }

    mapping = {}

    for concept, aliases in ALIASES.items():

        if concept in overrides:
            selected = overrides[concept]

            if selected not in df.columns:
                raise ValueError(
                    f"Mapped column '{selected}' for '{concept}' "
                    "does not exist in the dataset."
                )

            mapping[concept] = selected
            continue

        selected = None

        for alias in aliases:
            if normalize(alias) in normalized_columns:
                selected = normalized_columns[normalize(alias)]
                break

        mapping[concept] = selected

    return mapping


def create_data_dictionary(df, dataset_name, mapping):
    """Profile each column."""
    reverse_mapping = {
        value: key
        for key, value in mapping.items()
        if value is not None
    }

    records = []

    for column in df.columns:
        series = df[column]
        examples = series.dropna().astype(str).head(3).tolist()

        records.append({
            "dataset": dataset_name,
            "column_name": column,
            "business_concept": reverse_mapping.get(
                column, "unmapped"
            ),
            "data_type": str(series.dtype),
            "rows_profiled": len(df),
            "missing_count": int(series.isna().sum()),
            "missing_percentage": round(
                series.isna().mean() * 100, 2
            ),
            "distinct_values_in_sample": int(
                series.nunique(dropna=True)
            ),
            "sample_values": " | ".join(examples),
        })

    return pd.DataFrame(records)


def add_check(results, dataset, check, status, detail):
    results.append({
        "dataset": dataset,
        "check": check,
        "status": status,
        "detail": detail,
    })


def run_quality_checks(df, dataset_name, mapping):
    """Run basic sample-based data readiness checks."""
    results = []

    # Required business fields for the Day 1 contract.
    for concept in ["date", "product", "region", "own_price"]:
        column = mapping.get(concept)

        if column:
            add_check(
                results, dataset_name,
                f"Column mapping: {concept}",
                "PASS",
                f"Mapped to '{column}'."
            )
        else:
            add_check(
                results, dataset_name,
                f"Column mapping: {concept}",
                "REVIEW",
                "No matching column found. Confirm the correct source field."
            )

    # Numeric and positive value checks.
    for concept in [
        "own_price", "competitor_price", "revenue", "units"
    ]:
        column = mapping.get(concept)

        if not column:
            add_check(
                results, dataset_name,
                f"Numeric check: {concept}",
                "NOT RUN",
                "No mapped column."
            )
            continue

        numeric = pd.to_numeric(df[column], errors="coerce")

        invalid = int(
            (numeric.notna() & (numeric <= 0)).sum()
        )

        non_numeric = int(
            (df[column].notna() & numeric.isna()).sum()
        )

        status = (
            "PASS"
            if invalid == 0 and non_numeric == 0
            else "REVIEW"
        )

        add_check(
            results, dataset_name,
            f"Numeric check: {concept}",
            status,
            f"Non-positive values: {invalid}; "
            f"non-numeric values: {non_numeric}."
        )

    # Date parsing check.
    date_column = mapping.get("date")

    if date_column:
        parsed_dates = pd.to_datetime(
            df[date_column], errors="coerce"
        )

        invalid_dates = int(
            (
                df[date_column].notna()
                & parsed_dates.isna()
            ).sum()
        )

        add_check(
            results, dataset_name,
            "Date parsing",
            "PASS" if invalid_dates == 0 else "REVIEW",
            f"Unparseable non-empty dates: {invalid_dates}."
        )

    # Check duplicate product-region-date keys.
    key_columns = [
        mapping.get("date"),
        mapping.get("product"),
        mapping.get("region"),
    ]

    if all(key_columns):
        duplicate_count = int(
            df.duplicated(
                subset=key_columns,
                keep=False
            ).sum()
        )

        add_check(
            results, dataset_name,
            "Duplicate product-region-date keys",
            "PASS" if duplicate_count == 0 else "REVIEW",
            f"Rows in duplicate key groups: {duplicate_count}. "
            "Confirm the intended dataset grain before taking action."
        )
    else:
        add_check(
            results, dataset_name,
            "Duplicate product-region-date keys",
            "NOT RUN",
            "Date, product and region mappings are all required."
        )

    return results


def get_price_range(df, column):
    if df is None or not column:
        return None, None

    values = pd.to_numeric(
        df[column], errors="coerce"
    ).dropna()

    if values.empty:
        return None, None

    return float(values.min()), float(values.max())


def create_scenario_contract(
    panel_df, panel_map, competitor_df, competitor_map
):
    """Define the inputs expected by the future scenario application."""

    own_min, own_max = get_price_range(
        panel_df, panel_map.get("own_price")
    )

    competitor_column = (
        competitor_map.get("competitor_price")
        if competitor_map else None
    )

    competitor_source = competitor_df

    if not competitor_column:
        competitor_column = panel_map.get("competitor_price")
        competitor_source = panel_df

    comp_min, comp_max = get_price_range(
        competitor_source, competitor_column
    )

    fields = [
        {
            "field": "scenario_id",
            "type": "string",
            "purpose": "Unique scenario name or ID",
            "requirement": "Required",
            "source": "User/application input",
            "available": "Application input",
        },
        {
            "field": "product_id",
            "type": "string",
            "purpose": "Selected product or SKU",
            "requirement": "Required",
            "source": "Historical panel",
            "available": panel_map.get("product"),
        },
        {
            "field": "region",
            "type": "string",
            "purpose": "Selected market or region",
            "requirement": "Required",
            "source": "Historical panel",
            "available": panel_map.get("region"),
        },
        {
            "field": "scenario_date_or_period",
            "type": "date/string",
            "purpose": "Date or period being evaluated",
            "requirement": "Required",
            "source": "Historical panel",
            "available": panel_map.get("date"),
        },
        {
            "field": "current_own_price",
            "type": "numeric",
            "purpose": "Observed own selling price",
            "requirement": "Required",
            "source": "Historical panel",
            "available": panel_map.get("own_price"),
        },
        {
            "field": "proposed_own_price",
            "type": "numeric",
            "purpose": "Price entered by the product manager",
            "requirement": "Required",
            "source": "User input",
            "available": "User input",
        },
        {
            "field": "competitor_benchmark_price",
            "type": "numeric",
            "purpose": "Comparable competitor reference price",
            "requirement": "Conditional",
            "source": "Competitor dataset or approved benchmark",
            "available": competitor_column,
        },
        {
            "field": "promotion_status",
            "type": "boolean/string",
            "purpose": "Promotion or discount context",
            "requirement": "Conditional",
            "source": "Historical panel or user input",
            "available": panel_map.get("promotion"),
        },
        {
            "field": "baseline_units",
            "type": "numeric",
            "purpose": "Observed units for descriptive context",
            "requirement": "Optional",
            "source": "Historical panel",
            "available": panel_map.get("units"),
        },
        {
            "field": "currency_code",
            "type": "string",
            "purpose": "Currency shared by all price fields",
            "requirement": "Required before comparison",
            "source": "Source field or approved project configuration",
            "available": panel_map.get("currency"),
        },
        {
            "field": "price_unit",
            "type": "string",
            "purpose": "Per item, per pack, per kg, etc.",
            "requirement": "Required before comparison",
            "source": "Team-approved metadata",
            "available": "Team confirmation required",
        },
        {
            "field": "scenario_notes",
            "type": "string",
            "purpose": "Scenario assumptions and explanation",
            "requirement": "Optional",
            "source": "User input",
            "available": "User input",
        },
    ]

    for item in fields:
        item["source_column"] = (
            item["available"]
            if item["available"] in (
                list(panel_df.columns)
                + (
                    list(competitor_df.columns)
                    if competitor_df is not None else []
                )
            )
            else ""
        )

        item["observed_own_price_min"] = (
            own_min if item["field"] in [
                "current_own_price", "proposed_own_price"
            ] else None
        )

        item["observed_own_price_max"] = (
            own_max if item["field"] in [
                "current_own_price", "proposed_own_price"
            ] else None
        )

        item["observed_competitor_price_min"] = (
            comp_min
            if item["field"] == "competitor_benchmark_price"
            else None
        )

        item["observed_competitor_price_max"] = (
            comp_max
            if item["field"] == "competitor_benchmark_price"
            else None
        )

    return pd.DataFrame(fields)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--root", default=".")
    parser.add_argument("--panel", default=None)
    parser.add_argument("--competitor", default=None)
    parser.add_argument(
        "--output",
        default="outputs/week4_day1_"
    )
    parser.add_argument("--sample-rows", type=int, default=100000)

    args = parser.parse_args()

    root = Path(args.root).resolve()
    output = Path(args.output)

    if not output.is_absolute():
        output = root / output

    output.mkdir(parents=True, exist_ok=True)

    files = find_files(root)

    panel_path = select_file(
        files, "panel", args.panel
    )

    competitor_path = select_file(
        files, "competitor", args.competitor
    )

    if panel_path is None:
        raise FileNotFoundError(
            "No historical panel found. Pass --panel with the dataset path."
        )

    panel_df = read_dataset(
        panel_path, args.sample_rows
    )

    panel_map = map_columns(panel_df)

    competitor_df = None
    competitor_map = {}

    if (
        competitor_path
        and competitor_path.resolve() != panel_path.resolve()
    ):
        competitor_df = read_dataset(
            competitor_path, args.sample_rows
        )
        competitor_map = map_columns(competitor_df)

    # 1. Dataset inventory.
    inventory = [{
        "dataset_role": "historical_panel",
        "file_path": str(panel_path),
        "rows_profiled": len(panel_df),
        "columns": len(panel_df.columns),
    }]

    if competitor_df is not None:
        inventory.append({
            "dataset_role": "competitor_pricing",
            "file_path": str(competitor_path),
            "rows_profiled": len(competitor_df),
            "columns": len(competitor_df.columns),
        })

    pd.DataFrame(inventory).to_csv(
        output / "week4_day1_dataset_inventory.csv",
        index=False
    )

    # 2. Data dictionary.
    dictionaries = [
        create_data_dictionary(
            panel_df, "historical_panel", panel_map
        )
    ]

    if competitor_df is not None:
        dictionaries.append(
            create_data_dictionary(
                competitor_df,
                "competitor_pricing",
                competitor_map
            )
        )

    pd.concat(
        dictionaries,
        ignore_index=True
    ).to_csv(
        output / "week4_day1_data_dictionary.csv",
        index=False
    )

    # 3. Column mapping.
    mapping_output = {
        "historical_panel": {
            "file": str(panel_path),
            "mapping": panel_map,
        },
        "competitor_pricing": (
            {
                "file": str(competitor_path),
                "mapping": competitor_map,
            }
            if competitor_df is not None else None
        ),
        "note": (
            "Automatic suggestions only. Review and approve "
            "all mappings before application integration."
        ),
    }

    with open(
        output / "week4_day1_column_mapping.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            mapping_output,
            file,
            indent=4
        )

    # 4. Data-quality checks.
    checks = run_quality_checks(
        panel_df, "historical_panel", panel_map
    )

    if competitor_df is not None:
        checks.extend(
            run_quality_checks(
                competitor_df,
                "competitor_pricing",
                competitor_map
            )
        )
    else:
        add_check(
            checks,
            "competitor_pricing",
            "Separate competitor dataset",
            "REVIEW",
            "No separate competitor dataset was detected. "
            "Confirm whether competitor price is in the panel."
        )

    pd.DataFrame(checks).to_csv(
        output / "week4_day1_data_quality_checks.csv",
        index=False
    )

    # 5. Scenario input contract.
    contract = create_scenario_contract(
        panel_df,
        panel_map,
        competitor_df,
        competitor_map
    )

    contract.to_csv(
        output / "week4_day1_scenario_input_contract.csv",
        index=False
    )

    # 6. Human-readable summary.
    summary = f"""
# Week 4 Day 1 - Member 2: Sandeep Pal

## Datasets
Historical panel: {panel_path}
Competitor dataset: {competitor_path if competitor_df is not None else "Not detected"}

Rows profiled in historical panel: {len(panel_df)}
Columns in historical panel: {len(panel_df.columns)}

## Generated reports
1. week4_day1_dataset_inventory.csv
2. week4_day1_data_dictionary.csv
3. week4_day1_column_mapping.json
4. week4_day1_scenario_input_contract.csv
5. week4_day1_data_quality_checks.csv

## Team decisions required
1. Confirm the dataset row grain, such as one row per product-region-day.
2. Confirm the product, region and date keys.
3. Confirm own-price and competitor-price definitions.
4. Confirm currency and price unit before comparing prices.
5. Confirm how competitor prices are matched to product, region and date.
6. Confirm promotion and discount definitions.
7. Approve proposed-price bounds; historical ranges are descriptive only.
8. Confirm the owner and refresh frequency of competitor-price data.

## Analytical boundary
This work documents inputs and checks data readiness.
It does not estimate ATE/CATE or predict causal revenue uplift.
A proposed price entered by a user is not automatically a causal forecast.

Source datasets were not modified.
"""

    (output / "week4_day1_README.md").write_text(
        summary.strip(),
        encoding="utf-8"
    )

    print("\nDAY 1 REPORTS CREATED")
    print("Output folder:", output)

    for filename in [
        "week4_day1_dataset_inventory.csv",
        "week4_day1_data_dictionary.csv",
        "week4_day1_column_mapping.json",
        "week4_day1_scenario_input_contract.csv",
        "week4_day1_data_quality_checks.csv",
        "week4_day1_README.md",
    ]:
        print(" -", filename)


if __name__ == "__main__":
    main()