"""Run the analysis workflow and record reproducibility metadata."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.analysis.pipeline_config import (
    AnalysisConfig,
    get_config_summary,
)
from src.analysis.workflow_manifest import (
    build_workflow_manifest,
    save_workflow_manifest,
)


def main() -> None:
    input_path = (
        ROOT
        / "data"
        / "processed"
        / "regional_transactions_cleaned.csv"
    )

    output_dir = ROOT / "data" / "processed" / "runs"
    output_version = "v1"

    if not input_path.is_file():
        raise FileNotFoundError(
            f"Input dataset does not exist: {input_path}"
        )

    config = AnalysisConfig()
    configuration = get_config_summary(config)

    output_paths = {}

    cate_dir = ROOT / "data" / "processed" / "cate"

    expected_outputs = {
        "cate_matrix": cate_dir / "cate_matrix_v1.csv",
        "cate_feature_list": cate_dir / "cate_feature_list_v1.json",
        "cate_metadata": cate_dir / "cate_metadata_v1.json",
    }

    for name, path in expected_outputs.items():
        if path.is_file():
            output_paths[name] = path

    if not output_paths:
        raise FileNotFoundError(
            "No workflow output files were found. "
            "Run the required analysis preparation steps first."
        )

    manifest = build_workflow_manifest(
        input_path=input_path,
        configuration=configuration,
        output_paths=output_paths,
        output_version=output_version,
    )

    manifest_path = save_workflow_manifest(
        manifest=manifest,
        output_dir=output_dir,
        version=output_version,
    )

    print("Reproducible workflow completed successfully.")
    print(f"Input: {input_path}")
    print(f"Manifest: {manifest_path}")
    print()
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()