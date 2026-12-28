# Methodological corrections

Each section covers one correction: what was wrong, why it matters, what replaced it, the principle behind it, and what it does to the results. "Cross-validated" figures come from training patients only (`results/tables/ablations.csv`). The original numbers were first reproduced exactly with `legacy/reproduce_original.py`, so the comparisons start from the same data and code.

## 1. Follow-up time was used as a predictor

- **What was wrong.** `N_Days` was an input to every classifier.
- **Why.** `N_Days` is the time from registration to death, transplantation or study end. It is unknown when a prediction would be made, and it is part of the outcome: patients who die tend to have short follow-up (median 3.0 years, against 6.0 for those censored alive).
- **Correction.** `N_Days` is excluded from the predictors, and a test enforces it. It is used only in the survival analysis, where it belongs.
- **Principle.** A predictor must be available at the time of prediction (temporal leakage).
- **Effect.** Removing only `N_Days` from the otherwise unchanged original script lowers test ROC-AUC from 0.845 to 0.811 (tuned logistic regression), from 0.866 to 0.814 (Random Forest) and from 0.861 to 0.788 (Gradient Boosting). In the corrected pipeline, adding it back raises cross-validated ROC-AUC by 0.011 for logistic regression and 0.029 for Random Forest.

## 2. Preprocessing used the test patients

- **What was wrong.** Outlier limits, quartile boundaries, imputation and p-value feature selection were computed on all patients, and the data were split afterwards.
- **Why.** Feature selection saw the test patients' outcomes. The test set was no longer independent.
- **Correction.** The split comes first. Every learned step is inside a scikit-learn `Pipeline`, so it is refitted on the training part of every fold. P-value filtering is gone; regularisation does that job inside the model.
- **Principle.** Every step that learns from data is part of the model and must be validated with it.
- **Effect.** The test estimate can now be interpreted as performance on unseen patients from the same source.

## 3. Censoring and transplantation were misread

- **What was wrong.** The report described `CL` patients as having "dropped out of follow-up", and said that patients without a recorded treatment "largely overlap" with them.
- **Why.** The [UCI documentation](https://archive.ics.uci.edu/dataset/878/cirrhosis+patient+survival+prediction+dataset-1) defines `C` as censored, `CL` as censored due to liver transplantation and `D` as death. Missing treatment marks the 106 patients who were followed but never randomised. Only 6 of the 25 transplanted patients are among them.
- **Correction.** The survival analysis uses all 418 patients. Transplantation is censored when estimating the hazard of death, and treated as a competing event when estimating absolute risk. Excluding these patients would condition on something that happens after baseline.
- **For classification**, transplanted patients are still excluded in the main analysis. Their outcome without a transplant is unknown, so either label would be a guess, and this keeps the original question. The choice was checked against three other outcome definitions (section 4).
- **Principle.** Censored means "not observed", not "survived" or "lost". Competing events need their own handling.
- **Effect.** Small here, because only 25 patients were transplanted: the Cox hazard ratios are similar under all four approaches (`cox_transplant_sensitivity.csv`). At 10 years the estimated risk of death is 53% allowing for transplantation and 56% if it is ignored.

## 4. Binary classification ignores follow-up length

- **What was wrong.** Being alive after two years and being alive after twelve were given the same label.
- **Why.** The label "alive" partly measures how recently a patient was enrolled. The classifier's output is the probability of a *recorded death during this study's follow-up*, not a risk over a defined period.
- **Correction.** The binary analysis is kept as the original research question, with this limitation stated. The Cox model is the appropriate tool for prognosis. A fixed three-year outcome was added as a sensitivity analysis; only 24 of 418 patients have unknown status at three years.
- **Principle.** With unequal follow-up, time-to-event methods use the partial information that a binary label discards.
- **Effect.** Cross-validated ROC-AUC for logistic regression is 0.83 for the main outcome, 0.83 with transplants counted as non-deaths, 0.82 for death or transplantation, and 0.88 for death within three years.

## 5. The sickest patients were coded as "missing"

- **What was wrong.** Bilirubin above 7.05 mg/dL was deleted as an outlier and then recoded as category 0, "missing". The report said that bilirubin was excluded; in fact this recoded version was used.
- **Why.** High bilirubin is the main sign of advanced PBC. Of the 49 patients affected, 84% died.
- **Correction.** No values are removed. Skewed laboratory values are log-transformed. The R script's removal of high copper, cholesterol, platelet and prothrombin values was dropped too.
- **Principle.** Outlier rules look for measurement errors. A skewed biomarker with plausible extreme values needs a transformation.
- **Effect.** Deleting values beyond the IQR limits, even when done without leakage, lowers cross-validated ROC-AUC by 0.019 (logistic regression) and 0.025 (Random Forest), though both differences are within two standard errors.

## 6. Missing data

- **What was wrong.** (a) `KNNImputer` was given one column at a time. (b) Variables were labelled MCAR when a series of tests was non-significant, and MAR otherwise. (c) In R, missing cholesterol, copper, triglycerides and platelets were set to "normal".
- **Why.** (a) With one column there are no other variables from which to find neighbours, so KNN reduces to the column mean. (b) A non-significant test does not demonstrate MCAR, and no test on observed data can separate MAR from MNAR. (c) This treats an unmeasured value as a favourable result.
- **What the pattern shows.** The missingness is mostly by design. Nine variables (treatment, three clinical signs and five laboratory tests) are missing together in all 106 non-randomised patients. MAR given enrolment is plausible, but it is an assumption.
- **Correction.** Imputation is fitted within folds, on all variables jointly and after scaling. Four strategies were compared. In R, the main Cox model uses only variables measured in nearly everyone (416 of 418 patients), and the wider models use trial participants with complete data.
- **Principle.** Missingness mechanisms are assumptions supported by study design, not test results.
- **Effect.** All four strategies are within 0.002 of each other in cross-validated ROC-AUC, so the simplest (median) is used. The apparent protective effect of high cholesterol (HR 0.54, p = 0.019) disappears: HR 1.12 per doubling, 95% CI 0.76 to 1.67.

## 7. Engineered features

- **`Fluid_Overload`** compared text values (`"Y"`) with the number 1 and was 0 for every patient. The report nevertheless described an association with mortality. It now means ascites together with any edema. It identifies 18 patients, all of whom died.
- **`INR`** was Prothrombin / 12. INR is (patient PT / mean normal PT)<sup>ISI</sup>, and neither the laboratory's mean normal PT nor the reagent's ISI was recorded. The feature was an exact rescaling of an existing one, so it was removed.
- **`Prothrombin_Albumin_Ratio`** was dropped because a chi-square test for categories was applied to a continuous variable (p = 0.41). The appropriate Mann-Whitney test gives p < 0.001.
- **Principle.** A feature is worth keeping if it improves out-of-sample prediction beyond its own components, not because it is associated with the outcome.
- **Effect.** Neither remaining feature improves cross-validated ROC-AUC by more than its standard error (changes from -0.002 to +0.004). They are not in the final model. The code and tests are kept.

## 8. Exclusion of histologic stage

- **What was wrong.** `Stage` was dropped as "irrelevant", although it was strongly associated with death in the project's own test (p = 1 x 10<sup>-9</sup>).
- **Why.** Stage was recorded at baseline and is a recognised measure of PBC severity. Observed mortality rises from 10% in stage 1 to 63% in stage 4.
- **Correction.** Stage is included.
- **Effect.** It adds little once blood tests are known (change of about 0.001). As it requires a biopsy, a model without it would be a reasonable alternative.

## 9. Model evaluation

- **Inverted SVM probabilities.** ROC-AUC was calculated from `1 - p`, giving 0.226. The correct value for the same model is 0.774. An AUC well below 0.5 is a sign of reversed labels.
- **Selection by train/test ratio.** The model with the smallest gap between training and test AUC was chosen. That uses the test set for selection, and a small gap says nothing about how good a model is. Models are now compared on identical repeated cross-validation folds (5 folds, 3 repeats). The simplest model within one standard error of the best is selected.
- **Repeated use of the test set.** The original tested six models, chose one, tuned it and tested it again. The test set is now used once, after all choices have been fixed.
- **Tuning.** Hyperparameters minimise log-loss, which rewards accurate probabilities. ROC-AUC only measures ranking. An early run tuned on ROC-AUC with a solver that also penalises the intercept, and chose a model whose risks were pulled towards 50%. Both were changed after seeing cross-validation results and before any corrected test result was examined.
- **Scaling.** Features are standardised. Regularised logistic regression penalises coefficients by size and the SVM kernel uses distances, so both depend on units. The original logistic regression also failed to converge without scaling. Tree-based models are unaffected.
- **Thresholds.** The classification threshold is set on out-of-fold training predictions (Youden index), not at 0.5 and not on the test set.
- **Reporting.** ROC-AUC, PR-AUC, sensitivity, specificity, F1, Brier score, calibration slope and intercept, and confusion matrices, with 95% bootstrap intervals for the performance metrics.

## 10. Cox regression

- **What was wrong.** Proportional hazards was never tested. Bilirubin was entered linearly. Laboratory values were cut into categories. "Missing" categories were collinear with each other. Kaplan-Meier axes started at 0.5.
- **Correction.** The main model uses the five variables of the published Mayo model, chosen before looking at the results. Its coefficients are close to those published (`cox_vs_published_mayo.csv`), which supports the implementation, although the patients overlap with the original ones, so this is not independent validation.
- **Assumption checks.** Log bilirubin fits much better than linear bilirubin (AIC 1514 against 1559). Prothrombin time violates proportional hazards (p = 0.002): its hazard ratio per 10% increase is 1.62 (1.32 to 1.98) in the first three years and 1.02 (0.82 to 1.28) afterwards. The single overall hazard ratio is therefore an average over time.
- **Principle.** A hazard ratio has a simple meaning only if the model's assumptions hold.

## 11. Descriptive table

- **What was wrong.** For small cell counts, the table helper applied a Kruskal-Wallis test to categorical data. It reported p = 0.32 for ascites and mortality, although 23 of 24 patients with ascites died. "Missing" was also tested as a category, which produced a spurious treatment-group difference in ascites (p < 0.001) that the report interpreted as indication bias.
- **Correction.** Fisher's exact test, with missing values counted but not tested, and treatment comparisons limited to the randomised groups.
- **Effect.** Ascites is strongly associated with death (p < 0.001) and balanced between treatment groups (14 of 158 and 10 of 154, p = 0.53). There is no evidence of indication bias, as expected in a randomised trial.
