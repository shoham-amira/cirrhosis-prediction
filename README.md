# Predicting mortality in primary biliary cholangitis

A biomedical machine learning and survival analysis project investigating the prognostic value of baseline clinical and laboratory measurements in primary biliary cholangitis (PBC). The study compares six classifiers in Python and complementary statistical and time-to-event models in R.

**Key result:** Regularised logistic regression was selected using a training-based one-standard-error rule. It achieved a development cross-validation ROC-AUC of **0.838** and an internal held-out ROC-AUC of **0.883 (95% CI: 0.816–0.940)**, with an Average Precision of **0.832**. Bilirubin was the leading predictor in the classification and survival analyses.

[Research report (PDF)](reports/report.pdf) · [Report source](reports/report.md) · [Detailed methodology](docs/METHODOLOGY.md) · [Clinical data audit](notebooks/clinical_data_audit.ipynb)

## Clinical background and data

PBC is a chronic autoimmune cholestatic liver disease that can progress to cirrhosis and liver failure. The study population represents PBC across histological stages, not cirrhosis of all causes.

The [UCI Cirrhosis Patient Survival Prediction dataset](https://doi.org/10.24432/C5R02G) contains 418 patients from a Mayo Clinic study conducted between 1974 and 1984 and is distributed under CC BY 4.0. It includes 312 randomised trial participants and 106 observational patients.

| Recorded outcome | Patients |
|---|---:|
| Death (D) | 161 |
| Censored alive (C) | 232 |
| Censored at liver transplantation (CL) | 25 |
| **Total** | **418** |

Classification compares recorded death with censoring alive, excluding transplantation in the primary binary outcome. Survival analysis includes all 418 patients before model-specific complete-case restrictions. The binary classifier does not estimate mortality risk over a fixed clinical time horizon.

## Methodology

- **Clinical data audit:** missingness patterns were investigated separately by study cohort; extreme laboratory values were reviewed against other clinical indicators and the source dataset.
- **Predictors:** 16 baseline demographic, clinical, laboratory and histological variables. Follow-up duration, treatment assignment, patient identifiers and outcome status are excluded from classification inputs.
- **Preprocessing:** logarithmic transformation of seven laboratory variables, standardisation and median imputation. Learned parameters are fitted inside training folds.
- **Sensitivity analysis:** alternative imputation methods, extreme-value handling, transformations, engineered features and outcome definitions were evaluated on training data.
- **Model development:** stratified 70:30 split (275 training patients; 118 held-out patients), repeated stratified five-fold cross-validation with three repeats, grid search using log loss, and model selection using the one-standard-error rule.
- **Evaluation:** ROC-AUC, Average Precision, calibration and threshold-dependent metrics; thresholds estimated from out-of-fold training predictions; 2,000 stratified bootstrap replicates for held-out confidence intervals.
- **Survival analysis:** Kaplan–Meier estimation, cumulative incidence accounting for transplantation as a competing event, and Cox regression with functional-form and proportional hazards assessments.

Median imputation was selected as a transparent baseline after comparing it with median plus missingness indicators, multivariable KNN and iterative imputation. The similar observed discrimination did not establish equivalence across methods or patient cohorts. No measurements were removed or capped solely because of statistical extremeness.

The full scientific justification is available in the [methodology](docs/METHODOLOGY.md), and the supporting exploratory analysis in the [clinical data audit notebook](notebooks/clinical_data_audit.ipynb).

## Results

### Classification

| Model | CV ROC-AUC | Held-out ROC-AUC (95% CI) | Average Precision |
|---|---:|---:|---:|
| **Logistic Regression (selected)** | **0.838** | **0.883 (0.816–0.940)** | **0.832** |
| Decision Tree | 0.743 | 0.838 (0.762–0.906) | 0.746 |
| SVM | 0.858 | 0.855 (0.782–0.920) | 0.787 |
| Random Forest | 0.829 | 0.856 (0.780–0.920) | 0.800 |
| AdaBoost | 0.810 | 0.853 (0.780–0.918) | 0.781 |
| Gradient Boosting | 0.817 | 0.861 (0.790–0.924) | 0.810 |

![Model comparison](results/figures/model_comparison.png)

Although SVM achieved the highest development ROC-AUC, the simpler logistic regression model was within one corrected standard error of that score. The held-out result should be interpreted cautiously: five of the six models performed better on the internal test split than in cross-validation, suggesting a potentially favourable split. The development scores are also subject to selection optimism.

![ROC and precision-recall curves](results/figures/roc_pr_curves.png)

The complete evaluation, including calibration and threshold-dependent metrics, is available in [test_performance.csv](results/tables/test_performance.csv).

### Survival analysis

The reference Cox model included 416 complete cases and 160 deaths, with an optimism-corrected concordance index of **0.831**. Higher bilirubin was associated with a hazard ratio of **1.82 per doubling** (95% CI: 1.62–2.04), conditional on the other reference predictors. The estimated median net survival was 9.3 years (95% CI: 8.5–10.5).

![Adjusted Cox hazard ratios](results/figures/forest_cox.png)

Prothrombin time did not satisfy the proportional hazards assumption; supplementary analysis indicated a stronger association with mortality during the first three years. The survival results describe associations, not causal effects.

## Limitations

- The cohort is small, historical and drawn from a single centre; no external validation was performed.
- Classification ignores unequal follow-up duration and excludes patients transplanted during follow-up.
- Single median imputation cannot recover structurally unmeasured clinical values or quantify imputation uncertainty. Performance by enrolment cohort has not been independently established.
- Cross-validation was used for both tuning and model-family selection, rather than nested validation.
- The internal held-out set has been inspected during project review and implementation verification; it is not a fresh independent validation cohort.

**Research use only.** The models are not validated for clinical decision-making.

## Repository structure

```text
cirrhosis/             Python ML modules
R/                     Descriptive statistics and survival analysis
docs/                  Detailed research methodology
reports/               Research report (Markdown and PDF)
results/               Generated tables and figures
tests/                 Automated tests
run_pipeline.py        Reproducible Python workflow
requirements.txt       Python dependencies
notebooks/             Clinical data audit
```

## Reproduce the analysis

The project uses Python 3.12 and R 4.5. From the repository root:

```bash
git clone https://github.com/shoham-amira/liver-disease-mortality-prediction.git
cd liver-disease-mortality-prediction
python -m venv .venv
```

Activate the environment:

```bash
# Windows (Command Prompt)
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Install dependencies and run the Python analysis:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python run_pipeline.py
```

The pipeline downloads the public dataset if needed and verifies its SHA-256 checksum, including when reusing an existing local copy. The workflow accepts `--data`, `--results` and `--jobs` arguments.

Run the R analyses:

```bash
Rscript -e "install.packages(c('survival', 'glmnet', 'cmprsk'))"
Rscript R/01_descriptive_logistic.R
Rscript R/02_survival.R
```

Regenerate the PDF after the results and report source are updated (requires Chrome, Chromium or Edge):

```bash
python reports/build_pdf.py
```

## References

1. UCI Machine Learning Repository. [Cirrhosis Patient Survival Prediction Dataset](https://doi.org/10.24432/C5R02G).
2. Dickson ER, et al. Prognosis in primary biliary cirrhosis: model for decision making. *Hepatology*. 1989. [DOI](https://doi.org/10.1002/hep.1840100102).
3. Therneau TM, Grambsch PM. *Modeling Survival Data: Extending the Cox Model*. Springer; 2000. [DOI](https://doi.org/10.1007/978-1-4757-3294-8).
4. Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. *JASA*. 1999. [DOI](https://doi.org/10.1080/01621459.1999.10474144).
5. Collins GS, et al. TRIPOD+AI statement. *BMJ*. 2024. [DOI](https://doi.org/10.1136/bmj-2023-078378).

**Author:** Shoham Amira
