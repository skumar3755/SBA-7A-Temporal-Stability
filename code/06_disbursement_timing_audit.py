
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2020_Present_asof_260930.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

for col in [
    "ApprovalDate",
    "FirstDisbursementDate",
    "ChargeOffDate",
    "AsOfDate",
]:
    df[col] = pd.to_datetime(df[col], errors="coerce")

cutoff = pd.Timestamp("2026-09-30")

df["MaturityDate"] = (
    df["ApprovalDate"] + pd.DateOffset(months=36)
)

# Loans with complete 36-month calendar follow-up
mature = df.loc[
    df["ApprovalDate"].notna()
    & (df["MaturityDate"] <= cutoff)
].copy()

status = (
    mature["LoanStatus"]
    .astype("string")
    .str.strip()
    .str.upper()
)

# Candidate funded-loan statuses
candidate = mature.loc[
    status.isin(["EXEMPT", "P I F", "CHGOFF"])
].copy()

approval = candidate["ApprovalDate"]
disbursement = candidate["FirstDisbursementDate"]
maturity = candidate["MaturityDate"]

# Mutually exclusive disbursement categories
candidate["DisbursementTiming"] = "Unclassified"

candidate.loc[
    disbursement.isna(),
    "DisbursementTiming"
] = "Missing disbursement date"

candidate.loc[
    disbursement.notna()
    & (disbursement < approval),
    "DisbursementTiming"
] = "Before approval"

candidate.loc[
    disbursement.notna()
    & (disbursement >= approval)
    & (disbursement <= maturity),
    "DisbursementTiming"
] = "Within 36 months of approval"

candidate.loc[
    disbursement.notna()
    & (disbursement > maturity)
    & (disbursement <= cutoff),
    "DisbursementTiming"
] = "After 36 months, by snapshot"

candidate.loc[
    disbursement.notna()
    & (disbursement > cutoff),
    "DisbursementTiming"
] = "After snapshot"

# Summary by status and timing
summary = (
    candidate.groupby(
        ["LoanStatus", "DisbursementTiming"],
        dropna=False
    )
    .size()
    .reset_index(name="Count")
)

summary.to_csv(
    OUTPUT / "06_disbursement_timing_by_status.csv",
    index=False
)

print("\nDISBURSEMENT TIMING BY LOAN STATUS")
print(summary.to_string(index=False))

# Count disbursement timing categories
totals = (
    candidate["DisbursementTiming"]
    .value_counts(dropna=False)
    .rename_axis("DisbursementTiming")
    .reset_index(name="Count")
)

totals.to_csv(
    OUTPUT / "06_disbursement_timing_totals.csv",
    index=False
)

print("\nDISBURSEMENT TIMING TOTALS")
print(totals.to_string(index=False))

# Event consistency:
# A charge-off should not precede recorded first disbursement.
event_before_disbursement = (
    candidate["ChargeOffDate"].notna()
    & disbursement.notna()
    & (candidate["ChargeOffDate"] < disbursement)
)

print("\nADDITIONAL CONSISTENCY CHECK")
print(
    "Charge-off before first disbursement:",
    int(event_before_disbursement.sum())
)

print("\nCandidate records:", len(candidate))
print("Disbursement timing audit completed.")
print("Original source file remains unchanged.")
