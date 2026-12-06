
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2020_Present_asof_260930.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

date_cols = [
    "AsOfDate",
    "ApprovalDate",
    "FirstDisbursementDate",
    "ChargeOffDate",
    "PaidInFullDate",
]

for col in date_cols:
    df[col] = pd.to_datetime(df[col], errors="coerce")

cutoff = pd.Timestamp("2026-09-30")

# Restrict the audit to loans with 36 months of follow-up.
maturity = df["ApprovalDate"] + pd.DateOffset(months=36)
mature = df.loc[
    df["ApprovalDate"].notna() & (maturity <= cutoff)
].copy()

status = mature["LoanStatus"].astype("string").str.strip().str.upper()
chargeoff_date = mature["ChargeOffDate"]
approval_date = mature["ApprovalDate"]
pif_date = mature["PaidInFullDate"]
disbursement_date = mature["FirstDisbursementDate"]

checks = {
    "Mature records": pd.Series(True, index=mature.index),
    "Charge-off date before approval":
        chargeoff_date.notna() & (chargeoff_date < approval_date),
    "Charge-off date after snapshot":
        chargeoff_date.notna() & (chargeoff_date > cutoff),
    "CHGOFF with missing charge-off date":
        status.eq("CHGOFF") & chargeoff_date.isna(),
    "Non-CHGOFF with charge-off date":
        status.ne("CHGOFF") & chargeoff_date.notna(),
    "Non-CHGOFF with positive charge-off amount":
        status.ne("CHGOFF")
        & (pd.to_numeric(
            mature["GrossChargeOffAmount"], errors="coerce"
        ).fillna(0) > 0),
    "Paid-in-full date before approval":
        pif_date.notna() & (pif_date < approval_date),
    "P I F with missing paid-in-full date":
        status.eq("P I F") & pif_date.isna(),
    "EXEMPT with paid-in-full date":
        status.eq("EXEMPT") & pif_date.notna(),
    "First disbursement before approval":
        disbursement_date.notna()
        & (disbursement_date < approval_date),
    "EXEMPT or P I F without disbursement date":
        status.isin(["EXEMPT", "P I F"])
        & disbursement_date.isna(),
    "CHGOFF without disbursement date":
        status.eq("CHGOFF") & disbursement_date.isna(),
}

summary = pd.DataFrame([
    {
        "Check": name,
        "Count": int(mask.sum())
    }
    for name, mask in checks.items()
])

summary.to_csv(
    OUTPUT / "03_outcome_consistency_summary.csv",
    index=False
)

print("\nOUTCOME CONSISTENCY AUDIT")
print(summary.to_string(index=False))

# Cross-tabulate statuses and charge-off timing.
mature["ChargeOffTiming"] = "No charge-off date"

has_date = chargeoff_date.notna()
within_36 = (
    has_date
    & (chargeoff_date >= approval_date)
    & (chargeoff_date <= maturity.loc[mature.index])
)

mature.loc[within_36, "ChargeOffTiming"] = "Within 36 months"
mature.loc[
    has_date & (chargeoff_date > maturity.loc[mature.index]),
    "ChargeOffTiming"
] = "After 36 months"
mature.loc[
    has_date & (chargeoff_date < approval_date),
    "ChargeOffTiming"
] = "Before approval"

status_timing = pd.crosstab(
    mature["LoanStatus"],
    mature["ChargeOffTiming"],
    dropna=False
)

status_timing.to_csv(
    OUTPUT / "03_status_chargeoff_timing.csv"
)

print("\nSTATUS BY CHARGE-OFF TIMING")
print(status_timing.to_string())

print("\nAudit completed. Original CSV remains unchanged.")
