# Clinical and biochemical predictors of mortality in primary biliary cholangitis: survival and classification analysis

Shoham Amira. Revised version. This report replaces the original, which is archived as `legacy/Cirrhosis_Diagnosis_Report_original.pdf`.

## Summary

**Background.** Primary biliary cholangitis (PBC) is a chronic autoimmune liver disease with a variable course. This study examined which baseline findings are associated with death, and how well machine learning models can use them.

**Methods.** Public data on 418 patients from the Mayo Clinic (1974 to 1984) were analysed. Six classifiers were compared by repeated cross-validation on 275 patients, and evaluated once on 118 others. Survival was analysed with Kaplan-Meier curves, cumulative incidence and Cox regression in all patients.

**Results.** Regularised logistic regression was selected, with a cross-validated ROC-AUC of 0.838 and a test ROC-AUC of 0.883 (95% CI 0.816 to 0.940). No other model was clearly better or worse on the test set. In the Cox model, higher bilirubin, older age, lower albumin, edema and longer prothrombin time were associated with death. D-penicillamine had no detectable effect on survival.

**Conclusion.** A few routine measurements, above all bilirubin, carry most of the prognostic information. The results come from one historical centre and have not been externally validated.

**Corrections.** The original report gave a test ROC-AUC of 0.845. That model used follow-up time as a predictor, and several other steps were incorrect. Section 5 lists the claims that have changed.

## 1. Data

The data are UCI dataset 878, derived from the Mayo Clinic trial of D-penicillamine against placebo. Of the 418 patients, 312 were randomised. A further 106 agreed to follow-up only, and nine variables were not recorded for any of them: treatment, ascites, hepatomegaly, spider angiomas, cholesterol, urine copper, alkaline phosphatase, SGOT and triglycerides.

Outcomes at the end of follow-up (July 1986) were:

- **D (161 patients):** died.
- **C (232 patients):** censored. They were alive at last contact, and what happened later is unknown.
- **CL (25 patients):** censored at liver transplantation. They did not drop out of the study.

All patients had PBC, but only those at histologic stage 4 had cirrhosis.

**Table 1. Baseline characteristics by outcome.** Median (interquartile range) or number (%) of patients with a recorded value. P-values compare patients who died with those censored alive.

| Characteristic | Censored alive (n=232) | Transplanted (n=25) | Died (n=161) | p |
|---|---|---|---|---|
| Age, years | 49.8 (41.4-56.8) | 41.0 (36.5-47.2) | 53.5 (46.6-61.3) | <0.001 |
| Male | 17 (7.3%) | 3 (12.0%) | 24 (14.9%) | 0.019 |
| Bilirubin, mg/dL | 0.9 (0.6-1.6) | 3.1 (1.3-3.5) | 3.2 (1.4-7.1) | <0.001 |
| Albumin, g/dL | 3.6 (3.4-3.8) | 3.5 (3.2-3.8) | 3.4 (3.1-3.6) | <0.001 |
| Prothrombin time, s | 10.4 (9.9-10.8) | 10.3 (10.0-10.7) | 11.0 (10.5-11.8) | <0.001 |
| Urine copper, ug/day | 52.0 (33.5-77.5) | 102.0 (69.0-129.5) | 111.0 (63.5-199.2) | <0.001 |
| Alkaline phosphatase, U/L | 1107.5 (794-1641) | 1345.0 (1028.5-1777.5) | 1664.0 (1029-2468) | <0.001 |
| SGOT, U/mL | 94.5 (71.3-129.0) | 127.0 (113.9-151.1) | 134.8 (99.3-176.7) | <0.001 |
| Cholesterol, mg/dL | 292.0 (245.2-360.0) | 343.5 (311.5-445.5) | 339.0 (257.5-454.0) | 0.004 |
| Platelets, 1000/mL | 256.0 (203.5-313.0) | 304.0 (248.0-372.0) | 224.0 (158.0-312.5) | 0.011 |
| Ascites | 1 (0.6%) | 0 (0.0%) | 23 (18.4%) | <0.001 |
| Hepatomegaly | 60 (35.7%) | 12 (63.2%) | 88 (70.4%) | <0.001 |
| Spider angiomas | 33 (19.6%) | 5 (26.3%) | 52 (41.6%) | <0.001 |
| Edema despite diuretics | 1 (0.4%) | 0 (0.0%) | 19 (11.8%) | <0.001 |
| Histologic stage | 3 (2-3) | 3 (3-4) | 4 (3-4) | <0.001 |

The two treatment groups were similar at baseline. Those given D-penicillamine were somewhat older (median 51.9 against 48.1 years, p = 0.020). Ascites was equally common (14 of 158 and 10 of 154, p = 0.53).

## 2. Methods

### 2.1 Classification

The outcome was death (D) against censored alive (C). Transplanted patients were excluded because their outcome without a transplant is unknown. Three other definitions were examined as sensitivity analyses.

Predictors were 16 variables recorded at baseline. Follow-up time was excluded because it is unknown at the time of prediction. Treatment was excluded because its missing values identify the non-randomised patients.

The patients were divided at random into a training set (275 patients, 113 deaths) and a test set (118 patients, 48 deaths), with equal proportions of deaths. Skewed laboratory values were log-transformed, all variables were standardised, and missing values were replaced by the median. These steps were refitted within each training fold.

Logistic regression, decision tree, support vector machine (SVM), random forest, AdaBoost and gradient boosting were tuned on the same 15 folds (5-fold cross-validation, repeated three times). Hyperparameters were chosen by log-loss. The simplest model with a ROC-AUC within one standard error of the best was selected. Classification thresholds were set on out-of-fold training predictions. Confidence intervals come from 2,000 bootstrap samples of the test set.

### 2.2 Logistic regression for association

Odds ratios were estimated in the 258 randomised patients with complete data who were not transplanted (111 deaths). LASSO was used to see which variables remain under regularisation.

### 2.3 Survival analysis

All 418 patients were included. Transplantation was censored in the Kaplan-Meier and Cox analyses and treated as a competing event for cumulative incidence. The main Cox model used the five variables of the published Mayo model: age, bilirubin, albumin, prothrombin time and edema. Two patients without a prothrombin time were excluded. Proportional hazards was tested with scaled Schoenfeld residuals. The C-index was corrected for optimism with 300 bootstrap samples.

## 3. Results

### 3.1 Preprocessing choices

These comparisons used training patients only.

![Effect of preprocessing choices](../results/figures/ablations.png)

**Figure 1.** Change in cross-validated ROC-AUC compared with the reference pipeline.

- The four imputation methods gave nearly identical results, so the simplest was used.
- Deleting values outside the usual interquartile limits lowered ROC-AUC by about 0.02. For bilirubin, that rule removes 49 patients' values, and 84% of those patients died.
- The prothrombin/albumin ratio and fluid overload (ascites with edema) did not improve prediction. All 18 patients with fluid overload died, but the models already had both components.
- Adding follow-up time raised ROC-AUC, as expected for a variable that contains information about the outcome.

### 3.2 Model comparison

**Table 2. Performance of the six models.** The test set contained 118 patients, 41% of whom died.

| Model | CV ROC-AUC (SE) | Test ROC-AUC (95% CI) | PR-AUC | Sensitivity | Specificity | F1 |
|---|---|---|---|---|---|---|
| **Logistic regression** | 0.838 (0.027) | 0.883 (0.816-0.940) | 0.832 | 0.854 | 0.771 | 0.781 |
| SVM | 0.858 (0.026) | 0.855 (0.782-0.920) | 0.787 | 0.688 | 0.843 | 0.717 |
| Random forest | 0.829 (0.029) | 0.856 (0.780-0.920) | 0.800 | 0.688 | 0.857 | 0.725 |
| Gradient boosting | 0.817 (0.031) | 0.861 (0.790-0.924) | 0.810 | 0.667 | 0.857 | 0.711 |
| AdaBoost | 0.810 (0.035) | 0.853 (0.780-0.918) | 0.781 | 0.750 | 0.829 | 0.750 |
| Decision tree | 0.743 (0.033) | 0.838 (0.762-0.906) | 0.746 | 0.771 | 0.829 | 0.763 |

The SVM had the highest cross-validated ROC-AUC. Logistic regression was within one standard error of it and is simpler, so it was selected (L1 penalty, C = 0.3).

Five of the six models scored higher on the test set than in cross-validation. This suggests that the test patients happened to be easier to classify, and that the cross-validated value of 0.84 is the more cautious estimate. The 95% intervals for the difference from logistic regression include zero for every other model.

![ROC and precision-recall curves](../results/figures/roc_pr_curves.png)

**Figure 2.** Test-set ROC and precision-recall curves.

![Confusion matrices](../results/figures/confusion_matrices.png)

**Figure 3.** Test-set confusion matrices. The selected model identified 41 of 48 deaths and wrongly flagged 16 of 70 patients alive at last contact.

![Calibration](../results/figures/calibration.png)

**Figure 4.** Calibration of the selected model (slope 1.22, intercept -0.24, Brier score 0.138). Predicted risks were somewhat too high for low-risk patients. The intervals are wide.

![Permutation importance](../results/figures/permutation_importance.png)

**Figure 5.** Permutation importance. Bilirubin contributed most, followed by prothrombin time and age. Correlated variables can share or hide importance, so a low value does not show that a variable is irrelevant.

### 3.3 Other outcome definitions

**Table 3. Cross-validated ROC-AUC (SE) by outcome definition.** Fixed, untuned models; no test patients were used.

| Outcome | Patients (events) | Logistic regression | Random forest |
|---|---|---|---|
| Death, transplants excluded (main) | 275 (113) | 0.832 (0.028) | 0.837 (0.029) |
| Death, transplants counted as non-deaths | 300 (113) | 0.834 (0.033) | 0.829 (0.036) |
| Death or transplantation | 300 (138) | 0.819 (0.039) | 0.816 (0.039) |
| Death within three years | 280 (54) | 0.875 (0.032) | 0.872 (0.030) |

The handling of transplanted patients made little difference.

### 3.4 Factors associated with death: logistic regression

After adjustment for all 17 covariates, three variables were associated with recorded death at the 5% level: prothrombin time (odds ratio 2.11 per 10% increase, 95% CI 1.37 to 3.25), alkaline phosphatase (1.60 per doubling, 1.11 to 2.30) and age (1.04 per year, 1.00 to 1.08). Bilirubin had an odds ratio of 1.45 per doubling (0.97 to 2.16). With 111 deaths and 17 correlated covariates, the individual estimates are imprecise, and these odds ratios ignore follow-up time. Bilirubin, prothrombin time, alkaline phosphatase, copper, age and stage remained in the more strongly penalised LASSO model.

![Adjusted odds ratios](../results/figures/forest_logistic.png)

**Figure 6.** Adjusted odds ratios for recorded death.

### 3.5 Survival

Median survival was 9.3 years (95% CI 8.5 to 10.5), and median follow-up was 6.5 years. Estimated survival was 80% at three years, 70% at five years and 44% at ten years. At ten years, the cumulative incidence was 53% for death without transplantation and 8% for transplantation.

![Kaplan-Meier curves](../results/figures/kaplan_meier.png)

**Figure 7.** Kaplan-Meier curves. Subgroup curves for variables that were recorded only in the trial are limited to trial participants.

Survival was worse with older age, hepatomegaly and high SGOT, and similar in the two treatment groups (hazard ratio for D-penicillamine 1.06, 95% CI 0.75 to 1.50). The 21 patients with cholesterol of 200 mg/dL or below had more early deaths. This is a small group. Low cholesterol may reflect advanced liver failure, but the data cannot show this.

![Cumulative incidence](../results/figures/cumulative_incidence.png)

**Figure 8.** Cumulative incidence of death and transplantation.

### 3.6 Cox regression

**Table 4. Main Cox model** (416 patients, 160 deaths; C-index 0.835, corrected for optimism 0.831).

| Variable | Hazard ratio (95% CI) | p |
|---|---|---|
| Age, per year | 1.04 (1.03-1.06) | <0.001 |
| Bilirubin, per doubling | 1.82 (1.62-2.04) | <0.001 |
| Albumin, per g/dL | 0.47 (0.31-0.71) | <0.001 |
| Prothrombin time, per 10% increase | 1.25 (1.09-1.45) | 0.002 |
| Edema, none to refractory | 2.46 (1.45-4.20) | <0.001 |

The coefficients are close to those published for the Mayo model. The patients overlap, so this checks the analysis but does not validate the model independently.

**Assumptions.** Log-transformed bilirubin fitted better than untransformed bilirubin (AIC 1514 against 1559). Proportional hazards was violated for prothrombin time (p = 0.002): its hazard ratio per 10% increase was 1.62 (1.32 to 1.98) during the first three years and 1.02 (0.82 to 1.28) afterwards. Prothrombin time at baseline therefore appears informative mainly about early deaths. The evidence against proportional hazards was weaker for edema (p = 0.065).

**Transplantation.** Censoring transplanted patients, excluding them, combining transplantation with death, and the Fine-Gray model all led to the same conclusions.

**All covariates.** In 276 trial participants with complete data (111 deaths), bilirubin, age, edema, albumin and stage remained associated with death. Cholesterol did not (hazard ratio 1.12 per doubling, 0.76 to 1.67).

## 4. Discussion

Bilirubin was the strongest predictor in both the classification and survival analyses. This agrees with the Mayo model and with the biology of PBC, in which bilirubin rises as bile ducts are lost. Albumin and prothrombin time reflect the liver's capacity to make proteins, and edema reflects advanced disease.

More flexible models did not clearly outperform logistic regression. With only 113 deaths in the training set, there may be too little data for them to show an advantage. A simple model is also easier to check and explain.

**Limitations.**

- The binary outcome ignores the length of follow-up. A patient censored after two years counts the same as one alive after twelve. The Cox model or the three-year outcome is preferable for prognosis.
- The test set is small, and one random split can be favourable or unfavourable.
- All patients were treated at one centre before ursodeoxycholic acid became standard therapy. Predicted risks are unlikely to apply to patients today, and external validation is needed.
- Imputation assumes that values are missing at random given enrolment in the trial. This is plausible from the study design but cannot be tested.
- The solver for logistic regression and the tuning metric were changed after cross-validation results had been seen, but before any corrected test result was examined.
- The associations are not causal effects.

## 5. Claims changed from the original report

| Original claim | Revised finding |
|---|---|
| Final model: test ROC-AUC 0.845 | The model used follow-up time. Without it, the original procedure gives 0.811. The corrected model has a cross-validated ROC-AUC of 0.838 and a test ROC-AUC of 0.883 on a different test set, so the test values are not directly comparable |
| CL patients dropped out, and largely overlap with those lacking treatment data | They received a liver transplant. Only 6 of 25 lack treatment data |
| More ascites with D-penicillamine suggests indication bias | Treatment was randomised and ascites was balanced (p = 0.53). The original test counted "missing" as a category |
| No significant association between ascites and death (Table 1, p = 0.32) | Strong association (p < 0.001). The original used an unsuitable test |
| High cholesterol is associated with lower mortality (HR 0.54) | Not supported. Missing cholesterol had been coded as normal |
| Lower albumin and higher mortality "runs counter to clinical expectations" | This is the expected direction: albumin falls as liver function declines |
| Mortality is 3.6 and 4.5 times higher in the top quartiles of alkaline phosphatase | These were odds ratios, not risk ratios. The association remains, at 1.60 per doubling |
| Fluid overload was associated with mortality | The variable was zero for every patient. Once corrected, it identifies 18 patients, all of whom died, but does not improve prediction |
| INR was calculated from prothrombin time | INR cannot be calculated from these data. The variable was removed |
| Bilirubin was excluded because of outliers | It was used, with 49 high values recoded as missing. It is the strongest predictor |
| SVM performed much worse (ROC-AUC 0.23) | The probabilities were inverted. The correct value was 0.77 |
| Variables were shown to be MCAR or MAR by testing | These mechanisms cannot be established by such tests. Most values are missing by design |
| Stage is irrelevant | Stage is associated with death, but adds little once laboratory values are known |

## References

1. Dickson ER, Grambsch PM, Fleming TR, Fisher LD, Langworthy A. Prognosis in primary biliary cirrhosis: model for decision making. *Hepatology* 1989;10:1-7.
2. Fleming TR, Harrington DP. *Counting Processes and Survival Analysis*. Wiley, 1991.
3. Therneau TM, Grambsch PM. *Modeling Survival Data: Extending the Cox Model*. Springer, 2000.
4. Fine JP, Gray RJ. A proportional hazards model for the subdistribution of a competing risk. *J Am Stat Assoc* 1999;94:496-509.
5. Collins GS, et al. TRIPOD+AI statement. *BMJ* 2024;385:e078378.
6. Cirrhosis Patient Survival Prediction. UCI Machine Learning Repository, 2023. doi:10.24432/C5R02G.
