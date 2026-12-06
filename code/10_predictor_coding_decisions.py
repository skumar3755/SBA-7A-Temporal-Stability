
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/sba_7a_y36_provisional.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

df["TermInMonths"] = pd.to_numeric(
    df["TermInMonths"], errors="coerce"
)
df["InitialInterestRate"] = pd.to_numeric(
    df["InitialInterestRate"], errors="coerce"
)

# --------------------------------------------------
# 1. Identify combinations of overlapping flags
# --------------------------------------------------

flags = pd.DataFrame({
    "ZeroTerm": df["TermInMonths"].eq(0),
    "ZeroInterest": df["InitialInterestRate"].eq(0),
    "MissingBusinessAge": df["BusinessAge"].isna(),
    "MissingBusinessType": df["BusinessType"].isna(),
})

flagged = flags.loc[flags.sum(axis=1) > 1].copy()

if not flagged.empty:
    overlap_summary = (
        flagged.apply(
            lambda row: " + ".join(
                row.index[row].tolist()
            ),
            axis=1
        )
        .value_counts()
        .rename_axis("FlagCombination")
        .reset_index(name="Loans")
    )
else:
    overlap_summary = pd.DataFrame(
        columns=["FlagCombination", "Loans"]
    )

overlap_summary.to_csv(
    OUTPUT / "10_overlapping_flag_combinations.csv",
    index=False
)

print("\nOVERLAPPING FLAG COMBINATIONS")
print(overlap_summary.to_string(index=False))

# --------------------------------------------------
# 2. Zero-interest records by loan status
# --------------------------------------------------

zero_interest = df.loc[
    df["InitialInterestRate"].eq(0)
].copy()

status_summary = (
    zero_interest.groupby("LoanStatus", dropna=False)
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
    )
    .reset_index()
)

status_summary.to_csv(
    OUTPUT / "10_zero_interest_by_status.csv",
    index=False
)

print("\nZERO INTEREST BY LOAN STATUS")
print(status_summary.to_string(index=False))

# --------------------------------------------------
# 3. Zero-interest records by processing method
# --------------------------------------------------

processing_summary = (
    zero_interest.groupby(
        "ProcessingMethod", dropna=False
    )
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
    )
    .reset_index()
    .sort_values("Loans", ascending=False)
)

processing_summary.to_csv(
    OUTPUT / "10_zero_interest_by_processing.csv",
    index=False
)

print("\nZERO INTEREST BY PROCESSING METHOD")
print(processing_summary.to_string(index=False))

# --------------------------------------------------
# 4. Zero-interest records by approval fiscal year
# --------------------------------------------------

fy_summary = (
    zero_interest.groupby("ApprovalFY", dropna=False)
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
    )
    .reset_index()
)

fy_summary.to_csv(
    OUTPUT / "10_zero_interest_by_fy.csv",
    index=False
)

print("\nZERO INTEREST BY FISCAL YEAR")
print(fy_summary.to_string(index=False))

# --------------------------------------------------
# 5. Compare zero-interest and positive-interest loans
# --------------------------------------------------

df["InterestGroup"] = "Positive interest"

df.loc[
    df["InitialInterestRate"].eq(0),
    "InterestGroup"
] = "Zero interest"

comparison = (
    df.groupby("InterestGroup")
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
        MedianGrossApproval=("GrossApproval", "median"),
        MedianTermMonths=("TermInMonths", "median"),
    )
    .reset_index()
)

comparison.to_csv(
    OUTPUT / "10_interest_group_comparison.csv",
    index=False
)

print("\nINTEREST GROUP COMPARISON")
print(comparison.to_string(index=False))

print("\nStep 10 completed.")
print("No source or analytical records were modified.")
