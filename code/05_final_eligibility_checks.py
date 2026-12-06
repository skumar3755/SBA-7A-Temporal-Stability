
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2020_Present_asof_260930.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

for col in [
    "AsOfDate", "ApprovalDate",
    "ChargeOffDate", "FirstDisbursementDate"
]:
    df[col] = pd.to_datetime(df[col], errors="coerce")

cutoff = pd.Timestamp("2026-09-30")
maturity = df["ApprovalDate"] + pd.DateOffset(months=36)

# Date-mature records only
mature = df.loc[
    df["ApprovalDate"].notna()
    & (maturity <= cutoff)
].copy()

mature["MaturityDate"] = (
    mature["ApprovalDate"] + pd.DateOffset(months=36)
)

status = mature["LoanStatus"].astype("string").str.strip().str.upper()

# Check post-snapshot charge-off dates
future = mature.loc[
    mature["ChargeOffDate"] > cutoff
].copy()

future["TimingRelativeTo36Months"] = "After 36 months"
future.loc[
    future["ChargeOffDate"] <= future["MaturityDate"],
    "TimingRelativeTo36Months"
] = "Within 36 months"

future_summary = (
    future.groupby(
        ["LoanStatus", "TimingRelativeTo36Months"],
        dropna=False
    )
    .size()
    .reset_index(name="Count")
)

print("\nPOST-SNAPSHOT CHARGE-OFF DATE SUMMARY")
print(future_summary.to_string(index=False))

future_summary.to_csv(
    OUTPUT / "05_post_snapshot_chargeoffs.csv",
    index=False
)

# Verify fiscal-year assignment
expected_fy = (
    mature["ApprovalDate"].dt.year
    + (mature["ApprovalDate"].dt.month >= 10).astype(int)
)

reported_fy = pd.to_numeric(
    mature["ApprovalFY"], errors="coerce"
)

fy_mismatch = (
    expected_fy.ne(reported_fy)
    | reported_fy.isna()
)

print("\nFISCAL YEAR VERIFICATION")
print(f"FY mismatches: {int(fy_mismatch.sum()):,}")

# Inspect selected predictor values
candidate = mature.loc[
    status.isin(["EXEMPT", "P I F", "CHGOFF"])
].copy()

term = pd.to_numeric(
    candidate["TermInMonths"], errors="coerce"
)

gross = pd.to_numeric(
    candidate["GrossApproval"], errors="coerce"
)

interest = pd.to_numeric(
    candidate["InitialInterestRate"], errors="coerce"
)

predictor_checks = {
    "Candidate records": len(candidate),
    "Zero loan term": int(term.eq(0).sum()),
    "Negative loan term": int(term.lt(0).sum()),
    "Missing loan term": int(term.isna().sum()),
    "Nonpositive gross approval": int(gross.le(0).sum()),
    "Missing gross approval": int(gross.isna().sum()),
    "Missing initial interest rate": int(interest.isna().sum()),
    "Missing BusinessType": int(
        candidate["BusinessType"].isna().sum()
    ),
    "Missing BusinessAge": int(
        candidate["BusinessAge"].isna().sum()
    ),
}

predictor_summary = pd.DataFrame(
    predictor_checks.items(),
    columns=["Check", "Count"]
)

print("\nPREDICTOR ELIGIBILITY CHECKS")
print(predictor_summary.to_string(index=False))

predictor_summary.to_csv(
    OUTPUT / "05_predictor_eligibility_checks.csv",
    index=False
)

# Show categorical values and frequencies
for col in [
    "RevolverStatus", "CollateralInd",
    "BusinessType", "BusinessAge"
]:
    print(f"\n{col} VALUE COUNTS")
    print(candidate[col].value_counts(dropna=False).to_string())

    candidate[col].value_counts(
        dropna=False
    ).rename_axis(col).reset_index(
        name="Count"
    ).to_csv(
        OUTPUT / f"05_{col}_categories.csv",
        index=False
    )

print("\nFinal eligibility checks completed.")
print("Original source file remains unchanged.")
