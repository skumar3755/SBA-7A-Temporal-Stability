
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import qr

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/sba_7a_y36_modeling_v1.csv"
OUTPUT = ROOT / "outputs/tables"
OUTPUT.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(SOURCE, low_memory=False)

COHORTS = [
    "FY2020_Development",
    "FY2021_Validation",
    "FY2022_2023_OOT",
]

AGE_LEVELS = [
    "Existing or more than 2 years old",
    "New Business or 2 years or less",
    "Startup, Loan Funds will Open Business",
    "Change of Ownership",
    "Unanswered",
    "[MISSING]",
]

TYPE_LEVELS = [
    "CORPORATION",
    "INDIVIDUAL",
    "PARTNERSHIP",
]

NUMERIC = [
    "GrossApproval_100k",
    "InterestRate_pp",
    "TermYears",
]

BINARY = [
    "Revolver_Y",
    "Collateral_Y",
]

assert len(df) == 173491
assert int(df["Y36"].sum()) == 2869

# CSV files do not preserve pandas categorical metadata.
# Reconstruct categories and their reference levels.
df["BusinessType_Model"] = pd.Categorical(
    df["BusinessType_Model"],
    categories=TYPE_LEVELS,
)

df["BusinessAge_Model"] = pd.Categorical(
    df["BusinessAge_Model"].fillna("[MISSING]"),
    categories=AGE_LEVELS,
)

# --------------------------------------------------
# 1. Build one consistent predictor matrix
# --------------------------------------------------

continuous = df[NUMERIC].apply(
    pd.to_numeric, errors="coerce"
)

binary = df[BINARY].apply(
    pd.to_numeric, errors="coerce"
)

business_type = pd.get_dummies(
    df["BusinessType_Model"],
    prefix="BusinessType",
    drop_first=True,
    dtype=float,
)

business_age = pd.get_dummies(
    df["BusinessAge_Model"],
    prefix="BusinessAge",
    drop_first=True,
    dtype=float,
)

X = pd.concat(
    [continuous, binary, business_type, business_age],
    axis=1,
)

assert not X.isna().any().any(), (
    "Missing predictor values detected"
)

print("\nDESIGN MATRIX")
print("Rows:", len(X))
print("Predictor columns:", X.shape[1])
print("Predictor names:")
for name in X.columns:
    print(" -", name)

# --------------------------------------------------
# 2. Matrix rank by cohort
# --------------------------------------------------
# Scale continuous variables for numerical stability.
# Pivoted QR identifies independent columns.
# Zero-variance columns are reported separately.

rank_rows = []
problem_rows = []

for cohort in COHORTS:
    mask = df["ResearchCohort"].eq(cohort)
    group = X.loc[mask].copy()

    # Include intercept.
    matrix = group.to_numpy(dtype=float)

    means = matrix.mean(axis=0)
    scales = matrix.std(axis=0)

    zero_variance = scales == 0
    safe_scales = np.where(zero_variance, 1, scales)

    scaled = (matrix - means) / safe_scales

    # Keep the intercept separate.
    design = np.column_stack([
        np.ones(len(group)),
        scaled,
    ])

    _, r, pivots = qr(
        design,
        mode="economic",
        pivoting=True,
        check_finite=True,
    )

    diagonal = np.abs(np.diag(r))
    tolerance = (
        max(design.shape)
        * np.finfo(float).eps
        * diagonal.max()
    )

    rank = int((diagonal > tolerance).sum())
    expected = design.shape[1]

    rank_rows.append({
        "ResearchCohort": cohort,
        "Loans": len(group),
        "Events": int(df.loc[mask, "Y36"].sum()),
        "ColumnsIncludingIntercept": expected,
        "MatrixRank": rank,
        "RankDeficiency": expected - rank,
    })

    for column, is_zero in zip(
        group.columns, zero_variance
    ):
        if is_zero:
            problem_rows.append({
                "ResearchCohort": cohort,
                "Predictor": column,
                "Issue": "Zero variance",
            })

    dependent_positions = pivots[rank:]

    for position in dependent_positions:
        name = (
            "Intercept"
            if position == 0
            else group.columns[position - 1]
        )

        problem_rows.append({
            "ResearchCohort": cohort,
            "Predictor": name,
            "Issue": "Rank-dependent column",
        })

rank_df = pd.DataFrame(rank_rows)

rank_df.to_csv(
    OUTPUT / "12_matrix_rank_by_cohort.csv",
    index=False,
)

print("\nMATRIX RANK BY COHORT")
print(rank_df.to_string(index=False))

problems_df = pd.DataFrame(
    problem_rows,
    columns=["ResearchCohort", "Predictor", "Issue"],
)

problems_df.to_csv(
    OUTPUT / "12_design_matrix_problems.csv",
    index=False,
)

print("\nDESIGN MATRIX PROBLEMS")
if problems_df.empty:
    print("None detected")
else:
    print(problems_df.to_string(index=False))

# --------------------------------------------------
# 3. Continuous predictor correlations
# --------------------------------------------------

correlation = X[NUMERIC].corr()

correlation.to_csv(
    OUTPUT / "12_continuous_correlations.csv"
)

print("\nCONTINUOUS PREDICTOR CORRELATIONS")
print(correlation.to_string())

# --------------------------------------------------
# 4. Sparse categories by cohort
# --------------------------------------------------

sparse_rows = []

for cohort in COHORTS:
    group = df.loc[
        df["ResearchCohort"].eq(cohort)
    ]

    for variable in [
        "BusinessType_Model",
        "BusinessAge_Model",
    ]:
        summary = (
            group.groupby(
                variable,
                observed=False,
                dropna=False,
            )["Y36"]
            .agg(["size", "sum"])
        )

        for category, row in summary.iterrows():
            loans = int(row["size"])
            events = int(row["sum"])

            sparse_rows.append({
                "ResearchCohort": cohort,
                "Variable": variable,
                "Category": str(category),
                "Loans": loans,
                "Events": events,
                "NonEvents": loans - events,
                "FewerThan5Events": events < 5,
                "NoObservations": loans == 0,
            })

sparse_df = pd.DataFrame(sparse_rows)

sparse_df.to_csv(
    OUTPUT / "12_sparse_categories.csv",
    index=False,
)

print("\nSPARSE CATEGORIES: FEWER THAN 5 EVENTS")
print(
    sparse_df.loc[
        sparse_df["FewerThan5Events"]
    ].to_string(index=False)
)

# --------------------------------------------------
# 5. Overall predictor variability
# --------------------------------------------------

variability = pd.DataFrame({
    "Predictor": X.columns,
    "UniqueValues": [
        X[col].nunique() for col in X.columns
    ],
    "StandardDeviation": [
        X[col].std() for col in X.columns
    ],
})

variability.to_csv(
    OUTPUT / "12_predictor_variability.csv",
    index=False,
)

print("\nPREDICTOR VARIABILITY")
print(variability.to_string(index=False))

print("\nStep 12 completed.")
print("No regression model has been fitted.")
print("The modeling dataset remains unchanged.")
