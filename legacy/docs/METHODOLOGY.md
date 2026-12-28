# Research Methodology

## 1. Study objective and design

This retrospective modelling study investigates the association between baseline clinical characteristics and mortality in patients with primary biliary cholangitis (PBC), using two complementary approaches:

- **Binary classification:** compare machine learning models for discriminating patients with a recorded death from patients censored alive during study follow-up.
- **Survival analysis:** investigate time to death, accounting for unequal follow-up, censoring and liver transplantation.

The primary methodological objectives are to preserve clinically meaningful measurements, prevent information leakage, assess model performance transparently and distinguish predictive performance from clinical validity. The study includes patients across histological stages of PBC and is not restricted to patients with established cirrhosis.

## 2. Data source and study population

The data were obtained from the public [UCI Cirrhosis Patient Survival Prediction dataset](https://archive.ics.uci.edu/dataset/878/cirrhosis+patient+survival+prediction+dataset-1), derived from a Mayo Clinic study conducted between 1974 and 1984. The dataset contains 418 patients:

| Study cohort | Patients |
|---|---:|
| Randomised clinical trial | 312 |
| Observational follow-up | 106 |
| Total | 418 |

Clinical measurements include demographic information, laboratory results, physical examination findings and histological stage. The dataset is distributed under the CC BY 4.0 licence. A SHA-256 checksum is verified for both newly downloaded and existing local data files to ensure consistency with the expected source dataset.

### Outcome definition

The recorded outcome has three categories:

| Status | Interpretation | Patients |
|---|---|---:|
| D | Death | 161 |
| C | Censored alive | 232 |
| CL | Censored at liver transplantation | 25 |

The primary classification analysis includes the 393 patients with status D or C. Patients with status CL are excluded from this primary binary outcome because their mortality outcome without transplantation is unobserved. This restriction conditions on a post-baseline event and limits the population to which the classifier applies. Sensitivity analyses evaluate alternative outcome definitions.

The binary outcome represents recorded death during the available follow-up; it does not represent absolute mortality risk at a fixed time horizon. Follow-up time and all three outcome categories are retained for survival analysis.

## 3. Predictor definition and data partitioning

Sixteen baseline clinical variables are included:

| Domain | Predictors |
|---|---|
| Demographics | Age, Sex |
| Laboratory measurements | Bilirubin, Cholesterol, Albumin, Copper, Alk_Phos, SGOT, Tryglicerides, Platelets, Prothrombin |
| Clinical findings | Ascites, Hepatomegaly, Spiders, Edema |
| Histology | Stage |

Patient identifiers, outcome status, treatment assignment and follow-up duration (`N_Days`) are excluded from classification predictors. Follow-up duration is not available at baseline and would introduce temporal leakage. Treatment availability also identifies the enrolment cohort, so it is not used as a predictive feature.

A stratified 70:30 split (random seed 42) was used for classification:

| Partition | Patients | Deaths |
|---|---:|---:|
| Training | 275 | 113 |
| Held-out test | 118 | 48 |

Exploratory preprocessing assessments, hyperparameter tuning, model selection and threshold estimation are performed using training data. All learned preprocessing parameters are fitted within the corresponding training folds.

## 4. Clinical data assessment and preprocessing

### 4.1 Missing data

Missingness was investigated separately in the randomised and observational cohorts to distinguish sporadically missing measurements from systematic differences in data collection.

The training cohort comprised 214 randomised and 61 observational patients. In the observational cohort, treatment assignment, three clinical signs and five laboratory measurements are systematically unavailable as a consequence of the study design.

| Cohort | Variable | Training-set missingness |
|---|---|---:|
| Randomised | Cholesterol and triglycerides | Approximately 10% each |
| Randomised | Copper and platelets | Less than 1% each |
| Observational | Platelets | 6/61 (9.84%) |
| Observational | Histological stage | 3/61 (4.92%) |
| Observational | Prothrombin time | 1/61 (1.64%) |

Missingness patterns were assessed using descriptive comparisons by age, histological stage and recorded outcome, contingency tables, Fisher's exact tests, and Mann–Whitney U tests comparing liver-function markers by cholesterol measurement availability. Distributions, skewness and Spearman correlations were also examined.

Cholesterol and triglyceride missingness frequently co-occurred. The exploratory analyses did not identify clear evidence of associations with the examined patient characteristics, but the limited number of missing observations reduces statistical power. The underlying mechanisms (MCAR, MAR or MNAR) cannot be established from these findings.

Median imputation was selected as a pragmatic predictive baseline following a training-only comparison using a fixed logistic regression configuration:

| Imputation strategy | Mean CV ROC-AUC |
|---|---:|
| Median | 0.8318 |
| Median with missingness indicators | 0.8313 |
| Multivariable KNN | 0.8303 |
| Iterative | 0.8322 |

More complex approaches did not demonstrate a clear discrimination advantage. Median imputation is fitted inside each training fold and applied to model inputs, including structurally unavailable measurements. The original source records retain their missing values.

Structural missingness remains an important limitation: imputation does not recover unobserved laboratory measurements, and similar aggregate ROC-AUC does not establish equivalent calibration or performance across enrolment cohorts. Single imputation also does not quantify uncertainty in the imputed values. A distinct cohort-specific analysis would be required to address these limitations more directly.

### 4.2 Clinical outlier assessment

Statistical outliers were identified using the interquartile range (IQR) method on training data. Extreme laboratory measurements were reviewed alongside other clinical indicators and checked against the public source dataset.

No measurements are removed or capped in the final pipeline solely because of statistical extremeness. Extreme alkaline phosphatase measurements are retained because they are consistent with the source records, although the underlying laboratory measurements cannot be independently verified.

An ablation experiment indicated lower cross-validated discrimination when statistically extreme values were treated as missing. Extreme measurements may contain important information about disease severity; statistical extremeness alone is not evidence of measurement error.

### 4.3 Feature representation, transformation and scaling

Age is converted from days to years. Binary clinical findings are encoded numerically, oedema is represented on its ordered clinical scale (0, 0.5, 1), and histological stage is retained as an ordinal variable.

Logarithmic transformation is applied to seven positive laboratory measurements: bilirubin, cholesterol, copper, alkaline phosphatase, SGOT, triglycerides and prothrombin time. Standardisation is used to reduce dependence on measurement units, particularly for regularised and distance-based estimators. Median imputation follows the configured transformation and standardisation steps.

A repeated stratified cross-validation ablation experiment assessed preprocessing under a fixed logistic regression configuration. Combining logarithmic transformation and scaling yielded:

| Metric | Observed CV performance |
|---|---:|
| ROC-AUC | 0.8318 |
| Brier score | 0.1608 |
| Log loss | 0.5069 |

No convergence warnings were observed with the combined preprocessing strategy. Removing both techniques produced lower observed predictive performance and convergence warnings in 10 of 15 fits. These findings support the selected configuration, although statistical significance of the performance differences was not established.

The transformations are applied to computational representations of the predictors; the recorded clinical measurements and their units are preserved in the source data.

### 4.4 Feature engineering

Two additional clinical representations were evaluated: concurrent ascites and oedema (`Fluid_Overload`) and the prothrombin-to-albumin ratio. Neither demonstrated a clear incremental predictive benefit over the baseline variables in training cross-validation, and neither is included in the final classifier.

International normalised ratio (INR) is not derived from prothrombin time because the laboratory-specific reference time and reagent sensitivity information required for its calculation are unavailable.

## 5. Machine learning development and validation

Six supervised classification algorithms were compared:

- Regularised Logistic Regression
- Decision Tree
- Support Vector Machine (SVM)
- Random Forest
- AdaBoost
- Gradient Boosting

Hyperparameters are selected by grid search using log loss, which evaluates the quality of predicted probabilities. All candidates are evaluated on equivalent repeated stratified cross-validation splits (five folds, three repeats).

Preprocessing and estimation are implemented as scikit-learn pipelines. For the SVM, sigmoid probability calibration wraps the complete preprocessing and estimator pipeline, so that the preprocessing parameters are independently fitted within the internal calibration training folds.

The final model is selected using the one-standard-error rule, favouring the simplest candidate within one corrected standard error of the highest development ROC-AUC. Decision thresholds are estimated from out-of-fold training predictions using Youden's index.

### Evaluation metrics

- **Discrimination:** ROC-AUC and Average Precision (AP).
- **Probability accuracy and calibration:** Brier score, log loss (used for tuning), calibration plots, calibration slope and intercept.
- **Threshold-dependent classification:** sensitivity, specificity, F1 score and confusion matrices.

Average Precision is computed using the standard precision-recall weighted-mean definition, rather than trapezoidal integration of the precision-recall curve. Stratified bootstrap resampling (2,000 iterations) is used to estimate confidence intervals for the specified held-out metrics and paired differences between models.

### Model performance

| Model | CV ROC-AUC | Held-out ROC-AUC (95% CI) | Held-out AP |
|---|---:|---:|---:|
| **Logistic Regression (selected)** | 0.838 | 0.883 (0.816–0.940) | 0.832 |
| Decision Tree | 0.743 | 0.838 (0.762–0.906) | 0.746 |
| SVM | 0.858 | 0.855 (0.782–0.920) | 0.787 |
| Random Forest | 0.829 | 0.856 (0.780–0.920) | 0.800 |
| AdaBoost | 0.810 | 0.853 (0.780–0.918) | 0.781 |
| Gradient Boosting | 0.817 | 0.861 (0.790–0.924) | 0.810 |

The selected logistic regression model balances discrimination and model simplicity under the specified selection rule. The held-out ROC-AUC is higher than the development estimate and should be interpreted in the context of a small, potentially favourable internal test split. Cross-validation scores are development estimates because the same folds inform hyperparameter and model-family selection; nested cross-validation was not performed. The held-out set has been inspected during project review and subsequent implementation verification, so it is not a newly independent validation cohort.

## 6. Statistical and survival analyses

Complementary analyses in R describe baseline characteristics and assess associations with patient outcomes. Continuous and categorical variables are compared using appropriate nonparametric and exact tests, respectively. Missing measurements are counted and reported separately rather than treated as normal values. Treatment-group comparisons are restricted to randomised participants. Broader inferential models use complete records from the relevant analysis population.

Survival analysis includes all 418 patients before model-specific complete-case restrictions. Kaplan–Meier estimation describes net survival, and cumulative incidence estimation accounts for transplantation as a competing event. Cause-specific Cox regression treats transplantation as censoring at the time of the event.

The reference Cox model uses five clinically established predictors from the published Mayo Clinic prognostic model: age, bilirubin, albumin, prothrombin time and oedema. Bilirubin is represented on a log-base-2 scale and prothrombin time on a scale permitting interpretation per 10% increase. The complete-case reference Cox model includes 416 patients and 160 deaths.

Functional form and proportional hazards assumptions are assessed. The global proportional hazards test indicates a departure from the assumption (p = 0.0154). In particular, prothrombin time is associated with mortality more strongly during the first three years, motivating a supplementary time-period analysis. The constant-coefficient model is therefore interpreted as a reference summary rather than evidence of a constant prothrombin effect across follow-up.

Comparison with published Mayo coefficients serves as an implementation consistency check, not external validation, because the underlying patient cohorts overlap. The survival analysis is more appropriate than unrestricted binary classification for questions involving the timing of mortality.

## 7. Sensitivity and robustness analyses

Training-only sensitivity experiments examine alternative imputation methods, outlier handling, feature representations, and outcome definitions. Alternative binary outcomes include counting transplantation as a non-death, treating death or transplantation as a combined event, and defining mortality within three years while excluding patients whose three-year outcome is unobserved.

These experiments assess dependence on methodological choices; they do not establish causal associations, external validity or clinical utility.

## 8. Reproducibility and limitations

The Python and R analyses are organised into modular scripts. Fixed random seeds, dependency specifications, dataset integrity checks and automated tests support reproducibility. Generated tables and figures are stored under `results/tables/` and `results/figures/`.

The principal limitations are:

- A single historical cohort collected before contemporary PBC treatment practices.
- A small internal test set with only 48 recorded deaths and no external validation.
- Unequal follow-up and exclusion of transplant recipients in the primary classification outcome.
- Study-design-dependent missingness, single imputation, and unquantified cohort-specific model performance.
- Development cross-validation estimates that may be optimistic because model tuning and selection share the same resampling framework.
- Potential informative censoring and departures from the proportional hazards assumption.

The models constitute an educational research investigation. They are not validated for clinical deployment or individual patient decision-making.

## References

1. UCI Machine Learning Repository. [Cirrhosis Patient Survival Prediction Dataset](https://doi.org/10.24432/C5R02G).
2. Dickson ER, et al. Prognosis in primary biliary cirrhosis: model for decision making. *Hepatology*. 1989. [DOI](https://doi.org/10.1002/hep.1840100102).
3. Therneau TM, Grambsch PM. *Modeling Survival Data: Extending the Cox Model*. Springer; 2000. [DOI](https://doi.org/10.1007/978-1-4757-3294-8).
4. Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. *Journal of the American Statistical Association*. 1999. [DOI](https://doi.org/10.1080/01621459.1999.10474144).
5. Nadeau C, Bengio Y. Inference for the generalization error. *Machine Learning*. 2003. [DOI](https://doi.org/10.1023/A:1024068626366).
6. Kaufman S, et al. Leakage in data mining: formulation, detection, and avoidance. *ACM Transactions on Knowledge Discovery from Data*. 2012. [DOI](https://doi.org/10.1145/2382577.2382579).
7. Collins GS, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ*. 2024. [DOI](https://doi.org/10.1136/bmj-2023-078378).
