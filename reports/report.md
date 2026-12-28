# Clinical and biochemical predictors of mortality in primary biliary cholangitis: machine learning and survival analysis

**Shoham Amira**

## Abstract

**Background.** Primary biliary cholangitis (PBC) is a chronic autoimmune cholestatic liver disease with heterogeneous progression. This study investigated the prognostic information available in baseline clinical and laboratory measurements.

**Methods.** Public data from a historical Mayo Clinic cohort of 418 patients were analysed. Six classifiers were compared using repeated stratified cross-validation in 275 training patients, with internal held-out evaluation in 118 patients. Preprocessing decisions were informed by a training-set clinical data audit and ablation experiments. Survival analysis used Kaplan–Meier estimation, cumulative incidence and Cox regression.

**Results.** Regularised logistic regression was selected using the one-standard-error rule, yielding a cross-validated ROC-AUC of 0.838 and an internal held-out ROC-AUC of 0.883 (95% CI: 0.816–0.940), with Average Precision of 0.832. Bilirubin was the leading predictor in both analyses. The reference Cox model had an optimism-corrected concordance index of 0.831. Prothrombin time showed evidence of a time-varying association with mortality.

**Conclusion.** Baseline clinical measurements contain useful prognostic information in this historical cohort. More complex classifiers did not demonstrate an unequivocal advantage under the evaluated design. The estimates require external validation, and the binary outcome does not provide fixed-horizon mortality risk.

**Keywords:** Primary biliary cholangitis; biomedical machine learning; clinical prediction; survival analysis; missing data; model validation.

## 1. Introduction

PBC is characterised by chronic immune-mediated injury to intrahepatic bile ducts and may progress to advanced fibrosis, cirrhosis and liver failure. The Mayo Clinic prognostic model provides an established clinical framework for the association between baseline measurements and survival [2].

The objectives of this retrospective study were to compare supervised classification algorithms for recorded mortality, investigate the influence of clinically informed preprocessing decisions, and characterise time-to-event associations while accounting for censoring and transplantation. The study was designed as an educational research investigation, not a clinical deployment study.

## 2. Materials and methods

### 2.1 Data source and study population

The public UCI Cirrhosis Patient Survival Prediction dataset [1] contains 418 patients from a Mayo Clinic study conducted between 1974 and 1984. The cohort includes 312 randomised trial participants and 106 observational patients. Treatment, ascites, hepatomegaly, spider angiomas, cholesterol, urine copper, alkaline phosphatase, SGOT and triglycerides were systematically unavailable in the observational cohort.

Outcome categories were death (D, n = 161), censoring alive (C, n = 232) and censoring at liver transplantation (CL, n = 25). All histological stages of PBC were represented; the results do not apply to cirrhosis of all aetiologies.

### 2.2 Classification outcome and predictors

The primary binary classification analysis distinguished recorded death from censoring alive among 393 patients. Transplantation was excluded from this outcome because mortality without transplantation is unobserved. This choice restricts the target population based on a post-baseline event. The binary label ignores unequal follow-up and is not a fixed-horizon mortality endpoint.

Sixteen baseline predictors were used: age, sex, bilirubin, cholesterol, albumin, copper, alkaline phosphatase, SGOT, triglycerides, platelet count, prothrombin time, ascites, hepatomegaly, spider angiomas, oedema and histological stage. Identifiers, follow-up duration, treatment assignment and outcome status were excluded from the predictors.

### 2.3 Clinical data assessment and preprocessing

All exploratory preprocessing assessments used the training partition. Missingness was investigated separately in the randomised (n = 214) and observational (n = 61) training patients to distinguish systematic data-collection differences from sporadically missing measurements.

Descriptive comparisons by age, histological stage and outcome, contingency tables, Fisher's exact tests and Mann–Whitney U tests were used to investigate missingness patterns. Distributions, skewness and Spearman correlations were examined. Statistical outliers were flagged using the IQR method and reviewed in the context of other measurements and the public source records.

Age was converted to years, binary findings were encoded numerically, oedema was represented on an ordinal scale and histological stage was retained. Log transformation was applied to seven positive laboratory variables (bilirubin, cholesterol, copper, alkaline phosphatase, SGOT, triglycerides and prothrombin time), followed by standardisation and median imputation. No measurements were removed or capped solely because of statistical extremeness.

The imputation strategy was applied to computational model inputs, including structurally unavailable measurements. Source records retained their original missing values. Multivariable KNN, iterative imputation and missingness indicators were evaluated as alternatives. Fluid overload and the prothrombin-to-albumin ratio were assessed as candidate engineered features.

### 2.4 Model development and evaluation

A stratified 70:30 split (seed 42) allocated 275 patients (113 deaths) to training and 118 patients (48 deaths) to internal held-out evaluation.

Logistic regression, decision tree, SVM, random forest, AdaBoost and gradient boosting were tuned using grid search with log loss on the same repeated stratified five-fold cross-validation splits (three repeats). Preprocessing was fitted inside the corresponding training folds. Sigmoid calibration of the SVM wrapped the full preprocessing and SVC pipeline so that preprocessing was also fitted independently within calibration folds.

The simplest candidate within one corrected standard error of the highest cross-validated ROC-AUC was selected [5]. Thresholds were estimated from out-of-fold training predictions using Youden's index.

Discrimination was assessed with ROC-AUC and Average Precision (AP); probability quality with Brier score, log loss during tuning, calibration plots, calibration slope and intercept; and threshold-based performance with sensitivity, specificity and F1 score. Confidence intervals for held-out metrics and paired discrimination differences were estimated using 2,000 stratified bootstrap resamples.

### 2.5 Descriptive statistics and association analysis

Baseline characteristics were summarised with medians and interquartile ranges or counts and percentages of observed measurements. Continuous and categorical comparisons used nonparametric and exact tests, respectively. Missing measurements were reported separately. Treatment-arm comparisons were restricted to randomised trial patients.

Multivariable logistic regression for association used 258 complete-case randomised patients without transplantation (111 deaths). LASSO was used to assess variable retention under regularisation. These association analyses are distinct from the machine learning development workflow.

### 2.6 Survival analysis

All 418 patients were included before model-specific complete-case restrictions. Transplantation was censored in Kaplan–Meier and cause-specific Cox analyses; cumulative incidence estimation treated transplantation as a competing event [3, 4].

The reference Cox model incorporated age, bilirubin, albumin, prothrombin time and oedema, following the published Mayo Clinic model [2]. Functional form and proportional hazards assumptions were evaluated. The concordance index was corrected for optimism using 300 bootstrap resamples. Sensitivity analyses explored alternative transplantation handling and time-period effects.

## 3. Results

### 3.1 Baseline characteristics

**Table 1. Baseline characteristics by outcome.** Median (interquartile range) or number (%) of patients with a recorded value. P-values compare patients who died with those censored alive.

| Characteristic | Censored alive (n=232) | Transplanted (n=25) | Died (n=161) | p |
|---|---|---|---|---|
| Age, years | 49.8 (41.4-56.8) | 41.0 (36.5-47.2) | 53.5 (46.6-61.3) | <0.001 |
| Male | 17 (7.3%) | 3 (12.0%) | 24 (14.9%) | 0.019 |
| Bilirubin, mg/dL | 0.9 (0.6-1.6) | 3.1 (1.3-3.5) | 3.2 (1.4-7.1) | <0.001 |
| Albumin, g/dL | 3.6 (3.4-3.8) | 3.5 (3.2-3.8) | 3.4 (3.1-3.6) | <0.001 |
| Prothrombin time, s | 10.4 (9.9-10.8) | 10.3 (10.0-10.7) | 11.0 (10.5-11.8) | <0.001 |
| Urine copper, µg/day | 52.0 (33.5-77.5) | 102.0 (69.0-129.5) | 111.0 (63.5-199.2) | <0.001 |
| Alkaline phosphatase, U/L | 1107.5 (794-1641) | 1345.0 (1028.5-1777.5) | 1664.0 (1029-2468) | <0.001 |
| SGOT (source units) | 94.5 (71.3-129.0) | 127.0 (113.9-151.1) | 134.8 (99.3-176.7) | <0.001 |
| Cholesterol, mg/dL | 292.0 (245.2-360.0) | 343.5 (311.5-445.5) | 339.0 (257.5-454.0) | 0.004 |
| Platelets (source units) | 256.0 (203.5-313.0) | 304.0 (248.0-372.0) | 224.0 (158.0-312.5) | 0.011 |
| Ascites | 1 (0.6%) | 0 (0.0%) | 23 (18.4%) | <0.001 |
| Hepatomegaly | 60 (35.7%) | 12 (63.2%) | 88 (70.4%) | <0.001 |
| Spider angiomas | 33 (19.6%) | 5 (26.3%) | 52 (41.6%) | <0.001 |
| Edema despite diuretics | 1 (0.4%) | 0 (0.0%) | 19 (11.8%) | <0.001 |
| Histologic stage | 3 (2-3) | 3 (3-4) | 4 (3-4) | <0.001 |

Baseline characteristics were compared within the randomised trial. Those given D-penicillamine were somewhat older (median 51.9 against 48.1 years, p = 0.020). Ascites prevalence did not differ clearly (14 of 158 and 10 of 154, p = 0.53).

### 3.2 Clinical data audit and preprocessing experiments

**Table 2. Missingness in the classification training data.**

| Cohort | Measurement | Missingness |
|---|---|---:|
| Randomised (n = 214) | Cholesterol and triglycerides | Approximately 10% each |
| Randomised | Copper and platelets | Less than 1% each |
| Observational (n = 61) | Platelets | 6/61 (9.84%) |
| Observational | Histological stage | 3/61 (4.92%) |
| Observational | Prothrombin time | 1/61 (1.64%) |

Cholesterol and triglyceride missingness frequently co-occurred in randomised patients. No clear associations were detected with the examined patient characteristics, but statistical power was limited. These exploratory findings do not establish MCAR, MAR or MNAR.

Extreme laboratory values were retained in the final pipeline. Extreme alkaline phosphatase measurements matched the source records, although the underlying laboratory measurements could not be independently verified. Treating IQR-defined extreme values as missing reduced cross-validated discrimination in the evaluated models.

**Table 3. Imputation ablation using a fixed logistic regression configuration.**

| Strategy | Mean CV ROC-AUC |
|---|---:|
| Median | 0.8318 |
| Median with missingness indicators | 0.8313 |
| Multivariable KNN | 0.8303 |
| Iterative | 0.8322 |

Median imputation was retained as a pragmatic predictive baseline. The experiments did not demonstrate a clear discrimination advantage for the more complex methods, nor do they establish equivalence, imputation accuracy or comparable performance by enrolment cohort.

A separate preprocessing ablation supported the combination of logarithmic transformation and standardisation (ROC-AUC 0.8318; Brier score 0.1608; log loss 0.5069). No convergence warnings occurred under this configuration. Omitting both techniques reduced observed performance and generated convergence warnings in 10 of 15 fits. Statistical significance of the performance differences was not established.

Neither fluid overload nor the prothrombin-to-albumin ratio showed a clear incremental predictive benefit; both were excluded from the final feature set.

![Preprocessing sensitivity analyses](../results/figures/ablations.png)

**Figure 1.** Training cross-validation ROC-AUC differences relative to the reference pipeline.

### 3.3 Classification performance

**Table 4. Development and internal held-out discrimination.**

| Model | CV ROC-AUC | Held-out ROC-AUC (95% CI) | Average Precision |
|---|---:|---:|---:|
| **Logistic regression (selected)** | **0.838** | **0.883 (0.816–0.940)** | **0.832** |
| Decision tree | 0.743 | 0.838 (0.762–0.906) | 0.746 |
| SVM | 0.858 | 0.855 (0.782–0.920) | 0.787 |
| Random forest | 0.829 | 0.856 (0.780–0.920) | 0.800 |
| AdaBoost | 0.810 | 0.853 (0.780–0.918) | 0.781 |
| Gradient boosting | 0.817 | 0.861 (0.790–0.924) | 0.810 |

SVM had the highest development ROC-AUC, but logistic regression was within one corrected standard error and was therefore selected under the specified simplicity rule. Five of the six models performed better on the held-out test set than in cross-validation. This suggests that the internal split may have been favourable. The development estimate of 0.838 is more cautious, although it remains subject to model-selection optimism. The test set has only 48 deaths.

![ROC and precision-recall curves](../results/figures/roc_pr_curves.png)

**Figure 2.** Internal held-out ROC and precision-recall curves.

![Confusion matrices](../results/figures/confusion_matrices.png)

**Figure 3.** Held-out confusion matrices at thresholds estimated from training data. The logistic regression model identified 41 of 48 recorded deaths and classified 54 of 70 patients censored alive as non-events.

![Calibration](../results/figures/calibration.png)

**Figure 4.** Calibration of the selected model. The calibration slope was 1.22, the intercept was −0.24 and the Brier score was 0.1385. Calibration estimates are uncertain in this small test set and should not be interpreted as evidence of clinical probability validity.

![Permutation importance](../results/figures/permutation_importance.png)

**Figure 5.** Permutation importance. Bilirubin contributed most, followed by prothrombin time and age. Correlation between predictors can obscure individual importance, and predictive importance is not a causal effect.

### 3.4 Sensitivity to outcome definition

**Table 5. Cross-validated ROC-AUC (SE) by outcome definition.** Fixed, untuned models; no test patients were used.

| Outcome | Patients (events) | Logistic regression | Random forest |
|---|---|---|---|
| Death, transplants excluded (main) | 275 (113) | 0.832 (0.028) | 0.837 (0.029) |
| Death, transplants counted as non-deaths | 300 (113) | 0.834 (0.033) | 0.829 (0.036) |
| Death or transplantation | 300 (138) | 0.819 (0.039) | 0.816 (0.039) |
| Death within three years | 280 (54) | 0.875 (0.032) | 0.872 (0.030) |

The different definitions produced broadly similar development discrimination for recorded mortality; the three-year outcome represents a different prediction target and was evaluated on a different eligible sample. These results do not establish clinical equivalence or justify ignoring transplantation.

### 3.5 Clinical associations with recorded mortality

After adjustment for all 17 covariates, three variables showed nominal associations with recorded death (p < 0.05): prothrombin time (odds ratio 2.11 per 10% increase, 95% CI 1.37 to 3.25), alkaline phosphatase (1.60 per doubling, 1.11 to 2.30) and age (1.04 per year, 1.00 to 1.08). Bilirubin had an odds ratio of 1.45 per doubling (0.97 to 2.16). With 111 deaths and 17 correlated covariates, the individual estimates are imprecise, and these odds ratios ignore follow-up time. Bilirubin, prothrombin time, alkaline phosphatase, copper, age and stage remained in the more strongly penalised LASSO model.

![Adjusted odds ratios](../results/figures/forest_logistic.png)

**Figure 6.** Adjusted odds ratios for recorded death.

### 3.6 Survival and competing events

Median estimated net survival was 9.3 years (95% CI: 8.5–10.5). Median follow-up was 6.5 years. Kaplan–Meier survival estimates were approximately 80% at three years, 70% at five years and 44% at ten years. At ten years, the cumulative incidence was approximately 53% for death before transplantation and 8% for transplantation.

![Kaplan–Meier curves](../results/figures/kaplan_meier.png)

**Figure 7.** Kaplan–Meier curves. Subgroup curves for variables measured only in the trial are restricted to trial participants.

The estimated hazard ratio for D-penicillamine was 1.06 (95% CI: 0.75–1.50), providing no clear evidence of a survival difference in the analysed cohort. The confidence interval does not establish absence of a treatment effect.

![Cumulative incidence](../results/figures/cumulative_incidence.png)

**Figure 8.** Cumulative incidence of death and transplantation.

### 3.7 Cox regression

**Table 6. Reference Cox model.** (416 patients, 160 deaths; C-index 0.835, corrected for optimism 0.831).

| Variable | Hazard ratio (95% CI) | p |
|---|---|---|
| Age, per year | 1.04 (1.03-1.06) | <0.001 |
| Bilirubin, per doubling | 1.82 (1.62-2.04) | <0.001 |
| Albumin, per g/dL | 0.47 (0.31-0.71) | <0.001 |
| Prothrombin time, per 10% increase | 1.25 (1.09-1.45) | 0.002 |
| Edema, none to refractory | 2.46 (1.45-4.20) | <0.001 |

The coefficients are close to those published for the Mayo model [2]. The patients overlap, so this checks the analysis but does not validate the model independently.

**Assumptions.** Log-transformed bilirubin fitted better than untransformed bilirubin (AIC 1514 against 1559). Proportional hazards was violated for prothrombin time (p = 0.002): its hazard ratio per 10% increase was 1.62 (1.32 to 1.98) during the first three years and 1.02 (0.82 to 1.28) afterwards. Prothrombin time at baseline therefore appears informative mainly about early deaths. The global test also indicated a departure from proportional hazards (p = 0.0154). The evidence against proportional hazards was weaker for edema (p = 0.065).

**Transplantation.** Sensitivity analyses considering censoring at transplantation, excluding transplanted patients, a composite death/transplantation outcome and a Fine–Gray model gave broadly consistent results for the principal clinical predictors. These approaches estimate different quantities and should not be interpreted as interchangeable.

**All covariates.** In 276 trial participants with complete data (111 deaths), bilirubin, age, edema, albumin and stage remained associated with death. Cholesterol did not (hazard ratio 1.12 per doubling, 0.76 to 1.67).

![Adjusted hazard ratios](../results/figures/forest_cox.png)

**Figure 9.** Adjusted hazard ratios from the reference Cox model. The constant-coefficient estimates summarise associations across follow-up; prothrombin time requires the time-period interpretation described above.

## 4. Discussion

Bilirubin was the leading predictor in the classification and survival analyses, consistent with its role in the established Mayo prognostic model [2]. Albumin, prothrombin time, age and oedema also contributed information about clinical status and mortality associations. These findings are consistent with the clinical context of PBC, but they do not demonstrate causal effects.

The selected logistic regression model provides a relatively transparent prediction function and was competitive with more flexible classifiers. The study does not show that logistic regression is universally superior; the achievable discrimination and complexity trade-off depend on the sample, predictors and validation design.

The clinical data audit illustrates why rare or extreme measurements should not automatically be interpreted as errors. It also distinguishes structural missingness from sporadic missingness and supports a pragmatic use of median imputation under the evaluated configuration. Imputed model inputs are estimates, not verified clinical measurements.

### Limitations

- **Outcome validity:** recorded death during unequal follow-up is not a fixed-horizon mortality outcome. Excluding transplant recipients conditions on a post-baseline event. Survival methods are better suited to questions about prognosis over time.
- **Missing data:** study-design-dependent missingness is not resolved by single imputation. The mechanism of sporadic missingness is uncertain, and cohort-specific discrimination and calibration have not been established.
- **Measurement validity:** consistency with the public source dataset does not independently verify the original laboratory measurements.
- **Internal validation:** the same cross-validation framework was used for hyperparameter tuning and model-family selection. No nested cross-validation was performed. The held-out set was inspected during project review and subsequent implementation verification, so it is not a fresh independent validation cohort.
- **Generalisability:** the sample is small, historical and single-centre. No external validation was performed. Findings may not be transferable to contemporary clinical populations.
- **Survival assumptions and inference:** informative censoring is possible, proportional hazards does not hold for all predictors, and exploratory association tests should not be interpreted as causal or confirmatory evidence.

## 5. Conclusion

The study demonstrates a reproducible framework for combining clinical data assessment, supervised machine learning and survival analysis in PBC. Regularised logistic regression achieved useful internal discrimination while retaining a comparatively simple model representation. The survival analysis provides complementary insight into time-to-event associations and the role of competing transplantation events. Independent validation and more comprehensive investigation of structural missingness are required before any clinical application.

## Data and code availability

The dataset is publicly available from UCI [1]. The Python and R scripts, generated tables and figures, and detailed research methodology are included in the project repository. Dataset integrity is checked using SHA-256; fixed random seeds and automated tests support reproducibility. The detailed methodology is available in [docs/METHODOLOGY.md](../docs/METHODOLOGY.md).

## References

1. UCI Machine Learning Repository. Cirrhosis Patient Survival Prediction Dataset. [doi:10.24432/C5R02G](https://doi.org/10.24432/C5R02G).
2. Dickson ER, et al. Prognosis in primary biliary cirrhosis: model for decision making. *Hepatology*. 1989. [doi:10.1002/hep.1840100102](https://doi.org/10.1002/hep.1840100102).
3. Therneau TM, Grambsch PM. *Modeling Survival Data: Extending the Cox Model*. Springer; 2000. [doi:10.1007/978-1-4757-3294-8](https://doi.org/10.1007/978-1-4757-3294-8).
4. Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. *J Am Stat Assoc*. 1999. [doi:10.1080/01621459.1999.10474144](https://doi.org/10.1080/01621459.1999.10474144).
5. Nadeau C, Bengio Y. Inference for the generalization error. *Mach Learn*. 2003. [doi:10.1023/A:1024068626366](https://doi.org/10.1023/A:1024068626366).
6. Collins GS, et al. TRIPOD+AI statement: updated guidance for reporting clinical prediction models that use regression or machine learning methods. *BMJ*. 2024. [doi:10.1136/bmj-2023-078378](https://doi.org/10.1136/bmj-2023-078378).
