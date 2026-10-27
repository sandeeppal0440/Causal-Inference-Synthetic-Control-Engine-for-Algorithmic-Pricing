from __future__ import annotations

import io
import os
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(os.getenv("PROJECT_ROOT", str(Path(__file__).resolve().parents[1]))).expanduser().resolve()
OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"

OUT_PANEL = OUTPUT_DIR / "week3_day5_final_pricing_handoff_panel.csv"
OUT_MISSING = OUTPUT_DIR / "week3_day5_rows_missing_pricing_coverage.csv"
OUT_OVERALL = REPORT_DIR / "week3_day5_pricing_coverage_overall.csv"
OUT_REGION = REPORT_DIR / "week3_day5_pricing_coverage_by_region.csv"
OUT_PRODUCT = REPORT_DIR / "week3_day5_pricing_coverage_by_product.csv"
OUT_TREATMENT = REPORT_DIR / "week3_day5_pricing_coverage_by_treatment_phase.csv"
OUT_DICTIONARY = REPORT_DIR / "week3_day5_feature_dictionary.csv"
OUT_VALIDATION = REPORT_DIR / "week3_day5_pricing_handoff_validation.csv"
OUT_NOTES = REPORT_DIR / "week3_day5_final_pricing_handoff_notes.md"

DATE_ALIASES = ["analysis_date", "date", "date_id", "quote_date", "pricing_date", "timestamp", "day", "week_start", "transaction_date", "event_date", "panel_date"]
REGION_ALIASES = ["region_id", "market_id", "region", "market", "region_name", "market_name", "country", "geography", "city", "area"]
PRODUCT_ALIASES = ["product_id", "product", "product_name", "sku", "item_id", "item", "product_code", "category", "product_category"]
OWN_PRICE_ALIASES = ["own_selling_price", "average_selling_price", "avg_selling_price", "selling_price_mean", "selling_price", "own_price", "own_price_mean", "unit_selling_price", "avg_unit_price", "unit_price_mean", "product_price", "retail_price", "sales_price", "our_price", "list_price"]
COMPETITOR_PRICE_ALIASES = ["day5_competitor_price_mean", "daily_competitor_price_mean", "day4_daily_competitor_price_mean", "competitor_price_mean", "mean_competitor_price", "avg_competitor_price", "average_competitor_price", "competitor_price_avg", "competitor_price_median", "median_competitor_price", "average_competitor_unit_price", "mean_competitor_unit_price", "competitor_unit_price_mean", "competitor_price", "price_competitor", "competitor_price_usd", "competitor_price_local", "market_competitor_price"]
COMPETITOR_ID_ALIASES = ["competitor_id", "competitor_name", "vendor_id", "seller_id", "source_id"]
COMPETITOR_DISCOUNT_ALIASES = ["competitor_discount_pct", "competitor_discount_percent", "competitor_discount_percentage", "competitor_discount_mean", "mean_competitor_discount", "avg_competitor_discount", "competitor_discount_avg", "competitor_discount_rate", "competitor_discount", "discount_rate", "discount_pct", "discount_percentage", "discount_percent", "discount"]
COMPETITOR_PROMOTION_ALIASES = ["competitor_promo_flag", "competitor_promotion_flag", "competitor_promo_share", "competitor_promotion_share", "competitor_promotion_rate", "competitor_promo_rate", "is_competitor_promo", "competitor_promotion", "is_promotion", "is_promo", "promo_flag", "promotion_flag", "promotion", "promo"]
TREATMENT_PHASE_ALIASES = ["treatment_phase", "phase", "pre_post", "period", "event_period"]
TREATMENT_ALIASES = ["pricing_treatment_flag", "treatment_flag", "treated", "is_treated"]
OUTCOME_ALIASES = ["revenue", "total_revenue", "sales_revenue", "net_revenue", "average_demand_index", "demand_index", "units", "total_units", "quantity", "qty"]
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", "node_modules", ".idea"}


def norm(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def normalize_key(series: pd.Series) -> pd.Series:
    result = series.astype("string").str.strip()
    result = result.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "<NA>": pd.NA})
    return result.str.replace(r"^(\d+)\.0+$", r"\1", regex=True)


def numeric_values(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce").astype(float)
    cleaned = series.astype("string").str.strip().str.replace(",", "", regex=False)
    cleaned = cleaned.str.replace(r"[^0-9.\-]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce").astype(float)


def read_csv(path: Path, **kwargs: Any) -> pd.DataFrame:
    try:
        return pd.read_csv(path, low_memory=False, encoding="utf-8-sig", **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(path, low_memory=False, encoding="cp1252", **kwargs)


def resolve_column(
    frame: pd.DataFrame,
    aliases: list[str],
    env_name: str | None = None,
    required: bool = False,
    label: str = "column",
) -> str | None:
    if env_name and os.getenv(env_name, "").strip():
        wanted = os.getenv(env_name, "").strip()
        for column in frame.columns:
            if str(column).strip().lower() == wanted.lower() or norm(column) == norm(wanted):
                return str(column)
        raise ValueError(f"{env_name}='{wanted}' was not found. Available columns: {list(frame.columns)}")
    by_norm: dict[str, str] = {}
    for column in frame.columns:
        by_norm.setdefault(norm(column), str(column))
    for alias in aliases:
        found = by_norm.get(norm(alias))
        if found is not None:
            return found
    if required:
        raise ValueError(f"Could not identify required {label}. Available columns: {list(frame.columns)}")
    return None


def display_path(path_or_label: str | Path) -> str:
    text = str(path_or_label)
    if "!" in text:
        archive, member = text.split("!", 1)
        return f"{display_path(archive)}!{member}"
    path = Path(text).expanduser()
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except (ValueError, OSError):
        return path.name


def configured_path(env_name: str) -> Path | None:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"{env_name} points to a file that does not exist: {path}")
    return path


def should_skip(path: Path) -> bool:
    return any(part.lower() in SKIP_DIRS for part in path.parts)


def read_named_from_zip(zip_path: Path, basename: str) -> tuple[pd.DataFrame, str] | None:
    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            names = [name for name in archive.namelist() if Path(name).name.lower() == basename.lower()]
            if not names:
                return None
            names.sort(key=lambda name: (0 if "shared_data/" in name.lower().replace("\\", "/") else 1, len(name), name.lower()))
            member = names[0]
            raw = archive.read(member)
            try:
                frame = pd.read_csv(io.BytesIO(raw), low_memory=False, encoding="utf-8-sig")
            except UnicodeDecodeError:
                frame = pd.read_csv(io.BytesIO(raw), low_memory=False, encoding="cp1252")
            return frame, f"{zip_path}!{member}"
    except (OSError, zipfile.BadZipFile):
        return None


def find_named_csv(basename: str, env_name: str | None = None) -> tuple[pd.DataFrame, str] | None:
    override = configured_path(env_name) if env_name else None
    if override:
        if override.suffix.lower() == ".zip":
            found = read_named_from_zip(override, basename)
            if found is None:
                raise FileNotFoundError(f"Could not find {basename} inside {override}")
            return found
        return read_csv(override), str(override)

    preferred = [
        PROJECT_ROOT / "shared_data" / basename,
        PROJECT_ROOT / "data" / "raw" / basename,
        PROJECT_ROOT / "data" / "processed" / basename,
        PROJECT_ROOT / "project_inputs" / basename,
        PROJECT_ROOT / basename,
    ]
    for path in preferred:
        if path.is_file():
            return read_csv(path), str(path)
    if PROJECT_ROOT.exists():
        matches = [path for path in PROJECT_ROOT.rglob(basename) if path.is_file() and not should_skip(path)]
        matches.sort(key=lambda path: (0 if "shared_data" in [part.lower() for part in path.parts] else 1, len(path.parts), str(path).lower()))
        if matches:
            return read_csv(matches[0]), str(matches[0])
        archives = [path for path in PROJECT_ROOT.rglob("*.zip") if path.is_file() and not should_skip(path)]
        archives.sort(key=lambda path: (0 if ("dataset" in path.name.lower() or "bundle" in path.name.lower()) else 1, len(path.parts), str(path).lower()))
        for archive in archives:
            found = read_named_from_zip(archive, basename)
            if found is not None:
                return found
    return None


def build_daily_transaction_panel(tx: pd.DataFrame) -> pd.DataFrame:
    date_col = resolve_column(tx, DATE_ALIASES, "TRANSACTION_DATE_COLUMN", required=True, label="transaction date")
    region_col = resolve_column(tx, REGION_ALIASES, "TRANSACTION_REGION_COLUMN", required=True, label="transaction region")
    product_col = resolve_column(tx, PRODUCT_ALIASES, "TRANSACTION_PRODUCT_COLUMN", required=True, label="transaction product")
    own_col = resolve_column(tx, OWN_PRICE_ALIASES, "TRANSACTION_OWN_PRICE_COLUMN")
    revenue_col = resolve_column(tx, ["revenue", "total_revenue", "sales_revenue", "net_revenue"])
    units_col = resolve_column(tx, ["units", "total_units", "quantity", "qty"])
    treatment_col = resolve_column(tx, TREATMENT_ALIASES)
    phase_col = resolve_column(tx, TREATMENT_PHASE_ALIASES)
    region_name_col = resolve_column(tx, ["region_name", "market_name", "country_name"])
    product_name_col = resolve_column(tx, ["product_name", "item_name"])
    work = pd.DataFrame({
        "analysis_date": pd.to_datetime(tx[date_col], errors="coerce").dt.normalize(),
        "region_id": normalize_key(tx[region_col]),
        "product_id": normalize_key(tx[product_col]),
    })
    if own_col:
        work["__own_price"] = numeric_values(tx[own_col]).where(numeric_values(tx[own_col]) > 0)
    if revenue_col:
        work["__revenue"] = numeric_values(tx[revenue_col])
    if units_col:
        work["__units"] = numeric_values(tx[units_col])
    if treatment_col:
        work["__treatment"] = numeric_values(tx[treatment_col])
    if phase_col:
        work["__phase"] = tx[phase_col].astype("string")
    if region_name_col:
        work["region_name"] = tx[region_name_col].astype("string")
    if product_name_col:
        work["product_name"] = tx[product_name_col].astype("string")
    keys = ["analysis_date", "region_id", "product_id"]
    work = work.dropna(subset=keys)
    aggregations: dict[str, tuple[str, str]] = {"transaction_count": ("analysis_date", "size")}
    if "__own_price" in work:
        aggregations["average_selling_price"] = ("__own_price", "mean")
    if "__revenue" in work:
        aggregations["total_revenue"] = ("__revenue", "sum")
    if "__units" in work:
        aggregations["total_units"] = ("__units", "sum")
    if "__treatment" in work:
        aggregations["pricing_treatment_flag"] = ("__treatment", "max")
    if "__phase" in work:
        aggregations["treatment_phase"] = ("__phase", "first")
    if "region_name" in work:
        aggregations["region_name"] = ("region_name", "first")
    if "product_name" in work:
        aggregations["product_name"] = ("product_name", "first")
    return work.groupby(keys, dropna=False, as_index=False).agg(**aggregations)


def choose_panel() -> tuple[pd.DataFrame, str]:
    override = configured_path("FINAL_SAMPLE_FILE") or configured_path("PANEL_FILE")
    if override:
        frame = read_csv(override)
        for aliases, env, label in [
            (DATE_ALIASES, "PANEL_DATE_COLUMN", "date"),
            (REGION_ALIASES, "PANEL_REGION_COLUMN", "region"),
            (PRODUCT_ALIASES, "PANEL_PRODUCT_COLUMN", "product"),
        ]:
            resolve_column(frame, aliases, env, required=True, label=f"analysis panel {label}")
        return frame, display_path(override)

    candidates = [
        OUTPUT_DIR / "week3_final_analysis_sample.csv",
        OUTPUT_DIR / "final_analysis_sample.csv",
        OUTPUT_DIR / "week3_analysis_panel.csv",
        OUTPUT_DIR / "week3_day4_pricing_robustness_panel.csv",
        OUTPUT_DIR / "week3_day3_pricing_heterogeneity_panel.csv",
        OUTPUT_DIR / "week3_day2_member2_pricing_feature_panel.csv",
        OUTPUT_DIR / "week2_day5_final_modeling_panel.csv",
        OUTPUT_DIR / "week2_day4_pricing_feature_panel.csv",
        OUTPUT_DIR / "week2_day3_modeling_panel_quality_audited.csv",
        OUTPUT_DIR / "week2_day2_pre_post_panel.csv",
        OUTPUT_DIR / "week2_day1_modeling_panel_candidate.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "project_inputs" / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "data" / "processed" / "regional_product_daily_aggregated_new.csv",
    ]
    for path in candidates:
        if path.is_file():
            frame = read_csv(path)
            try:
                resolve_column(frame, DATE_ALIASES, "PANEL_DATE_COLUMN", required=True, label="analysis panel date")
                resolve_column(frame, REGION_ALIASES, "PANEL_REGION_COLUMN", required=True, label="analysis panel region")
                resolve_column(frame, PRODUCT_ALIASES, "PANEL_PRODUCT_COLUMN", required=True, label="analysis panel product")
            except ValueError:
                continue
            return frame, display_path(path)

    tx = find_named_csv("regional_transactions.csv", "TRANSACTIONS_FILE")
    if tx is None:
        raise FileNotFoundError(
            "No final analysis panel or daily aggregate was found, and regional_transactions.csv was not found. "
            "Run the Week 2/3 panel pipeline first, keep the dataset ZIP under the project root, or set FINAL_SAMPLE_FILE / TRANSACTIONS_FILE."
        )
    panel = build_daily_transaction_panel(tx[0])
    return panel, f"daily transaction panel built from {display_path(tx[1])}"


def parse_flag(series: pd.Series) -> pd.Series:
    text = series.astype("string").str.strip().str.lower().fillna("")
    numeric = numeric_values(series)
    negative = text.str.contains(r"\b(?:no|not|false|off|none|regular|normal|never)\b", regex=True)
    positive = text.str.contains(r"\b(?:yes|true|on|promo|promotion|sale|discounted)\b", regex=True)
    numeric = numeric.mask(numeric.isna() & negative, 0.0)
    numeric = numeric.mask(numeric.isna() & positive & ~negative, 1.0)
    return numeric.where(numeric.between(0, 1))


def daily_pricing_aggregate(pricing: pd.DataFrame, source: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    date_col = resolve_column(pricing, DATE_ALIASES, "PRICING_DATE_COLUMN", required=True, label="competitor quote date")
    region_col = resolve_column(pricing, REGION_ALIASES, "PRICING_REGION_COLUMN", required=True, label="competitor region")
    product_col = resolve_column(pricing, PRODUCT_ALIASES, "PRICING_PRODUCT_COLUMN", required=True, label="competitor product")
    price_col = resolve_column(pricing, ["competitor_price", "competitor_unit_price", "price_competitor", "market_competitor_price", "price"], "COMPETITOR_PRICE_COLUMN", required=True, label="competitor price")
    competitor_id_col = resolve_column(pricing, COMPETITOR_ID_ALIASES, "COMPETITOR_ID_COLUMN")
    discount_col = resolve_column(pricing, COMPETITOR_DISCOUNT_ALIASES, "COMPETITOR_DISCOUNT_COLUMN")
    promo_col = resolve_column(pricing, COMPETITOR_PROMOTION_ALIASES, "COMPETITOR_PROMOTION_COLUMN")
    quote_id_col = resolve_column(pricing, ["quote_id", "quoteid", "pricing_quote_id"])

    raw_rows = len(pricing)
    work = pricing.copy()
    duplicate_quote_ids_removed = 0
    exact_duplicate_rows_removed = 0
    if quote_id_col:
        has_quote_id = work[quote_id_col].notna()
        duplicate_quote_ids_removed = int(has_quote_id.sum() - work.loc[has_quote_id, quote_id_col].nunique())
        # Deduplicate only nonmissing quote IDs; do not collapse unrelated rows whose ID is missing.
        identified = work.loc[has_quote_id].drop_duplicates(subset=[quote_id_col], keep="first")
        unidentified = work.loc[~has_quote_id]
        work = pd.concat([identified, unidentified], ignore_index=True)
    exact_before = len(work)
    work = work.drop_duplicates(keep="first")
    exact_duplicate_rows_removed = exact_before - len(work)

    out = pd.DataFrame({
        "__date": pd.to_datetime(work[date_col], errors="coerce").dt.normalize(),
        "__region": normalize_key(work[region_col]),
        "__product": normalize_key(work[product_col]),
        "__raw_price": numeric_values(work[price_col]),
    })
    out["__valid_price"] = out["__raw_price"].where(out["__raw_price"] > 0)
    out["__raw_price_nonmissing"] = work[price_col].notna().to_numpy()
    out["__price_parse_failed"] = out["__raw_price_nonmissing"] & out["__raw_price"].isna()
    out["__nonpositive_price"] = out["__raw_price"].notna() & (out["__raw_price"] <= 0)
    if competitor_id_col:
        out["__competitor_id"] = normalize_key(work[competitor_id_col])
    if discount_col:
        out["__discount"] = numeric_values(work[discount_col])
    if promo_col:
        out["__promo"] = parse_flag(work[promo_col])

    keys = ["__date", "__region", "__product"]
    invalid_key_rows = int(out[keys].isna().any(axis=1).sum())
    valid = out.dropna(subset=keys).copy()
    if valid.empty:
        raise ValueError(f"No valid date-region-product keys were found in competitor pricing source: {source}")

    agg_spec: dict[str, tuple[str, str]] = {
        "day5_competitor_quote_count": ("__raw_price", "size"),
        "day5_valid_competitor_price_count": ("__valid_price", "count"),
        "day5_competitor_price_mean": ("__valid_price", "mean"),
        "day5_competitor_price_median": ("__valid_price", "median"),
        "day5_competitor_price_min": ("__valid_price", "min"),
        "day5_competitor_price_max": ("__valid_price", "max"),
        "day5_invalid_or_missing_price_quote_count": ("__valid_price", lambda s: int(s.isna().sum())),
    }
    if "__competitor_id" in valid:
        agg_spec["day5_unique_competitor_count"] = ("__competitor_id", "nunique")
    if "__discount" in valid:
        agg_spec["day5_competitor_discount_mean_source_units"] = ("__discount", "mean")
    if "__promo" in valid:
        agg_spec["day5_competitor_promotion_share"] = ("__promo", "mean")
    daily = valid.groupby(keys, dropna=False, as_index=False).agg(**agg_spec)
    daily = daily.rename(columns={"__date": "day5_analysis_date", "__region": "day5_region_key", "__product": "day5_product_key"})
    diagnostics = {
        "source": source,
        "source_rows_before_deduplication": raw_rows,
        "source_rows_after_deduplication": len(work),
        "duplicate_quote_ids_removed": duplicate_quote_ids_removed,
        "exact_duplicate_rows_removed": exact_duplicate_rows_removed,
        "source_rows_with_invalid_keys": invalid_key_rows,
        "source_missing_or_unparseable_prices": int(out["__valid_price"].isna().sum()),
        "source_unparseable_nonmissing_prices": int(out["__price_parse_failed"].sum()),
        "source_nonpositive_prices": int(out["__nonpositive_price"].sum()),
        "source_date_column": date_col,
        "source_region_column": region_col,
        "source_product_column": product_col,
        "source_price_column": price_col,
        "source_competitor_id_column": competitor_id_col or "not available",
        "source_discount_column": discount_col or "not available",
        "source_promotion_column": promo_col or "not available",
    }
    return daily, diagnostics


def pct(numerator: int | float, denominator: int | float) -> float:
    if not denominator:
        return float("nan")
    return round(100.0 * float(numerator) / float(denominator), 2)


def group_coverage(frame: pd.DataFrame, group_col: str, label_col: str | None = None) -> pd.DataFrame:
    work = frame.copy()
    work[group_col] = work[group_col].astype("string").fillna("(missing)")
    grouping = [group_col]
    if label_col and label_col in work.columns and label_col != group_col:
        work[label_col] = work[label_col].astype("string").fillna("(missing)")
        grouping.append(label_col)
    records: list[dict[str, Any]] = []
    for group_key, part in work.groupby(grouping, dropna=False, sort=True):
        if not isinstance(group_key, tuple):
            group_key = (group_key,)
        record = {col: str(value) for col, value in zip(grouping, group_key)}
        n = len(part)
        record["sample_rows"] = n
        record["rows_with_valid_competitor_price"] = int(part["day5_competitor_price_mean"].notna().sum())
        record["competitor_price_coverage_pct"] = pct(record["rows_with_valid_competitor_price"], n)
        record["rows_missing_competitor_price"] = int(part["day5_competitor_price_mean"].isna().sum())
        record["rows_with_no_quote_match"] = int((part["day5_pricing_coverage_status"] == "no_competitor_quote_match").sum())
        record["rows_with_quotes_but_no_valid_price"] = int((part["day5_pricing_coverage_status"] == "matched_quotes_no_valid_price").sum())
        record["own_price_coverage_pct"] = pct(int(part["day5_own_price"].notna().sum()), n)
        record["price_gap_coverage_pct"] = pct(int(part["day5_price_gap_own_minus_competitor"].notna().sum()), n)
        record["promotion_signal_coverage_pct"] = pct(int(part["day5_competitor_promotion_share"].notna().sum()), n)
        record["discount_signal_coverage_pct"] = pct(int(part["day5_competitor_discount_mean_source_units"].notna().sum()), n)
        record["median_relative_price_index"] = round(float(part["day5_relative_price_index"].median()), 4) if part["day5_relative_price_index"].notna().any() else np.nan
        records.append(record)
    return pd.DataFrame(records)


def markdown_table(frame: pd.DataFrame, max_rows: int = 20) -> str:
    if frame.empty:
        return "(No rows available.)"
    view = frame.head(max_rows).copy()
    headers = [str(c) for c in view.columns]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for _, row in view.iterrows():
        cells = []
        for value in row.tolist():
            if pd.isna(value):
                cell = ""
            elif isinstance(value, (float, np.floating)):
                cell = f"{float(value):.4g}"
            else:
                cell = str(value)
            cells.append(cell.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    if len(frame) > max_rows:
        lines.append(f"\n_Showing {max_rows} of {len(frame)} rows._")
    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    panel, panel_source = choose_panel()
    if panel.empty:
        raise ValueError(f"The selected final analysis sample is empty: {panel_source}")
    date_col = resolve_column(panel, DATE_ALIASES, "PANEL_DATE_COLUMN", required=True, label="panel date")
    region_col = resolve_column(panel, REGION_ALIASES, "PANEL_REGION_COLUMN", required=True, label="panel region")
    product_col = resolve_column(panel, PRODUCT_ALIASES, "PANEL_PRODUCT_COLUMN", required=True, label="panel product")
    own_col = resolve_column(panel, OWN_PRICE_ALIASES, "PANEL_OWN_PRICE_COLUMN")
    existing_price_col = resolve_column(panel, COMPETITOR_PRICE_ALIASES, "PANEL_COMPETITOR_PRICE_COLUMN")
    treatment_phase_col = resolve_column(panel, TREATMENT_PHASE_ALIASES)
    treatment_col = resolve_column(panel, TREATMENT_ALIASES)
    outcome_col = resolve_column(panel, OUTCOME_ALIASES)

    base = panel.copy().reset_index(drop=True)
    base["__day5_row_id"] = np.arange(len(base))
    base["__day5_date"] = pd.to_datetime(base[date_col], errors="coerce").dt.normalize()
    base["__day5_region"] = normalize_key(base[region_col])
    base["__day5_product"] = normalize_key(base[product_col])
    base["day5_own_price"] = numeric_values(base[own_col]).where(numeric_values(base[own_col]) > 0) if own_col else np.nan
    base_key_missing = int(base[["__day5_date", "__day5_region", "__day5_product"]].isna().any(axis=1).sum())
    valid_key_base = base.dropna(subset=["__day5_date", "__day5_region", "__day5_product"])
    unique_valid_keys = int(valid_key_base[["__day5_date", "__day5_region", "__day5_product"]].drop_duplicates().shape[0])
    duplicate_panel_key_rows = int(len(valid_key_base) - unique_valid_keys)

    pricing_loaded = find_named_csv("competitor_pricing.csv", "PRICING_FILE")
    pricing_diagnostics: dict[str, Any] = {}
    raw_pricing_used = pricing_loaded is not None
    if raw_pricing_used:
        pricing, pricing_source = pricing_loaded
        daily, pricing_diagnostics = daily_pricing_aggregate(pricing, pricing_source)
        # Drop any prior Day 5 fields so reruns are deterministic.
        prior_day5 = [col for col in base.columns if str(col).startswith("day5_")]
        base = base.drop(columns=prior_day5, errors="ignore")
        base["day5_own_price"] = numeric_values(panel[own_col]).where(numeric_values(panel[own_col]) > 0).to_numpy() if own_col else np.nan
        join_left = base[["__day5_row_id", "__day5_date", "__day5_region", "__day5_product"]].copy()
        join_left = join_left.merge(
            daily,
            left_on=["__day5_date", "__day5_region", "__day5_product"],
            right_on=["day5_analysis_date", "day5_region_key", "day5_product_key"],
            how="left",
            validate="many_to_one",
            sort=False,
        ).sort_values("__day5_row_id", kind="stable")
        generated_cols = [col for col in daily.columns if col.startswith("day5_") and col not in {"day5_analysis_date", "day5_region_key", "day5_product_key"}]
        for col in generated_cols:
            base[col] = join_left[col].to_numpy()
        base["day5_competitor_price_source"] = "raw_competitor_pricing_daily_aggregate"
    else:
        if not existing_price_col:
            raise FileNotFoundError(
                "No raw competitor_pricing.csv was found and the selected final sample has no recognizable competitor-price column. "
                "Place shared_data/competitor_pricing.csv or its dataset ZIP under the project root, or set PRICING_FILE / PANEL_COMPETITOR_PRICE_COLUMN."
            )
        base["day5_competitor_price_mean"] = numeric_values(panel[existing_price_col]).where(numeric_values(panel[existing_price_col]) > 0).to_numpy()
        base["day5_competitor_price_median"] = base["day5_competitor_price_mean"]
        quote_count_col = resolve_column(panel, ["day4_competitor_quote_count", "competitor_quote_count", "quote_count", "competitor_count"])
        valid_count_col = resolve_column(panel, ["day4_valid_price_quote_count", "valid_price_quote_count", "competitor_valid_quote_count"])
        unique_count_col = resolve_column(panel, ["day5_unique_competitor_count", "unique_competitor_count", "competitor_count", "n_competitors"])
        base["day5_competitor_quote_count"] = numeric_values(panel[quote_count_col]).to_numpy() if quote_count_col else np.nan
        base["day5_valid_competitor_price_count"] = numeric_values(panel[valid_count_col]).to_numpy() if valid_count_col else np.nan
        base["day5_unique_competitor_count"] = numeric_values(panel[unique_count_col]).to_numpy() if unique_count_col else np.nan
        discount_col = resolve_column(panel, COMPETITOR_DISCOUNT_ALIASES)
        promo_col = resolve_column(panel, COMPETITOR_PROMOTION_ALIASES)
        base["day5_competitor_discount_mean_source_units"] = numeric_values(panel[discount_col]).to_numpy() if discount_col else np.nan
        base["day5_competitor_promotion_share"] = parse_flag(panel[promo_col]).to_numpy() if promo_col else np.nan
        base["day5_invalid_or_missing_price_quote_count"] = np.nan
        base["day5_competitor_price_min"] = np.nan
        base["day5_competitor_price_max"] = np.nan
        base["day5_competitor_price_source"] = f"existing panel column: {existing_price_col}"
        pricing_source = f"existing panel feature: {existing_price_col}"
        pricing_diagnostics = {
            "source": pricing_source,
            "source_rows_before_deduplication": "not available",
            "source_rows_after_deduplication": "not available",
            "duplicate_quote_ids_removed": "not available",
            "exact_duplicate_rows_removed": "not available",
            "source_rows_with_invalid_keys": "not available",
            "source_missing_or_unparseable_prices": "not available",
            "source_unparseable_nonmissing_prices": "not available",
            "source_nonpositive_prices": "not available",
            "source_date_column": "panel fallback",
            "source_region_column": "panel fallback",
            "source_product_column": "panel fallback",
            "source_price_column": existing_price_col,
            "source_competitor_id_column": "not available",
            "source_discount_column": discount_col or "not available",
            "source_promotion_column": promo_col or "not available",
        }

    # Canonical features: no imputation; only positive, observed prices are accepted.
    base["day5_competitor_price_mean"] = numeric_values(base["day5_competitor_price_mean"]).where(numeric_values(base["day5_competitor_price_mean"]) > 0)
    base["day5_price_gap_own_minus_competitor"] = base["day5_own_price"] - base["day5_competitor_price_mean"]
    base["day5_price_ratio_own_to_competitor"] = base["day5_own_price"] / base["day5_competitor_price_mean"]
    base["day5_relative_price_index"] = 100.0 * base["day5_price_ratio_own_to_competitor"]
    base["day5_competitor_price_available"] = base["day5_competitor_price_mean"].notna()
    base["day5_pricing_coverage_status"] = "matched_valid_price"
    if raw_pricing_used:
        base.loc[base["day5_competitor_quote_count"].isna(), "day5_pricing_coverage_status"] = "no_competitor_quote_match"
        base.loc[base["day5_competitor_quote_count"].notna() & base["day5_competitor_price_mean"].isna(), "day5_pricing_coverage_status"] = "matched_quotes_no_valid_price"
    else:
        base.loc[base["day5_competitor_price_mean"].isna(), "day5_pricing_coverage_status"] = "no_valid_price_in_panel"
    base.loc[base[["__day5_date", "__day5_region", "__day5_product"]].isna().any(axis=1), "day5_pricing_coverage_status"] = "missing_panel_key"
    base["day5_missing_pricing_reason"] = ""
    base.loc[base["day5_pricing_coverage_status"] == "no_competitor_quote_match", "day5_missing_pricing_reason"] = "No competitor quote matched on date + region + product."
    base.loc[base["day5_pricing_coverage_status"] == "matched_quotes_no_valid_price", "day5_missing_pricing_reason"] = "Quotes matched, but all competitor prices were missing, unparseable, or nonpositive."
    base.loc[base["day5_pricing_coverage_status"] == "no_valid_price_in_panel", "day5_missing_pricing_reason"] = "Selected panel does not contain a valid positive competitor price for this row."
    base.loc[base["day5_pricing_coverage_status"] == "missing_panel_key", "day5_missing_pricing_reason"] = "Date, region, or product key is missing/unparseable; row could not be matched reliably."
    base.loc[base["day5_pricing_coverage_status"] == "matched_valid_price", "day5_missing_pricing_reason"] = ""

    # Keep the original row order and all source rows.
    base = base.sort_values("__day5_row_id", kind="stable")
    enriched = base.drop(columns=["__day5_row_id", "__day5_date", "__day5_region", "__day5_product"], errors="ignore")
    enriched.to_csv(OUT_PANEL, index=False, encoding="utf-8-sig")

    missing = enriched.loc[enriched["day5_competitor_price_mean"].isna() | enriched["day5_pricing_coverage_status"].eq("missing_panel_key")].copy()
    preferred_missing_cols = [col for col in [date_col, region_col, product_col, "day5_own_price", "day5_competitor_quote_count", "day5_valid_competitor_price_count", "day5_pricing_coverage_status", "day5_missing_pricing_reason"] if col in missing.columns]
    missing[preferred_missing_cols].to_csv(OUT_MISSING, index=False, encoding="utf-8-sig")

    n = len(enriched)
    price_n = int(enriched["day5_competitor_price_mean"].notna().sum())
    own_n = int(enriched["day5_own_price"].notna().sum())
    gap_n = int(enriched["day5_price_gap_own_minus_competitor"].notna().sum())
    ratio_n = int(enriched["day5_price_ratio_own_to_competitor"].notna().sum())
    index_n = int(enriched["day5_relative_price_index"].notna().sum())
    promo_n = int(enriched["day5_competitor_promotion_share"].notna().sum())
    discount_n = int(enriched["day5_competitor_discount_mean_source_units"].notna().sum())
    no_match_n = int(enriched["day5_pricing_coverage_status"].eq("no_competitor_quote_match").sum())
    matched_no_valid_n = int(enriched["day5_pricing_coverage_status"].eq("matched_quotes_no_valid_price").sum())
    missing_key_n = int(enriched["day5_pricing_coverage_status"].eq("missing_panel_key").sum())
    overall = pd.DataFrame([{
        "panel_source": panel_source,
        "competitor_pricing_source": display_path(pricing_source),
        "sample_rows": n,
        "valid_date_region_product_key_rows": int(n - base_key_missing),
        "unique_valid_date_region_product_keys": unique_valid_keys,
        "duplicate_panel_key_rows_preserved": duplicate_panel_key_rows,
        "rows_missing_panel_keys": base_key_missing,
        "competitor_price_rows": price_n,
        "competitor_price_coverage_pct": pct(price_n, n),
        "rows_missing_competitor_price": int(n - price_n),
        "rows_with_no_quote_match": no_match_n,
        "rows_with_quotes_but_no_valid_price": matched_no_valid_n,
        "rows_missing_panel_key_status": missing_key_n,
        "own_price_coverage_pct": pct(own_n, n),
        "price_gap_coverage_pct": pct(gap_n, n),
        "price_ratio_coverage_pct": pct(ratio_n, n),
        "relative_price_index_coverage_pct": pct(index_n, n),
        "competitor_promotion_coverage_pct": pct(promo_n, n),
        "competitor_discount_coverage_pct": pct(discount_n, n),
        "no_imputation_applied": True,
        "source_units_verified_by_script": False,
    }])
    overall.to_csv(OUT_OVERALL, index=False, encoding="utf-8-sig")

    # Region/product-level coverage uses original ID columns so labels remain familiar.
    region_name_col = resolve_column(enriched, ["region_name", "market_name", "country_name"])
    product_name_col = resolve_column(enriched, ["product_name", "item_name"])
    region_group_col = region_col if region_col in enriched.columns else None
    product_group_col = product_col if product_col in enriched.columns else None
    region_summary = group_coverage(enriched, region_group_col, region_name_col) if region_group_col else pd.DataFrame()
    product_summary = group_coverage(enriched, product_group_col, product_name_col) if product_group_col else pd.DataFrame()
    region_summary.to_csv(OUT_REGION, index=False, encoding="utf-8-sig")
    product_summary.to_csv(OUT_PRODUCT, index=False, encoding="utf-8-sig")

    phase_col_final = treatment_phase_col if treatment_phase_col and treatment_phase_col in enriched.columns else treatment_col if treatment_col and treatment_col in enriched.columns else None
    if phase_col_final:
        treatment_summary = group_coverage(enriched, phase_col_final)
    else:
        treatment_summary = pd.DataFrame(columns=["group", "sample_rows", "rows_with_valid_competitor_price", "competitor_price_coverage_pct", "rows_missing_competitor_price", "rows_with_no_quote_match", "rows_with_quotes_but_no_valid_price", "own_price_coverage_pct", "price_gap_coverage_pct", "promotion_signal_coverage_pct", "discount_signal_coverage_pct", "median_relative_price_index"])
    treatment_summary.to_csv(OUT_TREATMENT, index=False, encoding="utf-8-sig")

    feature_dictionary = pd.DataFrame([
        {"feature": "day5_competitor_price_mean", "definition": "Mean of valid positive competitor quote prices for the matching date-region-product key; no imputation.", "source": "Raw competitor pricing when available; otherwise selected panel feature.", "units": "Source price units; verify currency/units across markets."},
        {"feature": "day5_competitor_price_median", "definition": "Median of valid positive competitor quote prices for the matching key.", "source": "Raw competitor pricing when available; otherwise same as selected panel price feature.", "units": "Source price units."},
        {"feature": "day5_competitor_quote_count", "definition": "Number of quote rows available for the matching key after quote-ID/exact-row deduplication when raw quotes are available.", "source": "Raw competitor pricing or existing panel count when available.", "units": "Count."},
        {"feature": "day5_valid_competitor_price_count", "definition": "Count of positive, parseable competitor prices among matched quotes.", "source": "Raw competitor pricing or existing panel count when available.", "units": "Count."},
        {"feature": "day5_unique_competitor_count", "definition": "Number of distinct competitor IDs among matched quotes, when competitor ID exists.", "source": "Raw competitor pricing or existing panel count when available.", "units": "Count."},
        {"feature": "day5_competitor_discount_mean_source_units", "definition": "Mean competitor discount value; the script does not silently convert percentage units.", "source": "Competitor discount field when available.", "units": "Original source units; verify whether fraction or percentage."},
        {"feature": "day5_competitor_promotion_share", "definition": "Mean interpretable 0/1 competitor promotion flag among matched quotes.", "source": "Competitor promotion field when available.", "units": "Share from 0 to 1."},
        {"feature": "day5_price_gap_own_minus_competitor", "definition": "Own selling price minus observed competitor-price mean.", "source": "Computed only when both prices are available.", "units": "Source price units."},
        {"feature": "day5_price_ratio_own_to_competitor", "definition": "Own selling price divided by observed competitor-price mean.", "source": "Computed only when both prices are positive and available.", "units": "Ratio."},
        {"feature": "day5_relative_price_index", "definition": "100 times own-to-competitor price ratio; 100 means parity under consistent units.", "source": "Computed only when both prices are positive and available.", "units": "Index points; verify price units."},
        {"feature": "day5_pricing_coverage_status", "definition": "Reason-coded availability state for the competitor-price feature.", "source": "Computed from key and quote/price match results.", "units": "Categorical."},
        {"feature": "day5_missing_pricing_reason", "definition": "Human-readable reason when the competitor price is unavailable.", "source": "Computed from coverage status.", "units": "Text."},
    ])
    feature_dictionary.to_csv(OUT_DICTIONARY, index=False, encoding="utf-8-sig")

    row_count_preserved = len(enriched) == len(panel)
    bad_comp_prices = int((numeric_values(enriched["day5_competitor_price_mean"]).notna() & (numeric_values(enriched["day5_competitor_price_mean"]) <= 0)).sum())
    validation_rows: list[dict[str, Any]] = [
        {"check": "analysis_panel_source", "status": "INFO", "value": panel_source},
        {"check": "competitor_pricing_source", "status": "INFO", "value": display_path(pricing_source)},
        {"check": "pricing_source_mode", "status": "INFO", "value": "raw daily quote aggregation" if raw_pricing_used else "existing panel fallback"},
        {"check": "analysis_sample_rows", "status": "INFO", "value": n},
        {"check": "row_count_preserved_after_pricing_join", "status": "PASS" if row_count_preserved else "FAIL", "value": f"input={len(panel)}; output={len(enriched)}"},
        {"check": "rows_missing_date_region_product_key", "status": "WARN" if base_key_missing else "PASS", "value": base_key_missing},
        {"check": "duplicate_panel_rows_at_date_region_product_grain", "status": "WARN" if duplicate_panel_key_rows else "PASS", "value": duplicate_panel_key_rows},
        {"check": "competitor_price_coverage_pct", "status": "INFO", "value": pct(price_n, n)},
        {"check": "own_price_column_detected", "status": "PASS" if own_col else "WARN", "value": own_col or "not available; price gap/ratio/index will be blank"},
        {"check": "competitor_prices_are_positive_or_missing", "status": "PASS" if bad_comp_prices == 0 else "FAIL", "value": bad_comp_prices},
        {"check": "imputation_applied", "status": "PASS", "value": "No. Missing competitor prices are preserved and reason-coded."},
        {"check": "source_price_units_verified", "status": "WARN", "value": "Manual confirmation required for currency/units and comparability across regions."},
        {"check": "treatment_phase_available", "status": "PASS" if phase_col_final else "WARN", "value": phase_col_final or "No treatment_phase/treatment flag detected; phase coverage table is empty."},
        {"check": "outcome_column_detected", "status": "INFO", "value": outcome_col or "not detected; this is a market-data handoff, not an outcome model."},
    ]
    if raw_pricing_used:
        for key, label in [
            ("source_rows_before_deduplication", "raw_quote_rows_before_deduplication"),
            ("source_rows_after_deduplication", "raw_quote_rows_after_deduplication"),
            ("duplicate_quote_ids_removed", "duplicate_quote_ids_removed"),
            ("exact_duplicate_rows_removed", "exact_duplicate_rows_removed"),
            ("source_rows_with_invalid_keys", "raw_quote_rows_with_invalid_keys"),
            ("source_missing_or_unparseable_prices", "raw_quote_rows_with_missing_or_unparseable_prices"),
            ("source_unparseable_nonmissing_prices", "raw_quote_rows_with_unparseable_nonmissing_prices"),
            ("source_nonpositive_prices", "raw_quote_rows_with_nonpositive_prices"),
        ]:
            value = pricing_diagnostics.get(key, "not available")
            numeric_value = isinstance(value, (int, float, np.integer, np.floating))
            if key in {"source_rows_before_deduplication", "source_rows_after_deduplication"}:
                status = "INFO"
            elif numeric_value:
                status = "WARN" if float(value) > 0 else "PASS"
            else:
                status = "INFO"
            validation_rows.append({"check": label, "status": status, "value": value})
    validation = pd.DataFrame(validation_rows)
    validation.to_csv(OUT_VALIDATION, index=False, encoding="utf-8-sig")

    date_min = pd.to_datetime(enriched[date_col], errors="coerce").min() if date_col in enriched.columns else pd.NaT
    date_max = pd.to_datetime(enriched[date_col], errors="coerce").max() if date_col in enriched.columns else pd.NaT
    notes = f"""# Week 3 Day 5 — Final Competitor-Pricing Handoff

*Owner:* Sandeep Pal (Member 2)  
*Branch:* `feature/competitor-pricing`  
*Week 3 task:* Finalize competitor-feature coverage and missing-price notes for the final analysis sample.

## Input sources

- Analysis sample: `{panel_source}`
- Competitor-pricing source: `{display_path(pricing_source)}`
- Source mode: `{'raw competitor quote aggregation' if raw_pricing_used else 'existing panel fallback'}`
- Date field: `{date_col}`; region field: `{region_col}`; product field: `{product_col}`
- Own-price field: `{own_col or 'not detected'}`
- Sample date range: `{date_min.date() if not pd.isna(date_min) else 'unknown'}` to `{date_max.date() if not pd.isna(date_max) else 'unknown'}`

## Final sample coverage

{markdown_table(overall, max_rows=5)}

## Region coverage (first 20 rows)

{markdown_table(region_summary, max_rows=20)}

## Product coverage (first 20 rows)

{markdown_table(product_summary, max_rows=20)}

## Treatment-phase coverage

{markdown_table(treatment_summary, max_rows=20)}

## Missing-price interpretation

- `no_competitor_quote_match`: no competitor quote matched on the same date, region, and product.
- `matched_quotes_no_valid_price`: quotes matched, but all prices were missing, unparseable, or nonpositive.
- `no_valid_price_in_panel`: the raw quote source was not used and the selected panel's competitor price was missing or invalid.
- `missing_panel_key`: date, region, or product key is missing/unparseable; the row cannot be matched reliably.
- Missing prices are **not imputed** in this handoff. Day 4 rolling/carry-forward/historical-median results remain sensitivity scenarios and should not be treated as ground truth without team approval.
- The price gap is own selling price minus competitor price; the price ratio is own price divided by competitor price; the relative index is 100 times that ratio. Index 100 means parity only if price units and currency are consistent.
- Verify the currency/unit and discount conventions across regions before using these features in a causal model.
- This deliverable is a market-data coverage handoff. It does not estimate ATE/CATE or claim a causal effect.

## Outputs

- Enriched handoff panel: `{display_path(OUT_PANEL)}`
- Rows requiring pricing review: `{display_path(OUT_MISSING)}`
- Overall coverage: `{display_path(OUT_OVERALL)}`
- Coverage by region: `{display_path(OUT_REGION)}`
- Coverage by product: `{display_path(OUT_PRODUCT)}`
- Coverage by treatment phase/flag: `{display_path(OUT_TREATMENT)}`
- Feature dictionary: `{display_path(OUT_DICTIONARY)}`
- Validation checks: `{display_path(OUT_VALIDATION)}`

## Final handoff checks

- Confirm row count is preserved after the join.
- Review every `WARN`/`FAIL` in the validation report.
- Confirm source price currency/units and discount scale with the team.
- Agree with Member 1/5/6 on which pricing scenario, if any, enters the final model; do not choose a scenario solely to maximize coverage.
"""
    OUT_NOTES.write_text(notes, encoding="utf-8")

    print("\nWeek 3 Day 5 final competitor-pricing handoff completed.")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Analysis sample: {panel_source}")
    print(f"Competitor pricing source: {display_path(pricing_source)}")
    print(f"Rows: {len(panel):,}; competitor-price coverage: {pct(price_n, n)}%; missing competitor price: {n - price_n:,}")
    print("\nReview these reports before committing:")
    print(f"  {OUT_OVERALL}")
    print(f"  {OUT_VALIDATION}")
    print(f"  {OUT_NOTES}")
    print("\nNo source input was modified. Missing competitor prices were not imputed.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Check input paths and column overrides in the script header.", file=sys.stderr)
        raise