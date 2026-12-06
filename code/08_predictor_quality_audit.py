
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/sba_7a_y36_provisional.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

numeric_predictors = [
    "GrossApproval",
    "InitialInterestRate",
    "TermInMonths",
]

categorical_predictors = [
    "RevolverStatus",
    "CollateralInd",
    "BusinessType",
    "BusinessAge",
]

predictors = numeric_predictors + categorical_predictors

# 1. Missingness by research cohort
missing_rows = []

for cohort, group in df.groupby("ResearchCohort"):
    for predictor in predictors:
        missing_rows.append({
            "ResearchCohort": cohort,
            "Predictor": predictor,
            "Records": len(group),
            "Missing": int(group[predictor].isna().sum()),
            "MissingPct": round(
                100 * group[predictor].isna().mean(), 4
            ),
        })

missing_df = pd.DataFrame(missing_rows)
missing_df.to_csv(
    OUTPUT / "08_predictor_missingness_by_cohort.csv",
    index=False
)

print("\nPREDICTOR MISSINGNESS BY COHORT")
print(missing_df.to_string(index=False))

# 2. Numerical predictor distributions
numeric_rows = []

for cohort, group in df.groupby("ResearchCohort"):
    for predictor in numeric_predictors:
        values = pd.to_numeric(
            group[predictor], errors="coerce"
        )

        numeric_rows.append({
            "ResearchCohort": cohort,
            "Predictor": predictor,
            "NonMissing": int(values.notna().sum()),
            "Min": values.min(),
            "Median": values.median(),
            "Mean": values.mean(),
            "Max": values.max(),
            "ZeroCount": int(values.eq(0).sum()),
            "NegativeCount": int(values.lt(0).sum()),
        })

numeric_df = pd.DataFrame(numeric_rows)
numeric_df.to_csv(
    OUTPUT / "08_numeric_predictor_summary.csv",
    index=False
)

print("\nNUMERIC PREDICTOR SUMMARY")
print(numeric_df.to_string(index=False))

# 3. Categorical levels and event counts
category_rows = []

for cohort, group in df.groupby("ResearchCohort"):
    for predictor in categorical_predictors:
        categories = group[predictor].fillna(
            "[MISSING]"
        ).astype(str)

        temp = pd.DataFrame({
            "Category": categories,
            "Y36": group["Y36"],
        })

        summary = (
            temp.groupby("Category")
            .agg(
                Loans=("Y36", "size"),
                Events=("Y36", "sum"),
            )
            .reset_index()
        )

        for _, row in summary.iterrows():
            category_rows.append({
                "ResearchCohort": cohort,
                "Predictor": predictor,
                "Category": row["Category"],
                "Loans": int(row["Loans"]),
                "Events": int(row["Events"]),
                "EventRate": (
                    row["Events"] / row["Loans"]
                    if row["Loans"] else float("nan")
                ),
            })

category_df = pd.DataFrame(category_rows)
category_df.to_csv(
    OUTPUT / "08_categorical_events_by_cohort.csv",
    index=False
)

print("\nCATEGORICAL LEVELS AND EVENTS")
print(category_df.to_string(index=False))

# 4. Check unusual numeric values
unusual = pd.DataFrame({
    "Check": [
        "TermInMonths <= 0",
        "GrossApproval <= 0",
        "InitialInterestRate < 0",
        "InitialInterestRate > 100",
    ],
    "Count": [
        int(
            pd.to_numeric(
                df["TermInMonths"], errors="coerce"
            ).le(0).sum()
        ),
        int(
            pd.to_numeric(
                df["GrossApproval"], errors="coerce"
            ).le(0).sum()
        ),
        int(
            pd.to_numeric(
                df["InitialInterestRate"], errors="coerce"
            ).lt(0).sum()
        ),
        int(
            pd.to_numeric(
                df["InitialInterestRate"], errors="coerce"
            ).gt(100).sum()
        ),
    ],
})

unusual.to_csv(
    OUTPUT / "08_unusual_numeric_values.csv",
    index=False
)

print("\nUNUSUAL NUMERIC VALUES")
print(unusual.to_string(index=False))

print("\nPredictor quality audit completed.")
print("Original and provisional datasets remain unchanged.")
