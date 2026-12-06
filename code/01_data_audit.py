
from pathlib import Path
import pandas as pd

# Project directories
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "FOIA_7a_FY2020_Present_asof_260930.csv"
)
OUTPUT_DIR = PROJECT_ROOT / "outputs" / "tables"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Load the original dataset without modifying it
print("Loading SBA 7(a) source dataset...")
df = pd.read_csv(DATA_FILE, low_memory=False)

# Basic source-data audit
print("\nDATASET DIMENSIONS")
print(f"Rows: {len(df):,}")
print(f"Columns: {len(df.columns)}")

print("\nCOLUMN NAMES")
for col in df.columns:
    print(col)

print("\nMISSING VALUES")
missing = pd.DataFrame({
    "column": df.columns,
    "missing_count": df.isna().sum().values,
    "missing_percent": (
        df.isna().mean().values * 100
    ).round(2)
})

print(missing.to_string(index=False))

# Save audit tables
missing.to_csv(
    OUTPUT_DIR / "01_missingness_summary.csv",
    index=False
)

pd.DataFrame({
    "column": df.columns,
    "dtype": df.dtypes.astype(str).values
}).to_csv(
    OUTPUT_DIR / "01_variable_types.csv",
    index=False
)

print("\nAudit files saved in outputs/tables/")
print("Original source dataset remains unchanged.")
