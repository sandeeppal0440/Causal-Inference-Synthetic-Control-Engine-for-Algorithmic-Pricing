from __future__ import annotations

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

OUT_PANEL = OUTPUT_DIR / "week3_day4_pricing_robustness_panel.csv"
OUT_LONG = OUTPUT_DIR / "week3_day4_pricing_robustness_scenarios_long.csv"
OUT_SUMMARY = REPORT_DIR / "week3_day4_robustness_scenario_summary.csv"
OUT_REGION = REPORT_DIR / "week3_day4_robustness_by_region.csv"
OUT_VALIDATION = REPORT_DIR / "week3_day4_robustness_validation.csv"
OUT_NOTES = REPORT_DIR / "week3_day4_pricing_robustness_notes.md"

DATE_ALIASES = ["analysis_date", "date", "date_id", "quote_date", "pricing_date", "timestamp", "day", "week_start", "transaction_date", "event_date", "panel_date"]
REGION_ALIASES = ["region_id", "market_id", "region", "market", "region_name", "market_name", "country", "geography", "city", "area"]
PRODUCT_ALIASES = ["product_id", "product", "product_name", "sku", "item_id", "item", "product_code", "category", "product_category"]
COMPETITOR_PRICE_ALIASES = ["competitor_price", "competitor_price_mean", "mean_competitor_price", "avg_competitor_price", "average_competitor_price", "competitor_price_avg", "competitor_price_median", "median_competitor_price", "average_competitor_unit_price", "mean_competitor_unit_price", "competitor_unit_price_mean", "price_competitor", "competitor_price_usd", "competitor_price_local", "market_competitor_price"]
OWN_PRICE_ALIASES = ["own_selling_price", "average_selling_price", "avg_selling_price", "selling_price_mean", "selling_price", "own_price", "own_price_mean", "unit_selling_price", "avg_unit_price", "unit_price_mean", "product_price", "retail_price", "sales_price", "our_price", "list_price"]
COMPETITOR_ID_ALIASES = ["competitor_id", "competitor_name", "vendor_id", "seller_id", "source_id"]
REVENUE_ALIASES = ["revenue", "total_revenue", "sales_revenue", "net_revenue"]
UNITS_ALIASES = ["units", "total_units", "quantity", "qty", "units_sold"]
TREATMENT_ALIASES = ["pricing_treatment_flag", "treatment_flag", "treated", "is_treated"]
PROMOTION_ALIASES = ["promotion_flag", "is_promotion", "is_promo", "promo_flag", "promotion", "promo"]
DISCOUNT_ALIASES = ["discount_pct", "discount_percent", "discount_percentage", "discount_rate", "discount"]

WINDOWS = {
    "same_day_mean": None,
    "trailing_3d_mean": 3,
    "trailing_7d_mean": 7,
}
MISSING_RULES = ("observed_only", "carry_forward_3d", "historical_median_28d")
KEYS = ["analysis_date", "region_key", "product_key"]
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", "node_modules", ".idea"}


def normalize_name(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def normalize_key(series: pd.Series) -> pd.Series:
    result = series.astype("string").str.strip()
    result = result.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "<NA>": pd.NA})
    # Keep numeric IDs consistent when one CSV infers an integer and another a float.
    result = result.str.replace(r"^(\d+)\.0+$", r"\1", regex=True)
    return result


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
    exclude: set[str] | None = None,
    required: bool = False,
    label: str = "column",
) -> str | None:
    exclude = exclude or set()
    if env_name and os.getenv(env_name, "").strip():
        wanted = os.getenv(env_name, "").strip()
        for column in frame.columns:
            if str(column).strip().lower() == wanted.lower() or normalize_name(column) == normalize_name(wanted):
                if column in exclude:
                    raise ValueError(f"{env_name}='{wanted}' cannot be used because it is already assigned to another field.")
                return column
        raise ValueError(f"{env_name}='{wanted}' was not found. Available columns: {list(frame.columns)}")

    by_normalized: dict[str, str] = {}
    for column in frame.columns:
        by_normalized.setdefault(normalize_name(column), column)
    for alias in aliases:
        found = by_normalized.get(normalize_name(alias))
        if found is not None and found not in exclude:
            return found
    if required:
        raise ValueError(f"Could not identify required {label}. Available columns: {list(frame.columns)}")
    return None


def configured_file(env_name: str) -> Path | None:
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


def display_path(path: Path | str) -> str:
    """Return a project-relative path where possible, avoiding local usernames in reports."""
    candidate = Path(path).expanduser()
    try:
        return candidate.resolve().relative_to(PROJECT_ROOT).as_posix()
    except (ValueError, OSError):
        return candidate.name


def display_source_label(label: str) -> str:
    if "!" in label:
        archive, member = label.split("!", 1)
        return f"{display_path(archive)}!{member}"
    return display_path(label)


def find_csv_by_basename(basename: str) -> Path | None:
    preferred = [
        PROJECT_ROOT / "shared_data" / basename,
        PROJECT_ROOT / "data" / "raw" / basename,
        PROJECT_ROOT / "data" / "processed" / basename,
        PROJECT_ROOT / "project_inputs" / basename,
        PROJECT_ROOT / basename,
    ]
    for path in preferred:
        if path.is_file():
            return path.resolve()
    if PROJECT_ROOT.exists():
        matches = [p for p in PROJECT_ROOT.rglob(basename) if p.is_file() and not should_skip(p)]
        if matches:
            # Prefer shared_data/raw paths and then shortest paths.
            matches.sort(key=lambda p: (0 if "shared_data" in [x.lower() for x in p.parts] else 1, len(p.parts), str(p).lower()))
            return matches[0].resolve()
    return None


def read_named_csv_from_zip(zip_path: Path, basename: str) -> tuple[pd.DataFrame, str] | None:
    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            names = [n for n in archive.namelist() if Path(n).name.lower() == basename.lower()]
            if not names:
                return None
            names.sort(key=lambda n: (0 if "shared_data/" in n.lower().replace("\\", "/") else 1, len(n), n.lower()))
            member = names[0]
            import io
            try:
                frame = pd.read_csv(io.BytesIO(archive.read(member)), low_memory=False, encoding="utf-8-sig")
            except UnicodeDecodeError:
                frame = pd.read_csv(io.BytesIO(archive.read(member)), low_memory=False, encoding="cp1252")
            return frame, f"{zip_path}!{member}"
    except (OSError, zipfile.BadZipFile):
        return None


def find_csv_in_zip(basename: str) -> tuple[pd.DataFrame, str] | None:
    if not PROJECT_ROOT.exists():
        return None
    archives = [p for p in PROJECT_ROOT.rglob("*.zip") if p.is_file() and not should_skip(p)]
    archives.sort(key=lambda p: (0 if "dataset" in p.name.lower() or "bundle" in p.name.lower() else 1, len(p.parts), str(p).lower()))
    for archive in archives:
        result = read_named_csv_from_zip(archive, basename)
        if result is not None:
            return result
    return None


def load_csv_source(basename: str, override_env: str | None = None) -> tuple[pd.DataFrame, str] | None:
    override = configured_file(override_env) if override_env else None
    if override:
        if override.suffix.lower() == ".zip":
            result = read_named_csv_from_zip(override, basename)
            if result is None:
                raise FileNotFoundError(f"{basename} was not found inside {override}")
            frame, label = result
            return frame, display_source_label(label)
        return read_csv(override), display_path(override)
    direct = find_csv_by_basename(basename)
    if direct:
        return read_csv(direct), display_path(direct)
    result = find_csv_in_zip(basename)
    if result is not None:
        frame, label = result
        return frame, display_source_label(label)
    return None


def choose_base_panel() -> tuple[pd.DataFrame, str]:
    override = configured_file("PANEL_FILE")
    if override:
        return read_csv(override), display_path(override)

    candidates = [
        "week3_day3_pricing_heterogeneity_panel.csv",
        "week3_day2_member2_pricing_feature_panel.csv",
        "week2_day5_final_modeling_panel.csv",
        "week2_day4_pricing_feature_panel.csv",
        "week2_day3_modeling_panel_quality_audited.csv",
        "week2_day2_pre_post_panel.csv",
        "week2_day1_modeling_panel_candidate.csv",
        "regional_product_daily_aggregated_new.csv",
        "regional_product_daily_aggregated.csv",
    ]
    for basename in candidates:
        path = find_csv_by_basename(basename)
        if path:
            frame = read_csv(path)
            # A panel must contain date, region and product keys.
            if (resolve_column(frame, DATE_ALIASES) and resolve_column(frame, REGION_ALIASES) and resolve_column(frame, PRODUCT_ALIASES)):
                return frame, display_path(path)

    transactions = load_csv_source("regional_transactions.csv", "TRANSACTIONS_FILE")
    if transactions is None:
        raise FileNotFoundError(
            "No analysis panel or regional_transactions.csv was found. Put the Week 2/3 panel in outputs/, "
            "place shared_data/regional_transactions.csv in the project, keep the dataset ZIP under the project root, "
            "or set PANEL_FILE / TRANSACTIONS_FILE."
        )
    tx, source = transactions
    return build_daily_transactions_panel(tx), f"daily aggregation built from {source}"


def build_daily_transactions_panel(tx: pd.DataFrame) -> pd.DataFrame:
    date_col = resolve_column(tx, DATE_ALIASES, "TRANSACTION_DATE_COLUMN", required=True, label="transaction date")
    region_col = resolve_column(tx, REGION_ALIASES, "TRANSACTION_REGION_COLUMN", required=True, label="region key")
    product_col = resolve_column(tx, PRODUCT_ALIASES, "TRANSACTION_PRODUCT_COLUMN", required=True, label="product key")
    own_col = resolve_column(tx, OWN_PRICE_ALIASES, "TRANSACTION_OWN_PRICE_COLUMN")
    revenue_col = resolve_column(tx, REVENUE_ALIASES)
    units_col = resolve_column(tx, UNITS_ALIASES)
    treatment_col = resolve_column(tx, TREATMENT_ALIASES)
    promotion_col = resolve_column(tx, PROMOTION_ALIASES)
    discount_col = resolve_column(tx, DISCOUNT_ALIASES)
    region_name_col = resolve_column(tx, ["region_name", "market_name", "country_name"])
    product_name_col = resolve_column(tx, ["product_name", "item_name"])
    work = pd.DataFrame({
        "analysis_date": pd.to_datetime(tx[date_col], errors="coerce").dt.normalize(),
        "region_id": normalize_key(tx[region_col]),
        "product_id": normalize_key(tx[product_col]),
    })
    if own_col:
        work["__own_price"] = numeric_values(tx[own_col])
    if revenue_col:
        work["__revenue"] = numeric_values(tx[revenue_col])
    if units_col:
        work["__units"] = numeric_values(tx[units_col])
    if treatment_col:
        work["__treatment"] = numeric_values(tx[treatment_col])
    if promotion_col:
        work["__promotion"] = numeric_values(tx[promotion_col])
    if discount_col:
        work["__discount"] = numeric_values(tx[discount_col])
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
    if "__promotion" in work:
        aggregations["promotion_flag" ] = ("__promotion", "mean")
    if "__discount" in work:
        aggregations["discount_pct"] = ("__discount", "mean")
    if "region_name" in work:
        aggregations["region_name"] = ("region_name", "first")
    if "product_name" in work:
        aggregations["product_name"] = ("product_name", "first")
    return work.groupby(keys, dropna=False, as_index=False).agg(**aggregations)


def prepare_base_work(panel: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str | None], int]:
    date_col = resolve_column(panel, DATE_ALIASES, "PANEL_DATE_COLUMN", required=True, label="panel date")
    region_col = resolve_column(panel, REGION_ALIASES, "PANEL_REGION_COLUMN", required=True, label="panel region")
    product_col = resolve_column(panel, PRODUCT_ALIASES, "PANEL_PRODUCT_COLUMN", required=True, label="panel product")
    competitor_col = resolve_column(panel, COMPETITOR_PRICE_ALIASES, "PANEL_COMPETITOR_PRICE_COLUMN")
    own_col = resolve_column(panel, OWN_PRICE_ALIASES, "PANEL_OWN_PRICE_COLUMN", exclude={competitor_col} if competitor_col else set())
    work = pd.DataFrame({
        "__row_id": np.arange(len(panel)),
        "analysis_date": pd.to_datetime(panel[date_col], errors="coerce").dt.normalize(),
        "region_key": normalize_key(panel[region_col]),
        "product_key": normalize_key(panel[product_col]),
    })
    if own_col:
        work["own_price"] = numeric_values(panel[own_col]).where(numeric_values(panel[own_col]) > 0)
    else:
        work["own_price"] = np.nan
    key_missing_rows = int(work[KEYS].isna().any(axis=1).sum())
    metadata = {"date_col": date_col, "region_col": region_col, "product_col": product_col, "competitor_col": competitor_col, "own_col": own_col}
    return work, metadata, key_missing_rows


def prepare_daily_pricing(pricing: pd.DataFrame, source_label: str, use_panel_fallback: bool = False) -> tuple[pd.DataFrame, dict[str, Any]]:
    date_aliases = DATE_ALIASES
    region_aliases = REGION_ALIASES
    product_aliases = PRODUCT_ALIASES
    date_env = "PRICING_DATE_COLUMN" if not use_panel_fallback else "PANEL_DATE_COLUMN"
    region_env = "PRICING_REGION_COLUMN" if not use_panel_fallback else "PANEL_REGION_COLUMN"
    product_env = "PRICING_PRODUCT_COLUMN" if not use_panel_fallback else "PANEL_PRODUCT_COLUMN"
    price_env = "COMPETITOR_PRICE_COLUMN" if not use_panel_fallback else "PANEL_COMPETITOR_PRICE_COLUMN"
    date_col = resolve_column(pricing, date_aliases, date_env, required=True, label="competitor pricing date")
    region_col = resolve_column(pricing, region_aliases, region_env, required=True, label="competitor pricing region")
    product_col = resolve_column(pricing, product_aliases, product_env, required=True, label="competitor pricing product")
    price_col = resolve_column(pricing, COMPETITOR_PRICE_ALIASES, price_env, required=True, label="competitor price")
    competitor_id_col = resolve_column(pricing, COMPETITOR_ID_ALIASES)

    work = pd.DataFrame({
        "analysis_date": pd.to_datetime(pricing[date_col], errors="coerce").dt.normalize(),
        "region_key": normalize_key(pricing[region_col]),
        "product_key": normalize_key(pricing[product_col]),
        "__raw_price": numeric_values(pricing[price_col]),
    })
    original_nonmissing_price = pricing[price_col].notna()
    parsed_price_missing = int((original_nonmissing_price & work["__raw_price"].isna()).sum())
    nonpositive_count = int((work["__raw_price"].notna() & (work["__raw_price"] <= 0)).sum())
    work["__price"] = work["__raw_price"].where(work["__raw_price"] > 0)
    if competitor_id_col:
        work["__competitor_id"] = normalize_key(pricing[competitor_id_col])
    valid_key_rows = work.dropna(subset=KEYS)
    invalid_key_rows = int(len(work) - len(valid_key_rows))
    if valid_key_rows.empty:
        raise ValueError(f"No valid date-region-product keys found in pricing source: {source_label}")

    aggregations: dict[str, tuple[str, str]] = {
        "daily_competitor_price_mean": ("__price", "mean"),
        "daily_competitor_price_median": ("__price", "median"),
        "daily_competitor_price_min": ("__price", "min"),
        "daily_competitor_price_max": ("__price", "max"),
        "competitor_quote_count": ("__price", "size"),
        "valid_price_quote_count": ("__price", "count"),
    }
    if "__competitor_id" in valid_key_rows:
        aggregations["competitor_unique_count"] = ("__competitor_id", "nunique")
    daily = valid_key_rows.groupby(KEYS, dropna=False, as_index=False).agg(**aggregations)
    diagnostics = {
        "source": source_label,
        "source_rows": int(len(pricing)),
        "source_valid_key_rows": int(len(valid_key_rows)),
        "source_invalid_key_rows": invalid_key_rows,
        "source_nonpositive_prices": nonpositive_count,
        "source_unparseable_prices": parsed_price_missing,
        "source_date_column": date_col,
        "source_region_column": region_col,
        "source_product_column": product_col,
        "source_price_column": price_col,
        "source_mode": "panel_fallback" if use_panel_fallback else "raw_competitor_quotes",
    }
    return daily, diagnostics


def scenario_col(window_name: str, rule_name: str) -> str:
    return f"competitor_price__{window_name}__{rule_name}"


def build_scenario_grid(base_work: pd.DataFrame, daily_pricing: pd.DataFrame) -> tuple[pd.DataFrame, list[str], list[str]]:
    valid_base = base_work.dropna(subset=KEYS)
    base_keys = valid_base[KEYS].drop_duplicates().copy()
    base_keys["__is_base_key"] = True
    price_keys = daily_pricing[KEYS].drop_duplicates().copy()
    grid = pd.concat([base_keys[KEYS], price_keys], ignore_index=True).drop_duplicates(subset=KEYS)
    grid = grid.merge(daily_pricing, on=KEYS, how="left", validate="one_to_one")
    grid = grid.merge(base_keys, on=KEYS, how="left", validate="one_to_one")
    grid["__is_base_key"] = grid["__is_base_key"].fillna(False).astype(bool)
    grid = grid.sort_values(["region_key", "product_key", "analysis_date"], kind="stable").reset_index(drop=True)

    price_cols: list[str] = []
    imputed_cols: list[str] = []
    for window_name, days in WINDOWS.items():
        for rule in MISSING_RULES:
            price_cols.append(scenario_col(window_name, rule))
            imputed_cols.append(f"price_imputed__{window_name}__{rule}")
    for col in price_cols + imputed_cols:
        grid[col] = np.nan if col in price_cols else False
    grid["__last_observed_price_age_days"] = np.nan

    for _, group in grid.groupby(["region_key", "product_key"], dropna=False, sort=False):
        group = group.sort_values("analysis_date", kind="stable")
        row_indices = group.index
        dates = pd.DatetimeIndex(group["analysis_date"])
        daily_series = pd.Series(group["daily_competitor_price_mean"].to_numpy(dtype=float), index=dates)

        window_series: dict[str, pd.Series] = {"same_day_mean": daily_series.copy()}
        window_series["trailing_3d_mean"] = daily_series.rolling("3D", min_periods=1, closed="right").mean()
        window_series["trailing_7d_mean"] = daily_series.rolling("7D", min_periods=1, closed="right").mean()

        # Historical fallback uses only prior observed daily prices; current date is excluded.
        historical_median = daily_series.rolling("28D", min_periods=1, closed="left").median()
        last_observed_price = daily_series.ffill()
        date_series = pd.Series(dates, index=dates)
        last_observed_date = date_series.where(daily_series.notna()).ffill()
        age_days = (date_series - last_observed_date).dt.days
        grid.loc[row_indices, "__last_observed_price_age_days"] = age_days.to_numpy()

        for window_name, aggregated_series in window_series.items():
            raw_values = aggregated_series.to_numpy(dtype=float)
            observed = aggregated_series.copy()
            carry = aggregated_series.copy()
            carry_mask = carry.isna() & last_observed_price.notna() & age_days.between(0, 3)
            carry.loc[carry_mask] = last_observed_price.loc[carry_mask]
            historical = aggregated_series.copy()
            historical_mask = historical.isna() & historical_median.notna()
            historical.loc[historical_mask] = historical_median.loc[historical_mask]

            variants = {
                "observed_only": observed,
                "carry_forward_3d": carry,
                "historical_median_28d": historical,
            }
            for rule, values in variants.items():
                out_col = scenario_col(window_name, rule)
                imp_col = f"price_imputed__{window_name}__{rule}"
                grid.loc[row_indices, out_col] = values.to_numpy(dtype=float)
                imputed = aggregated_series.isna() & values.notna() if rule != "observed_only" else pd.Series(False, index=aggregated_series.index)
                grid.loc[row_indices, imp_col] = imputed.to_numpy(dtype=bool)

    grid["daily_competitor_price_mean"] = pd.to_numeric(grid["daily_competitor_price_mean"], errors="coerce")
    return grid, price_cols, imputed_cols


def make_feature_table(grid: pd.DataFrame, base_work: pd.DataFrame, price_cols: list[str], imputed_cols: list[str]) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    feature_table = grid.loc[grid["__is_base_key"]].copy()
    own_by_key = None
    if base_work["own_price"].notna().any():
        own_by_key = base_work.dropna(subset=KEYS).groupby(KEYS, dropna=False, as_index=False)["own_price"].mean()
        feature_table = feature_table.merge(own_by_key, on=KEYS, how="left", validate="one_to_one")
    else:
        feature_table["own_price"] = np.nan

    for price_col in price_cols:
        suffix = price_col.replace("competitor_price__", "")
        price = pd.to_numeric(feature_table[price_col], errors="coerce")
        own = pd.to_numeric(feature_table["own_price"], errors="coerce")
        valid = own.gt(0) & price.gt(0)
        feature_table[f"price_gap__{suffix}"] = (own - price).where(valid)
        feature_table[f"price_ratio__{suffix}"] = (own / price).where(valid)
        feature_table[f"relative_price_index__{suffix}"] = (100.0 * own / price).where(valid)
    return feature_table, own_by_key


def build_long_output(feature_table: pd.DataFrame, price_cols: list[str]) -> pd.DataFrame:
    records: list[pd.DataFrame] = []
    base_columns = ["analysis_date", "region_key", "product_key", "daily_competitor_price_mean", "daily_competitor_price_median", "competitor_quote_count", "valid_price_quote_count"]
    for price_col in price_cols:
        suffix = price_col.replace("competitor_price__", "")
        window, rule = suffix.split("__", 1)
        frame = feature_table[[c for c in base_columns if c in feature_table.columns]].copy()
        frame["aggregation_window"] = window
        frame["missing_price_rule"] = rule
        frame["scenario"] = suffix
        frame["competitor_price"] = feature_table[price_col].to_numpy()
        for metric in ("price_gap", "price_ratio", "relative_price_index"):
            metric_col = f"{metric}__{suffix}"
            frame[metric] = feature_table[metric_col].to_numpy() if metric_col in feature_table else np.nan
        imp_col = f"price_imputed__{suffix}"
        frame["price_imputed"] = feature_table[imp_col].fillna(False).astype(bool).to_numpy() if imp_col in feature_table else False
        records.append(frame)
    if not records:
        return pd.DataFrame()
    return pd.concat(records, ignore_index=True)


def summarize_scenarios(long_output: pd.DataFrame) -> pd.DataFrame:
    if long_output.empty:
        return pd.DataFrame()
    rows: list[dict[str, Any]] = []
    for scenario, group in long_output.groupby("scenario", sort=False):
        price = pd.to_numeric(group["competitor_price"], errors="coerce")
        gap = pd.to_numeric(group["price_gap"], errors="coerce")
        ratio = pd.to_numeric(group["price_ratio"], errors="coerce")
        index = pd.to_numeric(group["relative_price_index"], errors="coerce")
        available = int(price.notna().sum())
        imputed = int(group["price_imputed"].fillna(False).astype(bool).sum())
        n = int(len(group))
        rows.append({
            "scenario": scenario,
            "aggregation_window": group["aggregation_window"].iloc[0],
            "missing_price_rule": group["missing_price_rule"].iloc[0],
            "panel_keys": n,
            "price_available_count": available,
            "price_missing_count": n - available,
            "price_coverage_pct": round(100.0 * available / n, 2) if n else np.nan,
            "imputed_count": imputed,
            "imputed_pct_of_panel": round(100.0 * imputed / n, 2) if n else np.nan,
            "mean_competitor_price": round(float(price.mean()), 4) if price.notna().any() else np.nan,
            "median_competitor_price": round(float(price.median()), 4) if price.notna().any() else np.nan,
            "std_competitor_price": round(float(price.std()), 4) if price.notna().sum() > 1 else np.nan,
            "comparable_own_price_count": int(gap.notna().sum()),
            "median_price_gap_own_minus_competitor": round(float(gap.median()), 4) if gap.notna().any() else np.nan,
            "mean_price_ratio": round(float(ratio.mean()), 5) if ratio.notna().any() else np.nan,
            "mean_relative_price_index": round(float(index.mean()), 4) if index.notna().any() else np.nan,
        })
    return pd.DataFrame(rows).sort_values(["aggregation_window", "missing_price_rule"], kind="stable").reset_index(drop=True)


def summarize_by_region(long_output: pd.DataFrame) -> pd.DataFrame:
    if long_output.empty:
        return pd.DataFrame()
    rows: list[dict[str, Any]] = []
    for (region, scenario), group in long_output.groupby(["region_key", "scenario"], dropna=False, sort=False):
        price = pd.to_numeric(group["competitor_price"], errors="coerce")
        gap = pd.to_numeric(group["price_gap"], errors="coerce")
        index = pd.to_numeric(group["relative_price_index"], errors="coerce")
        n = len(group)
        available = int(price.notna().sum())
        rows.append({
            "region_key": region,
            "scenario": scenario,
            "aggregation_window": group["aggregation_window"].iloc[0],
            "missing_price_rule": group["missing_price_rule"].iloc[0],
            "panel_keys": int(n),
            "price_available_count": available,
            "price_missing_count": int(n - available),
            "price_coverage_pct": round(100 * available / n, 2) if n else np.nan,
            "imputed_count": int(group["price_imputed"].fillna(False).astype(bool).sum()),
            "mean_competitor_price": round(float(price.mean()), 4) if price.notna().any() else np.nan,
            "median_price_gap_own_minus_competitor": round(float(gap.median()), 4) if gap.notna().any() else np.nan,
            "mean_relative_price_index": round(float(index.mean()), 4) if index.notna().any() else np.nan,
        })
    return pd.DataFrame(rows).sort_values(["region_key", "scenario"], kind="stable").reset_index(drop=True)


def markdown_table(frame: pd.DataFrame, max_rows: int = 20) -> str:
    if frame.empty:
        return "(No rows available.)"
    view = frame.head(max_rows).copy()
    lines = ["| " + " | ".join(map(str, view.columns)) + " |", "| " + " | ".join(["---"] * len(view.columns)) + " |"]
    for _, row in view.iterrows():
        cells = []
        for value in row.tolist():
            cell = "" if pd.isna(value) else str(value)
            cells.append(cell.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    panel, panel_source = choose_base_panel()
    if panel.empty:
        raise ValueError(f"The selected analysis panel is empty: {panel_source}")
    base_work, panel_columns, key_missing_rows = prepare_base_work(panel)

    pricing_loaded = load_csv_source("competitor_pricing.csv", "PRICING_FILE")
    if pricing_loaded is not None:
        pricing, pricing_source = pricing_loaded
        daily_pricing, pricing_diagnostics = prepare_daily_pricing(pricing, pricing_source, use_panel_fallback=False)
    else:
        fallback_price_col = resolve_column(panel, COMPETITOR_PRICE_ALIASES, "PANEL_COMPETITOR_PRICE_COLUMN")
        if not fallback_price_col:
            raise FileNotFoundError(
                "No raw competitor_pricing.csv was found and the selected panel has no explicit competitor-price column. "
                "Place shared_data/competitor_pricing.csv in the project, keep the dataset ZIP under the project root, "
                "or set PRICING_FILE. If using a prebuilt panel, set PANEL_COMPETITOR_PRICE_COLUMN to its competitor price column."
            )
        pricing, pricing_source = panel, f"panel fallback: {panel_source}"
        daily_pricing, pricing_diagnostics = prepare_daily_pricing(pricing, pricing_source, use_panel_fallback=True)

    grid, price_cols, imputed_cols = build_scenario_grid(base_work, daily_pricing)
    feature_table, own_by_key = make_feature_table(grid, base_work, price_cols, imputed_cols)
    long_output = build_long_output(feature_table, price_cols)
    summary = summarize_scenarios(long_output)
    by_region = summarize_by_region(long_output)

    # Add scenario features back to every original panel row without changing row count/order.
    row_keys = base_work[["__row_id"] + KEYS].copy()
    row_features = row_keys.merge(feature_table, on=KEYS, how="left", validate="many_to_one", sort=False).sort_values("__row_id", kind="stable")
    wide_output = panel.copy().reset_index(drop=True)
    for col in price_cols + imputed_cols:
        wide_output[col] = row_features[col].to_numpy() if col in row_features.columns else np.nan
    for col in feature_table.columns:
        if col.startswith(("price_gap__", "price_ratio__", "relative_price_index__")):
            wide_output[col] = row_features[col].to_numpy()
    if "daily_competitor_price_mean" in row_features:
        wide_output["day4_daily_competitor_price_mean"] = row_features["daily_competitor_price_mean"].to_numpy()
    if "daily_competitor_price_median" in row_features:
        wide_output["day4_daily_competitor_price_median"] = row_features["daily_competitor_price_median"].to_numpy()
    if "competitor_quote_count" in row_features:
        wide_output["day4_competitor_quote_count"] = row_features["competitor_quote_count"].to_numpy()
    if "valid_price_quote_count" in row_features:
        wide_output["day4_valid_price_quote_count"] = row_features["valid_price_quote_count"].to_numpy()

    wide_output.to_csv(OUT_PANEL, index=False, encoding="utf-8-sig")
    long_output.to_csv(OUT_LONG, index=False, encoding="utf-8-sig")
    summary.to_csv(OUT_SUMMARY, index=False, encoding="utf-8-sig")
    by_region.to_csv(OUT_REGION, index=False, encoding="utf-8-sig")

    base_valid = base_work.dropna(subset=KEYS)
    unique_base_keys = base_valid[KEYS].drop_duplicates()
    same_day_coverage = int(feature_table["daily_competitor_price_mean"].notna().sum()) if "daily_competitor_price_mean" in feature_table else 0
    same_day_n = int(len(feature_table))
    any_nonpositive_scenario = 0
    for col in price_cols:
        vals = pd.to_numeric(feature_table[col], errors="coerce")
        any_nonpositive_scenario += int((vals.notna() & (vals <= 0)).sum())
    carry_imputed_cols = [c for c in imputed_cols if "carry_forward_3d" in c]
    carry_imputed_count = int(sum(feature_table[c].fillna(False).astype(bool).sum() for c in carry_imputed_cols))
    carry_max_age = np.nan
    if carry_imputed_count:
        imputed_mask = pd.Series(False, index=grid.index)
        for c in carry_imputed_cols:
            imputed_mask |= grid[c].fillna(False).astype(bool)
        ages = pd.to_numeric(grid.loc[imputed_mask, "__last_observed_price_age_days"], errors="coerce")
        carry_max_age = float(ages.max()) if ages.notna().any() else np.nan

    validation_rows = [
        {"check": "analysis_panel_source", "status": "INFO", "value": panel_source},
        {"check": "competitor_pricing_source", "status": "INFO", "value": pricing_diagnostics["source"]},
        {"check": "pricing_source_mode", "status": "INFO", "value": pricing_diagnostics["source_mode"]},
        {"check": "analysis_panel_rows", "status": "INFO", "value": int(len(panel))},
        {"check": "panel_rows_missing_date_region_or_product_key", "status": "WARN" if key_missing_rows else "PASS", "value": key_missing_rows},
        {"check": "unique_valid_panel_keys", "status": "INFO", "value": int(len(unique_base_keys))},
        {"check": "duplicate_panel_rows_at_same_date_region_product", "status": "WARN" if len(base_valid) > len(unique_base_keys) else "PASS", "value": int(len(base_valid) - len(unique_base_keys))},
        {"check": "competitor_pricing_source_rows", "status": "INFO", "value": pricing_diagnostics["source_rows"]},
        {"check": "pricing_rows_with_invalid_keys", "status": "WARN" if pricing_diagnostics["source_invalid_key_rows"] else "PASS", "value": pricing_diagnostics["source_invalid_key_rows"]},
        {"check": "nonpositive_competitor_prices_excluded", "status": "WARN" if pricing_diagnostics["source_nonpositive_prices"] else "PASS", "value": pricing_diagnostics["source_nonpositive_prices"]},
        {"check": "unparseable_nonmissing_competitor_prices", "status": "WARN" if pricing_diagnostics["source_unparseable_prices"] else "PASS", "value": pricing_diagnostics["source_unparseable_prices"]},
        {"check": "same_day_price_coverage_pct", "status": "INFO", "value": round(100 * same_day_coverage / same_day_n, 2) if same_day_n else np.nan},
        {"check": "scenario_values_that_are_zero_or_negative", "status": "PASS" if any_nonpositive_scenario == 0 else "FAIL", "value": any_nonpositive_scenario},
        {"check": "rolling_windows_use_current_and_past_only", "status": "PASS", "value": "Trailing 3-day and 7-day windows; no future quote rows used."},
        {"check": "carry_forward_age_limit_days", "status": "PASS" if pd.isna(carry_max_age) or carry_max_age <= 3 else "FAIL", "value": carry_max_age if not pd.isna(carry_max_age) else "No carry-forward fills were needed."},
        {"check": "historical_median_lookback", "status": "PASS", "value": "28-day lookback; current date excluded (closed='left')."},
        {"check": "own_price_column_detected", "status": "PASS" if panel_columns.get("own_col") else "WARN", "value": panel_columns.get("own_col") or "No own-price column; price gap/ratio/index will be blank."},
    ]
    for _, row in summary.iterrows():
        validation_rows.append({
            "check": f"coverage_{row['scenario']}",
            "status": "INFO",
            "value": f"coverage={row['price_coverage_pct']}%; imputed={row['imputed_count']} rows",
        })
    validation = pd.DataFrame(validation_rows)
    validation.to_csv(OUT_VALIDATION, index=False, encoding="utf-8-sig")

    notes = f"""# Week 3 Day 4 — Competitor Pricing Robustness Report

**Owner:** Sandeep Pal (Member 2)  
**Branch:** `feature/competitor-pricing`  
**Purpose:** Compare competitor-price aggregation windows and missing-price rules before downstream causal analysis.

## Inputs

- Analysis panel: `{panel_source}`
- Competitor pricing source: `{pricing_diagnostics['source']}`
- Pricing source mode: `{pricing_diagnostics['source_mode']}`
- Analysis panel rows: {len(panel):,}
- Unique valid date-region-product keys: {len(unique_base_keys):,}
- Competitor pricing source rows: {pricing_diagnostics['source_rows']:,}
- Competitor pricing source date column: `{pricing_diagnostics['source_date_column']}`
- Competitor pricing source region column: `{pricing_diagnostics['source_region_column']}`
- Competitor pricing source product column: `{pricing_diagnostics['source_product_column']}`
- Competitor price column: `{pricing_diagnostics['source_price_column']}`

## Scenarios tested

1. `same_day_mean`: average valid competitor quote price on the matching date.
2. `trailing_3d_mean`: mean of daily competitor-price means from the current date and previous two calendar days.
3. `trailing_7d_mean`: mean of daily competitor-price means from the current date and previous six calendar days.
4. `observed_only`: leave a missing scenario price missing.
5. `carry_forward_3d`: if the scenario value is missing, use the last observed daily competitor price only when it is no more than 3 calendar days old. No backward fill.
6. `historical_median_28d`: if the scenario value is missing, use the median of observed daily competitor prices in the prior 28 calendar days. The current date is excluded.

Trailing window means average daily means, so each observed day receives equal weight rather than each quote row receiving equal weight. Nonpositive competitor prices are excluded from price calculations and recorded in validation.

## Scenario coverage summary

{markdown_table(summary, max_rows=30)}

## Interpretation cautions

- Compare coverage and price-gap/index stability across scenarios; do not select a scenario only because it produces the most complete data.
- `carry_forward_3d` and `historical_median_28d` are sensitivity scenarios, not proof that a missing price equals the filled value.
- If prices vary sharply by product/region or price units differ across markets, investigate before interpreting the summaries.
- This script does not estimate ATE/CATE and does not establish a causal effect.
- Source input files are not modified.

## Outputs

- Enriched panel: `{display_path(OUT_PANEL)}`
- Long scenario comparison: `{display_path(OUT_LONG)}`
- Scenario summary: `{display_path(OUT_SUMMARY)}`
- Region-level comparison: `{display_path(OUT_REGION)}`
- Validation checks: `{display_path(OUT_VALIDATION)}`
"""
    OUT_NOTES.write_text(notes, encoding="utf-8")

    print("\nWeek 3 Day 4 pricing robustness checks completed.")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Panel input: {panel_source}")
    print(f"Pricing input: {pricing_diagnostics['source']}")
    print(f"Panel rows: {len(panel):,}; unique valid panel keys: {len(unique_base_keys):,}")
    print(f"\nScenario summary saved: {OUT_SUMMARY}")
    if not summary.empty:
        print(summary[["scenario", "price_coverage_pct", "imputed_count", "median_price_gap_own_minus_competitor"]].to_string(index=False))
    print("\nReview validation before committing:")
    print(f"  {OUT_VALIDATION}")
    print(f"  {OUT_NOTES}")
    print("\nNo input dataset was changed. Review reports and avoid committing row-level outputs unless the team agrees.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Check input paths/column names. Optional overrides are documented at the top of this script.", file=sys.stderr)
        raise