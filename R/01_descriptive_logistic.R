# Baseline tables, and logistic regression for death during follow-up.
source(file.path("R", "common.R"))
library(glmnet)

df <- load_data()
df$Platelets100 <- df$Platelets / 100

# ---- Table 1 -----------------------------------------------------------------
continuous <- c("Age", "Bilirubin", "Cholesterol", "Albumin", "Copper", "Alk_Phos", "SGOT",
                "Tryglicerides", "Platelets", "Prothrombin", "Stage")
categorical <- c("Sex", "Ascites", "Hepatomegaly", "Spiders", "Edema")

# p-values use only the groups listed in `test_groups`. Missing values are
# counted but never treated as a category of their own.
baseline_table <- function(data, group, test_groups) {
  tested <- data[data[[group]] %in% test_groups, ]
  tested_group <- factor(tested[[group]])
  groups <- split(data, data[[group]])
  rows <- list()
  for (v in continuous) {
    cells <- vapply(groups, function(g) {
      x <- g[[v]][!is.na(g[[v]])]
      if (!length(x)) return("not measured")
      q <- quantile(x, c(0.5, 0.25, 0.75)); sprintf("%.1f (%.1f-%.1f)", q[1], q[2], q[3])
    }, "")
    p <- kruskal.test(tested[[v]], tested_group)$p.value
    rows[[v]] <- data.frame(variable = paste0(v, ", median (IQR)"), t(cells),
                            missing = sum(is.na(data[[v]])), p = p, check.names = FALSE)
  }
  for (v in categorical) {
    p <- fisher.test(table(tested[[v]], tested_group), workspace = 2e7)$p.value
    for (level in levels(data[[v]])[-1]) {
      cells <- vapply(groups, function(g) {
        x <- g[[v]][!is.na(g[[v]])]
        if (!length(x)) return("not measured")
        sprintf("%d (%.1f%%)", sum(x == level), 100 * mean(x == level))
      }, "")
      rows[[paste(v, level)]] <- data.frame(variable = paste0(v, " = ", level, ", n (%)"), t(cells),
                                            missing = sum(is.na(data[[v]])), p = p, check.names = FALSE)
    }
  }
  out <- do.call(rbind, rows)
  rbind(data.frame(variable = "Patients", t(vapply(groups, function(g) as.character(nrow(g)), "")),
                   missing = 0, p = NA, check.names = FALSE), out)
}

df$Outcome <- factor(df$Status, levels = c("C", "CL", "D"),
                     labels = c("Censored alive", "Transplanted", "Died"))
write_table(baseline_table(df, "Outcome", c("Censored alive", "Died")), "table1_by_outcome")
df$Cohort <- factor(ifelse(is.na(df$Drug), "Not randomised", as.character(df$Drug)),
                    levels = c("D-penicillamine", "Placebo", "Not randomised"))
write_table(baseline_table(df, "Cohort", c("D-penicillamine", "Placebo")), "table1_by_cohort")

# ---- Logistic regression -----------------------------------------------------
# Trial participants with complete data. The non-randomised patients lack nine
# covariates by design, so a "Missing" level would only encode trial enrolment.
trial <- df[df$Randomised & df$Status != "CL", ]
complete <- trial[complete.cases(trial[, FULL_COVARIATES]), ]
cat(sprintf("Logistic models: %d patients, %d deaths\n", nrow(complete), sum(complete$Death)))

fit_one <- function(v) effect_table(glm(reformulate(v, "Death"), binomial, data = complete))
univariable <- do.call(rbind, lapply(FULL_COVARIATES, fit_one))
multivariable <- effect_table(glm(reformulate(FULL_COVARIATES, "Death"), binomial, data = complete))
merged <- merge(univariable, multivariable, by = "term", suffixes = c("_univariable", "_multivariable"),
                sort = FALSE)
merged$term <- pretty_term(merged$term)
write_table(merged, "logistic_odds_ratios")
forest_plot(multivariable, "forest_logistic", "Adjusted odds ratio (log scale)",
            c(0.2, 0.5, 1, 2, 5, 10, 40))

# ---- LASSO -------------------------------------------------------------------
set.seed(SEED)
x <- model.matrix(reformulate(FULL_COVARIATES), complete)[, -1]
folds <- integer(nrow(complete))
for (k in 0:1) folds[complete$Death == k] <- sample(rep(1:10, length.out = sum(complete$Death == k)))
lasso <- cv.glmnet(x, complete$Death, family = "binomial", foldid = folds)
coefficients <- cbind(as.matrix(coef(lasso, s = "lambda.min")), as.matrix(coef(lasso, s = "lambda.1se")))
write_table(data.frame(term = pretty_term(rownames(coefficients)), lambda_min = coefficients[, 1],
                       lambda_1se = coefficients[, 2])[-1, ], "lasso_coefficients")
