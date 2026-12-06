
from pathlib import Path
from numpy import char
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2020_Present_asof_260930.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

# Parse dates without changing the original CSV
for column in [
    "AsOfDate",
    "ApprovalDate",
    "FirstDisbursementDate",
    "ChargeOffDate",
    "PaidInFullDate",
]:
    df[column] = pd.to_datetime(df[column], errors="coerce")

# Verify the snapshot date
print("\nSNAPSHOT DATE")
print(df["AsOfDate"].value_counts(dropna=False))

# Calendar-month maturity rule
cutoff = pd.Timestamp("2026-09-30")
maturity_date = df["ApprovalDate"] + pd.DateOffset(months=36)

df["Full36MonthFollowUp"] = (
    df["ApprovalDate"].notna()
    & (maturity_date <= cutoff)
)

print("\nMATURITY SUMMARY")
print(df["Full36MonthFollowUp"].value_counts(dropna=False))

# Source status distribution
print("\nALL LOAN STATUSES")
print(df["LoanStatus"].value_counts(dropna=False))

# Mature records only
mature = df.loc[df["Full36MonthFollowUp"]].copy()

print("\nMATURE LOAN STATUSES")
print(mature["LoanStatus"].value_counts(dropna=False))

# Approval fiscal year summary
print("\nMATURE RECORDS BY APPROVAL FY")
print(
    mature.groupby("ApprovalFY", dropna=False)
    .size()
    .to_string()
)

# Charge-off timing audit
chargeoff = mature.loc[
    mature["LoanStatus"].astype("string").str.upper().eq("CHGOFF")
].copy()

chargeoff["ChargeOffTiming"] = "Within 36 months"
chargeoff.loc[
    chargeoff["ChargeOffDate"].isna(),
    "ChargeOffTiming"
] = "Missing charge-off date"
chargeoff.loc[
    chargeoff["ChargeOffDate"] < chargeoff["ApprovalDate"],
    "ChargeOffTiming"
] = "Before approval"
chargeoff.loc[
    chargeoff["ChargeOffDate"] > (
        chargeoff["ApprovalDate"] + pd.DateOffset(months=36)
    ),
    "ChargeOffTiming"
] = "After 36 months"

print("\nCHGOFF TIMING SUMMARY")
print(chargeoff["ChargeOffTiming"].value_counts(dropna=False))

# Save aggregate audit tables
mature["LoanStatus"].value_counts(dropna=False).rename_axis(
    "LoanStatus"
).reset_index(name="Count").to_csv(
    OUTPUT / "02_mature_status_summary.csv",
    index=False
)

mature.groupby(
    ["ApprovalFY", "LoanStatus"],
    dropna=False
).size().reset_index(name="Count").to_csv(
    OUTPUT / "02_mature_cohort_status.csv",
    index=False
)


#char goff_placeholder
