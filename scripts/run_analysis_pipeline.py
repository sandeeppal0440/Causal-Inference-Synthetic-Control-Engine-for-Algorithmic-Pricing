import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analysis.modeling_matrix import (
    build_modeling_matrix,
    get_split_summary,
    split_by_time,
)
from src.analysis.pipeline_config import (
    AnalysisConfig,
    PipelineConfigError,
    get_config_summary,
)


DEFAULT_INPUT = (
    ROOT / "data" / "processed" / "regional_transactions_cleaned.csv"
)


def parse_covariates(value: str) -> tuple[str, ...]:
    covariates = tuple(
        column.strip()
        for column in value.split(",")
        if column.strip()
    )

    if not covariates:
        raise argparse.ArgumentTypeError(
            "At least one covariate must be provided."
        )

    return covariates


def run_pipeline(
    input_path: str | Path,
    config: AnalysisConfig,
) -> dict:
    input_path = Path(input_path)

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Input dataset does not exist: {input_path}"
        )

    data = pd.read_csv(input_path)

    matrix = build_modeling_matrix(
        data=data,
        covariates=config.covariates,
    )

    training, evaluation = split_by_time(
        matrix=matrix,
        train_end=config.train_end,
        evaluation_start=config.evaluation_start,
        evaluation_end=config.evaluation_end,
    )

    summary = get_split_summary(
        training=training,
        evaluation=evaluation,
    )

    return {
        "input_dataset": str(input_path),
        "configuration": get_config_summary(config),
        "modeling_matrix_rows": len(matrix),
        "split_summary": summary,
        "estimator": {
            "name": config.estimator,
            "estimation_performed": False,
            "status": "configuration_validated",
        },
    }


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Run the configurable analysis preparation pipeline."
        )
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Path to the processed transaction dataset.",
    )

    parser.add_argument(
        "--covariates",
        type=parse_covariates,
        default=None,
        help=(
            "Comma-separated covariate names. "
            "Example: demand_index,inventory_level"
        ),
    )

    parser.add_argument(
        "--train-end",
        default="2026-05-31",
        help="Last date included in the training period.",
    )

    parser.add_argument(
        "--evaluation-start",
        default="2026-07-01",
        help="First date included in the evaluation period.",
    )

    parser.add_argument(
        "--evaluation-end",
        default="2026-08-31",
        help="Last date included in the evaluation period.",
    )

    parser.add_argument(
        "--estimator",
        default="dml",
        help="Estimator configuration to use.",
    )

    args = parser.parse_args()

    try:
        config_kwargs = {
            "train_end": args.train_end,
            "evaluation_start": args.evaluation_start,
            "evaluation_end": args.evaluation_end,
            "estimator": args.estimator,
        }

        if args.covariates is not None:
            config_kwargs["covariates"] = args.covariates

        config = AnalysisConfig(**config_kwargs)

        result = run_pipeline(
            input_path=args.input,
            config=config,
        )

        print(json.dumps(result, indent=2))

    except (
        FileNotFoundError,
        PipelineConfigError,
        ValueError,
    ) as error:
        print(f"Pipeline failed: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()