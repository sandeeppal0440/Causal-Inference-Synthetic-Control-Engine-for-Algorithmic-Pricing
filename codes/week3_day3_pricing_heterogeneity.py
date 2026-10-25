from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"

OUT_PANEL = OUTPUT_DIR / "week3_day3_pricing_heterogeneity_panel.csv"
OUT_MISSING = OUTPUT_DIR / "week3_day3_rows_missing_heterogeneity_signals.csv"
OUT_REGION = REPORT_DIR / "week3_day3_heterogeneity_by_region.csv"
OUT_PRODUCT = REPORT_DIR / "week3_day3_heterogeneity_by_product.csv"
OUT_REGION_PRODUCT = REPORT_DIR / "week3_day3_heterogeneity_by_region_product.csv"
OUT_SEGMENTS = REPORT_DIR / "week3_day3_heterogeneity_by_price_promotion_segment.csv"
OUT_VALIDATION = REPORT_DIR / "week3_day3_heterogeneity_validation.csv"
OUT_NOTES = REPORT_DIR / "week3_day3_pricing_heterogeneity_notes.md"

DATE_ALIASES = ["analysis_date", "date", "date_id", "quote_date", "pricing_date", "timestamp", "day", "week_start", "transaction_date"]
REGION_ALIASES = ["region", "region_id", "market", "market_id", "market_name", "country", "city", "geography", "area"]
PRODUCT_ALIASES = ["product_id", "product", "product_name", "sku", "item_id", "item", "product_code", "category", "product_category"]
COMPETITOR_PRICE_ALIASES = ["competitor_price_mean", "mean_competitor_price", "avg_competitor_price", "average_competitor_price", "competitor_price_avg", "competitor_avg_price", "average_competitor_unit_price", "mean_competitor_unit_price", "competitor_unit_price_mean", "competitor_price", "price_competitor", "competitor_price_usd", "competitor_price_local", "market_competitor_price"]
OWN_PRICE_ALIASES = ["own_selling_price", "selling_price", "own_price", "own_price_mean", "selling_price_mean", "average_selling_price", "avg_selling_price", "unit_price", "avg_unit_price", "unit_price_mean", "product_price", "retail_price", "sales_price", "our_price", "price"]
GAP_ALIASES = ["price_gap", "competitor_price_gap", "selling_price_gap", "own_vs_competitor_price_gap"]
RATIO_ALIASES = ["price_ratio", "own_to_competitor_price_ratio", "selling_to_competitor_ratio"]
INDEX_ALIASES = ["relative_price_index", "price_index", "competitor_relative_price_index"]
PROMOTION_ALIASES = ["competitor_promotion_share", "competitor_promo_share", "competitor_promotion_rate", "competitor_promo_rate", "promotion_share", "promo_share", "promotion_rate", "promo_rate", "promotion_pct", "promotion_percentage", "competitor_promotion_flag", "competitor_promo_flag", "is_competitor_promo", "is_promotion", "is_promo", "on_promotion", "promo_flag", "promotion", "promo"]
DISCOUNT_ALIASES = ["competitor_discount_mean", "mean_competitor_discount", "avg_competitor_discount", "competitor_discount_avg", "competitor_discount_rate", "competitor_discount_pct", "competitor_discount_percentage", "competitor_discount", "discount_rate", "discount_pct", "discount_percentage", "discount_percent", "discount"]
COMPETITOR_COUNT_ALIASES = ["unique_competitor_count", "competitor_count", "competitor_records_count", "competitor_record_count", "competitor_n", "n_competitors", "competitor_listing_count", "competitor_coverage_count", "pricing_source_count"]


def norm(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def configured_path(env_name: str) -> Path | None:
    raw = os.getenv(env_name, "").strip()
    if not raw:
        return None
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.is_file():
        raise FileNotFoundError(f"{env_name} points to a file that does not exist: {path}")
    return path


def read_csv(path: Path, **kwargs) -> pd.DataFrame:
    try:
        return pd.read_csv(path, low_memory=False, encoding="utf-8-sig", **kwargs)
    except UnicodeDecodeError:
        return pd.read_csv(path, low_memory=False, encoding="latin-1", **kwargs)


def resolve_column(frame: pd.DataFrame, aliases: list[str], env_name: str | None = None, exclude: set[str] | None = None) -> str | None:
    exclude = exclude or set()
    if env_name:
        override = os.getenv(env_name, "").strip()
        if override:
            matches = [col for col in frame.columns if str(col).strip().lower() == override.lower()]
            if not matches:
                raise ValueError(f"{env_name}='{override}' was not found. Available columns: {list(frame.columns)}")
            if matches[0] in exclude:
                raise ValueError(f"{env_name} cannot use '{matches[0]}' because it is already assigned to another field.")
            return matches[0]
    normalized = {}
    for col in frame.columns:
        normalized.setdefault(norm(col), col)
    for alias in aliases:
        col = normalized.get(norm(alias))
        if col is not None and col not in exclude:
            return col
    return None


def choose_panel() -> tuple[Path, pd.DataFrame]:
    override = configured_path("PANEL_FILE")
    if override:
        return override, read_csv(override)
    candidates = [
        OUTPUT_DIR / "week3_day2_member2_pricing_feature_panel.csv",
        OUTPUT_DIR / "week2_day4_pricing_feature_panel.csv",
        OUTPUT_DIR / "week2_day5_final_modeling_panel.csv",
        OUTPUT_DIR / "week2_day3_modeling_panel_quality_audited.csv",
        OUTPUT_DIR / "week2_day2_pre_post_panel.csv",
        OUTPUT_DIR / "week2_day1_modeling_panel_candidate.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated_new.csv",
        DATA_PROCESSED / "regional_product_daily_aggregated_new.csv",
        DATA_PROCESSED / "regional_product_daily_aggregated.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated_new.csv",
    ]
    existing = [p for p in candidates if p.is_file()]
    if not existing:
        raise FileNotFoundError(
            "No modeling/pricing panel was found. Expected outputs\\week3_day2_member2_pricing_feature_panel.csv "
            "or a Week 2 panel in outputs\\. Run the Day 2 script first, or set PANEL_FILE to the correct CSV."
        )
    # Prefer the Day 2 panel, but require at least one pricing-related field.
    for path in existing:
        header = read_csv(path, nrows=0)
        has_signal = any(resolve_column(header, aliases) for aliases in [COMPETITOR_PRICE_ALIASES, INDEX_ALIASES, GAP_ALIASES, PROMOTION_ALIASES, DISCOUNT_ALIASES])
        if has_signal:
            return path, read_csv(path)
    checked = "\n  - ".join(str(p) for p in existing)
    raise ValueError("CSV panels were found but none contained recognized pricing signals. Files checked:\n  - " + checked + "\nSet PANEL_FILE to the correct pricing-feature panel or configure the column names.")


def numeric_values(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce").astype(float)
    cleaned = series.astype("string").str.strip().str.replace(",", "", regex=False)
    cleaned = cleaned.str.replace(r"[^0-9.\-]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce").astype(float)


def standardize_promotion(series: pd.Series, source_column: str) -> tuple[pd.Series, str, int]:
    text = series.astype("string").str.strip().str.lower().fillna("")
    result = numeric_values(series)
    negative = text.str.contains(r"\b(?:no|not|false|off|none|regular|normal|never)\b", regex=True)
    positive = text.str.contains(r"\b(?:yes|true|on|promo|promotion|sale|discounted)\b", regex=True)
    result = result.mask(result.isna() & negative, 0.0)
    result = result.mask(result.isna() & positive & ~negative, 1.0)
    has_percent = text.str.contains("%", regex=False).any()
    name_suggests_rate = any(token in norm(source_column) for token in ("share", "rate", "pct", "percent", "percentage"))
    finite = result.dropna()
    note = "Promotion signal standardized where source values were interpretable."
    if not finite.empty and (has_percent or name_suggests_rate) and finite.max() > 1 and finite.max() <= 100:
        result = result / 100.0
        note += " Percentage-like values were divided by 100."
    invalid = result.notna() & ~result.between(0, 1)
    invalid_count = int(invalid.sum())
    result = result.mask(invalid)
    return result.astype(float), note, invalid_count


def standardize_discount(series: pd.Series, source_column: str) -> tuple[pd.Series, str]:
    text = series.astype("string").str.strip().str.lower().fillna("")
    result = numeric_values(series)
    has_percent = text.str.contains("%", regex=False).any()
    name_suggests_rate = any(token in norm(source_column) for token in ("rate", "pct", "percent", "percentage"))
    finite = result.dropna()
    if not finite.empty and (has_percent or name_suggests_rate) and finite.max() > 1 and finite.max() <= 100:
        return (result / 100.0).astype(float), "Percentage-like discount values were converted to fractions (0–1)."
    if not finite.empty and finite.between(0, 1).all():
        return result.astype(float), "Discount values were retained as fractions in the 0–1 range."
    return result.astype(float), "Discount values were parsed; source units were preserved unless percentage units were explicit. Verify units before cross-market comparisons."


def summarize_groups(frame: pd.DataFrame, group_columns: list[str]) -> pd.DataFrame:
    if not group_columns:
        return pd.DataFrame()
    working = frame.copy()
    grouped = working.groupby(group_columns, dropna=False, observed=False)
    records: list[dict[str, object]] = []
    for keys, group in grouped:
        if not isinstance(keys, tuple):
            keys = (keys,)
        record: dict[str, object] = {col: ("(missing)" if pd.isna(value) else str(value)) for col, value in zip(group_columns, keys)}
        n = len(group)
        record["row_count"] = n
        record["price_index_n"] = int(group["relative_price_index"].notna().sum())
        record["price_index_mean"] = round(group["relative_price_index"].mean(), 4) if group["relative_price_index"].notna().any() else None
        record["price_index_median"] = round(group["relative_price_index"].median(), 4) if group["relative_price_index"].notna().any() else None
        record["price_gap_mean"] = round(group["price_gap"].mean(), 4) if group["price_gap"].notna().any() else None
        record["price_gap_median"] = round(group["price_gap"].median(), 4) if group["price_gap"].notna().any() else None
        record["discount_mean"] = round(group["competitor_discount_mean"].mean(), 4) if group["competitor_discount_mean"].notna().any() else None
        record["promotion_mean"] = round(group["competitor_promotion_share"].mean(), 4) if group["competitor_promotion_share"].notna().any() else None
        record["promotion_signal_n"] = int(group["competitor_promotion_share"].notna().sum())
        record["promotion_present_pct_of_rows"] = round(100 * group["promotion_segment"].eq("PROMOTION_SIGNAL_PRESENT").mean(), 2)
        record["competitor_price_coverage_pct"] = round(100 * group["competitor_price_mean"].notna().mean(), 2)
        record["own_price_coverage_pct"] = round(100 * group["own_selling_price"].notna().mean(), 2)
        record["price_comparison_ready_pct"] = round(100 * group["price_comparison_ready_flag"].mean(), 2)
        record["discount_coverage_pct"] = round(100 * group["competitor_discount_mean"].notna().mean(), 2)
        record["competitor_count_mean"] = round(group["competitor_count_standardized"].mean(), 4) if group["competitor_count_standardized"].notna().any() else None
        record["below_competitor_index_pct"] = round(100 * group["price_position_segment"].eq("BELOW_COMPETITOR").mean(), 2)
        record["near_parity_index_pct"] = round(100 * group["price_position_segment"].eq("NEAR_PARITY").mean(), 2)
        record["above_competitor_index_pct"] = round(100 * group["price_position_segment"].eq("ABOVE_COMPETITOR").mean(), 2)
        records.append(record)
    result = pd.DataFrame(records)
    if "row_count" in result:
        result = result.sort_values("row_count", ascending=False, kind="stable")
    return result


def markdown_table(frame: pd.DataFrame, max_rows: int = 15) -> str:
    if frame.empty:
        return "(No group summary available because the required grouping columns were not detected.)"
    view = frame.head(max_rows).copy()
    lines = ["| " + " | ".join(map(str, view.columns)) + " |", "| " + " | ".join(["---"] * len(view.columns)) + " |"]
    for _, row in view.iterrows():
        values = []
        for value in row.tolist():
            cell = "" if pd.isna(value) else str(value)
            values.append(cell.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    panel_path, panel = choose_panel()
    if panel.empty:
        raise ValueError(f"Selected panel is empty: {panel_path}")

    date_col = resolve_column(panel, DATE_ALIASES, "DATE_COLUMN")
    region_col = resolve_column(panel, REGION_ALIASES, "REGION_COLUMN")
    product_col = resolve_column(panel, PRODUCT_ALIASES, "PRODUCT_COLUMN")
    competitor_col = resolve_column(panel, COMPETITOR_PRICE_ALIASES, "COMPETITOR_PRICE_COLUMN")
    own_col = resolve_column(panel, OWN_PRICE_ALIASES, "OWN_PRICE_COLUMN", exclude={competitor_col} if competitor_col else set())
    gap_col = resolve_column(panel, GAP_ALIASES)
    ratio_col = resolve_column(panel, RATIO_ALIASES)
    index_col = resolve_column(panel, INDEX_ALIASES)
    promotion_col = resolve_column(panel, PROMOTION_ALIASES, "PROMOTION_COLUMN")
    discount_col = resolve_column(panel, DISCOUNT_ALIASES, "DISCOUNT_COLUMN")
    competitor_count_col = resolve_column(panel, COMPETITOR_COUNT_ALIASES, "COMPETITOR_COUNT_COLUMN")

    result = panel.copy()
    original_rows = len(result)

    # Canonical price fields. Prefer source fields, and recalculate comparisons only when both prices exist.
    competitor_values = numeric_values(result[competitor_col]) if competitor_col else pd.Series(float("nan"), index=result.index)
    invalid_competitor_price = competitor_values.notna() & (competitor_values <= 0)
    result["competitor_price_mean"] = competitor_values.mask(competitor_values <= 0)

    own_values = numeric_values(result[own_col]) if own_col else pd.Series(float("nan"), index=result.index)
    invalid_own_price = own_values.notna() & (own_values <= 0)
    result["own_selling_price"] = own_values.mask(own_values <= 0)

    if own_col and competitor_col:
        valid_prices = result["own_selling_price"].notna() & result["competitor_price_mean"].notna()
        result["price_gap"] = (result["own_selling_price"] - result["competitor_price_mean"]).where(valid_prices)
        result["price_ratio"] = (result["own_selling_price"] / result["competitor_price_mean"]).where(valid_prices)
        result["relative_price_index"] = result["price_ratio"] * 100.0
        price_method = "Price gap, ratio and index were recalculated from valid own and competitor prices."
    else:
        result["price_gap"] = numeric_values(result[gap_col]) if gap_col else float("nan")
        result["price_ratio"] = numeric_values(result[ratio_col]) if ratio_col else float("nan")
        result["relative_price_index"] = numeric_values(result[index_col]) if index_col else float("nan")
        price_method = "Existing gap/ratio/index fields were preserved where available; missing fields could not be independently recalculated because one or both price inputs were not detected."

    if promotion_col:
        promo_values, promo_note, invalid_promo_count = standardize_promotion(result[promotion_col], promotion_col)
        result["competitor_promotion_share"] = promo_values
    else:
        promo_note = "No recognized promotion field was detected; promotion analysis is unavailable until the source column is mapped."
        invalid_promo_count = 0
        result["competitor_promotion_share"] = float("nan")

    if discount_col:
        discount_values, discount_note = standardize_discount(result[discount_col], discount_col)
        result["competitor_discount_mean"] = discount_values
    else:
        discount_note = "No recognized discount field was detected; discount analysis is unavailable until the source column is mapped."
        result["competitor_discount_mean"] = float("nan")

    if competitor_count_col:
        competitor_count_values = numeric_values(result[competitor_count_col])
        invalid_competitor_count = competitor_count_values.notna() & (competitor_count_values < 0)
        result["competitor_count_standardized"] = competitor_count_values.mask(competitor_count_values < 0)
        coverage_method = f"Competitor count was read from '{competitor_count_col}'; price coverage is also measured as valid-price availability."
    else:
        invalid_competitor_count = pd.Series(False, index=result.index)
        result["competitor_count_standardized"] = float("nan")
        coverage_method = "No explicit competitor-count field was detected; competitor coverage is measured as valid competitor-price availability."

    # Thresholds are diagnostic defaults, not universal pricing rules. Override via environment variables if desired.
    low_threshold = float(os.getenv("PRICE_INDEX_LOW_THRESHOLD", "98"))
    high_threshold = float(os.getenv("PRICE_INDEX_HIGH_THRESHOLD", "102"))
    if low_threshold >= high_threshold:
        raise ValueError("PRICE_INDEX_LOW_THRESHOLD must be less than PRICE_INDEX_HIGH_THRESHOLD.")

    idx = result["relative_price_index"]
    result["price_position_segment"] = "PRICE_INDEX_MISSING"
    result.loc[idx.notna() & (idx < low_threshold), "price_position_segment"] = "BELOW_COMPETITOR"
    result.loc[idx.notna() & idx.between(low_threshold, high_threshold, inclusive="both"), "price_position_segment"] = "NEAR_PARITY"
    result.loc[idx.notna() & (idx > high_threshold), "price_position_segment"] = "ABOVE_COMPETITOR"

    promo = result["competitor_promotion_share"]
    result["promotion_segment"] = "PROMOTION_SIGNAL_MISSING"
    result.loc[promo.notna() & (promo <= 0), "promotion_segment"] = "NO_PROMOTION_SIGNAL"
    result.loc[promo.notna() & (promo > 0), "promotion_segment"] = "PROMOTION_SIGNAL_PRESENT"

    result["competitor_price_coverage_flag"] = result["competitor_price_mean"].notna().astype(int)
    result["own_price_coverage_flag"] = result["own_selling_price"].notna().astype(int)
    result["price_comparison_ready_flag"] = (result["own_selling_price"].notna() & result["competitor_price_mean"].notna()).astype(int)
    result["discount_signal_coverage_flag"] = result["competitor_discount_mean"].notna().astype(int)
    result["promotion_signal_coverage_flag"] = result["competitor_promotion_share"].notna().astype(int)
    result["competitor_count_coverage_flag"] = result["competitor_count_standardized"].notna().astype(int)

    # Optional normalized date key is only used for diagnostics; original date remains unchanged.
    if date_col:
        parsed_dates = pd.to_datetime(result[date_col], errors="coerce")
        invalid_date_count = int(result[date_col].notna().sum() - parsed_dates.notna().sum())
    else:
        parsed_dates = pd.Series(pd.NaT, index=result.index)
        invalid_date_count = 0

    key_columns = [col for col in (date_col, region_col, product_col) if col]
    duplicate_key_rows = 0
    if len(key_columns) >= 2:
        key_frame = result[key_columns].copy()
        for col in key_columns:
            if col == date_col:
                key_frame[col] = pd.to_datetime(key_frame[col], errors="coerce").dt.normalize()
            else:
                key_frame[col] = key_frame[col].astype("string").str.strip().str.upper()
        duplicate_key_rows = int(key_frame.duplicated(keep=False).sum())

    # Segment summaries: region, product, region-product, and price-position x promotion.
    region_summary = summarize_groups(result, [region_col] if region_col else [])
    product_summary = summarize_groups(result, [product_col] if product_col else [])
    region_product_summary = summarize_groups(result, [col for col in (region_col, product_col) if col]) if region_col and product_col else pd.DataFrame()
    segment_summary = summarize_groups(result, ["price_position_segment", "promotion_segment"])

    # Small-group review: do not treat small cells as reliable causal subgroups.
    try:
        min_group_size = max(1, int(os.getenv("MIN_HETEROGENEITY_GROUP_SIZE", "30")))
    except ValueError as exc:
        raise ValueError("MIN_HETEROGENEITY_GROUP_SIZE must be an integer (default 30).") from exc
    small_groups = 0
    for summary in (region_summary, product_summary, region_product_summary):
        if not summary.empty:
            small_groups += int((summary["row_count"] < min_group_size).sum())

    index_values = result["relative_price_index"].dropna()
    extreme_index_count = int(((index_values < 0) | (index_values > 500)).sum())
    competitor_missing = int(result["competitor_price_mean"].isna().sum())
    own_missing = int(result["own_selling_price"].isna().sum())
    index_missing = int(result["relative_price_index"].isna().sum())
    discount_missing = int(result["competitor_discount_mean"].isna().sum())
    promotion_missing = int(result["competitor_promotion_share"].isna().sum())
    comparison_ready = int(result["price_comparison_ready_flag"].sum())

    validation_rows = [
        {"check": "Input panel loaded", "status": "PASS", "value": str(panel_path), "details": f"{original_rows:,} rows loaded."},
        {"check": "Output row count preserved", "status": "PASS" if len(result) == original_rows else "FAIL", "value": f"{len(result):,} / {original_rows:,}", "details": "No joins or row filters were applied to the main panel."},
        {"check": "Region field", "status": "PASS" if region_col else "WARN", "value": region_col or "NOT DETECTED", "details": "Needed for region-level heterogeneity summaries."},
        {"check": "Product field", "status": "PASS" if product_col else "WARN", "value": product_col or "NOT DETECTED", "details": "Needed for product-level heterogeneity summaries."},
        {"check": "Date field", "status": "PASS" if date_col else "WARN", "value": date_col or "NOT DETECTED", "details": "Needed for time-aware diagnostics and duplicate candidate keys."},
        {"check": "Competitor price field", "status": "PASS" if competitor_col else "WARN", "value": competitor_col or "NOT DETECTED", "details": "Valid positive competitor price values are used for coverage."},
        {"check": "Own price field", "status": "PASS" if own_col else "WARN", "value": own_col or "NOT DETECTED", "details": "Required to independently recompute price gap, ratio and index."},
        {"check": "Missing competitor price", "status": "WARN" if competitor_missing else "PASS", "value": f"{competitor_missing:,} ({100 * competitor_missing / original_rows:.2f}%)", "details": "Missing/invalid values are not imputed."},
        {"check": "Missing relative price index", "status": "WARN" if index_missing else "PASS", "value": f"{index_missing:,} ({100 * index_missing / original_rows:.2f}%)", "details": "Index needs both own and competitor prices unless a precomputed index exists."},
        {"check": "Rows ready for price comparison", "status": "PASS" if comparison_ready else "WARN", "value": f"{comparison_ready:,} ({100 * comparison_ready / original_rows:.2f}%)", "details": "Rows with both valid own and competitor prices."},
        {"check": "Discount field", "status": "PASS" if discount_col else "WARN", "value": discount_col or "NOT DETECTED", "details": discount_note},
        {"check": "Promotion field", "status": "PASS" if promotion_col else "WARN", "value": promotion_col or "NOT DETECTED", "details": promo_note},
        {"check": "Competitor count field", "status": "PASS" if competitor_count_col else "WARN", "value": competitor_count_col or "NOT DETECTED", "details": coverage_method},
        {"check": "Invalid non-positive competitor prices", "status": "WARN" if int(invalid_competitor_price.sum()) else "PASS", "value": int(invalid_competitor_price.sum()), "details": "These values were treated as missing in the standardized feature."},
        {"check": "Invalid non-positive own prices", "status": "WARN" if int(invalid_own_price.sum()) else "PASS", "value": int(invalid_own_price.sum()), "details": "These values were treated as missing in the standardized feature."},
        {"check": "Invalid promotion values", "status": "WARN" if invalid_promo_count else "PASS", "value": invalid_promo_count, "details": "Out-of-range standardized promotion values were set missing."},
        {"check": "Negative competitor counts", "status": "WARN" if int(invalid_competitor_count.sum()) else "PASS", "value": int(invalid_competitor_count.sum()), "details": "Negative counts were treated as missing."},
        {"check": "Extreme price index (<0 or >500)", "status": "WARN" if extreme_index_count else "PASS", "value": extreme_index_count, "details": "Review source units and unusually large ratios; the values are flagged, not automatically removed."},
        {"check": "Invalid date values", "status": "WARN" if invalid_date_count else "PASS", "value": invalid_date_count, "details": "Counted non-missing source dates that could not be parsed."},
        {"check": "Duplicate candidate keys", "status": "WARN" if duplicate_key_rows else "PASS", "value": duplicate_key_rows, "details": "Duplicate rows counted using: " + (", ".join(key_columns) if key_columns else "not enough date/region/product fields detected")},
        {"check": "Small segment groups", "status": "WARN" if small_groups else "PASS", "value": f"{small_groups} groups below n={min_group_size}", "details": "Small groups should be reviewed before interpretation or downstream subgroup modeling."},
    ]
    validation = pd.DataFrame(validation_rows)

    missing_mask = result["competitor_price_mean"].isna() | result["relative_price_index"].isna() | result["competitor_discount_mean"].isna() | result["competitor_promotion_share"].isna()
    missing_rows = result.loc[missing_mask].copy()

    result.to_csv(OUT_PANEL, index=False, encoding="utf-8-sig")
    missing_rows.to_csv(OUT_MISSING, index=False, encoding="utf-8-sig")
    region_summary.to_csv(OUT_REGION, index=False, encoding="utf-8-sig")
    product_summary.to_csv(OUT_PRODUCT, index=False, encoding="utf-8-sig")
    region_product_summary.to_csv(OUT_REGION_PRODUCT, index=False, encoding="utf-8-sig")
    segment_summary.to_csv(OUT_SEGMENTS, index=False, encoding="utf-8-sig")
    validation.to_csv(OUT_VALIDATION, index=False, encoding="utf-8-sig")

    notes = f"""# Week 3 Day 3 — Pricing Heterogeneity Signals

**Owner:** Sandeep Pal (Member 2)  
**Branch:** `feature/competitor-pricing`

## Input
- Panel: `{panel_path}`
- Rows: {original_rows:,}
- Date field: `{date_col or 'not detected'}`
- Region/market field: `{region_col or 'not detected'}`
- Product field: `{product_col or 'not detected'}`

## Pricing signal fields
- Competitor price: `{competitor_col or 'not detected'}`
- Own selling price: `{own_col or 'not detected'}`
- Discount signal: `{discount_col or 'not detected'}`
- Promotion signal: `{promotion_col or 'not detected'}`
- Competitor-count field: `{competitor_count_col or 'not detected'}`

## Analysis performed
- Compared price gap, price ratio and relative price index where data permitted.
- Created price-position categories using diagnostic thresholds: below competitor index < {low_threshold:g}; near parity from {low_threshold:g} to {high_threshold:g}; above competitor index > {high_threshold:g}.
- Compared pricing features and coverage by region, product and region-product where keys were available.
- Reviewed discount and promotion signal availability and promotion presence.
- Flagged small groups below n={min_group_size} and unusually large/invalid price-index values.
- Preserved the input row count and did not impute missing prices or infer causal effects.

## Calculation notes
- Price comparison: {price_method}
- Discount: {discount_note}
- Promotion: {promo_note}
- Competitor coverage: {coverage_method}

## Key counts
- Missing/invalid competitor price: {competitor_missing:,} ({100 * competitor_missing / original_rows:.2f}%).
- Missing/unavailable own selling price: {own_missing:,} ({100 * own_missing / original_rows:.2f}%).
- Missing relative price index: {index_missing:,} ({100 * index_missing / original_rows:.2f}%).
- Missing discount signal: {discount_missing:,} ({100 * discount_missing / original_rows:.2f}%).
- Missing promotion signal: {promotion_missing:,} ({100 * promotion_missing / original_rows:.2f}%).
- Rows ready for direct own-vs-competitor comparison: {comparison_ready:,} ({100 * comparison_ready / original_rows:.2f}%).

## Validation
{markdown_table(validation, max_rows=25)}

## Region summary preview
{markdown_table(region_summary, max_rows=10)}

## Interpretation cautions
- Index categories use configurable diagnostic cutoffs (default 98 and 102), not universal commercial rules.
- Confirm prices use consistent currencies, units and aggregation grain before comparing segments.
- Competitor-price coverage means valid competitor-price availability. An explicit competitor count is summarized separately when detected.
- A missing promotion/discount column is not the same as zero promotion/discount; it is reported as unavailable.
- Small or unsupported groups should not be interpreted as stable effects.
- This is descriptive feature heterogeneity and data-quality analysis. It does not estimate ATE/CATE or establish causal impact.

## Outputs
- Enriched panel: `{OUT_PANEL}`
- Missing-signal rows: `{OUT_MISSING}`
- By region: `{OUT_REGION}`
- By product: `{OUT_PRODUCT}`
- By region and product: `{OUT_REGION_PRODUCT}`
- By price-position and promotion segment: `{OUT_SEGMENTS}`
- Validation: `{OUT_VALIDATION}`
"""
    OUT_NOTES.write_text(notes, encoding="utf-8")

    print("\nSUCCESS — Week 3 Day 3 pricing heterogeneity diagnostics were generated.")
    print(f"Input panel: {panel_path}")
    print(f"Rows preserved: {len(result):,} / {original_rows:,}")
    print(f"Region field: {region_col or 'not detected'} | Product field: {product_col or 'not detected'}")
    print(f"Price-index categories: below < {low_threshold:g}, near parity {low_threshold:g}–{high_threshold:g}, above > {high_threshold:g}")
    print("\nValidation summary:")
    print(validation[["check", "status", "value"]].to_string(index=False))
    print("\nCreated files:")
    for path in [OUT_PANEL, OUT_MISSING, OUT_REGION, OUT_PRODUCT, OUT_REGION_PRODUCT, OUT_SEGMENTS, OUT_VALIDATION, OUT_NOTES]:
        print(f" - {path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}")
        print("\nCheck the panel path and column-name configuration above, then rerun the script.")
        sys.exit(1)
        