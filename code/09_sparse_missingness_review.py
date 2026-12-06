
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/sba_7a_y36_provisional.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

df["ApprovalDate"] = pd.to_datetime(
    df["ApprovalDate"], errors="coerce"
)

df["TermInMonths"] = pd.to_numeric(
    df["TermInMonths"], errors="coerce"
)

df["InitialInterestRate"] = pd.to_numeric(
    df["InitialInterestRate"], errors="coerce"
)

# --------------------------------------------------
# 1. Zero-term and zero-interest records
# --------------------------------------------------

flags = {
    "ZeroTerm": df["TermInMonths"].eq(0),
    "ZeroInterest": df["InitialInterestRate"].eq(0),
    "MissingBusinessAge": df["BusinessAge"].isna(),
    "MissingBusinessType": df["BusinessType"].isna(),
}

summary_rows = []

for flag_name, mask in flags.items():
    for cohort, group in df.loc[mask].groupby(
        "ResearchCohort"
    ):
        summary_rows.append({
            "Flag": flag_name,
            "ResearchCohort": cohort,
            "Loans": len(group),
            "Events": int(group["Y36"].sum()),
            "EventRate": group["Y36"].mean(),
        })

flag_summary = pd.DataFrame(summary_rows)

flag_summary.to_csv(
    OUTPUT / "09_flagged_records_by_cohort.csv",
    index=False
)

print("\nFLAGGED RECORDS BY COHORT")
print(flag_summary.to_string(index=False))

# --------------------------------------------------
# 2. Missing BusinessAge by approval fiscal year
# --------------------------------------------------

missing_age = df.loc[
    df["BusinessAge"].isna()
].copy()

fy_summary = (
    missing_age.groupby("ApprovalFY")
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
    )
    .reset_index()
)

fy_summary.to_csv(
    OUTPUT / "09_missing_businessage_by_fy.csv",
    index=False
)

print("\nMISSING BUSINESSAGE BY FISCAL YEAR")
print(fy_summary.to_string(index=False))

# --------------------------------------------------
# 3. Missing BusinessAge by processing method
# --------------------------------------------------

processing_summary = (
    missing_age.groupby(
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
    OUTPUT / "09_missing_businessage_processing.csv",
    index=False
)

print("\nMISSING BUSINESSAGE BY PROCESSING METHOD")
print(processing_summary.to_string(index=False))

# --------------------------------------------------
# 4. Missing BusinessAge by approval month
# --------------------------------------------------

missing_age["ApprovalMonth"] = (
    missing_age["ApprovalDate"].dt.to_period("M").astype(str)
)

month_summary = (
    missing_age.groupby("ApprovalMonth")
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
    )
    .reset_index()
    .sort_values("ApprovalMonth")
)

month_summary.to_csv(
    OUTPUT / "09_missing_businessage_by_month.csv",
    index=False
)

print("\nMISSING BUSINESSAGE BY APPROVAL MONTH")
print(month_summary.to_string(index=False))

# --------------------------------------------------
# 5. Check overlap between unusual-value flags
# --------------------------------------------------

flag_frame = pd.DataFrame(flags)

overlap = (
    flag_frame.sum(axis=1)
    .value_counts()
    .sort_index()
    .rename_axis("NumberOfFlags")
    .reset_index(name="Loans")
)

overlap.to_csv(
    OUTPUT / "09_flag_overlap.csv",
    index=False
)

print("\nFLAG OVERLAP")
print(overlap.to_string(index=False))

print("\nStep 9 completed.")
print("Original and provisional datasets remain unchanged.")
