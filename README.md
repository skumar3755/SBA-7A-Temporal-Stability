# Temporal Stability of Approval Credit Risk Factors in SBA 7(a) Lending

**QM640: Data Analytics Capstone | Walsh College | 2026–27**

This repository contains the Python/Jupyter research workflow supporting the QM640 final report, *Temporal Stability of Approval Credit Risk Factors in SBA 7(a) Lending*. The study examines whether selected characteristics recorded at loan approval are associated with **charge-off within 36 calendar months** and whether those associations and the performance of credit-risk prediction models change across SBA 7(a) lending cohorts.

The research is **retrospective, quantitative, and observational**. Its results support model-validation and monitoring discussions; they do not establish causality or authorize automated lending decisions.

## Research objectives and questions

The study addresses four research questions:

1. **RQ1 — Risk-factor associations:** Which selected approval-time characteristics are significantly associated with 36-month charge-off risk among FY2020 loans after adjustment for the other predictors?
2. **RQ2 — Temporal stability of associations:** Do adjusted associations differ across the FY2020–FY2023 approval cohorts?
3. **RQ3 — Predictive discrimination:** Does the ROC-AUC of FY2020-trained logistic regression and XGBoost models change between FY2021 validation and pooled FY2022–FY2023 out-of-time evaluation?
4. **RQ4 — Classification stability:** Do sensitivity, specificity, and precision change across those evaluation periods at prespecified predicted-risk thresholds?

All four corresponding null hypotheses were rejected at the **5% significance level** under the stated statistical tests. Rejection indicates evidence of the specified association or temporal difference, not causation or operational model suitability.

## Data source and analytical sample

- **Source:** [U.S. Small Business Administration (SBA), 7(a) & 504 FOIA data](https://data.sba.gov/dataset/7a-504-foia)
- **Extract:** `FOIA_7a_FY2020_Present_asof_260930.csv`, dated **September 30, 2026**
- **Original data:** **403,644 records and 42 variables**
- **Analysis period:** Loans approved during **FY2020–FY2023**
- **Final eligible sample:** **173,428 loans**
- **Positive outcomes:** **2,869 charge-offs within 36 months (1.65%)**
- **Unit of analysis:** An individual SBA 7(a) loan

The binary outcome `Y36` equals **1** when a qualifying charge-off occurs within 36 calendar months after approval and **0** when no qualifying charge-off occurs within that horizon. It is not a measure of all defaults or lifetime credit losses. A loan classified as `Y36 = 0` may charge off after the observation horizon.

The analytical sample was formed by removing exact duplicates, restricting approval cohorts, excluding ineligible loan statuses and invalid chronology or outcome records, and applying documented data-quality rules. Missing or unanswered `BusinessAge` observations were retained as **Unknown / Not Reported**. Full processing rules and sequential exclusions are documented in **Notebook 01** and the final report.

### Chronological cohort allocation

| Approval cohort | Experimental role | Loans | `Y36 = 1` | Charge-off rate |
|---|---|---:|---:|---:|
| FY2020 | Model development/training | 36,374 | 298 | 0.82% |
| FY2021 | Validation; XGBoost early stopping | 45,097 | 330 | 0.73% |
| FY2022 | Out-of-time testing | 41,735 | 793 | 1.90% |
| FY2023 | Out-of-time testing | 50,222 | 1,448 | 2.88% |
| **Total** | | **173,428** | **2,869** | **1.65%** |

The **pooled FY2022–FY2023 out-of-time sample** comprises **91,957 loans and 2,241 charge-offs**. Predictive evaluation used chronological—not random—cohort splitting. RQ2 separately used all four cohorts for interaction analysis.

## Predictors and feature engineering

The final primary model uses **six approval-time source variables**, transformed into **ten encoded predictor columns**:

| Source variable | Model representation |
|---|---|
| `GrossApproval` | `GrossApproval_100k`: approved amount per $100,000 |
| `InitialInterestRate` | `InterestRate_pp`: initial interest rate in percentage points |
| `RevolverStatus` | `Revolver_Y`: revolving-credit indicator |
| `CollateralInd` | `Collateral_Y`: reported-collateral indicator |
| `BusinessType` | `BusinessType_Model`: categorical predictors; corporation reference |
| `BusinessAge` | `BusinessAge_Model`: categorical predictors; established-business reference |

Numerical variables were **not additionally standardized**. Approval fiscal year identifies cohorts and supports interaction testing but is **not** a predictive feature in RQ3–RQ4. Loan status and charge-off dates were used to construct `Y36`, not to predict it.

Loan term was considered in preliminary model development but excluded from the **final six-predictor specification** because its interpretation and stability in this extract required further validation. This precaution does not prove information leakage. The final analysis also acknowledges that some later-cohort diagnostics informed feature-specification refinement.

## Methods and model development

- **RQ1:** FY2020 multivariable logistic regression; likelihood-ratio test against an intercept-only model; adjusted odds ratios and coefficient tests.
- **RQ2:** Cohort-adjusted logistic regression with **12 specified cohort-by-predictor interactions** involving approved amount, interest rate, revolving status, and collateral; joint likelihood-ratio test and Holm-adjusted predictor-specific Wald tests.
- **RQ3:** Logistic regression and Extreme Gradient Boosting (**XGBoost**) trained on FY2020, validated on FY2021, and evaluated on FY2022 and FY2023; ROC-AUC, average precision, and bootstrap confidence intervals.
- **RQ4:** Sensitivity, specificity, precision, and flagged-loan share at **0.5%, 1%, 2%, 5%, and 10% absolute predicted-risk thresholds**; statistical comparisons between FY2021 validation and pooled out-of-time data, with **Holm adjustment across 29 defined comparisons**.

Logistic-regression coefficients estimated from FY2020 remained fixed for subsequent prediction. XGBoost also trained on FY2020 and used FY2021 validation ROC-AUC for early stopping. Analyses were conducted in Python/Jupyter on a **MacBook Air with an Apple M2 processor using CPU computation only**.

## Main results

### RQ1 — Adjusted risk-factor associations

The FY2020 logistic-regression model improved significantly on an intercept-only model: **χ²(10) = 412.47, p < .001**, with McFadden's pseudo-**R² = .1193**. Selected adjusted odds ratios included:

- `GrossApproval`: **0.71 per $100,000**
- `InitialInterestRate`: **1.45 per percentage point**
- `RevolverStatus`: **0.61**
- New business versus established business: **1.67**
- Startup versus established business: **2.84**

`CollateralInd` was not individually significant in FY2020 (**p = .192**). These estimates describe associations conditional on the included variables.

### RQ2 — Temporal variation in associations

The joint cohort-interaction test was significant: **χ²(12) = 86.79, p < .001**. Holm-adjusted Wald tests detected temporal variation for the four specified core predictors: approved amount, interest rate, revolving status, and collateral. Changes were not consistently monotonic across cohorts.

### RQ3 — Training, validation, and out-of-time performance

| Model | Evaluation cohort | ROC-AUC | Average precision | Accuracy at 2% |
|---|---|---:|---:|---:|
| Logistic regression | FY2020 training | 0.8140 | 0.0336 | 0.8886 |
| Logistic regression | FY2021 validation | 0.8103 | 0.0348 | 0.9504 |
| Logistic regression | FY2022 out-of-time | 0.7586 | 0.0650 | 0.8824 |
| Logistic regression | FY2023 out-of-time | 0.7441 | 0.0743 | 0.5214 |
| Logistic regression | FY2022–FY2023 pooled | 0.7488 | 0.0670 | 0.6852 |
| XGBoost | FY2020 training | 0.8509 | 0.0557 | 0.8845 |
| XGBoost | FY2021 validation | 0.8220 | 0.0404 | 0.9346 |
| XGBoost | FY2022 out-of-time | 0.7664 | 0.0693 | 0.8786 |
| XGBoost | FY2023 out-of-time | 0.7253 | 0.0595 | 0.6773 |
| XGBoost | FY2022–FY2023 pooled | 0.7497 | 0.0603 | 0.7687 |

**Note:** Accuracy uses a fixed **2% predicted-risk cutoff**. Because charge-offs are uncommon, accuracy is supplementary and should not be interpreted independently of discrimination, precision, sensitivity, and specificity.

Relative to FY2021 validation, pooled out-of-time ROC-AUC decreased by **0.0615** for logistic regression (95% CI [−0.0855, −0.0376]) and **0.0723** for XGBoost (95% CI [−0.0965, −0.0481]). The pooled out-of-time ROC-AUC difference (**XGBoost − logistic regression = 0.0009**, 95% CI [−0.0035, 0.0054]) did **not** establish statistically significant model superiority.

Logistic regression achieved higher pooled out-of-time average precision (**0.0670 versus 0.0603**). Considering its interpretability, lower complexity, and comparable discrimination, it was selected as the **preferred candidate for a proposed monitoring application**, not as a production-approved model.

### RQ4 — Classification stability at a fixed 2% risk threshold

| Model / evaluation period | Sensitivity | Specificity | Precision | Loans flagged |
|---|---:|---:|---:|---:|
| Logistic regression — FY2021 validation | 23.64% | 95.57% | 3.78% | 4.57% |
| Logistic regression — pooled FY2022–FY2023 | 68.09% | 68.53% | 5.13% | 32.36% |
| XGBoost — FY2021 validation | 43.03% | 93.83% | 4.89% | 6.44% |
| XGBoost — pooled FY2022–FY2023 | 56.22% | 77.38% | 5.85% | 23.44% |

Both models' sensitivity changed significantly at the 2% threshold (**Holm-adjusted p < .001**). However, higher detection was accompanied by reduced specificity and more loans flagged for review. The cutoff is an **illustrative analytical threshold**, not an optimized lending or review policy.

The notebooks also explore percentile-based screening, fixed review capacities, and calibration diagnostics. These are **supplementary investigations**; the four research questions and numerical results above define the scope of the submitted final report.

## Repository structure and reproducibility

The repository contains `code/`, `data/`, `docs/`, `notebooks/`, and `outputs/` directories. The **four notebooks used for the reported workflow should be executed from `code/`**, because their relative file paths reference `../data/` and `../outputs/`.

```text
SBA-7A-Temporal-Stability/
├── README.md
├── requirements.txt
├── code/                       # Additional repository directory
├── data/
│   ├── raw/                    # Local SBA source extract
│   └── processed/              # Generated modeling data
├── docs/                       # Project documentation
├── notebooks/
│   ├── 01_data_preparation_eda.ipynb
│   ├── 02_rq1_logistic_regression.ipynb
│   ├── 03_rq2_temporal_stability.ipynb
│   └── 04_rq3_rq4_model_performance.ipynb                 
└── outputs/
    ├── models/                 # Model coefficients and artifacts
    └── figures/                # Analytical figures
```

The listing shows the **execution-oriented layout**; availability of individual large data and generated output files in the public repository may differ. Obtain the source extract from the official SBA portal rather than assuming it is stored on GitHub.

1. **`01_data_preparation_eda.ipynb`** — SBA data audit, eligibility screening, construction of `Y36`, EDA, and export of `data/processed/sba_7a_y36_modeling.csv`.
2. **`02_rq1_logistic_regression.ipynb`** — FY2020 adjusted logistic regression and export of model coefficients/odds ratios.
3. **`03_rq2_temporal_stability.ipynb`** — Cohort interactions and statistical tests of temporal association stability.
4. **`04_rq3_rq4_model_performance.ipynb`** — Frozen logistic-regression predictions, FY2020-trained XGBoost, ROC-AUC and average precision, bootstrapping, and fixed-threshold classification tests.

The reported FY2020 training performance should be retained in the saved Notebook 04 alongside its validation and out-of-time results. The published files and installed dependencies should be checked before claiming an independently reproduced, clean-environment end-to-end run.

## Proposed practical application

A **proposed**, not deployed, implementation would use periodic batch scoring and a monitoring dashboard for participating lenders or model-validation teams. It could display predicted risks, cohort-level performance, classification metrics, and flagged-loan volumes, subject to data controls, independent validation, calibrated thresholds, and human oversight.

**No production integration, operational savings, underwriting effectiveness, or live decision-support deployment was evaluated.**

## Limitations and responsible use

- The dependent variable measures **36-month charge-offs**, not all defaults or eventual lifetime losses.
- Observational associations are **not causal effects**.
- Event prevalence and borrower/loan composition differ across approval cohorts; accuracy and average precision are sensitive to those differences.
- Some categorical groups have sparse outcomes, and lender-level dependence was not explicitly modeled.
- FY2021 was used for XGBoost early stopping; some later-cohort inspection also informed final feature specification. Out-of-time results are therefore **not fully untouched confirmatory evidence**.
- Borrower financial details, macroeconomic conditions, lender-level losses, fairness evaluation, and institutional misclassification costs were outside the primary analysis.
- Operational probability thresholds require independent calibration, review-capacity assessment, governance approval, and monitoring before any real-world use.

## Source and project citation

**Official dataset:** U.S. Small Business Administration. [7(a) & 504 FOIA dataset](https://data.sba.gov/dataset/7a-504-foia) (September 30, 2026 extract).

**Academic project:** *Temporal Stability of Approval Credit Risk Factors in SBA 7(a) Lending*, QM640 Data Analytics Capstone, Walsh College (2026).

This repository accompanies an academic research report. It is not a lending product, credit-approval system, or regulatory compliance certification.
