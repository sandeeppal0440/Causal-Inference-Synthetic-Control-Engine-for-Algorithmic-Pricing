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

OUT_PANEL = OUTPUT_DIR / "week3_day2_member2_pricing_feature_panel.csv"
OUT_MISSING = OUTPUT_DIR / "week3_day2_member2_rows_missing_pricing.csv"
OUT_VALIDATION = REPORT_DIR / "week3_day2_member2_feature_validation.csv"
OUT_COVERAGE = REPORT_DIR / "week3_day2_member2_price_coverage_by_region.csv"
OUT_PROFILE = REPORT_DIR / "week3_day2_member2_feature_profile.csv"
OUT_NOTES = REPORT_DIR / "week3_day2_member2_missing_price_notes.md"

COMPETITOR_PRICE_ALIASES = [
    "competitor_price_mean", "mean_competitor_price", "avg_competitor_price",
    "average_competitor_price", "competitor_price_avg", "competitor_avg_price",
    "average_competitor_unit_price", "mean_competitor_unit_price",
    "competitor_unit_price_mean", "competitor_price", "price_competitor",
    "competitor_price_usd", "competitor_price_local", "market_competitor_price",
]
OWN_PRICE_ALIASES = [
    "own_selling_price", "selling_price", "own_price", "own_price_mean",
    "selling_price_mean", "average_selling_price", "avg_selling_price",
    "unit_price", "avg_unit_price", "unit_price_mean", "product_price",
    "retail_price", "sales_price", "our_price", "price",
]
DATE_ALIASES = ["analysis_date", "date", "date_id", "quote_date", "pricing_date", "timestamp", "day", "week_start"]
REGION_ALIASES = ["region", "region_id", "market", "market_id", "market_name", "country", "city", "geography"]
PRODUCT_ALIASES = ["product_id", "product", "product_name", "sku", "item_id", "item", "product_code"]
PROMOTION_ALIASES = [
    "competitor_promotion_share", "competitor_promo_share", "competitor_promotion_rate",
    "competitor_promo_rate", "promotion_share", "promo_share", "promotion_rate",
    "promo_rate", "promotion_pct", "promotion_percentage", "competitor_promotion_flag",
    "competitor_promo_flag", "is_competitor_promo", "is_promotion", "is_promo",
    "on_promotion", "promo_flag", "promotion", "promo",
]
DISCOUNT_ALIASES = [
    "competitor_discount_mean", "mean_competitor_discount", "avg_competitor_discount",
    "competitor_discount_avg", "competitor_discount_rate", "competitor_discount_pct",
    "competitor_discount_percentage", "competitor_discount", "discount_rate",
    "discount_pct", "discount_percentage", "discount_percent", "discount",
]
GAP_ALIASES = ["price_gap", "competitor_price_gap", "selling_price_gap", "own_vs_competitor_price_gap"]
RATIO_ALIASES = ["price_ratio", "own_to_competitor_price_ratio", "selling_to_competitor_ratio"]
INDEX_ALIASES = ["relative_price_index", "price_index", "competitor_relative_price_index"]


def norm(value: object) -> str:
    """Normalize a column name or alias for case/punctuation-insensitive matching."""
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


def choose_panel() -> tuple[Path, pd.DataFrame]:
    override = configured_path("PANEL_FILE")
    if override:
        return override, read_csv(override)

    candidates = [
        OUTPUT_DIR / "week2_day5_final_modeling_panel.csv",
        OUTPUT_DIR / "week2_day4_pricing_feature_panel.csv",
        OUTPUT_DIR / "week2_day3_modeling_panel_quality_audited.csv",
        OUTPUT_DIR / "week2_day2_pre_post_panel.csv",
        OUTPUT_DIR / "week2_day1_modeling_panel.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated_new.csv",
        DATA_PROCESSED / "regional_product_daily_aggregated_new.csv",
        DATA_PROCESSED / "regional_product_daily_aggregated.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated_new.csv",
    ]
    existing_candidates = [path for path in candidates if path.is_file()]
    if os.getenv("COMPETITOR_PRICE_COLUMN", "").strip():
        if existing_candidates:
            return existing_candidates[0], read_csv(existing_candidates[0])
    else:
        for path in existing_candidates:
            header = read_csv(path, nrows=0)
            if resolve_column(header, COMPETITOR_PRICE_ALIASES) is not None:
                return path, read_csv(path)

    if existing_candidates:
        checked = "\n  - ".join(str(path) for path in existing_candidates)
        raise FileNotFoundError(
            "Panel CSV files were found, but none had a recognized competitor-price column.\n"
            "Run the Week 2 Day 4 pricing integration and set PANEL_FILE to its output, or set "
            "COMPETITOR_PRICE_COLUMN to the exact column name in the panel.\n"
            f"Files checked:\n  - {checked}"
        )

    raise FileNotFoundError(
        "No modeling panel was found. Expected outputs\\week2_day5_final_modeling_panel.csv "
        "or outputs\\week2_day4_pricing_feature_panel.csv (or an earlier Week 2 panel).\n"
        "Set PANEL_FILE to the full path of the correct CSV if it is stored elsewhere."
    )


def resolve_column(
    frame: pd.DataFrame,
    aliases: list[str],
    env_name: str | None = None,
    exclude: set[str] | None = None,
) -> str | None:
    exclude = exclude or set()
    if env_name:
        override = os.getenv(env_name, "").strip()
        if override:
            matches = [col for col in frame.columns if str(col).strip().lower() == override.lower()]
            if not matches:
                raise ValueError(
                    f"{env_name}='{override}' was not found. Available columns: {list(frame.columns)}"
                )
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


def numeric_values(series: pd.Series) -> pd.Series:
    """Parse numbers that may contain commas, currency signs or percent symbols."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce").astype(float)
    cleaned = series.astype("string").str.strip().str.replace(",", "", regex=False)
    cleaned = cleaned.str.replace(r"[^0-9.\-]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce").astype(float)


def standardize_promotion(series: pd.Series, source_column: str) -> tuple[pd.Series, str, int]:
    """Return a promotion signal/share on a 0..1 scale; unrecognized values become missing."""
    text = series.astype("string").str.strip().str.lower().fillna("")
    result = numeric_values(series)

    negative = text.str.contains(r"\b(?:no|not|false|off|none|regular|normal|never)\b", regex=True)
    positive = text.str.contains(r"\b(?:yes|true|on|promo|promotion|sale|discounted)\b", regex=True)
    result = result.mask(result.isna() & negative, 0.0)
    result = result.mask(result.isna() & positive & ~negative, 1.0)

    source_has_percent = text.str.contains("%", regex=False).any()
    name_suggests_rate = any(token in norm(source_column) for token in ("share", "rate", "pct", "percent", "percentage"))
    finite = result.dropna()
    note = "Converted recognized promotion flags/shares to a 0–1 scale."
    if not finite.empty and (source_has_percent or name_suggests_rate) and finite.max() > 1 and finite.max() <= 100:
        result = result / 100.0
        note += " Percentage-like values were divided by 100."
    invalid = result.notna() & ~result.between(0, 1)
    invalid_count = int(invalid.sum())
    result = result.mask(invalid)
    return result.astype(float), note, invalid_count


def standardize_discount(series: pd.Series, source_column: str) -> tuple[pd.Series, str]:
    """Parse discount values; only convert to a fraction when percentage units are indicated."""
    text = series.astype("string").str.strip().str.lower().fillna("")
    result = numeric_values(series)
    source_has_percent = text.str.contains("%", regex=False).any()
    name_suggests_rate = any(token in norm(source_column) for token in ("rate", "pct", "percent", "percentage"))
    finite = result.dropna()
    if not finite.empty and (source_has_percent or name_suggests_rate) and finite.max() > 1 and finite.max() <= 100:
        result = result / 100.0
        return result.astype(float), "Percentage discount values were divided by 100 and stored as a fraction."
    if not finite.empty and finite.between(0, 1).all():
        return result.astype(float), "Discount values were retained as fractions in the 0–1 range."
    return result.astype(float), "Discount values were parsed but units were preserved because percentage units were not explicit. Verify units before comparing markets."


def markdown_table(frame: pd.DataFrame) -> str:
    if frame.empty:
        return "(No rows.)"
    cols = list(frame.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, row in frame.iterrows():
        vals = []
        for value in row.tolist():
            text = "" if pd.isna(value) else str(value)
            vals.append(text.replace("|", "\\|").replace("\n", " "))
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    panel_path, panel = choose_panel()
    if panel.empty:
        raise ValueError(f"The selected panel is empty: {panel_path}")

    competitor_col = resolve_column(panel, COMPETITOR_PRICE_ALIASES, "COMPETITOR_PRICE_COLUMN")
    if competitor_col is None:
        raise ValueError(
            "No recognized competitor-price column was found in the selected panel.\n"
            f"Selected panel: {panel_path}\n"
            f"Available columns: {list(panel.columns)}\n"
            "Run the Week 2 Day 4 competitor-pricing integration first and set PANEL_FILE to "
            "outputs\\week2_day4_pricing_feature_panel.csv, or set "
            "$env:COMPETITOR_PRICE_COLUMN to the exact competitor-price column name. "
            "Do not use a generic 'price' column unless you have verified that it is competitor price."
        )

    own_col = resolve_column(panel, OWN_PRICE_ALIASES, "OWN_PRICE_COLUMN", exclude={competitor_col})
    date_col = resolve_column(panel, DATE_ALIASES, "DATE_COLUMN")
    region_col = resolve_column(panel, REGION_ALIASES, "REGION_COLUMN")
    product_col = resolve_column(panel, PRODUCT_ALIASES, "PRODUCT_COLUMN")
    promotion_col = resolve_column(panel, PROMOTION_ALIASES, "PROMOTION_COLUMN")
    discount_col = resolve_column(panel, DISCOUNT_ALIASES, "DISCOUNT_COLUMN")

    original_rows = len(panel)
    result = panel.copy()

    # Standardize competitor price; non-positive values are treated as invalid/missing.
    competitor_raw = numeric_values(result[competitor_col])
    invalid_competitor_price = competitor_raw.notna() & (competitor_raw <= 0)
    result["competitor_price_mean"] = competitor_raw.mask(competitor_raw <= 0)

    # Standardize own selling price if present. Never assume the competitor-price field is own price.
    if own_col:
        own_raw = numeric_values(result[own_col])
        invalid_own_price = own_raw.notna() & (own_raw <= 0)
        result["own_selling_price"] = own_raw.mask(own_raw <= 0)
    else:
        invalid_own_price = pd.Series(False, index=result.index)
        result["own_selling_price"] = float("nan")

    existing_gap_col = resolve_column(result, GAP_ALIASES)
    existing_ratio_col = resolve_column(result, RATIO_ALIASES)
    existing_index_col = resolve_column(result, INDEX_ALIASES)

    if own_col:
        valid_comparison = result["own_selling_price"].notna() & result["competitor_price_mean"].notna()
        result["price_gap"] = (result["own_selling_price"] - result["competitor_price_mean"]).where(valid_comparison)
        result["price_ratio"] = (
            result["own_selling_price"] / result["competitor_price_mean"]
        ).where(valid_comparison)
        result["relative_price_index"] = result["price_ratio"] * 100.0
        gap_method = "Recomputed from own_selling_price minus competitor_price_mean."
        ratio_method = "Recomputed as own_selling_price divided by competitor_price_mean."
        index_method = "Recomputed as 100 multiplied by price_ratio."
    else:
        result["price_gap"] = numeric_values(result[existing_gap_col]) if existing_gap_col else float("nan")
        result["price_ratio"] = numeric_values(result[existing_ratio_col]) if existing_ratio_col else float("nan")
        result["relative_price_index"] = numeric_values(result[existing_index_col]) if existing_index_col else float("nan")
        gap_method = f"Preserved existing field '{existing_gap_col}'; not independently recomputed because own selling price was not detected." if existing_gap_col else "Unavailable: own selling price was not detected."
        ratio_method = f"Preserved existing field '{existing_ratio_col}'; not independently recomputed because own selling price was not detected." if existing_ratio_col else "Unavailable: own selling price was not detected."
        index_method = f"Preserved existing field '{existing_index_col}'; not independently recomputed because own selling price was not detected." if existing_index_col else "Unavailable: own selling price was not detected."

    # Standardize promotion and discount signals when source columns are available.
    if promotion_col:
        promo_values, promo_note, invalid_promo_count = standardize_promotion(result[promotion_col], promotion_col)
        result["competitor_promotion_share"] = promo_values
    else:
        promo_note = "No recognized promotion signal column was detected; competitor_promotion_share remains missing."
        invalid_promo_count = 0
        result["competitor_promotion_share"] = float("nan")

    if discount_col:
        discount_values, discount_note = standardize_discount(result[discount_col], discount_col)
        result["competitor_discount_mean"] = discount_values
    else:
        discount_note = "No recognized competitor discount column was detected; competitor_discount_mean remains missing."
        result["competitor_discount_mean"] = float("nan")

    # Explicit flags and human-readable missingness reasons.
    result["competitor_price_missing_flag"] = result["competitor_price_mean"].isna().astype(int)
    result["own_price_missing_flag"] = result["own_selling_price"].isna().astype(int)
    result["promotion_signal_missing_flag"] = result["competitor_promotion_share"].isna().astype(int)
    result["price_comparison_ready_flag"] = (
        result["own_selling_price"].notna() & result["competitor_price_mean"].notna()
    ).astype(int)
    result["pricing_feature_status"] = "READY"
    result.loc[result["competitor_price_mean"].isna(), "pricing_feature_status"] = "MISSING_COMPETITOR_PRICE"
    result.loc[
        result["competitor_price_mean"].notna() & result["own_selling_price"].isna(),
        "pricing_feature_status",
    ] = "MISSING_OWN_PRICE"

    competitor_missing_mask = result["competitor_price_mean"].isna()
    own_missing_mask = result["own_selling_price"].isna()
    reasons = pd.Series("", index=result.index, dtype="object")
    reasons.loc[competitor_missing_mask & ~own_missing_mask] = "competitor price missing or invalid"
    reasons.loc[own_missing_mask & ~competitor_missing_mask] = "own selling price missing or not detected"
    reasons.loc[competitor_missing_mask & own_missing_mask] = (
        "competitor price missing or invalid; own selling price missing or not detected"
    )
    result["pricing_feature_missing_reason"] = reasons
    missing_mask = result["competitor_price_mean"].isna() | result["own_selling_price"].isna()
    missing_rows = result.loc[missing_mask].copy()

    # Duplicate key diagnostics: use only the key columns actually present.
    key_columns = [col for col in (date_col, region_col, product_col) if col]
    duplicate_rows = 0
    if len(key_columns) >= 2:
        key_frame = result[key_columns].copy()
        for col in key_columns:
            if col == date_col:
                key_frame[col] = pd.to_datetime(key_frame[col], errors="coerce").dt.normalize()
            else:
                key_frame[col] = key_frame[col].astype("string").str.strip().str.upper()
        duplicate_rows = int(key_frame.duplicated(keep=False).sum())

    # Region-level coverage report.
    coverage_source = result.copy()
    coverage_key = region_col or "__coverage_region"
    if not region_col:
        coverage_source[coverage_key] = "ALL"
    coverage_rows = []
    for region_value, group in coverage_source.groupby(coverage_key, dropna=False):
        n = len(group)
        coverage_rows.append({
            "region": "(missing)" if pd.isna(region_value) else str(region_value),
            "panel_rows": n,
            "competitor_price_present": int(group["competitor_price_mean"].notna().sum()),
            "competitor_price_coverage_pct": round(100 * group["competitor_price_mean"].notna().mean(), 2) if n else 0.0,
            "own_price_present": int(group["own_selling_price"].notna().sum()),
            "own_price_coverage_pct": round(100 * group["own_selling_price"].notna().mean(), 2) if n else 0.0,
            "price_gap_present": int(group["price_gap"].notna().sum()),
            "price_ratio_present": int(group["price_ratio"].notna().sum()),
            "promotion_signal_present": int(group["competitor_promotion_share"].notna().sum()),
            "promotion_coverage_pct": round(100 * group["competitor_promotion_share"].notna().mean(), 2) if n else 0.0,
            "mean_competitor_price": round(group["competitor_price_mean"].mean(), 4) if group["competitor_price_mean"].notna().any() else None,
            "mean_relative_price_index": round(group["relative_price_index"].mean(), 4) if group["relative_price_index"].notna().any() else None,
        })
    coverage = pd.DataFrame(coverage_rows)

    # Numeric feature profile.
    feature_columns = [
        "competitor_price_mean", "own_selling_price", "price_gap", "price_ratio",
        "relative_price_index", "competitor_discount_mean", "competitor_promotion_share",
    ]
    profile_rows = []
    for col in feature_columns:
        values = pd.to_numeric(result[col], errors="coerce")
        profile_rows.append({
            "feature": col,
            "non_missing_count": int(values.notna().sum()),
            "missing_count": int(values.isna().sum()),
            "missing_pct": round(100 * values.isna().mean(), 2),
            "minimum": values.min() if values.notna().any() else None,
            "maximum": values.max() if values.notna().any() else None,
            "mean": values.mean() if values.notna().any() else None,
            "std_dev": values.std() if values.notna().sum() > 1 else None,
        })
    profile = pd.DataFrame(profile_rows)

    # Validation summary: warnings are informational and do not imply a causal result.
    competitor_missing = int(result["competitor_price_mean"].isna().sum())
    own_missing = int(result["own_selling_price"].isna().sum())
    promo_missing = int(result["competitor_promotion_share"].isna().sum())
    comparison_ready = int(result["price_comparison_ready_flag"].sum())
    validation_rows = [
        {"check": "Input panel loaded", "status": "PASS", "value": str(panel_path), "details": f"{original_rows:,} rows loaded."},
        {"check": "Competitor price field detected", "status": "PASS", "value": competitor_col, "details": "Values were parsed as numeric; zero/negative values were set missing."},
        {"check": "Output row count preserved", "status": "PASS" if len(result) == original_rows else "FAIL", "value": f"{len(result):,} / {original_rows:,}", "details": "No join was performed; the pipeline should preserve the panel row count."},
        {"check": "Invalid non-positive competitor prices", "status": "WARN" if int(invalid_competitor_price.sum()) else "PASS", "value": int(invalid_competitor_price.sum()), "details": "These values were excluded from standardized competitor_price_mean."},
        {"check": "Missing competitor prices", "status": "WARN" if competitor_missing else "PASS", "value": f"{competitor_missing:,} ({100 * competitor_missing / original_rows:.2f}%)", "details": "Review join keys and upstream market/date/product coverage; no imputation was applied."},
        {"check": "Own selling price field", "status": "PASS" if own_col else "WARN", "value": own_col or "NOT DETECTED", "details": "Required to independently recompute price gap, ratio and index."},
        {"check": "Missing own selling prices", "status": "WARN" if own_missing else "PASS", "value": f"{own_missing:,} ({100 * own_missing / original_rows:.2f}%)", "details": "Gap/ratio/index are unavailable where own or competitor price is missing."},
        {"check": "Rows with price comparison ready", "status": "PASS" if comparison_ready else "WARN", "value": f"{comparison_ready:,} ({100 * comparison_ready / original_rows:.2f}%)", "details": "Both own selling price and valid competitor mean price are present."},
        {"check": "Promotion signal field", "status": "PASS" if promotion_col else "WARN", "value": promotion_col or "NOT DETECTED", "details": promo_note},
        {"check": "Invalid promotion signal values", "status": "WARN" if invalid_promo_count else "PASS", "value": invalid_promo_count, "details": "Out-of-range values were set missing; valid standardized values are in [0, 1]."},
        {"check": "Competitor discount field", "status": "PASS" if discount_col else "WARN", "value": discount_col or "NOT DETECTED", "details": discount_note},
        {"check": "Duplicate candidate panel keys", "status": "WARN" if duplicate_rows else "PASS", "value": duplicate_rows, "details": "Duplicate rows counted using: " + (", ".join(key_columns) if key_columns else "not enough date/region/product columns detected")},
    ]
    validation = pd.DataFrame(validation_rows)

    # Save derived panel and lightweight diagnostics. Source files remain unchanged.
    result.to_csv(OUT_PANEL, index=False, encoding="utf-8-sig")
    missing_rows.to_csv(OUT_MISSING, index=False, encoding="utf-8-sig")
    validation.to_csv(OUT_VALIDATION, index=False, encoding="utf-8-sig")
    coverage.to_csv(OUT_COVERAGE, index=False, encoding="utf-8-sig")
    profile.to_csv(OUT_PROFILE, index=False, encoding="utf-8-sig")

    notes = f"""# Week 3 Day 2 — Competitor Pricing Feature Pipeline

**Owner:** Sandeep Pal (Member 2)  
**Branch:** `feature/competitor-pricing`

## Input
- Panel: `{panel_path}`
- Rows read: {original_rows:,}
- Date field detected: `{date_col or 'not detected'}`
- Region/market field detected: `{region_col or 'not detected'}`
- Product field detected: `{product_col or 'not detected'}`

## Selected source fields
- Competitor price: `{competitor_col}`
- Own selling price: `{own_col or 'not detected'}`
- Promotion signal: `{promotion_col or 'not detected'}`
- Discount signal: `{discount_col or 'not detected'}`

## Standardized feature definitions
- `competitor_price_mean`: valid positive competitor price parsed from `{competitor_col}`.
- `own_selling_price`: valid positive own selling price parsed from `{own_col or 'no detected source field'}`.
- `price_gap`: own selling price minus mean competitor price. Positive means own price is higher.
- `price_ratio`: own selling price divided by mean competitor price.
- `relative_price_index`: 100 × price ratio. 100 means equal to competitor mean; above 100 means own price is higher; below 100 means own price is lower.
- `competitor_promotion_share`: standardized promotion indicator/share on a 0–1 scale where source values allow it.
- `competitor_discount_mean`: parsed discount value. Percentage-like values are converted to fractions only when percent/rate units are explicit.

## Feature calculation notes
- Price gap: {gap_method}
- Price ratio: {ratio_method}
- Relative price index: {index_method}
- Promotion: {promo_note}
- Discount: {discount_note}

## Missing-price summary
- Missing/invalid competitor price rows: {competitor_missing:,} ({100 * competitor_missing / original_rows:.2f}%).
- Missing/unavailable own selling price rows: {own_missing:,} ({100 * own_missing / original_rows:.2f}%).
- Rows where both valid prices are available: {comparison_ready:,} ({100 * comparison_ready / original_rows:.2f}%).
- Rows written to missing-price diagnostic: {len(missing_rows):,}.
- Invalid non-positive competitor price source values: {int(invalid_competitor_price.sum()):,}.
- Invalid non-positive own price source values: {int(invalid_own_price.sum()):,}.

## Validation checks
{markdown_table(validation)}

## Interpretation cautions
- Missing prices were not replaced with zero, means, or forward-filled values; imputation can bias downstream causal estimates.
- Confirm price currency/units are consistent across products, dates and regions before comparing values.
- If own price was not detected, existing gap/ratio/index fields (if present) were preserved but were not independently recomputed.
- Promotion values outside the 0–1 range after standardization were set missing and counted in validation.
- This is a feature-preparation and data-quality workflow, not an ATE/CATE estimator and not evidence of causal impact.

## Outputs
- Main feature panel: `{OUT_PANEL}`
- Missing-price rows: `{OUT_MISSING}`
- Validation: `{OUT_VALIDATION}`
- Region coverage: `{OUT_COVERAGE}`
- Feature profile: `{OUT_PROFILE}`
"""
    OUT_NOTES.write_text(notes, encoding="utf-8")

    print("\nSUCCESS — Week 3 Day 2 competitor pricing features were generated.")
    print(f"Input panel: {panel_path}")
    print(f"Rows preserved: {len(result):,} / {original_rows:,}")
    print(f"Competitor price field: {competitor_col}")
    print(f"Own selling price field: {own_col or 'not detected'}")
    print(f"Promotion signal field: {promotion_col or 'not detected'}")
    print(f"Rows with valid own + competitor prices: {comparison_ready:,}")
    print("\nValidation summary:")
    print(validation[["check", "status", "value"]].to_string(index=False))
    print("\nCreated files:")
    for path in [OUT_PANEL, OUT_MISSING, OUT_VALIDATION, OUT_COVERAGE, OUT_PROFILE, OUT_NOTES]:
        print(f" - {path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}")
        print("\nFix the input path or column-name configuration shown above, then rerun the script.")
        sys.exit(1)