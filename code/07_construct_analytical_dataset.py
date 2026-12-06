
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/FOIA_7a_FY2020_Present_asof_260930.csv"
PROCESSED = ROOT / "data/processed"
TABLES = ROOT / "outputs/tables"

PROCESSED.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

for col in [
    "ApprovalDate",
    "FirstDisbursementDate",
    "ChargeOffDate",
    "PaidInFullDate",
]:
    df[col] = pd.to_datetime(df[col], errors="coerce")

cutoff = pd.Timestamp("2026-09-30")

df["MaturityDate"] = (
    df["ApprovalDate"] + pd.DateOffset(months=36)
)

df["LoanStatus"] = (
    df["LoanStatus"]
    .astype("string")
    .str.strip()
    .str.upper()
)

flow = []

def record_step(name, data):
    flow.append({
        "Step": name,
        "RemainingRecords": len(data)
    })

record_step("Original SBA extract", df)

# Restrict to FY2020-FY2023
fy = pd.to_numeric(df["ApprovalFY"], errors="coerce")

df = df.loc[fy.between(2020, 2023)].copy()
record_step("FY2020-FY2023 approvals", df)

# Require 36-month observation window
df = df.loc[
    df["ApprovalDate"].notna()
    & (df["MaturityDate"] <= cutoff)
].copy()
record_step("Complete 36-month follow-up", df)

# Restrict to candidate funded-loan statuses
df = df.loc[
    df["LoanStatus"].isin(["EXEMPT", "P I F", "CHGOFF"])
].copy()
record_step("Eligible loan statuses", df)

# Require first disbursement within 36 months of approval
df = df.loc[
    df["FirstDisbursementDate"].notna()
    & (df["FirstDisbursementDate"] >= df["ApprovalDate"])
    & (df["FirstDisbursementDate"] <= df["MaturityDate"])
].copy()
record_step("Valid disbursement within 36 months", df)

# Exclude charge-offs with missing or future-dated event dates
invalid_chargeoff = (
    df["LoanStatus"].eq("CHGOFF")
    & (
        df["ChargeOffDate"].isna()
        | (df["ChargeOffDate"] > cutoff)
        | (df["ChargeOffDate"] < df["ApprovalDate"])
    )
)

df = df.loc[~invalid_chargeoff].copy()
record_step("Determinate charge-off dates", df)

# Construct outcome
df["Y36"] = (
    df["LoanStatus"].eq("CHGOFF")
    & df["ChargeOffDate"].notna()
    & (df["ChargeOffDate"] >= df["ApprovalDate"])
    & (df["ChargeOffDate"] <= df["MaturityDate"])
    & (df["ChargeOffDate"] <= cutoff)
).astype(int)

# Assign research cohorts
df["ResearchCohort"] = df["ApprovalFY"].map({
    2020: "FY2020_Development",
    2021: "FY2021_Validation",
    2022: "FY2022_2023_OOT",
    2023: "FY2022_2023_OOT",
})

# Save sample flow
flow_df = pd.DataFrame(flow)
flow_df["ExcludedAtStep"] = (
    flow_df["RemainingRecords"]
    .shift(1)
    .sub(flow_df["RemainingRecords"])
)

flow_df.to_csv(
    TABLES / "07_sample_flow.csv",
    index=False
)

# Summarize events by cohort
cohort_summary = (
    df.groupby("ResearchCohort", dropna=False)
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
        EventRate=("Y36", "mean"),
    )
    .reset_index()
)

cohort_summary.to_csv(
    TABLES / "07_cohort_event_summary.csv",
    index=False
)

# Save provisional analytical dataset
df.to_csv(
    PROCESSED / "sba_7a_y36_provisional.csv",
    index=False
)

print("\nSAMPLE FLOW")
print(flow_df.to_string(index=False))

print("\nCOHORT EVENT SUMMARY")
print(cohort_summary.to_string(index=False))

print("\nTOTAL ANALYTICAL RECORDS:", len(df))
print("TOTAL 36-MONTH EVENTS:", int(df["Y36"].sum()))

print("\nProvisional dataset created.")
print("Original SBA extract remains unchanged.")
