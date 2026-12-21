
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

print("=" * 60)
print("MIDNIGHT METRICS - DATA QUALITY AUDIT")
print("=" * 60)

for file in sorted(DATA_DIR.glob("*.csv")):
    df = pd.read_csv(file, low_memory=False)

    print(f"\nFILE: {file.name}")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Duplicates: {df.duplicated().sum():,}")

    print("\nColumn Names:")
    print(df.columns.tolist())

    print("\nData Types:")
    print(df.dtypes)

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nSample Records:")
    print(df.head(3).to_string(index=False))

    print("-" * 60)

print("\nAUDIT COMPLETED SUCCESSFULLY")
