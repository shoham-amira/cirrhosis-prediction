# Time-to-event analysis: Kaplan-Meier, competing risks and Cox regression.
# All 418 patients are used. Transplantation is censored for the
# cause-specific hazard of death and is a competing event for absolute risk.
source(file.path("R", "common.R"))
library(cmprsk)

df <- load_data()
df$Platelets100 <- df$Platelets / 100

# ---- Follow-up and Kaplan-Meier ----------------------------------------------
overall <- survfit(Surv(Years, Death) ~ 1, data = df)
reverse_km <- survfit(Surv(Years, 1 - Death) ~ 1, data = df)
without_tx <- survfit(Surv(Years, Death) ~ 1, data = df, subset = Status != "CL")
at <- summary(overall, times = c(1, 3, 5, 10))
write_table(data.frame(years = at$time, at_risk = at$n.risk, survival = at$surv,
                       low = at$lower, high = at$upper), "km_overall")
median_row <- function(label, fit) {
  m <- summary(fit)$table
  data.frame(quantity = label, years = m[["median"]], low = m[["0.95LCL"]], high = m[["0.95UCL"]])
}
write_table(rbind(median_row("Median survival, transplant censored (n=418)", overall),
                  median_row("Median survival, transplants excluded (n=393)", without_tx),
                  median_row("Median follow-up, reverse Kaplan-Meier", reverse_km)), "km_medians")

df$AgeGroup <- cut(df$Age, c(0, 45, 60, Inf), labels = c("45 or younger", "46-60", "Over 60"))
trial <- df[df$Randomised, ]
trial$SGOTGroup <- factor(ifelse(trial$SGOT > 80, "Above 80 U/mL", "80 U/mL or below"))
trial$CholesterolGroup <- factor(ifelse(trial$Cholesterol > 200, "Above 200 mg/dL", "200 mg/dL or below"))
panels <- list(
  list("Age group (all patients)", "AgeGroup", df),
  list("Treatment (trial cohort)", "Drug", trial),
  list("Hepatomegaly (trial cohort)", "Hepatomegaly", trial),
  list("SGOT (trial cohort)", "SGOTGroup", trial),
  list("Cholesterol (trial cohort)", "CholesterolGroup", trial))
colours <- c(BLUE, ORANGE, AQUA)
log_rank <- NULL
open_png("kaplan_meier", 10, 6.4)
par(mfrow = c(2, 3), mar = c(4, 4, 3, 1), las = 1, bty = "l")
plot(overall, xlab = "Years", ylab = "Survival probability", col = BLUE, lwd = 2, ylim = c(0, 1),
     main = "All patients (95% CI)", mark.time = FALSE)
for (panel in panels) {
  formula <- as.formula(paste("Surv(Years, Death) ~", panel[[2]]))
  test <- survdiff(formula, data = panel[[3]])
  p <- pchisq(test$chisq, length(test$n) - 1, lower.tail = FALSE)
  log_rank <- rbind(log_rank, data.frame(comparison = panel[[1]], patients = sum(test$n), p = p))
  fit <- survfit(formula, data = panel[[3]])
  plot(fit, xlab = "Years", ylab = "Survival probability", ylim = c(0, 1), lwd = 2,
       col = colours, lty = seq_along(fit$strata), mark.time = FALSE, main = panel[[1]])
  legend("bottomleft", bty = "n", lwd = 2, col = colours, lty = seq_along(fit$strata),
         legend = sprintf("%s (n=%d)", sub(".*=", "", names(fit$strata)), fit$n))
  mtext(if (p < 0.001) "log-rank p<0.001" else sprintf("log-rank p=%.3f", p), cex = 0.65, adj = 1)
}
invisible(dev.off())
write_table(log_rank, "log_rank_tests")

# ---- Competing risks ---------------------------------------------------------
event <- c(C = 0, D = 1, CL = 2)[df$Status]
incidence <- cuminc(df$Years, event, cencode = 0)
risk_at <- timepoints(incidence, c(1, 3, 5, 10))$est
write_table(data.frame(years = c(1, 3, 5, 10), death = risk_at[1, ], transplant = risk_at[2, ],
                       one_minus_km = 1 - at$surv), "cumulative_incidence")
open_png("cumulative_incidence", 6, 4.2)
par(mar = c(4, 4, 1, 1), las = 1, bty = "l")
plot(incidence[[1]]$time, incidence[[1]]$est, type = "l", lwd = 2, col = BLUE, ylim = c(0, 0.7),
     xlab = "Years since registration", ylab = "Cumulative incidence")
lines(incidence[[2]]$time, incidence[[2]]$est, lwd = 2, col = ORANGE, lty = 2)
legend("topleft", bty = "n", lwd = 2, lty = 1:2, col = c(BLUE, ORANGE),
       legend = c("Death without transplant", "Transplant"))
invisible(dev.off())

# ---- Cox models --------------------------------------------------------------
# Main model: the five covariates of the published Mayo model. They are nearly
# complete in every patient, so neither imputation nor data-driven selection
# is needed.
mayo_formula <- reformulate(MAYO_COVARIATES, "Surv(Years, Death)")
mayo_data <- df[complete.cases(df[, MAYO_COVARIATES]), ]
mayo <- coxph(mayo_formula, data = mayo_data, x = TRUE)
mayo_table <- effect_table(mayo)
cat(sprintf("Main Cox model: %d patients, %d deaths\n", mayo$n, mayo$nevent))
write_table(transform(mayo_table, term = pretty_term(term)), "cox_mayo_model")
forest_plot(mayo_table, "forest_cox", "Adjusted hazard ratio (log scale)", c(0.25, 0.5, 1, 2, 5))

# The same model on the published scale, compared with Dickson et al. (1989).
published <- coxph(Surv(Years, Death) ~ Age + log(Bilirubin) + log(Albumin) + log(Prothrombin) + EdemaScore,
                   data = mayo_data)
write_table(data.frame(term = names(coef(published)), this_analysis = unname(coef(published)),
                       dickson_1989 = c(0.039, 0.871, -2.53, 2.38, 0.859)), "cox_vs_published_mayo")

# Secondary: every covariate, trial participants with complete data.
complete <- trial[complete.cases(trial[, FULL_COVARIATES]), ]
full <- coxph(reformulate(FULL_COVARIATES, "Surv(Years, Death)"), data = complete)
cat(sprintf("Full Cox model: %d patients, %d deaths\n", full$n, full$nevent))
univariable <- do.call(rbind, lapply(FULL_COVARIATES, function(v)
  effect_table(coxph(reformulate(v, "Surv(Years, Death)"), data = complete))))
merged <- merge(univariable, effect_table(full), by = "term", sort = FALSE,
                suffixes = c("_univariable", "_multivariable"))
write_table(transform(merged, term = pretty_term(term)), "cox_full_model")

# Treatment effect as randomised: all trial participants, unadjusted.
write_table(transform(effect_table(coxph(Surv(Years, Death) ~ Drug, data = trial)),
                      term = pretty_term(term)), "cox_treatment")

# ---- Assumptions -------------------------------------------------------------
ph_table <- function(model, label) {
  z <- cox.zph(model)$table
  data.frame(model = label, term = pretty_term(rownames(z)), chisq = z[, "chisq"], p = z[, "p"])
}
write_table(rbind(ph_table(mayo, "Main model"), ph_table(full, "Full model")),
            "cox_proportional_hazards_tests")
linear <- coxph(update(mayo_formula, . ~ . - log2_Bilirubin + Bilirubin), data = mayo_data)
write_table(data.frame(bilirubin_form = c("log2 (used)", "linear (original report)"),
                       AIC = c(AIC(mayo), AIC(linear))), "cox_functional_form")

# Hazard ratios before and after three years, without assuming proportionality.
split_data <- survSplit(Surv(Years, Death) ~ ., data = mayo_data, cut = 3, episode = "Period")
period_table <- do.call(rbind, lapply(1:2, function(k) {
  fit <- coxph(reformulate(MAYO_COVARIATES, "Surv(tstart, Years, Death)"),
               data = split_data[split_data$Period == k, ])
  cbind(period = c("0-3 years", "After 3 years")[k], deaths = fit$nevent, effect_table(fit))
}))
write_table(transform(period_table, term = pretty_term(term)), "cox_by_period")

# ---- Sensitivity to the handling of transplanted patients --------------------
mayo_event <- event[complete.cases(df[, MAYO_COVARIATES])]
excluded <- coxph(mayo_formula, data = mayo_data, subset = Status != "CL")
composite <- coxph(reformulate(MAYO_COVARIATES, "Surv(Years, Status != 'C')"), data = mayo_data)
fine_gray <- crr(mayo_data$Years, mayo_event, as.matrix(mayo_data[, MAYO_COVARIATES]))
fg <- summary(fine_gray)
sensitivity <- rbind(
  cbind(analysis = "Transplant censored (main)", mayo_table),
  cbind(analysis = "Transplanted patients excluded (original)", effect_table(excluded)),
  cbind(analysis = "Death or transplant", effect_table(composite)),
  data.frame(analysis = "Fine-Gray subdistribution hazard", term = MAYO_COVARIATES,
             estimate = fg$conf.int[, 1], low = fg$conf.int[, 3], high = fg$conf.int[, 4],
             p = fg$coef[, 5]))
write_table(transform(sensitivity, term = pretty_term(term)), "cox_transplant_sensitivity")

# ---- Discrimination with bootstrap optimism correction -----------------------
set.seed(SEED)
c_index <- function(model, data) {
  concordance(Surv(Years, Death) ~ predict(model, newdata = data), data = data, reverse = TRUE)$concordance
}
apparent <- c_index(mayo, mayo_data)
optimism <- replicate(300, {
  sample_data <- mayo_data[sample(nrow(mayo_data), replace = TRUE), ]
  refit <- coxph(mayo_formula, data = sample_data)
  c_index(refit, sample_data) - c_index(refit, mayo_data)
})
write_table(data.frame(apparent_c_index = apparent, optimism = mean(optimism),
                       corrected_c_index = apparent - mean(optimism)), "cox_c_index")
