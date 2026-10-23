from pathlib import Path
from datetime import datetime
import os
import io
import re
import zipfile
import pandas as pd


ROOT = Path(
    os.getenv("PROJECT_ROOT", str(Path(__file__).resolve().parents[1]))
).expanduser().resolve()

OUTPUT_DIR = ROOT / "outputs"
REPORT_DIR = ROOT / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

OUT_INVENTORY = REPORT_DIR / "week3_day1_dataset_inventory.csv"
OUT_SCHEMA = REPORT_DIR / "week3_day1_schema_profile.csv"
OUT_DICTIONARY = REPORT_DIR / "week3_day1_pricing_feature_dictionary.csv"
OUT_COVERAGE = REPORT_DIR / "week3_day1_pricing_coverage.csv"
OUT_REGION = REPORT_DIR / "week3_day1_pricing_summary_by_region.csv"
OUT_REPORT = REPORT_DIR / "week3_day1_pricing_audit.md"
OUT_UNMATCHED = OUTPUT_DIR / "week3_day1_unmatched_panel_rows.csv"
OUT_INVALID = OUTPUT_DIR / "week3_day1_invalid_pricing_rows.csv"

DATE_ALIASES = [
    "transaction_date", "analysis_date", "date", "observation_date",
    "panel_date", "event_date", "day", "date_id", "quote_date"
]
PRICING_DATE_ALIASES = [
    "quote_date", "date", "transaction_date", "observation_date",
    "panel_date", "event_date", "day", "date_id"
]
REGION_ALIASES = [
    "region_id", "market_id", "region", "market", "country_id",
    "region_name", "market_name", "country", "country_name"
]
PRODUCT_ALIASES = [
    "product_id", "product", "product_name", "sku", "item_id", "product_code"
]
PRICE_ALIASES = [
    "competitor_price", "competitor_price_mean", "avg_competitor_price",
    "average_competitor_price", "competitor_price_avg", "quoted_price",
    "observed_price", "unit_price", "product_price", "price"
]
COMPETITOR_ALIASES = [
    "competitor_id", "competitor_name", "vendor_id", "seller_id"
]

FEATURES = [
    (
        "competitor_price_mean",
        ["competitor_price_mean", "mean_competitor_price", "avg_competitor_price",
         "average_competitor_price"],
        "Mean valid competitor quote price at the panel grain.",
        "Same numeric scale as source; currency/unit is not specified."
    ),
    (
        "competitor_price_median",
        ["competitor_price_median", "median_competitor_price"],
        "Median valid competitor quote price.",
        "Same numeric scale as source; currency/unit is not specified."
    ),
    (
        "competitor_price_min",
        ["competitor_price_min", "min_competitor_price"],
        "Minimum valid competitor quote price.",
        "Same numeric scale as source; currency/unit is not specified."
    ),
    (
        "competitor_price_max",
        ["competitor_price_max", "max_competitor_price"],
        "Maximum valid competitor quote price.",
        "Same numeric scale as source; currency/unit is not specified."
    ),
    (
        "competitor_price_std",
        ["competitor_price_std", "std_competitor_price"],
        "Standard deviation of competitor quote prices.",
        "Same numeric scale as source."
    ),
    (
        "competitor_price_record_count",
        ["competitor_price_record_count", "competitor_quote_count",
         "price_record_count"],
        "Number of valid competitor quotes in the aggregate.",
        "Count."
    ),
    (
        "competitor_unique_count",
        ["competitor_unique_count", "unique_competitor_count",
         "competitor_count"],
        "Number of distinct competitors contributing quotes.",
        "Count."
    ),
    (
        "competitor_discount_mean",
        ["competitor_discount_mean", "mean_competitor_discount",
         "avg_competitor_discount"],
        "Mean competitor discount.",
        "Confirm whether the source scale is 0–100 or 0–1."
    ),
    (
        "competitor_discount_max",
        ["competitor_discount_max", "max_competitor_discount"],
        "Maximum competitor discount.",
        "Confirm the source percentage scale."
    ),
    (
        "competitor_promo_share",
        ["competitor_promo_share", "competitor_promotion_share", "promo_share"],
        "Share of competitor quotes marked as promotional.",
        "Usually a proportion from 0 to 1; verify implementation."
    ),
    (
        "competitor_stock_available_share",
        ["competitor_stock_available_share", "stock_available_share",
         "competitor_in_stock_share"],
        "Share of competitor quotes marked as available/in stock.",
        "Usually a proportion from 0 to 1; verify implementation."
    ),
    (
        "competitor_price_change_pct",
        ["competitor_price_change_pct", "competitor_price_change_percent"],
        "Percentage change versus the previous competitor-price observation.",
        "Percentage; check that no future observations are used."
    ),
    (
        "price_gap_vs_competitor",
        ["price_gap_vs_competitor", "price_gap"],
        "Own selling price minus mean competitor price.",
        "Same price scale as source, if implemented with this formula."
    ),
    (
        "price_ratio_vs_competitor",
        ["price_ratio_vs_competitor", "price_ratio"],
        "Own selling price divided by mean competitor price.",
        "Unitless ratio."
    ),
    (
        "relative_price_index",
        ["relative_price_index", "price_index_vs_competitor"],
        "100 times own selling price divided by mean competitor price.",
        "Index; 100 means equal prices if implemented with this formula."
    ),
]


def norm(value):
    """Normalize column names for matching."""
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def read_csv(path):
    """Read CSV with common UTF-8 and Windows encodings."""
    try:
        return pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(path, encoding="cp1252", low_memory=False)


def resolve_column(df, aliases, env_name=None):
    """Resolve a column, optionally using an exact-name environment override."""
    override = os.getenv(env_name) if env_name else None
    if override:
        for col in df.columns:
            if norm(col) == norm(override):
                return col
        raise ValueError(
            f"{env_name}='{override}' was not found. "
            f"Available columns: {list(df.columns)}"
        )

    lookup = {norm(col): col for col in df.columns}
    for alias in aliases:
        if norm(alias) in lookup:
            return lookup[norm(alias)]
    return None


def configured_path(env_name):
    value = os.getenv(env_name)
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = ROOT / path
    path = path.resolve()
    if not path.exists():
        raise FileNotFoundError(f"{env_name} does not exist: {path}")
    return path


def project_files(extension):
    """Find project files without scanning Git or virtual-environment folders."""
    skipped = {
        ".git", ".venv", "venv", "env", "__pycache__", "node_modules"
    }
    result = []
    if not ROOT.exists():
        return result

    for path in ROOT.rglob(f"*{extension}"):
        if any(part.lower() in skipped for part in path.parts):
            continue
        if path.is_file():
            result.append(path.resolve())
    return sorted(set(result))


def choose_panel():
    override = configured_path("PANEL_FILE")
    if override:
        return override, "Explicit PANEL_FILE override"

    candidates = [
        ROOT / "outputs" / "week2_day5_final_modeling_panel.csv",
        ROOT / "outputs" / "week2_day4_pricing_feature_panel.csv",
        ROOT / "outputs" / "week2_day3_modeling_panel_quality_audited.csv",
        ROOT / "outputs" / "week2_day2_pre_post_panel.csv",
        ROOT / "outputs" / "week2_day1_modeling_panel.csv",
        ROOT / "outputs" / "regional_product_daily_aggregated_new.csv",
        ROOT / "data" / "processed" / "regional_product_daily_aggregated_new.csv",
        ROOT / "regional_product_daily_aggregated_new.csv",
    ]

    for path in candidates:
        if path.is_file():
            name = path.name.lower()
            if "day5" in name:
                stage = "Week 2 Day 5 final panel"
            elif "day4" in name:
                stage = "Week 2 Day 4 pricing-feature panel"
            elif "day3" in name:
                stage = "Week 2 Day 3 audited panel"
            elif "day2" in name:
                stage = "Week 2 Day 2 panel"
            elif "day1" in name:
                stage = "Week 2 Day 1 panel"
            else:
                stage = "Fallback aggregated panel — preliminary only"
            return path.resolve(), stage

    # Try to find another clearly named Week 2 panel.
    candidates = [
        p for p in project_files(".csv")
        if "week2" in p.name.lower() and "panel" in p.name.lower()
    ]
    if candidates:
        candidates.sort(
            key=lambda p: (
                0 if "day5" in p.name.lower()
                else 1 if "day4" in p.name.lower()
                else 2,
                str(p)
            )
        )
        return candidates[0], "Discovered Week 2 panel — verify its stage"

    raise FileNotFoundError(
        "No modeling panel found. Generate the Week 2 Day 5 panel first, "
        "or set PANEL_FILE to your panel's full path."
    )


def read_pricing_zip(path):
    with zipfile.ZipFile(path, "r") as archive:
        matches = [
            name for name in archive.namelist()
            if Path(name).name.lower() == "competitor_pricing.csv"
        ]
        if not matches:
            matches = [
                name for name in archive.namelist()
                if name.lower().endswith(".csv")
                and "competitor" in name.lower()
                and "pric" in name.lower()
            ]
        if not matches:
            return None
        matches.sort(
            key=lambda name: (
                "shared_data/competitor_pricing.csv" not in name.lower(),
                name.lower()
            )
        )
        chosen = matches[0]
        data = archive.read(chosen)
        try:
            df = pd.read_csv(io.BytesIO(data), encoding="utf-8-sig",
                             low_memory=False)
        except UnicodeDecodeError:
            df = pd.read_csv(io.BytesIO(data), encoding="cp1252",
                             low_memory=False)
        return df, f"{path}!{chosen}"


def choose_pricing():
    override = configured_path("PRICING_FILE")
    if override:
        if override.suffix.lower() == ".zip":
            result = read_pricing_zip(override)
            if result is None:
                raise FileNotFoundError(
                    f"No competitor_pricing.csv found inside {override}"
                )
            return result
        if override.suffix.lower() == ".csv":
            return read_csv(override), str(override)
        raise ValueError("PRICING_FILE must be a .csv or .zip file.")

    direct = [
        ROOT / "shared_data" / "competitor_pricing.csv",
        ROOT / "data" / "raw" / "competitor_pricing.csv",
        ROOT / "data" / "processed" / "competitor_pricing.csv",
        ROOT / "competitor_pricing.csv",
    ]
    for path in direct:
        if path.is_file():
            return read_csv(path), str(path.resolve())

    for path in project_files(".csv"):
        name = path.name.lower()
        if "competitor" in name and "pric" in name:
            try:
                df = read_csv(path)
                if resolve_column(df, PRICE_ALIASES):
                    return df, str(path)
            except Exception:
                pass

    for path in project_files(".zip"):
        try:
            result = read_pricing_zip(path)
            if result is not None:
                df, source = result
                return df, source
        except (OSError, zipfile.BadZipFile):
            continue

    return None, "NOT FOUND — set PRICING_FILE to CSV or dataset ZIP"


def parse_dates(series):
    return pd.to_datetime(series, errors="coerce").dt.normalize()


def normalize_key(series):
    values = series.astype("string").str.strip().str.upper()
    return values.replace({"": pd.NA, "NAN": pd.NA, "NONE": pd.NA})


def safe_pct(numerator, denominator):
    if not denominator:
        return None
    return round(100.0 * float(numerator) / float(denominator), 2)


def date_range(df, column):
    if not column:
        return "", ""
    dates = parse_dates(df[column]).dropna()
    if dates.empty:
        return "", ""
    return str(dates.min().date()), str(dates.max().date())


def profile(df, dataset_name):
    rows = []
    for col in df.columns:
        series = df[col]
        nonnull = series.dropna()
        numeric = pd.to_numeric(series, errors="coerce").dropna()
        sample = " | ".join(str(v)[:60] for v in nonnull.astype(str).head(3))

        minimum = median = maximum = None
        if len(numeric) and (
            pd.api.types.is_numeric_dtype(series.dtype)
            or len(numeric) / max(1, len(nonnull)) >= 0.8
        ):
            minimum = float(numeric.min())
            median = float(numeric.median())
            maximum = float(numeric.max())

        dmin, dmax = "", ""
        if "date" in str(col).lower() or str(col).lower() in {"day", "date_id"}:
            dmin, dmax = date_range(df, col)

        rows.append({
            "dataset": dataset_name,
            "column": str(col),
            "dtype": str(series.dtype),
            "row_count": len(df),
            "missing_count": int(series.isna().sum()),
            "missing_pct": safe_pct(int(series.isna().sum()), len(df)),
            "unique_non_null_count": int(series.nunique(dropna=True)),
            "sample_values": sample,
            "numeric_min": minimum,
            "numeric_median": median,
            "numeric_max": maximum,
            "date_min": dmin,
            "date_max": dmax,
        })
    return rows


def find_feature(df, aliases):
    lookup = {norm(col): col for col in df.columns}
    for alias in aliases:
        if norm(alias) in lookup:
            return lookup[norm(alias)]
    return None


def feature_dictionary(panel):
    rows = []
    for feature, aliases, definition, unit_note in FEATURES:
        col = find_feature(panel, aliases)
        if col:
            values = pd.to_numeric(panel[col], errors="coerce").dropna()
            rows.append({
                "canonical_feature": feature,
                "panel_column_found": col,
                "presence_status": "PRESENT",
                "definition": definition,
                "unit_or_scale_note": unit_note,
                "non_missing_pct": safe_pct(
                    int(panel[col].notna().sum()), len(panel)
                ),
                "observed_min": float(values.min()) if len(values) else None,
                "observed_median": float(values.median()) if len(values) else None,
                "observed_max": float(values.max()) if len(values) else None,
            })
        else:
            rows.append({
                "canonical_feature": feature,
                "panel_column_found": "",
                "presence_status": "NOT FOUND IN PANEL",
                "definition": definition,
                "unit_or_scale_note": unit_note,
                "non_missing_pct": None,
                "observed_min": None,
                "observed_median": None,
                "observed_max": None,
            })
    return pd.DataFrame(rows)


def make_keys(df, date_col, region_col, product_col=None, use_product=False):
    keys = pd.DataFrame(index=df.index)
    keys["__date"] = parse_dates(df[date_col])
    keys["__region"] = normalize_key(df[region_col])
    if use_product and product_col:
        keys["__product"] = normalize_key(df[product_col])
    return keys


def make_region_summary(pricing):
    if pricing is None or pricing.empty:
        return pd.DataFrame()

    region_col = resolve_column(pricing, REGION_ALIASES, "PRICING_REGION_COLUMN")
    price_col = resolve_column(pricing, PRICE_ALIASES, "PRICING_PRICE_COLUMN")
    product_col = resolve_column(pricing, PRODUCT_ALIASES, "PRICING_PRODUCT_COLUMN")
    competitor_col = resolve_column(pricing, COMPETITOR_ALIASES)
    date_col = resolve_column(pricing, PRICING_DATE_ALIASES, "PRICING_DATE_COLUMN")

    if not region_col or not price_col:
        return pd.DataFrame()

    work = pricing.copy()
    work["__price"] = pd.to_numeric(work[price_col], errors="coerce")
    work["__date"] = parse_dates(work[date_col]) if date_col else pd.NaT

    rows = []
    for region, group in work.groupby(region_col, dropna=False):
        prices = group["__price"]
        valid = prices[prices.gt(0)]
        dates = group["__date"].dropna()
        rows.append({
            "region": region,
            "source_quote_rows": len(group),
            "valid_positive_price_rows": int(prices.gt(0).sum()),
            "missing_or_non_numeric_price_rows": int(prices.isna().sum()),
            "nonpositive_price_rows": int((prices.notna() & prices.le(0)).sum()),
            "unique_products": (
                int(group[product_col].nunique(dropna=True))
                if product_col else None
            ),
            "unique_competitors": (
                int(group[competitor_col].nunique(dropna=True))
                if competitor_col else None
            ),
            "date_min": str(dates.min().date()) if len(dates) else "",
            "date_max": str(dates.max().date()) if len(dates) else "",
            "price_mean": float(valid.mean()) if len(valid) else None,
            "price_median": float(valid.median()) if len(valid) else None,
            "price_min": float(valid.min()) if len(valid) else None,
            "price_max": float(valid.max()) if len(valid) else None,
        })
    return pd.DataFrame(rows)


def main():
    print("=" * 72)
    print("WEEK 3 DAY 1 — MEMBER 2: COMPETITOR PRICING AUDIT")
    print("=" * 72)
    print("Project root:", ROOT)

    panel_path, panel_stage = choose_panel()
    panel = read_csv(panel_path)
    pricing, pricing_source = choose_pricing()

    print("Panel:", panel_path)
    print("Panel shape:", panel.shape)
    print("Panel stage:", panel_stage)
    print("Pricing source:", pricing_source)
    if pricing is not None:
        print("Pricing shape:", pricing.shape)

    # Resolve panel fields.
    p_date = resolve_column(panel, DATE_ALIASES, "PANEL_DATE_COLUMN")
    p_region = resolve_column(panel, REGION_ALIASES, "PANEL_REGION_COLUMN")
    p_product = resolve_column(panel, PRODUCT_ALIASES, "PANEL_PRODUCT_COLUMN")
    p_start, p_end = date_range(panel, p_date)

    # Inventory and schema.
    inventory = [{
        "dataset_role": "modeling_panel",
        "file": str(panel_path),
        "stage": panel_stage,
        "rows": len(panel),
        "columns": len(panel.columns),
        "date_column": p_date or "",
        "date_min": p_start,
        "date_max": p_end,
    }]
    schema_rows = profile(panel, "modeling_panel")

    if pricing is not None:
        r_date = resolve_column(pricing, PRICING_DATE_ALIASES, "PRICING_DATE_COLUMN")
        r_start, r_end = date_range(pricing, r_date)
        inventory.append({
            "dataset_role": "competitor_pricing_source",
            "file": pricing_source,
            "stage": "raw pricing source",
            "rows": len(pricing),
            "columns": len(pricing.columns),
            "date_column": r_date or "",
            "date_min": r_start,
            "date_max": r_end,
        })
        schema_rows.extend(profile(pricing, "competitor_pricing_source"))
    else:
        r_date = None
        r_start = r_end = ""
        inventory.append({
            "dataset_role": "competitor_pricing_source",
            "file": pricing_source,
            "stage": "raw pricing source",
            "rows": None,
            "columns": None,
            "date_column": "",
            "date_min": "",
            "date_max": "",
        })

    schema = pd.DataFrame(schema_rows)
    dictionary = feature_dictionary(panel)
    region_summary = make_region_summary(pricing)

    # Start with a coverage record; populate it when the required keys are available.
    coverage = {
        "panel_file": str(panel_path),
        "panel_stage": panel_stage,
        "panel_rows": len(panel),
        "pricing_source": pricing_source,
        "pricing_rows": len(pricing) if pricing is not None else None,
        "panel_date_column": p_date or "",
        "panel_region_column": p_region or "",
        "panel_product_column": p_product or "",
        "join_grain": "not measurable",
        "panel_unique_keys": None,
        "duplicate_panel_key_groups": None,
        "duplicate_panel_key_rows": None,
        "pricing_rows_with_valid_keys_and_positive_price": None,
        "pricing_unique_valid_keys": None,
        "matched_panel_rows": None,
        "panel_row_match_pct": None,
        "matched_unique_panel_keys": None,
        "unique_panel_key_match_pct": None,
        "existing_pricing_feature": "",
        "existing_pricing_feature_non_missing_pct": None,
        "audit_status": "",
        "notes": "",
    }

    unmatched = pd.DataFrame()
    invalid_pricing = pd.DataFrame()

    existing_price_col = find_feature(
        panel,
        ["competitor_price_mean", "mean_competitor_price",
         "avg_competitor_price", "average_competitor_price",
         "competitor_price"]
    )
    existing_count_col = find_feature(
        panel, ["competitor_price_record_count", "competitor_quote_count"]
    )

    if existing_price_col:
        coverage["existing_pricing_feature"] = existing_price_col
        coverage["existing_pricing_feature_non_missing_pct"] = safe_pct(
            int(panel[existing_price_col].notna().sum()), len(panel)
        )
    elif existing_count_col:
        counts = pd.to_numeric(panel[existing_count_col], errors="coerce").fillna(0)
        coverage["existing_pricing_feature"] = existing_count_col
        coverage["existing_pricing_feature_non_missing_pct"] = safe_pct(
            int(counts.gt(0).sum()), len(panel)
        )

    if not p_date or not p_region:
        coverage["audit_status"] = "BLOCKED: panel date/region column missing"
        coverage["notes"] = (
            "Set PANEL_DATE_COLUMN and/or PANEL_REGION_COLUMN to the correct column names."
        )
    else:
        native_keys = make_keys(
            panel, p_date, p_region, p_product, use_product=bool(p_product)
        )
        native_cols = ["__date", "__region"] + (
            ["__product"] if p_product else []
        )
        native_valid = native_keys[native_cols].notna().all(axis=1)
        dup_mask = native_keys.duplicated(
            subset=native_cols, keep=False
        ) & native_valid

        native_tuples = [
            tuple(row)
            for row in native_keys.loc[native_valid, native_cols].itertuples(
                index=False, name=None
            )
        ]
        unique_native = set(native_tuples)

        coverage["panel_unique_keys"] = len(unique_native)
        coverage["duplicate_panel_key_groups"] = (
            native_keys.loc[dup_mask, native_cols].drop_duplicates().shape[0]
            if dup_mask.any() else 0
        )
        coverage["duplicate_panel_key_rows"] = int(dup_mask.sum())

        if pricing is None:
            coverage["audit_status"] = "PARTIAL: raw pricing source not found"
            coverage["notes"] = (
                "Existing panel features were audited, but raw pricing-source coverage "
                "could not be measured. Set PRICING_FILE."
            )
        else:
            r_date = resolve_column(
                pricing, PRICING_DATE_ALIASES, "PRICING_DATE_COLUMN"
            )
            r_region = resolve_column(
                pricing, REGION_ALIASES, "PRICING_REGION_COLUMN"
            )
            r_product = resolve_column(
                pricing, PRODUCT_ALIASES, "PRICING_PRODUCT_COLUMN"
            )
            r_price = resolve_column(
                pricing, PRICE_ALIASES, "PRICING_PRICE_COLUMN"
            )

            if not r_date or not r_region or not r_price:
                coverage["audit_status"] = "BLOCKED: pricing date/region/price missing"
                coverage["notes"] = (
                    "Set PRICING_DATE_COLUMN, PRICING_REGION_COLUMN, and/or "
                    "PRICING_PRICE_COLUMN to the correct source column names."
                )
            else:
                use_product = bool(p_product and r_product)
                join_cols = ["__date", "__region"] + (
                    ["__product"] if use_product else []
                )
                coverage["join_grain"] = (
                    "date + region + product" if use_product else "date + region"
                )

                panel_join_keys = make_keys(
                    panel, p_date, p_region, p_product, use_product
                )
                price_join_keys = make_keys(
                    pricing, r_date, r_region, r_product, use_product
                )

                panel_valid = panel_join_keys[join_cols].notna().all(axis=1)
                price_key_valid = price_join_keys[join_cols].notna().all(axis=1)
                price_numeric = pd.to_numeric(pricing[r_price], errors="coerce")
                price_positive = price_numeric.gt(0)
                price_valid = price_key_valid & price_positive

                bad_mask = ~price_valid
                invalid_pricing = pricing.loc[bad_mask].copy()
                reasons = []
                for idx in invalid_pricing.index:
                    issue = []
                    if not bool(price_key_valid.loc[idx]):
                        issue.append("missing/invalid date, region or product key")
                    value = price_numeric.loc[idx]
                    if pd.isna(value):
                        issue.append("missing/non-numeric price")
                    elif value <= 0:
                        issue.append("nonpositive price")
                    reasons.append("; ".join(issue))
                if not invalid_pricing.empty:
                    invalid_pricing["audit_issue"] = reasons

                valid_price_tuples = price_join_keys.loc[
                    price_valid, join_cols
                ].itertuples(index=False, name=None)
                price_key_set = set(tuple(row) for row in valid_price_tuples)

                panel_tuples = []
                for row, valid in zip(
                    panel_join_keys[join_cols].itertuples(index=False, name=None),
                    panel_valid.tolist()
                ):
                    panel_tuples.append(tuple(row) if valid else None)

                matched_values = [
                    key is not None and key in price_key_set
                    for key in panel_tuples
                ]
                matched = pd.Series(matched_values, index=panel.index)
                unique_panel_keys = {
                    key for key in panel_tuples if key is not None
                }
                matched_unique = len(unique_panel_keys.intersection(price_key_set))
                valid_panel_rows = int(panel_valid.sum())
                matched_panel_rows = int((matched & panel_valid).sum())

                coverage["pricing_rows_with_valid_keys_and_positive_price"] = int(
                    price_valid.sum()
                )
                coverage["pricing_unique_valid_keys"] = len(price_key_set)
                coverage["matched_panel_rows"] = matched_panel_rows
                coverage["panel_row_match_pct"] = safe_pct(
                    matched_panel_rows, valid_panel_rows
                )
                coverage["matched_unique_panel_keys"] = matched_unique
                coverage["unique_panel_key_match_pct"] = safe_pct(
                    matched_unique, len(unique_panel_keys)
                )

                unmatched_mask = (~matched) | (~panel_valid)
                unmatched = panel.loc[unmatched_mask].copy()
                if not unmatched.empty:
                    unmatched["audit_issue"] = [
                        "Missing/invalid panel join key"
                        if not bool(panel_valid.loc[idx])
                        else "No valid competitor price at selected join grain"
                        for idx in unmatched.index
                    ]

                if use_product:
                    coverage["notes"] = (
                        "Coverage uses date + region + product. Multiple raw quotes per key "
                        "are expected; this audit checks whether a valid positive price exists."
                    )
                else:
                    coverage["notes"] = (
                        "Coverage uses date + region because a product key was not available "
                        "in both sources. Confirm this coarser grain with the team."
                    )

                if "week2_day5_final_modeling_panel.csv" in str(panel_path).lower():
                    coverage["audit_status"] = "AUDIT COMPLETE: Week 2 Day 5 final panel"
                else:
                    coverage["audit_status"] = (
                        "PRELIMINARY: selected input is not confirmed as Week 2 Day 5 final"
                    )
                    coverage["notes"] += (
                        " Rerun against outputs\\week2_day5_final_modeling_panel.csv "
                        "before final handoff."
                    )

                if coverage["duplicate_panel_key_groups"]:
                    coverage["notes"] += (
                        f" Duplicate panel key groups: "
                        f"{coverage['duplicate_panel_key_groups']}. Review before estimation."
                    )

    coverage_df = pd.DataFrame([coverage])

    # Save outputs.
    pd.DataFrame(inventory).to_csv(OUT_INVENTORY, index=False, encoding="utf-8-sig")
    schema.to_csv(OUT_SCHEMA, index=False, encoding="utf-8-sig")
    dictionary.to_csv(OUT_DICTIONARY, index=False, encoding="utf-8-sig")
    coverage_df.to_csv(OUT_COVERAGE, index=False, encoding="utf-8-sig")
    region_summary.to_csv(OUT_REGION, index=False, encoding="utf-8-sig")
    unmatched.to_csv(OUT_UNMATCHED, index=False, encoding="utf-8-sig")
    invalid_pricing.to_csv(OUT_INVALID, index=False, encoding="utf-8-sig")

    present = dictionary.loc[
        dictionary["presence_status"] == "PRESENT", "canonical_feature"
    ].tolist()
    missing = dictionary.loc[
        dictionary["presence_status"] != "PRESENT", "canonical_feature"
    ].tolist()

    report = f"""# Week 3 Day 1 — Member 2 Competitor Pricing Audit

**Owner:** Sandeep Pal  
**Role:** Market Data Analyst  
**Branch:** `feature/competitor-pricing`  
**Run time:** {datetime.now().astimezone().isoformat(timespec='seconds')}

## 1. Input summary

- Panel: `{panel_path}`
- Panel stage: {panel_stage}
- Panel rows and columns: {len(panel):,} × {len(panel.columns):,}
- Panel date range: {p_start or 'not detected'} to {p_end or 'not detected'}
- Competitor pricing source: `{pricing_source}`
- print(f"- Pricing rows: {len(pricing) if pricing is not None else 'not loaded'}")

## 2. Coverage and key checks

{coverage_df.to_string(index=False)}

## 3. Pricing features

Features detected: {', '.join(present) if present else 'None of the expected features were detected.'}

Expected features not detected: {', '.join(missing) if missing else 'None.'}

See `week3_day1_pricing_feature_dictionary.csv` for definitions, observed ranges, missingness and scale notes.

## 4. Price-unit warning

The supplied dataset dictionary defines `competitor_price` as an observed competitor price greater than zero after cleaning, but does not specify the currency or price unit. Confirm this with the data owner/team; do not infer a currency from numeric values alone. Also confirm the scale used for discount percentages.

## 5. Region-level descriptive pricing

See `week3_day1_pricing_summary_by_region.csv` for quote counts, valid positive prices, missing/non-numeric prices, nonpositive prices, and descriptive price summaries.

## 6. Diagnostics

- Unmatched panel rows exported: {len(unmatched):,}
- Invalid pricing rows exported: {len(invalid_pricing):,}
- Review `outputs/week3_day1_unmatched_panel_rows.csv`.
- Review `outputs/week3_day1_invalid_pricing_rows.csv`.

## 7. Required review before Day 2

1. Confirm that the Week 2 Day 5 final panel was selected. If this run is marked preliminary, rerun after the final panel is generated.
2. Confirm the join grain. Prefer date + region + product when both sources have those identifiers.
3. Confirm price currency/unit and discount percentage scale.
4. Review unmatched rows, invalid prices, and duplicate panel keys with the Data Quality Analyst.
5. Check that time-dependent price features use only current/prior observations, not future data.
6. Do not interpret these descriptive summaries as ATE or CATE estimates.

## 8. Outputs

- `reports/week3_day1_dataset_inventory.csv`
- `reports/week3_day1_schema_profile.csv`
- `reports/week3_day1_pricing_feature_dictionary.csv`
- `reports/week3_day1_pricing_coverage.csv`
- `reports/week3_day1_pricing_summary_by_region.csv`
- `reports/week3_day1_pricing_audit.md`
- `outputs/week3_day1_unmatched_panel_rows.csv`
- `outputs/week3_day1_invalid_pricing_rows.csv`
"""
    OUT_REPORT.write_text(report, encoding="utf-8")

    print("\nAUDIT FINISHED")
    print("Status:", coverage.get("audit_status"))
    print("Join grain:", coverage.get("join_grain"))
    print("Unmatched panel rows:", len(unmatched))
    print("Invalid pricing rows:", len(invalid_pricing))
    print("Main report:", OUT_REPORT)
    print("Review the coverage CSV, feature dictionary, and report before committing.")


if __name__ == "__main__":
    main()