# Temporal Stability of Credit-Risk Factors in SBA 7(a) Lending

**QM640 — Data Analytics Capstone | Walsh College | 2026**

This repository documents a retrospective study of whether selected loan-approval characteristics are associated with **SBA 7(a) loan charge-off within 36 calendar months of approval** and whether adjusted associations, model discrimination, probability calibration, and illustrative review-screening performance remain stable across approval cohorts.

> **Research scope:** An observed `Y36 = 1` denotes a qualifying charge-off within 36 months, **not any form of loan default**. A non-event does not establish that a loan can never charge off. Results are associations and performance assessments, not causal effects, underwriting decisions, fairness certification, or deployment approval.

## Data source and analytical population

- Official source: [U.S. SBA 7(a) & 504 FOIA data](https://data.sba.gov/dataset/7a-504-foia)
- Source extract used: `FOIA_7a_FY2020_Present_asof_260930.csv` (**as of September 30, 2026**).
- Source table described by Notebook 01: **403,644 rows × 42 columns** before eligibility filtering.
- Final six-predictor analysis: **173,428 loans, 2,869 observed 36-month charge-offs**.
- Fiscal-year splits are chronological, not randomly shuffled.

| Approval cohort | Role | Loans | Y36 charge-offs | Observed rate |
|---|---|---:|---:|---:|
| FY2020 | Logistic-regression development and XGBoost training | 36,374 | 298 | 0.8193% |
| FY2021 | Validation; XGBoost early stopping | 45,097 | 330 | 0.7318% |
| FY2022 | Out-of-time evaluation | 41,735 | 793 | 1.9001% |
| FY2023 | Out-of-time evaluation | 50,222 | 1,448 | 2.8832% |
| **Total** | | **173,428** | **2,869** | **1.6543%** |

The pooled FY2022–FY2023 OOT set contains **91,957 loans, 2,241 events (2.4370%)**. Eligibility criteria and outcome timing rules are implemented in Notebook 01; readers should inspect the original code and audit outputs for boundary conditions rather than infer eligibility solely from the summary table.

## Primary predictors

The final **six source predictors** produce **ten encoded model columns** (plus one logistic-regression intercept):

| Primary modeling column | Meaning |
|---|---|
| `GrossApproval_100k` | Gross approval amount, units of $100,000 |
| `InterestRate_pp` | Initial interest rate, percentage-point units |
| `Revolver_Y` | Revolving-credit indicator |
| `Collateral_Y` | Collateral indicator |
| `BusinessType_Model` | Business type; corporation reference |
| `BusinessAge_Model` | Business age/stage; existing business reference |

**Loan-term provenance and specification revision:** `TermInMonths`/`TermYears` was considered in an earlier seven-predictor model. Exploratory diagnostics identified an unusually strong association between recorded term values and outcomes, and model behavior changed materially when term was included. Because its approval-time provenance and cross-cohort stability in this extract remain **unresolved**, loan term is **precautionarily excluded from the primary six-predictor specification**. This does **not** prove information leakage; original contractual term may be a valid approval-time predictor. Loan term remains in the supplementary term-audit export. The existing exclusion of 15 zero-month-term records was retained as a data-quality eligibility rule.

**Important design limitation:** Some later-cohort results were inspected during six-predictor specification refinement. Consequently, the final OOT results are useful but **must not be represented as fully untouched confirmatory validation**.

## Repository structure and execution order

The notebooks belong in the repository's `code/` directory. Their relative file paths (`../data/` and `../outputs/`) assume that `code/` is the working directory when they are executed. The layout below describes the **intended local research workspace**; large source-data files and generated outputs need not be committed to GitHub.

```text
SBA-7A-Temporal-Stability/
├── README.md
├── requirements.txt
├── code/
│   ├── 01_data_preparation_eda.ipynb
│   ├── 02_rq1_logistic_regression.ipynb
│   ├── 03_rq2_temporal_stability.ipynb
│   └── 04_rq3_rq4_model_performance.ipynb
├── data/
│   ├── raw/
│   │   └── FOIA_7a_FY2020_Present_asof_260930.csv  # local source file
│   └── processed/
│       ├── sba_7a_y36_modeling.csv
│       └── sba_7a_y36_term_sensitivity.csv
├── docs/
└── outputs/
    ├── models/
    └── figures/
```

The original SBA FOIA extract must be obtained from the [official SBA source](https://data.sba.gov/dataset/7a-504-foia) or an existing verified local copy. It is a large input file and should not be assumed to be downloadable from this GitHub repository. Confirm that actual notebook filenames and directories match this tree before publication.

### Environment

The research was developed on a macOS Apple Silicon environment with **Python 3.13.5** and VS Code / Jupyter. The notebooks use pandas, NumPy, SciPy, statsmodels, scikit-learn, XGBoost, Matplotlib and IPython. Exact installed package versions are not asserted here because they have not been independently captured from the running environment.

Typical setup commands (run from the repository root):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
# Install from requirements.txt after checking that it includes the needed dependencies:
python -m pip install -r requirements.txt
# If dependencies are missing, add them to requirements.txt and reinstall
python -m ipykernel install --user --name sba7a-capstone --display-name "SBA 7(a) Capstone"
python -m pip freeze > requirements-lock.txt
```

Open the repository in VS Code, select the virtual-environment kernel, and run the notebooks with `code/` as the working directory (so `../data` and `../outputs` resolve correctly). **Restart the kernel and run each notebook top to bottom** in this order:

1. **Notebook 01:** Load raw SBA data; audit eligibility/outcome; conduct EDA; export the final eight-column modeling CSV and separate term audit.
2. **Notebook 02:** Fit FY2020 six-predictor logistic regression; export coefficient, odds-ratio, confidence-interval, and p-value table used by Notebook 04.
3. **Notebook 03:** Fit cohort-adjusted logistic regression and FY interactions, including Holm-corrected core and supplementary tests.
4. **Notebook 04:** Freeze FY2020 logistic-regression coefficients; train six-predictor XGBoost with FY2021 early stopping; evaluate out-of-time discrimination, bootstraps, fixed review thresholds, equal review capacities, and calibration. The final section includes the **original five absolute risk thresholds** extension; its outputs must be executed and independently checked before being reported as completed.

**Reproducibility status:** The reported RQ1–RQ4 *six-predictor numerical outputs* and principal figures have been checked against notebook execution results. A separate fresh-environment, end-to-end reproducibility run has not been documented. The original absolute-risk-threshold addendum requires execution and verification before its results may be reported as completed.

## Main findings — final six-predictor specification

### RQ1 — Associations (FY2020)

Multivariable logistic regression converged on 36,374 FY2020 loans (298 events); overall model LRT **χ²(10) = 412.47, p < .001**, McFadden pseudo-R² **0.1193**. Examples of adjusted associations: initial interest rate **OR 1.4512 per percentage point**, gross approval **OR 0.7067 per $100,000**, and start-up business category **OR 2.8396 versus established businesses**. Collateral was not statistically significant in FY2020 (p = .1915). These are associations, not causal effects.

### RQ2 — Temporal coefficient stability

Four core predictors showed joint coefficient instability across FY2020–FY2023: **χ²(12) = 86.79, p < .001**. Holm-adjusted Wald tests detected variation for gross approval, interest rate, revolving status, and collateral. A supplementary interaction model identified temporal variation in selected business-age associations. Sparse/zero-event subgroups limit individual category interpretation.

### RQ3 — Predictive generalization

| Evaluation set | LR ROC-AUC | XGB ROC-AUC | LR Average Precision | XGB Average Precision |
|---|---:|---:|---:|---:|
| FY2021 validation | .8103 | .8220 | .0348 | .0404 |
| FY2022 OOT | .7586 | .7664 | .0650 | .0693 |
| FY2023 OOT | .7441 | .7253 | .0743 | .0595 |
| Pooled FY2022–2023 OOT | .7488 | .7497 | .0670 | .0603 |

Validation-to-pooled-OOT ROC-AUC changes:
- **LR:** −.0615, 95% bootstrap CI [−.0855, −.0376].
- **XGB:** −.0723, 95% bootstrap CI [−.0965, −.0481].

Paired OOT XGB−LR ROC-AUC difference **+.0009** (95% CI [−.0035, .0054]) was not statistically distinguished from zero; Average Precision difference **−.0066** (95% CI [−.0104, −.0030]) favored LR. FY2021 was used to tune XGB early stopping, and AUC changes should be interpreted in that light.

### RQ4 — Operational screening and calibration

The fixed **FY2021 95th-percentile predicted-risk cutoffs** were **1.962% LR** and **2.1447% XGB** (model-specific probability thresholds, *not* review capacities). Under those same cutoffs, the share flagged in FY2023 rose to **50.60% LR** and **28.97% XGB**.

With a **fixed top-5% review capacity per fiscal-year cohort**, FY2023 sensitivity was **18.37% LR** and **13.54% XGB**. Those are retrospective ranking comparisons, not prospective queue experiments.

Temporal **calibration relationships changed** in both models: logistic regression **χ²(4) = 140.37, p < .001**; XGBoost **χ²(4) = 69.44, p < .001**. Comparing their separate chi-square values does not establish which model drifted more.

**Protocol-alignment extension:** The earlier synopsis specified *absolute predicted-risk cutoffs* of **0.5%, 1%, 2%, 5%, and 10%**. The final Notebook 04 now contains an addendum to calculate classification metrics, Wilson 95% CIs, and exploratory Holm-adjusted independent-cohort comparisons at those exact cutoffs. Its outputs must be run and checked before declaring the original RQ4 fully addressed. The calibration LRT is complementary, not a substitute.

## Statistical and operational limitations

- Source events are **36-month charge-offs**, not all defaults or lifetime loan losses.
- Results are observational and do **not** establish causal effects.
- Bootstraps and regression tests primarily assume loan-level independence; lender-level clustering and model-refitting uncertainty are not incorporated.
- Some business-age and partnership strata are extremely sparse, including zero-event years.
- Charge-off prevalence changes substantially by fiscal year; AP, Brier score, log loss, and predictive values are influenced by prevalence.
- Screening metrics are retrospective; fixed model-specific cutoffs are not equivalent to a fixed review budget.
- No lender-specific loss amounts, cost function, model fairness evaluation, capital impacts, or policy optimization was established.
- This public administrative dataset may not generalize to other commercial lending contexts.
- The original synopsis described an earlier source snapshot and different analytic sample; the final report should document and reconcile the revision.
- The six-predictor primary model was specified after some exploratory OOT inspection.
- Cohort-level calibration intercept/slope confidence intervals and LRTs rely on conventional independent-loan assumptions.

## Citation, governance, and appropriate use

Official data: U.S. Small Business Administration, [7(a) & 504 FOIA](https://data.sba.gov/dataset/7a-504-foia).

Model risk and monitoring considerations are discussed in the context of the **April 2026 revised U.S. interagency model-risk-management guidance** [Federal Reserve SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm), which **superseded the 2011 SR 11-7 guidance**, and [NIST AI RMF 1.0](https://doi.org/10.6028/NIST.AI.100-1). These are governance context, not evidence that an institution's lending system meets supervisory requirements.

**Submission note:** Confirm final RQ wording and protocol changes with the course mentor. Verify the original risk-threshold addendum outputs, record dependency versions, and document a clean four-notebook execution before describing the pipeline as independently reproducible.
