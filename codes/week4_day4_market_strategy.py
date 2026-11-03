import argparse
import json
import re
import sys
from pathlib import Path
import pandas as pd

ALIASES = {
    "product": ["product", "product_id", "product_name", "sku", "item_id"],
    "region": ["region", "market", "country", "geography", "territory"],
    "own_price": ["own_price", "our_price", "selling_price", "unit_price", "price", "current_price"],
    "competitor_price": ["competitor_price_benchmark", "competitor_price", "comp_price", "market_price", "benchmark_price"],
    "price_index": ["price_index", "competitor_price_index"],
    "price_gap": ["price_gap", "price_difference"],
    "price_gap_pct": ["price_gap_pct", "price_gap_percent", "relative_price_gap"],
    "effect_type": ["effect_type", "effect_name", "metric", "estimand"],
    "estimate": ["estimate", "effect", "effect_estimate", "treatment_effect", "causal_effect", "value"],
    "ate": ["ate", "average_treatment_effect"],
    "cate": ["cate", "conditional_average_treatment_effect", "group_average_treatment_effect"],
    "ci_lower": ["ci_lower", "lower_ci", "confidence_interval_lower", "lower_bound", "ci_low"],
    "ci_upper": ["ci_upper", "upper_ci", "confidence_interval_upper", "upper_bound", "ci_high"],
    "sample_size": ["sample_size", "n", "n_obs", "observations", "sample_count", "support"],
    "treatment": ["treatment", "treatment_name", "intervention"],
    "outcome": ["outcome", "outcome_name", "target", "dependent_variable"],
    "p_value": ["p_value", "pvalue"],
}

def normalize(value):
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())

def find_col(columns, key):
    lookup = {normalize(c): c for c in columns}
    for alias in ALIASES.get(key, []):
        if normalize(alias) in lookup:
            return lookup[normalize(alias)]
    return None

def read_table(path):
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
            try:
                return pd.read_csv(path, encoding=encoding, low_memory=False)
            except UnicodeDecodeError:
                continue
        raise ValueError("Could not decode CSV: " + str(path))
    if suffix in (".xlsx", ".xls"):
        return pd.read_excel(path)
    if suffix == ".parquet":
        return pd.read_parquet(path)
    raise ValueError("Supported input formats: CSV, XLSX, XLS, Parquet")

def numeric(series):
    return pd.to_numeric(
        series.astype("string").str.replace(",", "", regex=False)
        .str.replace(r"[^0-9eE+\-.]", "", regex=True),
        errors="coerce"
    )

def path_from(root, value, label):
    p = Path(value)
    if not p.is_absolute():
        p = root / p
    p = p.resolve()
    if not p.exists():
        raise FileNotFoundError(f"{label} was not found: {p}")
    return p

def normalize_context(raw):
    mapping = {k: find_col(raw.columns, k) for k in
               ("product", "region", "own_price", "competitor_price",
                "price_index", "price_gap", "price_gap_pct")}
    out = pd.DataFrame(index=raw.index)
    for key in ("product", "region"):
        col = mapping[key]
        out[key] = raw[col].astype("string").str.strip() if col else pd.NA
    for key in ("own_price", "competitor_price", "price_index", "price_gap", "price_gap_pct"):
        col = mapping[key]
        out[key] = numeric(raw[col]) if col else float("nan")
    ratio = out["own_price"].div(out["competitor_price"].where(out["competitor_price"] > 0))
    out["price_index"] = out["price_index"].where(out["price_index"].notna(), ratio * 100)
    out["price_gap"] = out["price_gap"].where(
        out["price_gap"].notna(), out["own_price"] - out["competitor_price"])
    out["price_gap_pct"] = out["price_gap_pct"].where(
        out["price_gap_pct"].notna(), ratio - 1)
    return out.reset_index(drop=True), mapping

def summarize_market(context, parity_band):
    keys = [k for k in ("product", "region") if context[k].notna().any()]
    work = context.copy()
    for key in keys:
        work[key] = work[key].astype("string").fillna("UNKNOWN")
    agg = {
        "market_rows": ("own_price", "size"),
        "own_price_median": ("own_price", "median"),
        "competitor_benchmark_median": ("competitor_price", "median"),
        "price_index_median": ("price_index", "median"),
        "price_gap_median": ("price_gap", "median"),
        "price_gap_pct_median": ("price_gap_pct", "median"),
        "own_price_missing_count": ("own_price", lambda s: int(s.isna().sum())),
        "competitor_price_missing_count": ("competitor_price", lambda s: int(s.isna().sum())),
    }
    if keys:
        summary = work.groupby(keys, dropna=False).agg(**agg).reset_index()
    else:
        summary = pd.DataFrame([{name: fn(work[col]) if callable(fn) else work[col].agg(fn)
                                 for name, (col, fn) in agg.items()}])
    low, high = 100 * (1 - parity_band), 100 * (1 + parity_band)
    def position(x):
        if pd.isna(x): return "UNAVAILABLE"
        if x < low: return "BELOW_COMPETITOR_BENCHMARK"
        if x > high: return "ABOVE_COMPETITOR_BENCHMARK"
        return "NEAR_COMPETITOR_PARITY"
    summary["market_position"] = summary["price_index_median"].apply(position)
    summary["parity_band_percent"] = parity_band * 100
    return summary, keys

def normalize_effects(raw):
    mapping = {k: find_col(raw.columns, k) for k in
               ("product", "region", "effect_type", "estimate", "ate", "cate",
                "ci_lower", "ci_upper", "sample_size", "treatment", "outcome", "p_value")}
    keys = [k for k in ("product", "region") if mapping[k]]
    base = pd.DataFrame(index=raw.index)
    for key in keys:
        base[key] = raw[mapping[key]].astype("string").str.strip()
    for key in ("treatment", "outcome", "sample_size", "p_value"):
        base[key] = raw[mapping[key]] if mapping[key] else pd.NA
    blocks = []
    if mapping["ate"] or mapping["cate"]:
        for label, col in (("ATE", mapping["ate"]), ("CATE", mapping["cate"])):
            if col:
                block = base.copy()
                block["effect_type"] = label
                block["estimate"] = numeric(raw[col])
                block["ci_lower"] = numeric(raw[mapping["ci_lower"]]) if mapping["ci_lower"] else float("nan")
                block["ci_upper"] = numeric(raw[mapping["ci_upper"]]) if mapping["ci_upper"] else float("nan")
                blocks.append(block)
    elif mapping["estimate"]:
        block = base.copy()
        block["effect_type"] = raw[mapping["effect_type"]].astype("string") if mapping["effect_type"] else "EFFECT_TYPE_NOT_SPECIFIED"
        block["estimate"] = numeric(raw[mapping["estimate"]])
        block["ci_lower"] = numeric(raw[mapping["ci_lower"]]) if mapping["ci_lower"] else float("nan")
        block["ci_upper"] = numeric(raw[mapping["ci_upper"]]) if mapping["ci_upper"] else float("nan")
        blocks.append(block)
    else:
        raise ValueError("Effects file needs ATE/CATE columns or an estimate/effect column.")
    effects = pd.concat(blocks, ignore_index=True)
    effects = effects[effects["estimate"].notna()].copy()
    effects["sample_size"] = pd.to_numeric(effects["sample_size"], errors="coerce")
    effects["p_value"] = pd.to_numeric(effects["p_value"], errors="coerce")
    def evidence(row):
        lo, hi, est = row["ci_lower"], row["ci_upper"], row["estimate"]
        if pd.notna(lo) and pd.notna(hi):
            if lo > 0: return "CI_ABOVE_ZERO"
            if hi < 0: return "CI_BELOW_ZERO"
            return "CI_INCLUDES_ZERO"
        if est > 0: return "POSITIVE_ESTIMATE_UNCERTAINTY_NOT_PROVIDED"
        if est < 0: return "NEGATIVE_ESTIMATE_UNCERTAINTY_NOT_PROVIDED"
        return "ZERO_ESTIMATE_UNCERTAINTY_NOT_PROVIDED"
    effects["effect_evidence_status"] = effects.apply(evidence, axis=1)
    effects["uncertainty_available"] = effects["ci_lower"].notna() & effects["ci_upper"].notna()
    columns = keys + ["effect_type", "estimate", "ci_lower", "ci_upper",
                      "effect_evidence_status", "uncertainty_available",
                      "sample_size", "p_value", "treatment", "outcome"]
    return effects[columns].reset_index(drop=True), mapping, keys

def combine(summary, effects, market_keys, effect_keys):
    shared = [k for k in ("product", "region") if k in market_keys and k in effect_keys]
    market = summary.copy()
    if effects.empty:
        result = market.copy()
        for c in ("effect_type", "treatment", "outcome"):
            result[c] = pd.NA
        for c in ("estimate", "ci_lower", "ci_upper", "sample_size", "p_value"):
            result[c] = float("nan")
        result["effect_evidence_status"] = "NO_CAUSAL_ESTIMATE_PROVIDED"
        result["causal_match_type"] = "NO_EFFECTS_FILE"
        return result, shared
    if shared:
        for key in shared:
            market[key] = market[key].astype("string").fillna("UNKNOWN")
            effects[key] = effects[key].astype("string").fillna("UNKNOWN")
        result = market.merge(effects, on=shared, how="left", validate="one_to_many")
        result["causal_match_type"] = result["effect_type"].notna().map(
            {True: "SEGMENT_KEY_MATCH", False: "NO_SEGMENT_EFFECT_MATCH"})
    else:
        result = market.copy()
        for c in ("effect_type", "treatment", "outcome"):
            result[c] = pd.NA
        for c in ("estimate", "ci_lower", "ci_upper", "sample_size", "p_value"):
            result[c] = float("nan")
        result["effect_evidence_status"] = "OVERALL_EFFECT_NOT_MAPPED_TO_SEGMENTS"
        result["causal_match_type"] = "NO_SHARED_SEGMENT_KEYS"
    return result, shared

def strategy_note(row):
    position = row.get("market_position", "UNAVAILABLE")
    if position == "BELOW_COMPETITOR_BENCHMARK":
        market_note = "Own median price is below the competitor benchmark."
    elif position == "ABOVE_COMPETITOR_BENCHMARK":
        market_note = "Own median price is above the competitor benchmark."
    elif position == "NEAR_COMPETITOR_PARITY":
        market_note = "Own median price is near competitor parity within the configured band."
    else:
        market_note = "Competitor position is unavailable; check benchmark coverage."
    status = row.get("effect_evidence_status", "NO_CAUSAL_ESTIMATE_PROVIDED")
    if status == "NO_CAUSAL_ESTIMATE_PROVIDED":
        effect_note = "No ATE/CATE file supplied; causal interpretation is pending."
    elif status == "OVERALL_EFFECT_NOT_MAPPED_TO_SEGMENTS":
        effect_note = "An overall effect was not mapped to this segment; do not treat it as segment-specific."
    elif status == "NO_SEGMENT_EFFECT_MATCH":
        effect_note = "No causal estimate matched this product/region segment."
    else:
        treat = row.get("treatment")
        out = row.get("outcome")
        effect_note = f"Review {status} for treatment={treat}, outcome={out}; verify CI and sample support."
    return (market_note + " " + effect_note + " Price position and effect sign alone do not justify "
            "an automatic price change. Confirm treatment definition, outcome units, uncertainty, "
            "sample support, business constraints and Product Manager approval.")

def main():
    parser = argparse.ArgumentParser(description="Week 4 Day 4 Member 2 market-pricing strategy review.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--context", default="outputs/week4_day2_market_pricing_context.csv")
    parser.add_argument("--effects", default=None, help="Approved ATE/CATE export; optional.")
    parser.add_argument("--output", default="outputs")
    parser.add_argument("--parity-band", type=float, default=0.02, help="Default 0.02 means price index 98-102 is near parity.")
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.exists(): raise FileNotFoundError(f"Project root not found: {root}")
    if not 0 <= args.parity_band < 1: raise ValueError("--parity-band must be >=0 and <1.")
    context_path = path_from(root, args.context, "Day 2 market context")
    effects_path = path_from(root, args.effects, "ATE/CATE file") if args.effects else None
    output = Path(args.output)
    if not output.is_absolute(): output = root / output
    output.mkdir(parents=True, exist_ok=True)

    raw_context = read_table(context_path)
    context, context_mapping = normalize_context(raw_context)
    summary, market_keys = summarize_market(context, args.parity_band)
    effects, effects_mapping, effect_keys = pd.DataFrame(), {}, []
    if effects_path:
        effects, effects_mapping, effect_keys = normalize_effects(read_table(effects_path))
    assessment, shared = combine(summary, effects, market_keys, effect_keys)
    assessment["market_causal_strategy_review"] = assessment.apply(strategy_note, axis=1)
    assessment["strategy_decision"] = "REVIEW_REQUIRED_NO_AUTOMATIC_PRICE_ACTION"

    summary_path = output / "week4_day4_market_pricing_segment_summary.csv"
    assessment_path = output / "week4_day4_market_causal_strategy_assessment.csv"
    checks_path = output / "week4_day4_data_quality_checks.csv"
    mapping_path = output / "week4_day4_column_mapping.json"
    readme_path = output / "week4_day4_README.md"
    effects_out = output / "week4_day4_normalized_ate_cate.csv"

    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")
    assessment.to_csv(assessment_path, index=False, encoding="utf-8-sig")
    if not effects.empty: effects.to_csv(effects_out, index=False, encoding="utf-8-sig")

    checks = [
        {"check": "Market context rows", "value": len(context), "status": "INFO", "note": "Input rows read."},
        {"check": "Market segments", "value": len(summary), "status": "INFO", "note": "Product/region summary rows."},
        {"check": "Missing own prices", "value": int(context["own_price"].isna().sum()), "status": "REVIEW", "note": "No imputation performed."},
        {"check": "Non-positive own prices", "value": int((context["own_price"].notna() & (context["own_price"] <= 0)).sum()), "status": "REVIEW", "note": "Investigate source records."},
        {"check": "Missing competitor benchmarks", "value": int(context["competitor_price"].isna().sum()), "status": "REVIEW", "note": "Check competitor coverage/matching."},
        {"check": "Non-positive competitor benchmarks", "value": int((context["competitor_price"].notna() & (context["competitor_price"] <= 0)).sum()), "status": "REVIEW", "note": "Do not use in price ratio/index."},
        {"check": "Effects input", "value": str(effects_path) if effects_path else "NOT PROVIDED", "status": "INFO", "note": "Without effects, output is descriptive only."},
        {"check": "Shared segment join keys", "value": ", ".join(shared) if shared else "NONE", "status": "INFO", "note": "Overall effects are not broadcast to segments."},
    ]
    if not effects.empty:
        checks += [
            {"check": "Normalized effect rows", "value": len(effects), "status": "INFO", "note": "Rows with valid effect estimates."},
            {"check": "Effects with CI bounds", "value": int(effects["uncertainty_available"].sum()), "status": "INFO", "note": "Both interval bounds available."},
            {"check": "Effects missing sample size", "value": int(effects["sample_size"].isna().sum()), "status": "REVIEW", "note": "Check subgroup support."},
        ]
    pd.DataFrame(checks).to_csv(checks_path, index=False, encoding="utf-8-sig")

    payload = {
        "project": "Causal Inference & Synthetic Control Engine for Algorithmic Pricing",
        "week": 4, "day": 4, "owner": "Sandeep Pal - Member 2",
        "market_context_file": str(context_path),
        "effects_file": str(effects_path) if effects_path else None,
        "market_context_mapping": context_mapping,
        "effects_mapping": effects_mapping,
        "market_segment_keys": market_keys, "effects_segment_keys": effect_keys,
        "shared_join_keys": shared,
        "review_note": "Verify mappings, grain, units, treatment, outcome, CI and sample support before interpretation."
    }
    mapping_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    report = f"""# Week 4 Day 4 - Member 2: Sandeep Pal

## Purpose
Combine competitor market position with approved team ATE/CATE results for a cautious market-pricing strategy review.

## Inputs
- Day 2 market context: {context_path}
- Approved effects file: {str(effects_path) if effects_path else "Not supplied; causal interpretation remains pending."}

## Outputs
- `week4_day4_market_pricing_segment_summary.csv`: descriptive product/region market-price summaries.
- `week4_day4_market_causal_strategy_assessment.csv`: market position, matched effect details and review notes.
- `week4_day4_normalized_ate_cate.csv`: normalized effects (when supplied).
- `week4_day4_data_quality_checks.csv`: coverage and validation counts.
- `week4_day4_column_mapping.json`: detected source mappings and join keys.

## Market index
Price index = own price / competitor benchmark * 100.
Near-parity band = {100*(1-args.parity_band):.1f} to {100*(1+args.parity_band):.1f}. This is descriptive, not a pricing policy.

## Interpretation safeguards
ATE/CATE is interpreted only for its stated treatment and outcome. Review confidence intervals and sample support. An overall effect is not assigned to every product/region segment. Effect direction or competitor price position alone does not establish a recommended price change.

## Scope
This script does not estimate ATE, CATE, synthetic counterfactuals or revenue uplift; it does not modify source data or impute missing prices. All rows require business review before action.
"""
    readme_path.write_text(report, encoding="utf-8")
    print("WEEK 4 DAY 4 MEMBER 2 OUTPUTS CREATED")
    print(f"Market context: {context_path}")
    print(f"Effects input: {effects_path if effects_path else 'Not supplied'}")
    print(f"Market segments: {len(summary)}")
    print(f"Output folder: {output}")
    for p in (summary_path, assessment_path, checks_path, mapping_path, readme_path):
        print(" -", p)
    if not effects.empty: print(" -", effects_out)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        print("Verify input paths and source columns. Pass the exact effects path using --effects.", file=sys.stderr)
        sys.exit(1)