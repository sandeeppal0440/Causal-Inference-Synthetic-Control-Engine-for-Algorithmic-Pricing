"""Week 2 Day 4 — competitor-pricing feature integration for Sandeep Pal.

Save this file as:
    <project root>\\code\\competitor_day4_pricing_features.py

Run from the VS Code PowerShell terminal:
    python .\\code\\competitor_day4_pricing_features.py

The script automatically searches for:
- Day 3 audited panel, then Day 2 pre/post panel
- regional_product_daily_aggregated_new.csv as a fallback panel
- shared_data/competitor_pricing.csv or data/raw/competitor_pricing.csv
- competitor_pricing.csv inside Causal_Pricing_Week1_Dataset_Bundle.zip

Optional PowerShell overrides:
    $env:PANEL_FILE = "outputs\\week2_day3_modeling_panel_quality_audited.csv"
    $env:PRICING_FILE = "shared_data\\competitor_pricing.csv"
"""

from __future__ import annotations

import io
import os
import sys
import zipfile
from pathlib import Path

import pandas as pd


# This script is intended to be saved in the project's code folder.
# __file__.resolve().parents[1] therefore points to the project root.
PROJECT_ROOT = Path(
    os.getenv("PROJECT_ROOT", str(Path(__file__).resolve().parents[1]))
).expanduser().resolve()
OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Output files for Week 2, Day 4.
OUT_PANEL = OUTPUT_DIR / "week2_day4_pricing_feature_panel.csv"
OUT_UNMATCHED = OUTPUT_DIR / "week2_day4_unmatched_panel_rows.csv"
OUT_INVALID_KEYS = OUTPUT_DIR / "week2_day4_invalid_pricing_keys.csv"
OUT_JOIN_SUMMARY = REPORT_DIR / "week2_day4_pricing_feature_join_summary.csv"
OUT_COVERAGE = REPORT_DIR / "week2_day4_pricing_feature_coverage.csv"
OUT_PROFILE = REPORT_DIR / "week2_day4_pricing_feature_profile.csv"
OUT_REPORT = REPORT_DIR / "week2_day4_pricing_feature_integration.md"

DATE_ALIASES = [
    "date", "quote_date", "transaction_date", "observation_date",
    "event_date", "panel_date", "day", "date_id",
]
MARKET_ALIASES = [
    "market_id", "region_id", "market", "region", "region_name",
    "market_name", "country", "country_name", "geography", "geo",
]
PRODUCT_ALIASES = [
    "product_id", "product", "product_name", "sku", "item_id", "product_code",
]
# These are acceptable pricing-source fields. The more generic names at the end
# are allowed only after a source file has already been identified as pricing data.
PRICE_ALIASES = [
    "competitor_price", "competitor_price_mean", "avg_competitor_price",
    "average_competitor_price", "competitor_price_avg", "median_competitor_price",
    "quoted_price", "observed_price", "unit_price", "product_price", "price",
]
EXPLICIT_COMPETITOR_PRICE_ALIASES = [
    "competitor_price", "competitor_price_mean", "avg_competitor_price",
    "average_competitor_price", "competitor_price_avg", "median_competitor_price",
    "quoted_price", "observed_price",
]
COMPETITOR_ALIASES = ["competitor_id", "competitor_name", "vendor_id", "seller_id"]
DISCOUNT_ALIASES = [
    "competitor_discount_pct", "discount_pct", "discount_percent",
    "discount_percentage", "competitor_discount", "discount",
]
PROMO_ALIASES = [
    "competitor_promo_flag", "promo_flag", "promotion_flag",
    "is_promotion", "is_promo", "promo", "promotion",
]
STOCK_ALIASES = [
    "competitor_stock_status", "stock_status", "availability",
    "availability_status", "in_stock", "stock",
]
OWN_PRICE_ALIASES = [
    "average_selling_price", "mean_selling_price", "avg_selling_price",
    "selling_price_mean", "selling_price", "own_price", "our_price",
    "average_price", "unit_selling_price",
]

FEATURE_COLUMNS = [
    "competitor_price_mean",
    "competitor_price_median",
    "competitor_price_min",
    "competitor_price_max",
    "competitor_price_std",
    "competitor_price_record_count",
    "competitor_unique_count",
    "competitor_discount_mean",
    "competitor_discount_max",
    "competitor_promo_share",
    "competitor_stock_available_share",
    "competitor_price_change_pct",
    "price_gap_vs_competitor",
    "price_ratio_vs_competitor",
    "relative_price_index",
]


def normalize_name(value: object) -> str:
    """Normalize column names for case/space/underscore-insensitive matching."""
    return "".join(ch.lower() for ch in str(value) if ch.isalnum())


def read_csv(path: Path, nrows: int | None = None) -> pd.DataFrame:
    """Read CSV with common UTF-8 and Windows encodings."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig", nrows=nrows, low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="cp1252", nrows=nrows, low_memory=False)


def read_csv_bytes(data: bytes, source_label: str) -> pd.DataFrame:
    """Read a CSV file's bytes, including a CSV stored inside a ZIP archive."""
    try:
        return pd.read_csv(io.BytesIO(data), encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        try:
            return pd.read_csv(io.BytesIO(data), encoding="cp1252", low_memory=False)
        except Exception as exc:
            raise ValueError(f"Could not read CSV source {source_label}: {exc}") from exc


def resolve_column(
    df: pd.DataFrame,
    aliases: list[str],
    env_name: str | None = None,
    required: bool = False,
    label: str = "column",
) -> str | None:
    """Resolve a column using an optional environment override then aliases."""
    override = os.getenv(env_name) if env_name else None
    if override:
        for column in df.columns:
            if column == override or normalize_name(column) == normalize_name(override):
                return column
        raise ValueError(
            f"{env_name}='{override}' was not found. Available columns: {list(df.columns)}"
        )

    by_normalized = {normalize_name(column): column for column in df.columns}
    for alias in aliases:
        found = by_normalized.get(normalize_name(alias))
        if found is not None:
            return found

    if required:
        raise ValueError(
            f"Could not identify the required {label}. Available columns: {list(df.columns)}"
        )
    return None


def configured_path(setting_name: str) -> Path | None:
    """Return an environment-configured path, resolving relative paths at project root."""
    value = os.getenv(setting_name)
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path.resolve()


def project_files(suffix: str) -> list[Path]:
    """Find files under the project while skipping Git and virtual environments."""
    found: list[Path] = []
    if not PROJECT_ROOT.exists():
        return found
    skip_dirs = {".git", ".venv", "venv", "env", "__pycache__", "node_modules"}
    for path in PROJECT_ROOT.rglob(f"*{suffix}"):
        if any(part.lower() in skip_dirs for part in path.parts):
            continue
        if path.is_file():
            found.append(path)
    return sorted(set(found))


def read_pricing_from_zip(zip_path: Path) -> tuple[pd.DataFrame, str] | None:
    """Read competitor_pricing.csv from a ZIP without manually extracting it."""
    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            names = archive.namelist()
            matches = [
                name for name in names
                if Path(name).name.lower() == "competitor_pricing.csv"
            ]
            if not matches:
                # A fallback for similarly named competitor pricing CSV files.
                matches = [
                    name for name in names
                    if name.lower().endswith(".csv")
                    and "competitor" in name.lower()
                    and "pric" in name.lower()
                ]
            if not matches:
                return None
            member = sorted(matches, key=lambda item: ("shared_data" not in item.lower(), item))[0]
            label = f"{zip_path}!{member}"
            data = archive.read(member)
            return read_csv_bytes(data, label), label
    except (zipfile.BadZipFile, OSError):
        return None


def choose_panel_file() -> tuple[Path, pd.DataFrame]:
    """Prefer the Week 2 panel; fall back to the available aggregated transactions CSV."""
    override = configured_path("PANEL_FILE")
    if override:
        if not override.is_file():
            raise FileNotFoundError(f"PANEL_FILE does not exist: {override}")
        return override, read_csv(override)

    candidates = [
        OUTPUT_DIR / "week2_day3_modeling_panel_quality_audited.csv",
        OUTPUT_DIR / "week2_day2_pre_post_panel.csv",
        OUTPUT_DIR / "week2_day1_modeling_panel.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated_new.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated.csv",
        PROJECT_ROOT / "data" / "processed" / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "data" / "processed" / "regional_product_daily_aggregated.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "shared_data" / "regional_product_daily_aggregated_new.csv",
    ]
    for path in candidates:
        if path.is_file():
            return path, read_csv(path)

    # Last fallback: any plausible aggregate CSV, but never choose the Day-4 output.
    for path in project_files(".csv"):
        if path.name.lower().startswith("week2_day4_"):
            continue
        if "regional_product_daily_aggregated" not in path.name.lower():
            continue
        return path, read_csv(path)

    found = [str(path) for path in project_files(".csv")]
    raise FileNotFoundError(
        "No modeling panel was found. Expected the Day-3 panel, Day-2 panel, or "
        "regional_product_daily_aggregated_new.csv.\nCSV files found:\n  - "
        + ("\n  - ".join(found) if found else "(none)")
    )


def choose_pricing_source() -> tuple[pd.DataFrame, str]:
    """Find competitor pricing in a CSV or inside the provided Week-1 ZIP bundle."""
    override = configured_path("PRICING_FILE")
    if override:
        if not override.is_file():
            raise FileNotFoundError(
                f"PRICING_FILE does not exist: {override}. Check the path and filename."
            )
        if override.suffix.lower() == ".zip":
            result = read_pricing_from_zip(override)
            if result:
                return result
            raise FileNotFoundError(
                f"No competitor pricing CSV was found inside ZIP file: {override}"
            )
        return read_csv(override), str(override)

    direct_candidates = [
        PROJECT_ROOT / "shared_data" / "competitor_pricing.csv",
        PROJECT_ROOT / "data" / "raw" / "competitor_pricing.csv",
        PROJECT_ROOT / "data" / "processed" / "competitor_pricing_daily.csv",
        PROJECT_ROOT / "data" / "processed" / "competitor_daily_agg.csv",
        OUTPUT_DIR / "competitor_daily_agg.csv",
        OUTPUT_DIR / "competitor_pricing_daily.csv",
        OUTPUT_DIR / "competitor_pricing_aggregated.csv",
        PROJECT_ROOT / "competitor_pricing.csv",
    ]
    for path in direct_candidates:
        if path.is_file():
            data = read_csv(path)
            price_col = resolve_column(data, EXPLICIT_COMPETITOR_PRICE_ALIASES)
            if price_col:
                return data, str(path)

    # Search for a specifically named pricing CSV (avoid selecting the transaction panel).
    for path in project_files(".csv"):
        name = path.name.lower()
        if path.name.lower().startswith("week2_day4_"):
            continue
        if "competitor" not in name or not ("price" in name or "pric" in name):
            continue
        data = read_csv(path)
        if resolve_column(data, EXPLICIT_COMPETITOR_PRICE_ALIASES):
            return data, str(path)

    # The user's dataset bundle may still be zipped in the project folder.
    for zip_path in project_files(".zip"):
        result = read_pricing_from_zip(zip_path)
        if result:
            return result

    csv_found = [str(path) for path in project_files(".csv")]
    zip_found = [str(path) for path in project_files(".zip")]
    raise FileNotFoundError(
        "No competitor pricing source was found.\n\n"
        "I checked for shared_data\\competitor_pricing.csv, data\\raw\\competitor_pricing.csv, "
        "known pricing CSVs, and competitor_pricing.csv inside ZIP files.\n\n"
        "CSV files found:\n  - " + ("\n  - ".join(csv_found) if csv_found else "(none)")
        + "\n\nZIP files found:\n  - " + ("\n  - ".join(zip_found) if zip_found else "(none)")
        + "\n\nIf your ZIP bundle is elsewhere, set PRICING_FILE to its full path, for example:\n"
        '$env:PRICING_FILE = "C:\\full\\path\\Causal_Pricing_Week1_Dataset_Bundle.zip"'
    )


def make_join_key(series: pd.Series, is_date: bool = False) -> pd.Series:
    """Normalize dates and ID fields for reliable joins."""
    if is_date:
        return pd.to_datetime(series, errors="coerce").dt.normalize()
    return series.astype("string").str.strip().str.upper().replace("", pd.NA)


def binary_flag(series: pd.Series) -> pd.Series:
    """Convert common promotion values to 0/1; leave unrecognized values missing."""
    numeric = pd.to_numeric(series, errors="coerce")
    result = pd.Series(float("nan"), index=series.index, dtype="float64")
    numeric_mask = numeric.notna()
    result.loc[numeric_mask] = (numeric.loc[numeric_mask] > 0).astype(float)
    text = series.astype("string").str.strip().str.lower()
    true_values = {"yes", "y", "true", "t", "1", "on", "active", "promo", "promotion"}
    false_values = {"no", "n", "false", "f", "0", "off", "inactive", "no promo"}
    result.loc[~numeric_mask & text.isin(true_values)] = 1.0
    result.loc[~numeric_mask & text.isin(false_values)] = 0.0
    return result


def stock_available_flag(series: pd.Series) -> pd.Series:
    """Map stock status to availability: in-stock/low-stock are available."""
    text = series.astype("string").str.strip().str.lower()
    result = pd.Series(float("nan"), index=series.index, dtype="float64")
    available = {
        "in stock", "instock", "low stock", "limited stock", "available",
        "yes", "true", "1", "in_stock",
    }
    unavailable = {
        "out of stock", "outofstock", "unavailable", "sold out", "no stock",
        "no", "false", "0", "out_of_stock",
    }
    result.loc[text.isin(available)] = 1.0
    result.loc[text.isin(unavailable)] = 0.0
    numeric = pd.to_numeric(series, errors="coerce")
    numeric_mask = numeric.notna()
    result.loc[numeric_mask] = (numeric.loc[numeric_mask] > 0).astype(float)
    return result


def drop_internal_columns(df: pd.DataFrame) -> pd.DataFrame:
    internal = [
        col for col in df.columns
        if str(col).startswith("__join_") or col in {"_merge", "__merge_status"}
    ]
    return df.drop(columns=internal, errors="ignore")


def main() -> None:
    print("=" * 72)
    print("WEEK 2 DAY 4 — COMPETITOR PRICING FEATURES")
    print("Member 2: Sandeep Pal")
    print(f"Project root: {PROJECT_ROOT}")
    print("=" * 72)

    if not PROJECT_ROOT.is_dir():
        raise FileNotFoundError(
            f"Project root does not exist: {PROJECT_ROOT}\n"
            "Save this script inside the project's code folder, then run it there."
        )

    panel_path, panel = choose_panel_file()
    pricing, pricing_source = choose_pricing_source()

    # Resolve the actual field names used by the supplied project data.
    panel_date = resolve_column(panel, DATE_ALIASES, "PANEL_DATE_COLUMN", True, "panel date")
    panel_market = resolve_column(panel, MARKET_ALIASES, "PANEL_MARKET_COLUMN", True, "panel market/region")
    pricing_date = resolve_column(pricing, DATE_ALIASES, "PRICING_DATE_COLUMN", True, "pricing quote date")
    pricing_market = resolve_column(pricing, MARKET_ALIASES, "PRICING_MARKET_COLUMN", True, "pricing market/region")
    panel_product = resolve_column(panel, PRODUCT_ALIASES, "PANEL_PRODUCT_COLUMN")
    pricing_product = resolve_column(pricing, PRODUCT_ALIASES, "PRICING_PRODUCT_COLUMN")
    price_col = resolve_column(pricing, PRICE_ALIASES, "PRICING_PRICE_COLUMN", True, "competitor price")
    competitor_col = resolve_column(pricing, COMPETITOR_ALIASES)
    discount_col = resolve_column(pricing, DISCOUNT_ALIASES)
    promo_col = resolve_column(pricing, PROMO_ALIASES)
    stock_col = resolve_column(pricing, STOCK_ALIASES)
    own_price_col = resolve_column(panel, OWN_PRICE_ALIASES)

    use_product_key = bool(panel_product and pricing_product)
    join_keys = ["__join_date", "__join_market"]
    if use_product_key:
        join_keys.append("__join_product")

    print(f"Modeling panel: {panel_path}")
    print(f"Pricing source: {pricing_source}")
    print(f"Panel rows: {len(panel):,}")
    print(f"Pricing source rows: {len(pricing):,}")
    print(f"Date key: {panel_date} <-> {pricing_date}")
    print(f"Market key: {panel_market} <-> {pricing_market}")
    print(f"Product key used: {'yes' if use_product_key else 'no'}")
    print(f"Competitor price column: {price_col}")
    print(f"Own selling-price column: {own_price_col or 'not found; gap/ratio/index will be omitted'}")

    panel_work = panel.copy()
    pricing_work = pricing.copy()
    panel_work["__join_date"] = make_join_key(panel_work[panel_date], is_date=True)
    panel_work["__join_market"] = make_join_key(panel_work[panel_market])
    pricing_work["__join_date"] = make_join_key(pricing_work[pricing_date], is_date=True)
    pricing_work["__join_market"] = make_join_key(pricing_work[pricing_market])
    if use_product_key:
        panel_work["__join_product"] = make_join_key(panel_work[panel_product])
        pricing_work["__join_product"] = make_join_key(pricing_work[pricing_product])

    invalid_key_mask = pricing_work[join_keys].isna().any(axis=1)
    invalid_keys = pricing_work.loc[invalid_key_mask].copy()
    if not invalid_keys.empty:
        invalid_keys["invalid_key_reason"] = invalid_keys.apply(
            lambda row: ", ".join(
                key.replace("__join_", "") for key in join_keys if pd.isna(row[key])
            ),
            axis=1,
        )
    else:
        invalid_keys["invalid_key_reason"] = pd.Series(dtype="object")

    # Convert prices to numeric and exclude zero/negative prices from price statistics.
    pricing_work["__price_numeric"] = pd.to_numeric(pricing_work[price_col], errors="coerce")
    pricing_work.loc[pricing_work["__price_numeric"] <= 0, "__price_numeric"] = float("nan")
    if discount_col:
        pricing_work["__discount_numeric"] = pd.to_numeric(pricing_work[discount_col], errors="coerce")
    if promo_col:
        pricing_work["__promo_flag"] = binary_flag(pricing_work[promo_col])
    if stock_col:
        pricing_work["__stock_available_flag"] = stock_available_flag(pricing_work[stock_col])

    valid_pricing = pricing_work.loc[~invalid_key_mask].copy()
    if valid_pricing.empty:
        raise ValueError("The pricing source has no rows with valid date/market join keys.")

    aggregations = {
        "competitor_price_mean": ("__price_numeric", "mean"),
        "competitor_price_median": ("__price_numeric", "median"),
        "competitor_price_min": ("__price_numeric", "min"),
        "competitor_price_max": ("__price_numeric", "max"),
        "competitor_price_std": ("__price_numeric", "std"),
        "competitor_price_record_count": ("__price_numeric", "count"),
    }
    if competitor_col:
        aggregations["competitor_unique_count"] = (competitor_col, "nunique")
    if discount_col:
        aggregations["competitor_discount_mean"] = ("__discount_numeric", "mean")
        aggregations["competitor_discount_max"] = ("__discount_numeric", "max")
    if promo_col:
        aggregations["competitor_promo_share"] = ("__promo_flag", "mean")
    if stock_col:
        aggregations["competitor_stock_available_share"] = ("__stock_available_flag", "mean")

    # One pricing row per date/market/product join key prevents row multiplication.
    pricing_features = (
        valid_pricing.groupby(join_keys, dropna=False)
        .agg(**aggregations)
        .reset_index()
    )

    entity_keys = ["__join_market"] + (["__join_product"] if use_product_key else [])
    pricing_features = pricing_features.sort_values(entity_keys + ["__join_date"])
    pricing_features["competitor_price_change_pct"] = (
        pricing_features.groupby(entity_keys, dropna=False)["competitor_price_mean"]
        .pct_change()
        .mul(100)
        .replace([float("inf"), float("-inf")], float("nan"))
    )

    # Remove stale copies if rerunning the script on a panel with prior Day-4 features.
    panel_work = panel_work.drop(
        columns=[col for col in FEATURE_COLUMNS if col in panel_work.columns],
        errors="ignore",
    )

    result = panel_work.merge(
        pricing_features,
        on=join_keys,
        how="left",
        validate="many_to_one",
        indicator="_merge",
    )
    result["competitor_price_record_count"] = (
        pd.to_numeric(result["competitor_price_record_count"], errors="coerce")
        .fillna(0)
        .astype("int64")
    )

    result["pricing_feature_join_status"] = "NO_MATCH"
    key_match = result["_merge"].eq("both")
    has_valid_price = result["competitor_price_record_count"].gt(0)
    result.loc[key_match & ~has_valid_price, "pricing_feature_join_status"] = "KEY_MATCH_NO_VALID_PRICE"
    result.loc[key_match & has_valid_price, "pricing_feature_join_status"] = "MATCHED"

    # Derived price comparison features use the panel's own selling price, if available.
    if own_price_col:
        own_price = pd.to_numeric(result[own_price_col], errors="coerce")
        competitor_mean = pd.to_numeric(result["competitor_price_mean"], errors="coerce")
        valid_comparison = own_price.notna() & competitor_mean.gt(0)
        result["price_gap_vs_competitor"] = (own_price - competitor_mean).where(valid_comparison)
        result["price_ratio_vs_competitor"] = (own_price / competitor_mean).where(valid_comparison)
        # 100 means our selling price equals the average competitor price.
        result["relative_price_index"] = (100 * own_price / competitor_mean).where(valid_comparison)

    if len(result) != len(panel):
        raise RuntimeError(
            f"Panel row count changed from {len(panel):,} to {len(result):,}. "
            "Stop and inspect the join keys before using this output."
        )

    unmatched = result.loc[result["pricing_feature_join_status"] != "MATCHED"].copy()
    status_counts = result["pricing_feature_join_status"].value_counts()

    coverage = (
        result.groupby(panel_market, dropna=False)
        .agg(
            panel_rows=("pricing_feature_join_status", "size"),
            matched_rows=("pricing_feature_join_status", lambda values: (values == "MATCHED").sum()),
            key_match_no_valid_price_rows=(
                "pricing_feature_join_status",
                lambda values: (values == "KEY_MATCH_NO_VALID_PRICE").sum(),
            ),
            no_match_rows=("pricing_feature_join_status", lambda values: (values == "NO_MATCH").sum()),
        )
        .reset_index()
    )
    coverage["matched_rate_pct"] = (
        100 * coverage["matched_rows"] / coverage["panel_rows"]
    ).round(2)

    matched_count = int(status_counts.get("MATCHED", 0))
    panel_count = len(panel)
    join_summary = pd.DataFrame([{
        "panel_file": str(panel_path),
        "pricing_source": pricing_source,
        "panel_rows": panel_count,
        "pricing_source_rows": len(pricing),
        "pricing_rows_with_invalid_keys": int(invalid_key_mask.sum()),
        "panel_date_column": panel_date,
        "pricing_date_column": pricing_date,
        "panel_market_column": panel_market,
        "pricing_market_column": pricing_market,
        "panel_product_column": panel_product or "not available",
        "pricing_product_column": pricing_product or "not available",
        "product_key_used": use_product_key,
        "competitor_price_column": price_col,
        "own_selling_price_column": own_price_col or "not available",
        "matched_panel_rows": matched_count,
        "key_match_no_valid_price_rows": int(status_counts.get("KEY_MATCH_NO_VALID_PRICE", 0)),
        "no_match_panel_rows": int(status_counts.get("NO_MATCH", 0)),
        "matched_rate_pct": round(100 * matched_count / panel_count, 2) if panel_count else 0.0,
    }])

    profile_rows = []
    for column in FEATURE_COLUMNS:
        if column not in result.columns:
            continue
        values = pd.to_numeric(result[column], errors="coerce")
        profile_rows.append({
            "feature": column,
            "non_missing_count": int(values.notna().sum()),
            "missing_count": int(values.isna().sum()),
            "minimum": values.min(),
            "maximum": values.max(),
            "mean": values.mean(),
        })
    feature_profile = pd.DataFrame(profile_rows)

    # Save all generated artifacts. Do not overwrite or alter source CSVs.
    drop_internal_columns(result).to_csv(OUT_PANEL, index=False, encoding="utf-8-sig")
    drop_internal_columns(unmatched).to_csv(OUT_UNMATCHED, index=False, encoding="utf-8-sig")
    drop_internal_columns(invalid_keys).to_csv(OUT_INVALID_KEYS, index=False, encoding="utf-8-sig")
    join_summary.to_csv(OUT_JOIN_SUMMARY, index=False, encoding="utf-8-sig")
    coverage.to_csv(OUT_COVERAGE, index=False, encoding="utf-8-sig")
    feature_profile.to_csv(OUT_PROFILE, index=False, encoding="utf-8-sig")

    report = f"""# Week 2 Day 4 — Competitor Pricing Feature Integration

**Owner:** Sandeep Pal (Member 2)

## Input files
- Modeling panel: `{panel_path}`
- Pricing source: `{pricing_source}`

## Join configuration
- Panel date: `{panel_date}`
- Pricing date: `{pricing_date}`
- Panel market: `{panel_market}`
- Pricing market: `{pricing_market}`
- Panel product: `{panel_product or 'not available'}`
- Pricing product: `{pricing_product or 'not available'}`
- Product key used: `{use_product_key}`
- Competitor price field: `{price_col}`
- Own selling-price field: `{own_price_col or 'not available'}`

## Join results
- Panel rows: {panel_count:,}
- Pricing source rows: {len(pricing):,}
- Pricing rows with invalid join keys: {int(invalid_key_mask.sum()):,}
- Matched panel rows: {matched_count:,}
- Key matched but no valid positive price: {int(status_counts.get('KEY_MATCH_NO_VALID_PRICE', 0)):,}
- No matching pricing keys: {int(status_counts.get('NO_MATCH', 0)):,}
- Matched rate: {join_summary.loc[0, 'matched_rate_pct']}%

## Features
- Competitor price mean, median, minimum, maximum, standard deviation and record count
- Unique competitor count (when a competitor ID exists)
- Mean/maximum competitor discount (when discount data exists)
- Competitor promotion share (when promotion data exists)
- Competitor stock availability share (when stock status exists)
- Competitor price change percentage over time
- Price gap = panel selling price − mean competitor price (when own selling price exists)
- Price ratio = panel selling price ÷ mean competitor price (when own selling price exists)
- Relative price index = 100 × price ratio; 100 means equal to mean competitor price

## Output files
- Main panel: `{OUT_PANEL}`
- Unmatched panel rows: `{OUT_UNMATCHED}`
- Invalid pricing keys: `{OUT_INVALID_KEYS}`
- Join summary: `{OUT_JOIN_SUMMARY}`
- Market coverage: `{OUT_COVERAGE}`
- Feature profile: `{OUT_PROFILE}`

## Checks before causal modeling
1. Review the matched rate in the join summary.
2. Review market-level coverage and unmatched rows.
3. Check that the main panel row count equals the input panel row count.
4. Do not interpret a low match rate as success; verify that dates, region IDs and product IDs align.
5. The source bundle may be read directly from its ZIP file; it is not necessary to extract it manually.
"""
    OUT_REPORT.write_text(report, encoding="utf-8")

    print("\nSUCCESS — Day-4 pricing features were generated.")
    print("Join status counts:")
    print(result["pricing_feature_join_status"].value_counts(dropna=False).to_string())
    print("\nCreated files:")
    for path in [OUT_PANEL, OUT_UNMATCHED, OUT_INVALID_KEYS, OUT_JOIN_SUMMARY, OUT_COVERAGE, OUT_PROFILE, OUT_REPORT]:
        print(f"  {path}")
    print("\nNext: inspect the join summary and coverage report before committing outputs.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}")
        print(
            "\nIf a column is missing, use the column names shown in the error. "
            "If no pricing source was found, put the dataset ZIP or competitor_pricing.csv "
            "inside your project folder, or set PRICING_FILE in PowerShell."
        )
        sys.exit(1)