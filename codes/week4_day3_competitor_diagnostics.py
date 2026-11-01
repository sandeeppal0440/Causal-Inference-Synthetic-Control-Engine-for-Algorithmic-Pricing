from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

SUPPORTED = {".csv", ".xlsx", ".xls", ".parquet"}
EXCLUDED = {".git", ".venv", "venv", "env", "__pycache__", "node_modules"}

ALIASES = {
    "date": ["date", "transaction_date", "pricing_date", "business_date", "order_date", "day", "period", "ds", "week_start"],
    "product": ["product", "product_id", "product_name", "sku", "item", "item_id", "product_code"],
    "region": ["region", "market", "country", "geography", "territory", "sales_region", "country_name"],
    "own_price": ["own_price", "our_price", "selling_price", "unit_price", "price", "avg_price", "average_price", "current_price", "retail_price"],
    "competitor_price": ["competitor_price_benchmark", "competitor_price", "competitor_avg_price", "comp_price", "market_price", "benchmark_price", "rival_price"],
    "price_index": ["price_index", "competitor_price_index", "relative_price_index"],
    "price_gap_pct": ["price_gap_pct", "price_gap_percent", "relative_price_gap", "price_difference_pct"],
    "revenue": ["revenue", "sales", "total_revenue", "net_revenue", "sales_amount", "actual_revenue"],
    "units": ["units", "units_sold", "quantity", "qty", "volume", "sales_quantity"],
    "actual_revenue": ["actual_revenue", "actual_sales", "observed_revenue", "revenue_actual", "actual"],
    "synthetic_revenue": ["synthetic_revenue", "counterfactual_revenue", "synthetic_control_revenue", "predicted_revenue", "revenue_synthetic", "counterfactual", "synthetic"],
    "currency": ["currency", "currency_code", "price_currency"],
}


def norm(value) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).strip().lower())


def find_col(columns, logical):
    lookup = {norm(c): c for c in columns}
    for alias in ALIASES[logical]:
        if norm(alias) in lookup:
            return lookup[norm(alias)]
    return None


def read_table(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        last_error = None
        for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin1"):
            try:
                return pd.read_csv(path, encoding=encoding, low_memory=False)
            except UnicodeDecodeError as exc:
                last_error = exc
        raise RuntimeError(f"Could not decode CSV {path}: {last_error}")
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    if suffix == ".parquet":
        return pd.read_parquet(path)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def numeric(series: pd.Series) -> pd.Series:
    cleaned = series.astype("string").str.replace(",", "", regex=False)
    cleaned = cleaned.str.replace(r"[^0-9eE+.-]", "", regex=True)
    return pd.to_numeric(cleaned, errors="coerce")


def resolve_path(root: Path, supplied: str) -> Path:
    path = Path(supplied).expanduser()
    return path.resolve() if path.is_absolute() else (root / path).resolve()


def discover_files(root: Path, output_dir: Path):
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        if any(part.lower() in EXCLUDED for part in path.parts):
            continue
        try:
            path.resolve().relative_to(output_dir.resolve())
            continue
        except ValueError:
            pass
        yield path


def choose_candidate(files, keywords):
    ranked = []
    for path in files:
        stem = norm(path.stem)
        score = sum(10 for keyword in keywords if norm(keyword) in stem)
        if score:
            ranked.append((score, len(str(path)), path))
    return sorted(ranked, key=lambda x: (-x[0], x[1]))[0][2] if ranked else None


def normalize_context(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    mapping = {key: find_col(df.columns, key) for key in ("date", "product", "region", "own_price", "competitor_price", "price_index", "price_gap_pct", "revenue", "units", "currency")}
    out = pd.DataFrame(index=df.index)
    for key in ("product", "region", "currency"):
        source = mapping[key]
        out[key] = df[source].astype("string").str.strip() if source else pd.Series(pd.NA, index=df.index, dtype="string")
    date_source = mapping["date"]
    out["date"] = pd.to_datetime(df[date_source], errors="coerce") if date_source else pd.NaT
    for key in ("own_price", "competitor_price", "price_index", "price_gap_pct", "revenue", "units"):
        source = mapping[key]
        out[key] = numeric(df[source]) if source else float("nan")
    # Derive only descriptive competitor-price metrics if they are absent.
    valid_benchmark = out["competitor_price"].gt(0)
    if out["price_index"].isna().all():
        out["price_index"] = (out["own_price"] / out["competitor_price"] * 100).where(valid_benchmark)
    if out["price_gap_pct"].isna().all():
        out["price_gap_pct"] = (out["own_price"] / out["competitor_price"] - 1).where(valid_benchmark)
    out["price_gap"] = out["own_price"] - out["competitor_price"]
    out["price_position"] = "UNAVAILABLE"
    out.loc[out["price_index"].lt(100), "price_position"] = "BELOW_COMPETITOR"
    out.loc[out["price_index"].between(99.999999, 100.000001), "price_position"] = "AT_COMPETITOR"
    out.loc[out["price_index"].gt(100.000001), "price_position"] = "ABOVE_COMPETITOR"
    return out.reset_index(drop=True), mapping


def normalize_trajectory(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    mapping = {key: find_col(df.columns, key) for key in ("date", "product", "region", "actual_revenue", "synthetic_revenue")}
    out = pd.DataFrame(index=df.index)
    for key in ("product", "region"):
        source = mapping[key]
        out[key] = df[source].astype("string").str.strip() if source else pd.Series(pd.NA, index=df.index, dtype="string")
    source_date = mapping["date"]
    out["date"] = pd.to_datetime(df[source_date], errors="coerce") if source_date else pd.NaT
    for key in ("actual_revenue", "synthetic_revenue"):
        source = mapping[key]
        out[key] = numeric(df[source]) if source else float("nan")
    return out.reset_index(drop=True), mapping


def make_overlay(context: pd.DataFrame, trajectory: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    join_keys = [key for key in ("date", "product", "region") if context[key].notna().any() and trajectory[key].notna().any()]
    if not join_keys:
        raise ValueError("Trajectory file has no common date/product/region key with the Day 2 market context.")
    c = context.copy()
    t = trajectory.copy()
    for key in join_keys:
        c[key] = c[key].astype("string").fillna("UNKNOWN")
        t[key] = t[key].astype("string").fillna("UNKNOWN")
    metric_cols = [col for col in ("own_price", "competitor_price", "price_index", "price_gap_pct", "price_gap") if col in c.columns]
    # Aggregate market context to the exact join grain so merge cardinality is controlled.
    agg = {col: "mean" for col in metric_cols}
    market = c.groupby(join_keys, dropna=False).agg(agg).reset_index()
    if t.duplicated(join_keys).any():
        # Multiple trajectory rows at a grain are retained only if identical keys have unique revenue values.
        # Aggregate repeated observations using the mean, and report this explicitly.
        trajectory_aggs = {col: "mean" for col in ("actual_revenue", "synthetic_revenue")}
        t = t.groupby(join_keys, dropna=False).agg(trajectory_aggs).reset_index()
    overlay = t.merge(market, on=join_keys, how="left", validate="one_to_one", indicator=True)
    overlay["competitor_context_match"] = overlay["_merge"].map({"both": "MATCHED", "left_only": "NO_MARKET_MATCH"})
    overlay = overlay.drop(columns=["_merge"])
    return overlay, join_keys


def save_plot(context: pd.DataFrame, output_path: Path, max_groups: int = 6) -> str:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return "Matplotlib is not installed; chart skipped. Install with: python -m pip install matplotlib"

    data = context.dropna(subset=["date"]).copy()
    data = data.dropna(subset=["own_price", "competitor_price"])
    if data.empty:
        return "No rows have valid dates, own prices and competitor benchmarks; chart skipped."
    group_cols = [key for key in ("product", "region") if data[key].notna().any()]
    if group_cols:
        group_counts = data.groupby(group_cols, dropna=False).size().sort_values(ascending=False)
        selected = list(group_counts.head(max_groups).index)
        if len(group_cols) == 1:
            selected = [(x,) for x in selected]
        data["_segment"] = data[group_cols].astype("string").fillna("UNKNOWN").agg(" | ".join, axis=1)
        selected_labels = [" | ".join(map(str, x if isinstance(x, tuple) else (x,))) for x in selected]
        data = data[data["_segment"].isin(selected_labels)]
        # A compact overall daily median trend is easier to interpret than an overcrowded multi-line plot.
        plot_data = data.groupby("date", as_index=False).agg(own_price=("own_price", "median"), competitor_price=("competitor_price", "median"))
        title = "Daily median own price vs competitor benchmark (selected segments)"
    else:
        plot_data = data.groupby("date", as_index=False).agg(own_price=("own_price", "median"), competitor_price=("competitor_price", "median"))
        title = "Daily median own price vs competitor benchmark"
    plot_data = plot_data.sort_values("date")
    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.plot(plot_data["date"], plot_data["own_price"], label="Own price", linewidth=2)
    ax.plot(plot_data["date"], plot_data["competitor_price"], label="Competitor benchmark", linewidth=2)
    ax.set_title(title)
    ax.set_xlabel("Date")
    ax.set_ylabel("Price (source currency / unit)")
    ax.legend()
    ax.grid(True, alpha=0.25)
    fig.autofmt_xdate()
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=160)
    plt.close(fig)
    return "Chart created from observed own and competitor prices; it is descriptive, not a causal result."


def main():
    parser = argparse.ArgumentParser(description="Week 4 Day 3 Member 2 competitor-price diagnostic preparation")
    parser.add_argument("--root", default=".", help="Project root folder")
    parser.add_argument("--context", default="outputs/week4_day2_market_pricing_context.csv", help="Day 2 market context CSV")
    parser.add_argument("--trajectory", default=None, help="Optional team actual-vs-synthetic revenue trajectory file")
    parser.add_argument("--output", default="outputs", help="Output directory relative to project root")
    parser.add_argument("--max-groups", type=int, default=6, help="Maximum product/region segments considered for chart context")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Project root folder does not exist: {root}")
    if args.max_groups < 1:
        raise ValueError("--max-groups must be at least 1")
    out_dir = resolve_path(root, args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    context_path = resolve_path(root, args.context)
    if not context_path.exists():
        raise FileNotFoundError(
            f"Day 2 context file not found: {context_path}. Run the Week 4 Day 2 script first, "
            "or pass the correct file using --context."
        )
    context_raw = read_table(context_path)
    context, context_mapping = normalize_context(context_raw)
    if context.empty:
        raise ValueError("Day 2 market context file is empty.")
    if context["own_price"].isna().all() or context["competitor_price"].isna().all():
        raise ValueError("The Day 2 context must contain usable own-price and competitor benchmark columns.")

    # Save clean chart-ready market context without changing any original source data.
    context_output = out_dir / "week4_day3_competitor_context_for_diagnostics.csv"
    context.to_csv(context_output, index=False, encoding="utf-8-sig")

    segment_keys = [key for key in ("product", "region") if context[key].notna().any()]
    if segment_keys:
        summary = context.groupby(segment_keys, dropna=False).agg(
            row_count=("own_price", "size"),
            own_price_median=("own_price", "median"),
            competitor_price_median=("competitor_price", "median"),
            median_price_index=("price_index", "median"),
            median_price_gap_pct=("price_gap_pct", "median"),
            below_competitor_rows=("price_position", lambda s: int(s.eq("BELOW_COMPETITOR").sum())),
            at_competitor_rows=("price_position", lambda s: int(s.eq("AT_COMPETITOR").sum())),
            above_competitor_rows=("price_position", lambda s: int(s.eq("ABOVE_COMPETITOR").sum())),
        ).reset_index()
    else:
        summary = pd.DataFrame([{
            "row_count": len(context),
            "own_price_median": context["own_price"].median(),
            "competitor_price_median": context["competitor_price"].median(),
            "median_price_index": context["price_index"].median(),
            "median_price_gap_pct": context["price_gap_pct"].median(),
        }])
    summary_path = out_dir / "week4_day3_competitor_diagnostic_segment_summary.csv"
    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")

    checks = [
        {"check": "context rows", "affected_rows": len(context), "status": "INFO", "note": "Rows in normalized Day 2 market context."},
        {"check": "missing date", "affected_rows": int(context["date"].isna().sum()), "status": "REVIEW", "note": "Date is needed for time-series diagnostic plots."},
        {"check": "missing own price", "affected_rows": int(context["own_price"].isna().sum()), "status": "REVIEW", "note": "Do not impute automatically."},
        {"check": "missing competitor benchmark", "affected_rows": int(context["competitor_price"].isna().sum()), "status": "REVIEW", "note": "Review competitor feed coverage and matching keys."},
        {"check": "non-positive own price", "affected_rows": int((context["own_price"].notna() & context["own_price"].le(0)).sum()), "status": "REVIEW", "note": "Investigate source values."},
        {"check": "non-positive competitor benchmark", "affected_rows": int((context["competitor_price"].notna() & context["competitor_price"].le(0)).sum()), "status": "REVIEW", "note": "Investigate source values."},
        {"check": "unavailable price index", "affected_rows": int(context["price_index"].isna().sum()), "status": "INFO", "note": "Usually caused by missing or non-positive benchmark prices."},
    ]
    keys = [key for key in ("date", "product", "region") if context[key].notna().any()]
    if keys:
        checks.append({"check": "duplicate context keys", "affected_rows": int(context.duplicated(keys, keep=False).sum()), "status": "REVIEW", "note": "Review source grain before merging with trajectory data."})
    checks_path = out_dir / "week4_day3_diagnostic_readiness_checks.csv"
    pd.DataFrame(checks).to_csv(checks_path, index=False, encoding="utf-8-sig")

    plot_path = out_dir / "week4_day3_competitor_price_trend_diagnostic.png"
    plot_note = save_plot(context, plot_path, args.max_groups)

    trajectory_path = None
    if args.trajectory:
        trajectory_path = resolve_path(root, args.trajectory)
    else:
        candidate_files = list(discover_files(root, out_dir))
        trajectory_path = choose_candidate(candidate_files, [
            "actual_vs_synthetic_revenue", "actual_synthetic_revenue", "synthetic_counterfactual",
            "revenue_trajectory", "counterfactual_revenue", "synthetic_control_trajectory"
        ])
        # Do not accidentally select the Day 2 panel or the current output.
        if trajectory_path and trajectory_path.resolve() == context_path.resolve():
            trajectory_path = None

    overlay_path = None
    trajectory_mapping = None
    join_keys = []
    trajectory_note = "No actual-vs-synthetic trajectory file was supplied or discovered. Competitor context outputs are still ready for chart integration."
    if trajectory_path:
        if not trajectory_path.exists():
            raise FileNotFoundError(f"Trajectory file not found: {trajectory_path}")
        trajectory_raw = read_table(trajectory_path)
        trajectory, trajectory_mapping = normalize_trajectory(trajectory_raw)
        if trajectory["actual_revenue"].isna().all() or trajectory["synthetic_revenue"].isna().all():
            raise ValueError("Trajectory file must include both actual-revenue and synthetic/counterfactual-revenue columns. Pass the correct file with --trajectory.")
        overlay, join_keys = make_overlay(context, trajectory)
        overlay_path = out_dir / "week4_day3_actual_synthetic_competitor_diagnostic_overlay.csv"
        overlay.to_csv(overlay_path, index=False, encoding="utf-8-sig")
        matched = int(overlay["competitor_context_match"].eq("MATCHED").sum())
        trajectory_note = f"Joined supplied trajectory to competitor context on: {', '.join(join_keys)}. Competitor context matched on {matched:,} of {len(overlay):,} trajectory rows. Revenue series were retained from the team input; not recalculated."

    mapping_path = out_dir / "week4_day3_source_column_mapping.json"
    mapping_payload = {
        "day2_context_file": str(context_path),
        "context_mapping": context_mapping,
        "trajectory_file": str(trajectory_path) if trajectory_path else None,
        "trajectory_mapping": trajectory_mapping,
        "trajectory_join_keys": join_keys,
        "review_required": True,
    }
    mapping_path.write_text(json.dumps(mapping_payload, indent=2, default=str), encoding="utf-8")

    readme_path = out_dir / "week4_day3_README.md"
    readme = f"""# Week 4 Day 3 - Member 2: Sandeep Pal\n\n## Objective\nPrepare competitor-pricing context for the team's visual diagnostics comparing actual revenue with the synthetic counterfactual.\n\n## Input\n- Day 2 market context: `{context_path}`\n- Actual/synthetic trajectory: `{trajectory_path if trajectory_path else 'Not supplied/discovered'}`\n\n## Outputs\n- `week4_day3_competitor_context_for_diagnostics.csv`: normalized time-series market context.\n- `week4_day3_competitor_diagnostic_segment_summary.csv`: product/region price-position summary.\n- `week4_day3_diagnostic_readiness_checks.csv`: date, price coverage and validity checks.\n- `week4_day3_competitor_price_trend_diagnostic.png`: descriptive own-price vs competitor benchmark trend, if valid dated observations exist.\n- `week4_day3_source_column_mapping.json`: source-to-standardized column mappings.\n- `week4_day3_actual_synthetic_competitor_diagnostic_overlay.csv`: created only when a valid team trajectory file is supplied.\n\n## Diagnostic definitions\n- `price_gap = own_price - competitor_price_benchmark`\n- `price_gap_pct = own_price / competitor_price_benchmark - 1`\n- `price_index = own_price / competitor_price_benchmark * 100`; 100 means parity.\n\n## Trajectory integration\n{trajectory_note}\n\n## Review required\n1. Confirm date/product/region matching keys and grain.\n2. Confirm own and competitor prices use the same currency and unit.\n3. Review unmatched rows and missing/non-positive prices; do not impute automatically.\n4. Ask Mohamed/the model owner to confirm the actual and synthetic revenue series are approved outputs.\n5. Do not interpret competitor-price association as causal impact.\n\n## Scope boundary\nThis Member 2 task adds market-price context to diagnostics. It does not generate synthetic-control predictions, ATE/CATE, or causal revenue uplift.\n\n## Chart note\n{plot_note}\n"""
    readme_path.write_text(readme, encoding="utf-8")

    print("\nWEEK 4 DAY 3 - MEMBER 2 OUTPUTS PREPARED")
    print(f"Project root: {root}")
    print(f"Day 2 context: {context_path}")
    print(f"Trajectory: {trajectory_path if trajectory_path else 'Not supplied/discovered (optional)'}")
    print(f"Rows in market context: {len(context):,}")
    print(f"Output folder: {out_dir}")
    for path in [context_output, summary_path, checks_path, plot_path, mapping_path, readme_path]:
        if path.exists():
            print(f" - {path.relative_to(root) if path.is_relative_to(root) else path}")
    if overlay_path:
        print(f" - {overlay_path.relative_to(root) if overlay_path.is_relative_to(root) else overlay_path}")
    print(f"\nChart: {plot_note}")
    print(f"Trajectory integration: {trajectory_note}")
    print("Review mappings, match coverage and validation checks before committing.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print("Check the input path and column names. Use --context and --trajectory to specify exact files.", file=sys.stderr)
        sys.exit(1)