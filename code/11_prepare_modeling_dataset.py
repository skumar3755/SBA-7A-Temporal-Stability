
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/sba_7a_y36_provisional.csv"
PROCESSED = ROOT / "data/processed"
TABLES = ROOT / "outputs/tables"

PROCESSED.mkdir(parents=True, exist_ok=True)
TABLES.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

# --------------------------------------------------
# 1. Verify the provisional dataset
# --------------------------------------------------

assert len(df) == 173510, "Unexpected provisional sample size"
assert int(df["Y36"].sum()) == 2870, "Unexpected event count"
assert df["Y36"].isin([0, 1]).all(), "Invalid outcome values"

print("\nPROVISIONAL DATASET")
print("Loans:", len(df))
print("Events:", int(df["Y36"].sum()))

# --------------------------------------------------
# 2. Apply documented exclusions
# --------------------------------------------------

df["TermInMonths"] = pd.to_numeric(
    df["TermInMonths"], errors="coerce"
)

df["GrossApproval"] = pd.to_numeric(
    df["GrossApproval"], errors="coerce"
)

df["InitialInterestRate"] = pd.to_numeric(
    df["InitialInterestRate"], errors="coerce"
)

flow = [{
    "Step": "Provisional eligible dataset",
    "RemainingLoans": len(df),
    "RemainingEvents": int(df["Y36"].sum()),
}]

df = df.loc[
    df["TermInMonths"].notna()
    & (df["TermInMonths"] > 0)
].copy()

flow.append({
    "Step": "Exclude invalid loan terms",
    "RemainingLoans": len(df),
    "RemainingEvents": int(df["Y36"].sum()),
})

df = df.loc[
    df["BusinessType"].notna()
].copy()

flow.append({
    "Step": "Exclude missing BusinessType",
    "RemainingLoans": len(df),
    "RemainingEvents": int(df["Y36"].sum()),
})

# --------------------------------------------------
# 3. Construct model predictors
# --------------------------------------------------

# Gross approval measured in $100,000 units
df["GrossApproval_100k"] = (
    df["GrossApproval"] / 100000
)

# Interest rate measured in percentage points
df["InterestRate_pp"] = df["InitialInterestRate"]

# Loan term measured in years
df["TermYears"] = df["TermInMonths"] / 12

# Binary indicators
df["Revolver_Y"] = (
    df["RevolverStatus"].astype(str).str.strip() == "Y"
).astype(int)

df["Collateral_Y"] = (
    df["CollateralInd"].astype(str).str.strip() == "Y"
).astype(int)

# BusinessType: CORPORATION is reference
df["BusinessType_Model"] = pd.Categorical(
    df["BusinessType"],
    categories=[
        "CORPORATION",
        "INDIVIDUAL",
        "PARTNERSHIP",
    ],
)

# Preserve actual missing BusinessAge separately
df["BusinessAge_Model"] = (
    df["BusinessAge"].fillna("[MISSING]")
)

age_categories = [
    "Existing or more than 2 years old",
    "New Business or 2 years or less",
    "Startup, Loan Funds will Open Business",
    "Change of Ownership",
    "Unanswered",
    "[MISSING]",
]

df["BusinessAge_Model"] = pd.Categorical(
    df["BusinessAge_Model"],
    categories=age_categories,
)

# --------------------------------------------------
# 4. Verify predictor values
# --------------------------------------------------

required = [
    "GrossApproval_100k",
    "InterestRate_pp",
    "TermYears",
    "Revolver_Y",
    "Collateral_Y",
    "BusinessType_Model",
    "BusinessAge_Model",
    "ResearchCohort",
    "Y36",
]

assert not df[required].isna().any().any(), (
    "Unexpected missing modeling values"
)

# --------------------------------------------------
# 5. Save cohort summary
# --------------------------------------------------

cohort_summary = (
    df.groupby("ResearchCohort")
    .agg(
        Loans=("Y36", "size"),
        Events=("Y36", "sum"),
        EventRate=("Y36", "mean"),
    )
    .reset_index()
)

cohort_summary.to_csv(
    TABLES / "11_modeling_cohort_summary.csv",
    index=False
)

# --------------------------------------------------
# 6. Save exclusion log
# --------------------------------------------------

flow_df = pd.DataFrame(flow)

flow_df["ExcludedLoans"] = (
    flow_df["RemainingLoans"]
    .shift(1)
    .sub(flow_df["RemainingLoans"])
)

flow_df["ExcludedEvents"] = (
    flow_df["RemainingEvents"]
    .shift(1)
    .sub(flow_df["RemainingEvents"])
)

flow_df.to_csv(
    TABLES / "11_modeling_exclusion_log.csv",
    index=False
)

# --------------------------------------------------
# 7. Save predictor dictionary
# --------------------------------------------------

dictionary = pd.DataFrame([
    ["GrossApproval_100k", "Continuous",
     "Gross approval / 100000", "None"],
    ["InterestRate_pp", "Continuous",
     "Initial interest rate, percentage points",
     "Zero retained provisionally"],
    ["TermYears", "Continuous",
     "Loan term / 12", "Zero terms excluded"],
    ["Revolver_Y", "Binary",
     "Y=1, N=0", "N"],
    ["Collateral_Y", "Binary",
     "Y=1, N=0", "N"],
    ["BusinessType_Model", "Categorical",
     "Three business types", "CORPORATION"],
    ["BusinessAge_Model", "Categorical",
     "Five source categories plus missing",
     "Existing or more than 2 years old"],
], columns=[
    "Variable", "Measurement", "Coding", "ReferenceOrRule"
])

dictionary.to_csv(
    TABLES / "11_predictor_dictionary.csv",
    index=False
)

# --------------------------------------------------
# 8. Save modeling dataset
# --------------------------------------------------

destination = (
    PROCESSED / "sba_7a_y36_modeling_v1.csv"
)

df.to_csv(destination, index=False)

print("\nMODELING EXCLUSION LOG")
print(flow_df.to_string(index=False))

print("\nFINAL MODELING COHORT SUMMARY")
print(cohort_summary.to_string(index=False))

print("\nTOTAL MODELING LOANS:", len(df))
print("TOTAL MODELING EVENTS:", int(df["Y36"].sum()))

print("\nSaved:", destination)
print("Original and provisional datasets remain unchanged.")
