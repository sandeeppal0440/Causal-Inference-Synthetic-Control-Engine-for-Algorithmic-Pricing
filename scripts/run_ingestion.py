from pathlib import Path
import sys

# Add the project root to Python's import path.
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_ingestion.ingestion import ingest_transactions


def main():
    dataset_path = (
        PROJECT_ROOT
        / "data"
        / "raw"
        / "regional_transactions.csv"
    )

    df = ingest_transactions(dataset_path)

    print("\nTransaction ingestion successful!")
    print("-" * 40)

    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nSample transactions:")
    print(df.head())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nRecords by region:")
    print(df["region"].value_counts())


if __name__ == "__main__":
    main()