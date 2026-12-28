# Predicting mortality in primary biliary cholangitis

Which clinical and laboratory findings at study entry predict death in patients with primary biliary cholangitis (PBC), and how well can machine learning models use them? This project answers the question with six classifiers in Python and a survival analysis in R, using the public Mayo Clinic PBC data.

**Main result.** A regularised logistic regression separates patients who died from those alive at last contact with a cross-validated ROC-AUC of 0.84 and a held-out test ROC-AUC of 0.88 (95% CI 0.82 to 0.94). More complex models were not clearly better. Bilirubin is by far the strongest predictor.

This is the second version of the project. The first reported a test ROC-AUC of 0.845, but used follow-up time as a predictor and had other errors. They are explained in [docs/METHODOLOGY.md](docs/METHODOLOGY.md) and summarised [below](#what-changed-from-the-first-version).

## Clinical background

PBC is a chronic autoimmune disease that destroys the small bile ducts and can progress to cirrhosis and liver failure. It was called primary biliary *cirrhosis* until 2015, although cirrhosis is present only in advanced disease. The dataset is often published as a "cirrhosis" dataset, but its patients have PBC at all four histologic stages. The results should not be applied to cirrhosis from other causes.

## Data

[UCI dataset 878](https://doi.org/10.24432/C5R02G), from the Mayo Clinic trial of D-penicillamine (1974 to 1984). It is public, de-identified and licensed CC BY 4.0. The pipeline downloads it and verifies its checksum. The values were also checked against `survival::pbc` in R.

| | Patients | Notes |
|---|---:|---|
| Randomised in the trial | 312 | Nearly complete data |
| Followed, not randomised | 106 | Nine variables never recorded |
| **Total** | **418** | |
| `D`: died | 161 | |
| `C`: censored | 232 | Alive at last contact |
| `CL`: censored at transplantation | 25 | Not "lost to follow-up" |

The UCI file contains a malformed missing-value code, `NaNN`, which makes pandas read four laboratory columns as text unless it is handled.

## Methods

**Classification (Python).** The outcome is recorded death (`D`) against censored alive (`C`); transplanted patients are excluded, as in the original question.

1. Stratified split: 275 training patients (113 deaths) and 118 test patients (48 deaths).
2. Sixteen baseline predictors: age, sex, clinical signs, laboratory values and histologic stage. Follow-up time and treatment are not predictors.
3. Log transformation, standardisation and median imputation, all fitted within each training fold.
4. Six models tuned on the same 15 folds (5-fold cross-validation, repeated 3 times).
5. Selection of the simplest model within one standard error of the best cross-validated ROC-AUC.
6. One evaluation on the test set, with 2,000 bootstrap resamples for confidence intervals.

**Preprocessing choices** were tested on training patients only. Four imputation methods performed equally well. Deleting "outliers" lowered performance. Two engineered features (prothrombin/albumin ratio, and ascites with edema) added nothing beyond their components and are not used.

**Survival analysis (R).** Kaplan-Meier curves, cumulative incidence with transplantation as a competing event, and Cox regression with tests of its assumptions, using all 418 patients.

## Results

### Classification

| Model | CV ROC-AUC (SE) | Test ROC-AUC (95% CI) | Test PR-AUC | Sensitivity | Specificity | F1 | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Logistic Regression (selected)** | 0.838 (0.027) | 0.883 (0.816-0.940) | 0.832 | 0.854 | 0.771 | 0.781 | 0.138 |
| SVM | 0.858 (0.026) | 0.855 (0.782-0.920) | 0.787 | 0.688 | 0.843 | 0.717 | 0.158 |
| Random Forest | 0.829 (0.029) | 0.856 (0.780-0.920) | 0.800 | 0.688 | 0.857 | 0.725 | 0.151 |
| Gradient Boosting | 0.817 (0.031) | 0.861 (0.790-0.924) | 0.810 | 0.667 | 0.857 | 0.711 | 0.151 |
| AdaBoost | 0.810 (0.035) | 0.853 (0.780-0.918) | 0.781 | 0.750 | 0.829 | 0.750 | 0.166 |
| Decision Tree | 0.743 (0.033) | 0.838 (0.762-0.906) | 0.746 | 0.771 | 0.829 | 0.763 | 0.161 |

PR-AUC should be compared with the 0.41 proportion of deaths. Confidence intervals for all metrics are in [test_performance.csv](results/tables/test_performance.csv).

![Model comparison](results/figures/model_comparison.png)

**The test result is probably optimistic.** Five of the six models scored higher on the test set than in cross-validation, which suggests that this split was an easy one. The cross-validated 0.84 is the more cautious estimate. No model differs clearly from the selected one on the test set: every 95% interval for the difference in ROC-AUC includes zero.

![ROC and precision-recall curves](results/figures/roc_pr_curves.png)

Calibration is acceptable given the sample size (slope 1.22, intercept -0.24). Risks are somewhat overestimated for low-risk patients.

<img src="results/figures/calibration.png" alt="Calibration plot" width="420">

### Survival

Median survival was 9.3 years (95% CI 8.5 to 10.5). The main Cox model uses the five variables of the published Mayo model (416 patients, 160 deaths; optimism-corrected C-index 0.83).

![Adjusted hazard ratios](results/figures/forest_cox.png)

![Kaplan-Meier curves](results/figures/kaplan_meier.png)

The effect of prothrombin time is not constant. A 10% increase raises the hazard by 62% in the first three years, with no clear effect afterwards.

## Clinical interpretation

- **Bilirubin** dominates both analyses. Each doubling is associated with an 82% higher hazard of death.
- Older age, low albumin, edema and prolonged prothrombin time are also associated with death, in line with the Mayo model.
- **D-penicillamine** shows no survival benefit (hazard ratio 1.06, 95% CI 0.75 to 1.50).
- These are associations. They support prognosis, not conclusions about what would happen if a value were treated.

## What changed from the first version

The original script was re-run on the same data and reproduced its reported 0.845.

| Problem in the first version | Correction |
|---|---|
| `N_Days` (follow-up time) used as a predictor. Removing it alone lowers the original ROC-AUC from 0.845 to 0.811 | Excluded, and enforced by a test |
| Imputation, outlier removal and feature selection done before the split | All fitted within training folds |
| 49 patients with high bilirubin (84% died) recoded as "missing" | Values kept and log-transformed |
| SVM probabilities inverted (ROC-AUC 0.226; correct value 0.774) | Fixed, with a regression test |
| `Fluid_Overload` was 0 for every patient; `INR` was a rescaled copy of prothrombin time | Fixed; removed |
| `CL` described as dropout | Treated as transplantation |
| Missing cholesterol coded as "normal", giving a false protective effect | Effect disappears without this coding |

| ROC-AUC on each version's own test set | First version | N_Days removed only | Corrected |
|---|---:|---:|---:|
| Logistic Regression (tuned) | 0.845 | 0.811 | 0.883 |
| Random Forest | 0.866 | 0.814 | 0.856 |
| Gradient Boosting | 0.861 | 0.788 | 0.861 |
| AdaBoost | 0.841 | 0.800 | 0.853 |
| Decision Tree | 0.700 | 0.675 | 0.838 |
| SVM | 0.774 (reported as 0.226) | 0.720 | 0.855 |

The first two columns share a test set of 152 patients. The corrected column uses a different one of 118 patients, so **0.883 against 0.845 is not evidence of better performance**. What improved is that the estimate is no longer based on information from the future.

## Limitations

- **Outcome.** The classifier predicts a recorded death during unequal follow-up, not risk over a fixed period. The Cox model is better suited to prognosis. For death within three years, cross-validated ROC-AUC was 0.88.
- **Sample size.** With 48 deaths in the test set, the intervals are wide and small differences between models cannot be detected.
- **No external validation.** All patients come from one centre and were enrolled from 1974 to 1984, before ursodeoxycholic acid became standard treatment. Risks today would be different.
- **Missing data.** Imputation assumes that values are missing at random given enrolment, which cannot be tested. Single imputation is used.
- **Development choices.** Logistic regression's solver and the tuning metric were changed after seeing cross-validation results, but before any corrected test result.
- **Not for clinical use.**

## Repository structure

```
run_pipeline.py        Runs the full Python workflow
cirrhosis/             Data loading, features, preprocessing, models, evaluation, plots
R/                     Baseline tables, logistic regression, survival analysis
tests/                 Tests for data handling, features, leakage and evaluation
results/               Generated tables and figures
reports/               Scientific report (Markdown and PDF)
docs/METHODOLOGY.md    Each correction, with its reasoning and effect
notebooks/             Original exploratory notebook, archived
legacy/                Original scripts and report, and a script to reproduce them
```

## Installation and use

Tested with Python 3.12 and, for the survival analysis, R 4.5.

```bash
git clone https://github.com/shoham-amira/cirrhosis-prediction.git
cd cirrhosis-prediction
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python run_pipeline.py             # about 4 minutes; downloads the data
python -m pytest

Rscript -e 'install.packages(c("survival", "glmnet", "cmprsk"))'
Rscript R/01_descriptive_logistic.R
Rscript R/02_survival.R
```

`run_pipeline.py` accepts `--data`, `--results` and `--jobs`.

**Reproducibility.** Package versions are pinned, the dataset checksum is verified, and all random steps use seed 42. To reproduce the first version's results, run `python legacy/reproduce_original.py original` (or `without_n_days`). To rebuild the PDF report, run `python reports/build_pdf.py`.

## References

1. Dickson ER, Grambsch PM, Fleming TR, Fisher LD, Langworthy A. Prognosis in primary biliary cirrhosis: model for decision making. *Hepatology* 1989;10:1-7.
2. Fleming TR, Harrington DP. *Counting Processes and Survival Analysis*. Wiley, 1991.
3. Therneau TM, Grambsch PM. *Modeling Survival Data: Extending the Cox Model*. Springer, 2000.
4. Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. *J Am Stat Assoc* 1999;94:496-509.
5. Kaufman S, Rosset S, Perlich C, Stitelman O. Leakage in data mining: formulation, detection, and avoidance. *ACM Trans Knowl Discov Data* 2012;6(4):15.
6. Nadeau C, Bengio Y. Inference for the generalization error. *Mach Learn* 2003;52:239-281.
7. Collins GS, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ* 2024;385:e078378.
8. Beuers U, et al. Changing nomenclature for PBC: from 'cirrhosis' to 'cholangitis'. *Gut* 2015;64:1671-1672.

This project began in an academic research methods workshop.
