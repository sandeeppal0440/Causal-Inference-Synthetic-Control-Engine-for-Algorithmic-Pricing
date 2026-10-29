"""Generate versioned CATE input artifacts."""

import sys
from pathlib import Path

import pandas as pd



ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.analysis.cate_inputs import (
DEFAULT_COVARIATES,
build_cate_matrix,
save_cate_artifacts,
)

SOURCE_PATH = ROOT / "data" / "processed" / "regional_transactions_cleaned.csv"
OUTPUT_DIR = ROOT / "data" / "processed" / "cate"

def main():
    if not SOURCE_PATH.is_file():
        raise FileNotFoundError(
            f"Source dataset not found: {SOURCE_PATH}"
)

data = pd.read_csv(SOURCE_PATH)

matrix = build_cate_matrix(
    data,
    covariates=DEFAULT_COVARIATES,
)

result = save_cate_artifacts(
    matrix=matrix,
    output_dir=OUTPUT_DIR,
    source_path=SOURCE_PATH,
    covariates=DEFAULT_COVARIATES,
)

print("CATE artifacts generated successfully.")
print(f"Rows: {result['row_count']}")
print(f"Matrix: {result['matrix_path']}")
print(f"Feature list: {result['feature_list_path']}")
print(f"Metadata: {result['metadata_path']}")

if __name__ == "__main__":
    main()
