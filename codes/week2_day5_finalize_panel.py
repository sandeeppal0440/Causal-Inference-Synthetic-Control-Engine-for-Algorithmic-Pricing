from __future__ import annotations

import io
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(
    os.getenv("PROJECT_ROOT", str(Path(__file__).resolve().parents[1]))
).expanduser().resolve()
OUTPUT_DIR = PROJECT_ROOT / "outputs"
REPORT_DIR = PROJECT_ROOT / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Main outputs
OUT_FINAL = OUTPUT_DIR / "week2_day5_final_modeling_panel.csv"
OUT_DUPLICATES = OUTPUT_DIR / "week2_day5_duplicate_panel_keys.csv"
OUT_INVALID_KEYS = OUTPUT_DIR / "week2_day5_invalid_panel_keys.csv"
OUT_UNMATCHED_CONTEXT = OUTPUT_DIR / "week2_day5_unmatched_context_rows.csv"
OUT_UNMATCHED_CALENDAR = OUTPUT_DIR / "week2_day5_unmatched_treatment_regions.csv"
OUT_VALIDATION = REPORT_DIR / "week2_day5_final_panel_validation.csv"
OUT_COVERAGE = REPORT_DIR / "week2_day5_panel_coverage.csv"
OUT_PROFILE = REPORT_DIR / "week2_day5_final_panel_profile.csv"
OUT_MANIFEST = REPORT_DIR / "week2_day5_handoff_manifest.json"
OUT_HANDOFF = REPORT_DIR / "week2_day5_final_panel_handoff.md"

DATE_ALIASES = [
    "transaction_date", "analysis_date", "date", "observation_date",
    "panel_date", "event_date", "day", "date_id",
]
REGION_ALIASES = ["region_id", "market_id", "region", "market", "country_id", "geo_id"]
PRODUCT_ALIASES = ["product_id", "sku", "item_id", "product_code", "product"]
OUTCOME_ALIASES = ["total_revenue", "revenue", "total_sales", "sales", "average_revenue"]
COMPETITOR_FEATURE_PREFIXES = (
    "competitor_price", "mean_competitor_price", "median_competitor_price",
    "price_gap_vs_competitor", "price_ratio_vs_competitor", "relative_price_index",
    "competitor_discount", "competitor_promotion", "competitor_promo",
)


def resolve_col(df: pd.DataFrame, aliases: list[str]) -> str | None:
    """Find a column by case-insensitive name, preserving the original spelling."""
    lookup = {str(c).strip().lower(): c for c in df.columns}
    for alias in aliases:
        if alias.lower() in lookup:
            return lookup[alias.lower()]
    return None


def read_csv_path(path: Path) -> pd.DataFrame:
    """Read CSV with a few common encoding fallbacks."""
    last_error: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, low_memory=False)
        except UnicodeDecodeError as exc:
            last_error = exc
    if last_error:
        raise last_error
    return pd.read_csv(path, low_memory=False)


def resolve_path(value: str, label: str) -> Path:
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    candidate = candidate.resolve()
    if not candidate.is_file():
        raise FileNotFoundError(f"{label} was configured but does not exist: {candidate}")
    return candidate


def project_files(suffix: str | None = None) -> list[Path]:
    """List project files without descending into Git or virtual environments."""
    found: list[Path] = []
    ignored = {".git", ".venv", "venv", "__pycache__", "node_modules"}
    if not PROJECT_ROOT.exists():
        return found
    for path in PROJECT_ROOT.rglob("*"):
        if not path.is_file():
            continue
        try:
            relative_parts = path.relative_to(PROJECT_ROOT).parts
        except ValueError:
            continue
        if any(part in ignored for part in relative_parts):
            continue
        if suffix is None or path.suffix.lower() == suffix.lower():
            found.append(path)
    return sorted(found)


def find_panel() -> tuple[pd.DataFrame, str]:
    configured = os.getenv("PANEL_FILE")
    if configured:
        path = resolve_path(configured, "PANEL_FILE")
        return read_csv_path(path), str(path)

    candidates = [
        OUTPUT_DIR / "week2_day4_pricing_feature_panel.csv",
        OUTPUT_DIR / "week2_day3_modeling_panel_quality_audited.csv",
        OUTPUT_DIR / "week2_day2_pre_post_panel.csv",
        OUTPUT_DIR / "week2_day1_modeling_panel.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated_new.csv",
        OUTPUT_DIR / "regional_product_daily_aggregated.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "regional_product_daily_aggregated.csv",
        PROJECT_ROOT / "data" / "processed" / "regional_product_daily_aggregated_new.csv",
        PROJECT_ROOT / "data" / "processed" / "regional_product_daily_aggregated.csv",
    ]
    for path in candidates:
        if path.is_file():
            return read_csv_path(path), str(path)

    # Last-resort filename discovery. Avoid selecting a Day-5 output or raw pricing file.
    for path in project_files(".csv"):
        name = path.name.lower()
        if name.startswith("week2_day5_"):
            continue
        if "competitor" in name and "pricing" in name:
            continue
        if "regional_product_daily_aggregated" in name or "modeling_panel" in name or "pre_post_panel" in name:
            return read_csv_path(path), str(path)

    csv_paths = [str(p) for p in project_files(".csv")]
    raise FileNotFoundError(
        "No modeling panel was found. Run the Day-4 script first, or place the "
        "Day-2/Day-3 panel in outputs.\nCSV files discovered:\n  - "
        + ("\n  - ".join(csv_paths) if csv_paths else "(none)")
    )


def find_bundle() -> Path | None:
    configured = os.getenv("DATA_BUNDLE")
    if configured:
        return resolve_path(configured, "DATA_BUNDLE")
    zips = project_files(".zip")
    if not zips:
        return None
    preferred = [p for p in zips if "causal_pricing" in p.name.lower() or "dataset_bundle" in p.name.lower()]
    return (preferred or zips)[0]


def read_shared_csv(filename: str, env_var: str, direct_candidates: list[Path]) -> tuple[pd.DataFrame, str]:
    configured = os.getenv(env_var)
    if configured:
        path = resolve_path(configured, env_var)
        return read_csv_path(path), str(path)

    for path in direct_candidates:
        if path.is_file():
            return read_csv_path(path), str(path)

    bundle = find_bundle()
    if bundle:
        expected_suffix = f"shared_data/{filename}".lower()
        try:
            with zipfile.ZipFile(bundle) as archive:
                members = [n for n in archive.namelist() if n.replace("\\", "/").lower().endswith(expected_suffix)]
                if members:
                    # Prefer an exact shared_data path if the bundle contains more than one match.
                    member = sorted(members, key=lambda n: (n.count("/"), n))[0]
                    with archive.open(member) as handle:
                        data = pd.read_csv(io.BytesIO(handle.read()), low_memory=False)
                    return data, f"{bundle}::{member}"
        except zipfile.BadZipFile as exc:
            raise ValueError(f"The data bundle is not a valid ZIP file: {bundle}") from exc

    raise FileNotFoundError(
        f"Could not find {filename}. Looked for an extracted shared_data copy and inside a ZIP bundle. "
        f"If needed, set ${env_var} to the full CSV path or $env:DATA_BUNDLE to the ZIP path."
    )


def normalize_date(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce").dt.normalize()


def normalize_id(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.upper().replace("", pd.NA)


def same_values(left: pd.Series, right: pd.Series) -> pd.Series:
    """Elementwise equality for context-conflict reporting, tolerant of numeric floats."""
    left_num = pd.to_numeric(left, errors="coerce")
    right_num = pd.to_numeric(right, errors="coerce")
    both_numeric = left_num.notna() & right_num.notna()
    equal = pd.Series(False, index=left.index)
    equal.loc[both_numeric] = (left_num.loc[both_numeric] - right_num.loc[both_numeric]).abs() <= 1e-8
    other = ~both_numeric & left.notna() & right.notna()
    equal.loc[other] = (
        left.loc[other].astype("string").str.strip().str.lower().to_numpy()
        == right.loc[other].astype("string").str.strip().str.lower().to_numpy()
    )
    return equal


def save_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, encoding="utf-8-sig")


def markdown_table(df: pd.DataFrame) -> str:
    """Render a small Markdown table without requiring the optional tabulate package."""
    if df.empty:
        return "(No rows)"
    headers = [str(c) for c in df.columns]
    rows = [[str(value).replace("|", "\\|").replace("\n", " ") for value in row] for row in df.fillna("").itertuples(index=False, name=None)]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(lines)


def add_validation(rows: list[dict[str, Any]], name: str, passed: bool, value: Any, details: str = "", severity: str = "BLOCKER") -> None:
    rows.append({
        "check": name,
        "status": "PASS" if passed else ("WARN" if severity == "WARN" else "FAIL"),
        "value": value,
        "details": details,
    })


def main() -> int:
    print("=" * 72)
    print("Week 2 Day 5 — Final Modeling Panel and Handoff")
    print(f"Project root: {PROJECT_ROOT}")
    print("=" * 72)

    panel, panel_path = find_panel()
    print(f"[1/7] Panel loaded: {panel_path} ({len(panel):,} rows, {len(panel.columns):,} columns)")
    if panel.empty:
        raise ValueError(f"The modeling panel is empty: {panel_path}")

    date_col = resolve_col(panel, DATE_ALIASES)
    region_col = resolve_col(panel, REGION_ALIASES)
    product_col = resolve_col(panel, PRODUCT_ALIASES)
    if not date_col or not region_col or not product_col:
        raise ValueError(
            "The panel must contain date, region ID and product ID columns. "
            f"Detected date={date_col!r}, region={region_col!r}, product={product_col!r}. "
            f"Available columns: {list(panel.columns)}"
        )

    source_row_count = len(panel)
    panel = panel.copy()
    panel["__day5_date"] = normalize_date(panel[date_col])
    panel["__day5_region"] = normalize_id(panel[region_col])
    panel["__day5_product"] = normalize_id(panel[product_col])
    panel["analysis_date"] = panel["__day5_date"].dt.strftime("%Y-%m-%d")
    # Canonical IDs for downstream use when the source used aliases.
    if "region_id" not in panel.columns:
        panel["region_id"] = panel[region_col]
    if "product_id" not in panel.columns:
        panel["product_id"] = panel[product_col]

    invalid_panel_mask = panel[["__day5_date", "__day5_region", "__day5_product"]].isna().any(axis=1)
    invalid_panel_rows = panel.loc[invalid_panel_mask].copy()
    save_csv(invalid_panel_rows.drop(columns=[c for c in invalid_panel_rows.columns if c.startswith("__day5_")], errors="ignore"), OUT_INVALID_KEYS)

    key_columns = ["__day5_date", "__day5_region", "__day5_product"]
    duplicate_mask = panel.duplicated(key_columns, keep=False) & ~invalid_panel_mask
    if duplicate_mask.any():
        duplicate_keys = (
            panel.loc[duplicate_mask, key_columns]
            .groupby(key_columns, dropna=False)
            .size().reset_index(name="duplicate_row_count")
            .rename(columns={"__day5_date": "analysis_date", "__day5_region": "region_id", "__day5_product": "product_id"})
        )
    else:
        duplicate_keys = pd.DataFrame(columns=["analysis_date", "region_id", "product_id", "duplicate_row_count"])
    save_csv(duplicate_keys, OUT_DUPLICATES)
    print(f"[2/7] Key checks: {int(invalid_panel_mask.sum()):,} invalid-key rows; {len(duplicate_keys):,} duplicate key combinations")

    # Attach market context at date + region grain, keeping panel rows unchanged.
    context, context_path = read_shared_csv(
        "market_context.csv", "CONTEXT_FILE",
        [PROJECT_ROOT / "shared_data" / "market_context.csv", PROJECT_ROOT / "data" / "raw" / "market_context.csv", PROJECT_ROOT / "market_context.csv"],
    )
    ctx_date_col = resolve_col(context, ["date", "transaction_date", "analysis_date", "observation_date"])
    ctx_region_col = resolve_col(context, REGION_ALIASES)
    if not ctx_date_col or not ctx_region_col:
        raise ValueError(f"market_context.csv must contain date and region_id columns. Found: {list(context.columns)}")
    context = context.copy()
    context["__ctx_date"] = normalize_date(context[ctx_date_col])
    context["__ctx_region"] = normalize_id(context[ctx_region_col])
    bad_context_keys = context[["__ctx_date", "__ctx_region"]].isna().any(axis=1)
    context_invalid_count = int(bad_context_keys.sum())
    context = context.loc[~bad_context_keys].copy()
    duplicate_context_mask = context.duplicated(["__ctx_date", "__ctx_region"], keep=False)
    if duplicate_context_mask.any():
        duplicate_context = (
            context.loc[duplicate_context_mask, ["__ctx_date", "__ctx_region"]]
            .groupby(["__ctx_date", "__ctx_region"]).size().reset_index(name="duplicate_row_count")
        )
        save_csv(duplicate_context, REPORT_DIR / "week2_day5_duplicate_context_keys.csv")
        raise ValueError(
            "market_context.csv contains duplicate date-region keys. A many-to-many join was blocked. "
            f"See {REPORT_DIR / 'week2_day5_duplicate_context_keys.csv'}"
        )
    context_key_columns = {ctx_date_col, ctx_region_col, "__ctx_date", "__ctx_region"}
    context_feature_columns = [c for c in context.columns if c not in context_key_columns]
    context_for_merge = context[["__ctx_date", "__ctx_region"] + context_feature_columns].copy()
    context_rename = {c: f"__ctx__{c}" for c in context_feature_columns}
    context_for_merge = context_for_merge.rename(columns=context_rename)

    merged = panel.merge(
        context_for_merge,
        how="left",
        left_on=["__day5_date", "__day5_region"],
        right_on=["__ctx_date", "__ctx_region"],
        validate="many_to_one",
        indicator="__context_merge",
    )
    context_match_mask = merged["__context_merge"].eq("both")
    context_match_count = int(context_match_mask.sum())
    context_match_pct = round(context_match_count / len(merged) * 100, 2) if len(merged) else 0.0
    context_conflicts: dict[str, int] = {}
    for source_name in context_feature_columns:
        ctx_name = f"__ctx__{source_name}"
        if source_name in merged.columns:
            both = merged[source_name].notna() & merged[ctx_name].notna()
            equal = same_values(merged[source_name], merged[ctx_name])
            conflict_count = int((both & ~equal).sum())
            if conflict_count:
                context_conflicts[source_name] = conflict_count
            merged[source_name] = merged[source_name].combine_first(merged[ctx_name])
        else:
            merged[source_name] = merged[ctx_name]
        merged.drop(columns=[ctx_name], inplace=True)
    merged.drop(columns=["__ctx_date", "__ctx_region"], inplace=True, errors="ignore")
    unmatched_context = merged.loc[~context_match_mask].copy()
    save_csv(unmatched_context.drop(columns=[c for c in unmatched_context.columns if c.startswith("__day5_") or c == "__context_merge"], errors="ignore"), OUT_UNMATCHED_CONTEXT)
    merged.drop(columns=["__context_merge"], inplace=True)
    print(f"[3/7] Market context joined: {context_match_count:,}/{len(merged):,} rows ({context_match_pct:.2f}%)")

    # Attach treatment calendar at region grain.
    calendar, calendar_path = read_shared_csv(
        "treatment_calendar.csv", "TREATMENT_CALENDAR_FILE",
        [PROJECT_ROOT / "shared_data" / "treatment_calendar.csv", PROJECT_ROOT / "data" / "raw" / "treatment_calendar.csv", PROJECT_ROOT / "treatment_calendar.csv"],
    )
    cal_region_col = resolve_col(calendar, REGION_ALIASES)
    if not cal_region_col:
        raise ValueError(f"treatment_calendar.csv must contain region_id. Found: {list(calendar.columns)}")
    calendar = calendar.copy()
    calendar["__cal_region"] = normalize_id(calendar[cal_region_col])
    calendar = calendar.loc[calendar["__cal_region"].notna()].copy()
    duplicate_calendar_mask = calendar.duplicated("__cal_region", keep=False)
    if duplicate_calendar_mask.any():
        dup_calendar = calendar.loc[duplicate_calendar_mask].copy()
        save_csv(dup_calendar, REPORT_DIR / "week2_day5_duplicate_treatment_calendar_regions.csv")
        raise ValueError(
            "treatment_calendar.csv contains duplicate region IDs. A many-to-many join was blocked. "
            f"See {REPORT_DIR / 'week2_day5_duplicate_treatment_calendar_regions.csv'}"
        )

    group_col = resolve_col(calendar, ["group", "treatment_group", "assignment", "treatment_status"])
    start_col = resolve_col(calendar, ["treatment_start_date", "start_date", "intervention_start_date"])
    end_col = resolve_col(calendar, ["treatment_end_date", "end_date", "intervention_end_date"])
    name_col = resolve_col(calendar, ["treatment_name", "intervention_name"])
    intensity_col = resolve_col(calendar, ["treatment_intensity", "intensity", "treatment_dose"])
    calendar_features: list[tuple[str, str]] = []
    if group_col:
        calendar_features.append((group_col, "treatment_group"))
    if start_col:
        calendar_features.append((start_col, "treatment_start_date"))
    if end_col:
        calendar_features.append((end_col, "treatment_end_date"))
    if name_col:
        calendar_features.append((name_col, "treatment_name"))
    if intensity_col:
        calendar_features.append((intensity_col, "treatment_intensity"))
    if not group_col and not start_col:
        raise ValueError("treatment_calendar.csv needs a treatment group or treatment start date column.")

    calendar_for_merge = calendar[["__cal_region"] + [source for source, _ in calendar_features]].copy()
    calendar_rename = {source: f"__cal__{target}" for source, target in calendar_features}
    calendar_for_merge = calendar_for_merge.rename(columns=calendar_rename)
    merged = merged.merge(
        calendar_for_merge,
        how="left",
        left_on="__day5_region",
        right_on="__cal_region",
        validate="many_to_one",
        indicator="__calendar_merge",
    )
    calendar_match_mask = merged["__calendar_merge"].eq("both")
    calendar_match_count = int(calendar_match_mask.sum())
    calendar_match_pct = round(calendar_match_count / len(merged) * 100, 2) if len(merged) else 0.0
    calendar_conflicts: dict[str, int] = {}

    for _, target in calendar_features:
        source_name = f"__cal__{target}"
        if target in merged.columns:
            existing = merged[target]
            incoming = merged[source_name]
            both = existing.notna() & incoming.notna()
            equal = same_values(existing, incoming)
            conflict_count = int((both & ~equal).sum())
            if conflict_count:
                calendar_conflicts[target] = conflict_count
                source_backup = f"source_{target}"
                if source_backup not in merged.columns:
                    merged[source_backup] = existing
            merged[target] = incoming.combine_first(existing)
        else:
            merged[target] = merged[source_name]
        merged.drop(columns=[source_name], inplace=True)
    unmatched_calendar = merged.loc[~calendar_match_mask, ["__day5_region"]].drop_duplicates().rename(columns={"__day5_region": "region_id"})
    save_csv(unmatched_calendar, OUT_UNMATCHED_CALENDAR)
    merged.drop(columns=["__cal_region", "__calendar_merge"], inplace=True, errors="ignore")
    print(f"[4/7] Treatment calendar joined: {calendar_match_count:,}/{len(merged):,} rows ({calendar_match_pct:.2f}%)")

    # Canonical treatment fields and globally aligned time periods.
    merged["__day5_date"] = pd.to_datetime(merged["__day5_date"], errors="coerce")
    if "treatment_start_date" in merged.columns:
        merged["treatment_start_date"] = normalize_date(merged["treatment_start_date"])
    else:
        merged["treatment_start_date"] = pd.NaT
    if "treatment_end_date" in merged.columns:
        merged["treatment_end_date"] = normalize_date(merged["treatment_end_date"])
    else:
        merged["treatment_end_date"] = pd.NaT

    if "treatment_group" in merged.columns:
        group_text = merged["treatment_group"].astype("string").str.strip().str.lower()
        is_treated = group_text.str.contains("treated", na=False) & ~group_text.str.contains("control", na=False)
    else:
        intensity = pd.to_numeric(merged.get("treatment_intensity", pd.Series(index=merged.index, dtype="float64")), errors="coerce")
        is_treated = intensity.fillna(0).gt(0) & merged["treatment_start_date"].notna()
    merged["is_treated_region"] = is_treated.astype("int64")

    treated_calendar_rows = calendar.copy()
    if group_col:
        group_text_calendar = treated_calendar_rows[group_col].astype("string").str.strip().str.lower()
        treated_calendar_rows = treated_calendar_rows.loc[group_text_calendar.str.contains("treated", na=False) & ~group_text_calendar.str.contains("control", na=False)]
    elif start_col:
        treated_calendar_rows = treated_calendar_rows.loc[treated_calendar_rows[start_col].notna()]
    global_start = normalize_date(treated_calendar_rows[start_col]).min() if start_col and not treated_calendar_rows.empty else pd.NaT
    global_end = normalize_date(treated_calendar_rows[end_col]).max() if end_col and not treated_calendar_rows.empty else pd.NaT
    if pd.isna(global_start):
        global_start = merged["treatment_start_date"].min()
    if pd.isna(global_end):
        global_end = merged["treatment_end_date"].max()

    if pd.notna(global_start):
        merged["analysis_period"] = "treatment-period"
        merged.loc[merged["__day5_date"] < global_start, "analysis_period"] = "pre-treatment"
        if pd.notna(global_end):
            merged.loc[merged["__day5_date"] > global_end, "analysis_period"] = "post-treatment"
    else:
        merged["analysis_period"] = "unknown"
    if pd.notna(global_start) and pd.notna(global_end):
        active = (
            merged["is_treated_region"].eq(1)
            & merged["__day5_date"].ge(merged["treatment_start_date"])
            & merged["__day5_date"].le(merged["treatment_end_date"])
        )
    else:
        active = pd.Series(False, index=merged.index)
    merged["treatment_active"] = active.fillna(False).astype("int64")
    merged["pre_treatment"] = merged["analysis_period"].eq("pre-treatment").astype("int64")
    merged["during_treatment_window"] = merged["analysis_period"].eq("treatment-period").astype("int64")
    merged["post_treatment"] = merged["analysis_period"].eq("post-treatment").astype("int64")

    network_col = resolve_col(merged, ["network_exposure", "spillover_exposure", "network_exposure_score"])
    if network_col:
        network_numeric = pd.to_numeric(merged[network_col], errors="coerce")
        merged["network_exposed"] = network_numeric.gt(0).fillna(False).astype("int64")
    else:
        merged["network_exposed"] = pd.NA

    # Normalize key date/ID columns and remove internal join columns.
    merged["analysis_date"] = merged["__day5_date"].dt.strftime("%Y-%m-%d")
    if date_col in merged.columns:
        merged[date_col] = merged["analysis_date"]
    if region_col in merged.columns:
        merged[region_col] = merged[region_col].astype("string").str.strip()
    if product_col in merged.columns:
        merged[product_col] = merged[product_col].astype("string").str.strip()
    merged["region_id"] = merged["__day5_region"].astype("string")
    merged["product_id"] = merged["__day5_product"].astype("string")

    # Choose outcome and pricing feature coverage for validation/summary.
    outcome_col = resolve_col(merged, OUTCOME_ALIASES)
    competitor_cols = [
        str(c) for c in merged.columns
        if str(c).strip().lower().startswith(COMPETITOR_FEATURE_PREFIXES)
    ]
    own_price_col = resolve_col(merged, ["average_selling_price", "selling_price", "mean_selling_price", "own_selling_price"])

    # Data coverage by treatment group and aligned period.
    coverage_keys = [c for c in ["treatment_group", "analysis_period"] if c in merged.columns]
    if not coverage_keys:
        coverage_keys = ["analysis_period"]
    coverage = merged.groupby(coverage_keys, dropna=False).agg(
        row_count=("analysis_date", "size"),
        unique_dates=("analysis_date", "nunique"),
        unique_regions=("region_id", "nunique"),
        unique_products=("product_id", "nunique"),
        treated_region_rows=("is_treated_region", "sum"),
        treatment_active_rows=("treatment_active", "sum"),
    ).reset_index()
    if outcome_col:
        outcome_summary = merged.groupby(coverage_keys, dropna=False)[outcome_col].agg(outcome_sum="sum", outcome_mean="mean").reset_index()
        coverage = coverage.merge(outcome_summary, on=coverage_keys, how="left", validate="one_to_one")
    save_csv(coverage, OUT_COVERAGE)

    # Quality gate: outputs are written even when a blocker is found, but handoff status will be BLOCKED.
    invalid_date_count = int(merged["__day5_date"].isna().sum())
    missing_region_count = int(merged["__day5_region"].isna().sum())
    missing_product_count = int(merged["__day5_product"].isna().sum())
    duplicate_key_combinations = int(len(duplicate_keys))
    outcome_present = outcome_col is not None
    competitor_features_present = len(competitor_cols) > 0
    context_ok = context_match_pct >= 95.0
    calendar_ok = calendar_match_pct >= 99.0
    unique_keys_ok = duplicate_key_combinations == 0
    keys_ok = invalid_date_count == 0 and missing_region_count == 0 and missing_product_count == 0
    row_count_ok = len(merged) == source_row_count

    validation_rows: list[dict[str, Any]] = []
    add_validation(validation_rows, "panel_row_count_preserved", row_count_ok, f"{source_row_count} -> {len(merged)}", "Context and calendar joins must not increase or decrease panel rows.")
    add_validation(validation_rows, "panel_keys_valid", keys_ok, f"invalid dates={invalid_date_count}; missing regions={missing_region_count}; missing products={missing_product_count}", "Each row needs a valid date, region ID and product ID.")
    add_validation(validation_rows, "unique_date_region_product_key", unique_keys_ok, duplicate_key_combinations, f"Duplicate-key combinations are listed in {OUT_DUPLICATES}.")
    add_validation(validation_rows, "market_context_coverage_at_least_95_pct", context_ok, context_match_pct, f"Unmatched rows are listed in {OUT_UNMATCHED_CONTEXT}.")
    add_validation(validation_rows, "treatment_calendar_coverage_at_least_99_pct", calendar_ok, calendar_match_pct, f"Unmatched region IDs are listed in {OUT_UNMATCHED_CALENDAR}.")
    add_validation(validation_rows, "outcome_column_present", outcome_present, outcome_col or "NOT FOUND", "Expected an outcome such as total_revenue or revenue.")
    add_validation(validation_rows, "competitor_pricing_features_present", competitor_features_present, "; ".join(competitor_cols) if competitor_cols else "NOT FOUND", "Prefer the Day-4 integrated panel so competitor pricing features are retained.", severity="WARN")
    add_validation(validation_rows, "invalid_market_context_key_rows", context_invalid_count == 0, context_invalid_count, "Invalid date/region keys were excluded from context before joining.", severity="WARN")
    add_validation(validation_rows, "existing_panel_vs_context_value_conflicts", not context_conflicts, len(context_conflicts), f"Conflicting fields and row counts: {context_conflicts or 'none'}. Existing panel values were kept where non-null.", severity="WARN")
    add_validation(validation_rows, "existing_panel_vs_calendar_value_conflicts", not calendar_conflicts, len(calendar_conflicts), f"Conflicting fields and row counts: {calendar_conflicts or 'none'}. Calendar values take precedence; original values are backed up when conflicts are found.", severity="WARN")
    validation = pd.DataFrame(validation_rows)

    blocking_checks = validation.loc[validation["status"].eq("FAIL"), "check"].tolist()
    handoff_status = "READY" if not blocking_checks else "BLOCKED"

    # Put canonical analysis keys and causal fields near the front; preserve all other columns.
    preferred_front = [
        "analysis_date", "region_id", "product_id", "region_name", "product_name", "category",
        outcome_col, own_price_col, "competitor_price_mean", "price_gap_vs_competitor",
        "price_ratio_vs_competitor", "relative_price_index", "treatment_group",
        "is_treated_region", "treatment_active", "analysis_period", "pre_treatment",
        "during_treatment_window", "post_treatment", "treatment_start_date", "treatment_end_date",
        "treatment_intensity", "network_exposure", "network_exposed",
    ]
    preferred_front = [c for c in preferred_front if c and c in merged.columns]
    # Drop internal helper columns; keep only user-facing panel columns.
    internal_cols = [c for c in merged.columns if c.startswith("__day5_") or c.startswith("__ctx__") or c.startswith("__cal__")]
    final_panel = merged.drop(columns=internal_cols, errors="ignore")
    ordered_cols = preferred_front + [c for c in final_panel.columns if c not in preferred_front]
    final_panel = final_panel[ordered_cols]
    # Standardize treatment dates as ISO strings for portability.
    for date_field in ("treatment_start_date", "treatment_end_date"):
        if date_field in final_panel.columns:
            final_panel[date_field] = pd.to_datetime(final_panel[date_field], errors="coerce").dt.strftime("%Y-%m-%d")

    # Profile only the final handoff schema (not temporary join-helper columns).
    profile_rows: list[dict[str, Any]] = []
    for col in final_panel.columns:
        series = final_panel[col]
        record: dict[str, Any] = {
            "column": str(col),
            "dtype": str(series.dtype),
            "row_count": int(len(series)),
            "non_null_count": int(series.notna().sum()),
            "missing_count": int(series.isna().sum()),
            "missing_pct": round(float(series.isna().mean() * 100), 2) if len(series) else 0.0,
            "unique_non_null_count": int(series.nunique(dropna=True)),
        }
        numeric = pd.to_numeric(series, errors="coerce")
        if numeric.notna().any() and numeric.notna().sum() >= max(3, int(len(series) * 0.5)):
            record["numeric_min"] = float(numeric.min())
            record["numeric_max"] = float(numeric.max())
            record["numeric_mean"] = float(numeric.mean())
        else:
            record["numeric_min"] = None
            record["numeric_max"] = None
            record["numeric_mean"] = None
        profile_rows.append(record)
    profile = pd.DataFrame(profile_rows)

    save_csv(final_panel, OUT_FINAL)
    save_csv(validation, OUT_VALIDATION)
    save_csv(profile, OUT_PROFILE)

    # Handoff report and machine-readable manifest.
    min_date = final_panel["analysis_date"].dropna().min() if "analysis_date" in final_panel.columns else None
    max_date = final_panel["analysis_date"].dropna().max() if "analysis_date" in final_panel.columns else None
    treated_regions = sorted(final_panel.loc[final_panel["is_treated_region"].eq(1), "region_id"].dropna().astype(str).unique().tolist())
    control_regions = sorted(final_panel.loc[final_panel["is_treated_region"].eq(0), "region_id"].dropna().astype(str).unique().tolist())
    report = f"""# Week 2 Day 5 — Final Modeling Panel Handoff

**Owner:** Sandeep Pal (Member 2 — Market Data Analyst)  
**Git branch:** `feature/competitor-pricing`  
**Handoff status:** **{handoff_status}**

## 1. Purpose

Finalize the integrated date-region-product panel for downstream causal analysis. The pipeline preserves the panel's row count, attaches market-context variables at date + region grain, attaches treatment-calendar metadata at region grain, and records diagnostics instead of silently discarding unmatched panel rows.

## 2. Inputs

- Modeling panel: `{panel_path}`
- Market context: `{context_path}`
- Treatment calendar: `{calendar_path}`

## 3. Panel overview

- Rows before enrichment: **{source_row_count:,}**
- Rows after enrichment: **{len(final_panel):,}**
- Columns in final panel: **{len(final_panel.columns):,}**
- Date range: **{min_date or 'unknown'}** to **{max_date or 'unknown'}**
- Unique treated regions found: **{', '.join(treated_regions) if treated_regions else 'none'}**
- Unique control/non-treated regions found: **{', '.join(control_regions) if control_regions else 'none'}**
- Outcome column detected: **{outcome_col or 'NOT FOUND'}**
- Own selling-price column detected: **{own_price_col or 'NOT FOUND'}**
- Competitor pricing features detected: **{len(competitor_cols)}**
- Market-context match rate: **{context_match_pct:.2f}%**
- Treatment-calendar match rate: **{calendar_match_pct:.2f}%**
- Duplicate date-region-product key combinations: **{duplicate_key_combinations}**
- Rows with invalid panel keys: **{int(invalid_panel_mask.sum())}**
- Existing panel/context conflicting fields: **{context_conflicts or 'none'}**
- Existing panel/calendar conflicting fields: **{calendar_conflicts or 'none'}**

## 4. Derived analysis fields

- `analysis_date`: normalized date in `YYYY-MM-DD` format.
- `treatment_group`: assignment from the treatment calendar.
- `is_treated_region`: 1 for treated regions, otherwise 0.
- `treatment_active`: 1 only for treated regions inside their calendar treatment window.
- `analysis_period`: globally aligned `pre-treatment`, `treatment-period`, or `post-treatment` period.
- `pre_treatment`, `during_treatment_window`, `post_treatment`: one-hot period indicators.
- `network_exposed`: 1 when the available `network_exposure` field is greater than zero.

The calendar's intervention window used for aligned periods is **{global_start.strftime('%Y-%m-%d') if pd.notna(global_start) else 'unknown'} to {global_end.strftime('%Y-%m-%d') if pd.notna(global_end) else 'unknown'}**. Confirm that this matches the team's analysis plan before fitting a causal model.

## 5. Validation results

{markdown_table(validation)}

## 6. Output files

- Main dataset: `{OUT_FINAL}`
- Validation checks: `{OUT_VALIDATION}`
- Panel coverage: `{OUT_COVERAGE}`
- Column profile: `{OUT_PROFILE}`
- Duplicate panel keys: `{OUT_DUPLICATES}`
- Invalid panel keys: `{OUT_INVALID_KEYS}`
- Unmatched context rows: `{OUT_UNMATCHED_CONTEXT}`
- Unmatched treatment regions: `{OUT_UNMATCHED_CALENDAR}`
- JSON handoff manifest: `{OUT_MANIFEST}`

## 7. Handoff decision

{('All blocking checks passed. The panel can be handed to the causal-inference and synthetic-control owners for their independent review.' if handoff_status == 'READY' else 'The panel is **not ready for causal modeling**. Resolve the FAIL checks in the validation CSV and review the diagnostics before handoff.')}

**Important:** A `READY` status means these pipeline checks passed; it does not prove causal identification, parallel trends, or donor-pool validity. Those remain separate team analyses.
"""
    OUT_HANDOFF.write_text(report, encoding="utf-8")

    manifest = {
        "project": "Causal Inference & Synthetic Control Engine for Algorithmic Pricing",
        "week": 2,
        "day": 5,
        "owner": "Sandeep Pal",
        "member": 2,
        "branch": "feature/competitor-pricing",
        "handoff_status": handoff_status,
        "inputs": {"panel": panel_path, "market_context": context_path, "treatment_calendar": calendar_path},
        "panel_rows_before_enrichment": int(source_row_count),
        "panel_rows_after_enrichment": int(len(final_panel)),
        "panel_columns_after_enrichment": int(len(final_panel.columns)),
        "date_min": min_date,
        "date_max": max_date,
        "panel_key": ["analysis_date", "region_id", "product_id"],
        "outcome_column": outcome_col,
        "own_price_column": own_price_col,
        "competitor_feature_columns": competitor_cols,
        "context_match_pct": context_match_pct,
        "treatment_calendar_match_pct": calendar_match_pct,
        "duplicate_panel_key_combinations": duplicate_key_combinations,
        "invalid_panel_key_rows": int(invalid_panel_mask.sum()),
        "context_value_conflicts": context_conflicts,
        "calendar_value_conflicts": calendar_conflicts,
        "global_treatment_start": global_start.strftime("%Y-%m-%d") if pd.notna(global_start) else None,
        "global_treatment_end": global_end.strftime("%Y-%m-%d") if pd.notna(global_end) else None,
        "validation": validation.to_dict(orient="records"),
        "outputs": {
            "final_panel": str(OUT_FINAL),
            "validation": str(OUT_VALIDATION),
            "coverage": str(OUT_COVERAGE),
            "profile": str(OUT_PROFILE),
            "duplicate_keys": str(OUT_DUPLICATES),
            "invalid_keys": str(OUT_INVALID_KEYS),
            "unmatched_context": str(OUT_UNMATCHED_CONTEXT),
            "unmatched_treatment_regions": str(OUT_UNMATCHED_CALENDAR),
            "handoff_report": str(OUT_HANDOFF),
        },
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")

    print("[5/7] Created final panel and diagnostic reports")
    print(f"[6/7] Handoff status: {handoff_status}")
    print(f"[7/7] Main output: {OUT_FINAL}")
    print("\nValidation summary:")
    print(validation[["check", "status", "value"]].to_string(index=False))
    print("\nCreated files:")
    for path in [OUT_FINAL, OUT_DUPLICATES, OUT_INVALID_KEYS, OUT_UNMATCHED_CONTEXT, OUT_UNMATCHED_CALENDAR,
                 OUT_VALIDATION, OUT_COVERAGE, OUT_PROFILE, OUT_MANIFEST, OUT_HANDOFF]:
        print(f" - {path}")

    if handoff_status != "READY":
        print("\nACTION REQUIRED: Review the FAIL rows in the validation report before handing off this panel.")
        return 2
    print("\nSUCCESS: Day-5 finalization completed and the panel passed the configured handoff checks.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        print("No source files were modified. Review the error and check your input paths/column names.", file=sys.stderr)
        raise SystemExit(1)