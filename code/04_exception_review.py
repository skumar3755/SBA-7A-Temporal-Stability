
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2020_Present_asof_260930.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

date_columns = [
    "AsOfDate",
    "ApprovalDate",
    "FirstDisbursementDate",
    "ChargeOffDate",
    "PaidInFullDate",
]

for col in date_columns:
    df[col] = pd.to_datetime(df[col], errors="coerce")

cutoff = pd.Timestamp("2026-09-30")
maturity = df["ApprovalDate"] + pd.DateOffset(months=36)

mature = df.loc[
    df["ApprovalDate"].notna() & (maturity <= cutoff)
].copy()

status = mature["LoanStatus"].astype("string").str.strip().str.upper()

flags = pd.DataFrame(index=mature.index)

flags["ChargeOffAfterSnapshot"] = (
    mature["ChargeOffDate"].notna()
    & (mature["ChargeOffDate"] > cutoff)
)

flags["CHGOFFMissingDate"] = (
    status.eq("CHGOFF")
    & mature["ChargeOffDate"].isna()
)

flags["EXEMPTWithPIFDate"] = (
    status.eq("EXEMPT")
    & mature["PaidInFullDate"].notna()
)

flags["DisbursementBeforeApproval"] = (
    mature["FirstDisbursementDate"].notna()
    & (
        mature["FirstDisbursementDate"]
        < mature["ApprovalDate"]
    )
)

flags["EXEMPTPIFMissingDisbursement"] = (
    status.isin(["EXEMPT", "P I F"])
    & mature["FirstDisbursementDate"].isna()
)

# Count overlapping flags without exposing borrower details.
summary = pd.DataFrame({
    "Flag": flags.columns,
    "Count": flags.sum().astype(int).values
})

summary.to_csv(
    OUTPUT / "04_exception_flag_counts.csv",
    index=False
)

mature["ExceptionFlagCount"] = flags.sum(axis=1)

overlap = (
    mature["ExceptionFlagCount"]
    .value_counts()
    .sort_index()
    .rename_axis("NumberOfFlags")
    .reset_index(name="Records")
)

overlap.to_csv(
    OUTPUT / "04_exception_overlap.csv",
    index=False
)

print("\nEXCEPTION FLAG COUNTS")
print(summary.to_string(index=False))

print("\nEXCEPTION OVERLAP")
print(overlap.to_string(index=False))

print("\nUNIQUE RECORDS WITH ANY FLAG")
print(int(flags.any(axis=1).sum()))

print("\nException review completed.")
