# Load required libraries
library(readr)
library(dplyr)
library(survival)
library(broom)
library(purrr)
library(openxlsx)
library(forestplot)
library(grid)
library(stringr)
library(glmnet)

source("mechkar_reduced.R")

# Reading data
df <- read.csv("cirrhosis.csv") %>% select(-Stage)

# Filtering and cleaning without deleting ID and N_Days
df_filtered <- df %>%
  filter(Status %in% c("D", "C")) %>%
  mutate(Age = Age / 365)

# Exclude ID from summary tables only
summary_vars <- setdiff(names(df_filtered), c("ID"))

# Identify categorical variables and convert to factors
factor_vars <- c("Status", "Drug", "Sex", "Ascites", "Hepatomegaly", "Spiders", "Edema")
df_filtered[factor_vars] <- lapply(df_filtered[factor_vars], as.factor)

# Handling extreme numeric values
numeric_limits <- list(
  Cholesterol = c(50, 1500), Copper = c(9, 500), Alk_Phos = c(10, 14000),
  Bilirubin = c(0, 40), Albumin = c(1.5, 6.0), SGOT = c(5, 400),
  Tryglicerides = c(10, 500), Platelets = c(10, 600), Prothrombin = c(0.1, 17)
)

for (var in names(numeric_limits)) {
  limits <- numeric_limits[[var]]
  original_na_count <- sum(is.na(df_filtered[[var]]))
  df_filtered[[var]][df_filtered[[var]] < limits[1] | df_filtered[[var]] > limits[2]] <- NA
  new_na_count <- sum(is.na(df_filtered[[var]]))
  cat(var, ":", new_na_count - original_na_count, "values replaced with NA\n")
}

# Generate Table 1 summaries stratified by Status and Drug
tab1_status <- Table1(data = df_filtered[, summary_vars], y = "Status", factorVars = factor_vars)
tab1_status <- tab1_status[tab1_status[, 1] != "Status", ]
write.csv(tab1_status, "table1_status.csv")

tab1_drug <- Table1(data = df_filtered[, summary_vars], y = "Drug", factorVars = factor_vars)
tab1_drug <- tab1_drug[tab1_drug[, 1] != "Drug", ]
write.csv(tab1_drug, "table1_drug.csv")

# PART 2
# Step 1: Find variables with missing values (NA)
cols_with_na <- names(df_filtered)[sapply(df_filtered, function(x) any(is.na(x)))]

# Step 2: Print the names of variables with missing data
print(paste("Variables with missing values:", paste(cols_with_na, collapse = ", ")))

# List of categorical variables that have missing data
categorical_with_na <- c("Ascites", "Spiders", "Hepatomegaly")

# Loop through categorical variables and replace NA with "Missing"
for (col_name in categorical_with_na) {
  if (!("Missing" %in% levels(df_filtered[[col_name]]))) {
    levels(df_filtered[[col_name]]) <- c(levels(df_filtered[[col_name]]), "Missing")
  }
  df_filtered[[col_name]][is.na(df_filtered[[col_name]])] <- "Missing"
  cat(paste0("Missing values in ", col_name, " replaced with 'Missing'
"))
}


# Categorize numeric variables based on medical thresholds
# Cholesterol: ≤200 = Normal_or_Low, >200 = High
# Categorize Cholesterol and assign missing values to "Normal_or_Low" to stabilize the model
cholesterol_cut <- cut(df_filtered$Cholesterol,
                       breaks = c(-Inf, 200, Inf),
                       labels = c("Normal_or_Low", "High"),
                       include.lowest = TRUE)
df_filtered$Cholesterol <- cholesterol_cut
df_filtered$Cholesterol[is.na(df_filtered$Cholesterol)] <- "Normal_or_Low"
df_filtered$Cholesterol <- factor(df_filtered$Cholesterol, levels = c("Normal_or_Low", "High"))

# Copper: ≤150 = Normal_or_Low, >150 = High
# Categorize Copper and assign missing values to "Normal_or_Low" to stabilize the model
copper_cut <- cut(df_filtered$Copper,
                  breaks = c(-Inf, 150, Inf),
                  labels = c("Normal_or_Low", "High"),
                  include.lowest = TRUE)
df_filtered$Copper <- copper_cut
df_filtered$Copper[is.na(df_filtered$Copper)] <- "Normal_or_Low"
df_filtered$Copper <- factor(df_filtered$Copper, levels = c("Normal_or_Low", "High"))
#Alk_Phos
# Calculate quartiles (Q1, Q2, Q3, Q4) for Alk_Phos, excluding missing values
quantiles <- quantile(df_filtered$Alk_Phos, probs = c(0, 0.25, 0.5, 0.75, 1), na.rm = TRUE)
# Categorize Alk_Phos based on quartile ranges
df_filtered$Alk_Phos <- cut(
  df_filtered$Alk_Phos,
  breaks = quantiles,
  labels = c("Q1", "Q2", "Q3", "Q4"),
  include.lowest = TRUE
)
# Add "Missing" category for NA values
df_filtered$Alk_Phos <- addNA(df_filtered$Alk_Phos)
levels(df_filtered$Alk_Phos)[is.na(levels(df_filtered$Alk_Phos))] <- "Missing"

# SGOT: ≤80 = Normal_or_Low, >80 = High
sgot_cut <- cut(df_filtered$SGOT,
                breaks = c(-Inf, 80, Inf),
                labels = c("Normal_or_Low", "High"))
df_filtered$SGOT <- addNA(sgot_cut)
levels(df_filtered$SGOT)[is.na(levels(df_filtered$SGOT))] <- "Missing"

# Tryglicerides: ≤150 = Normal, >150 = High
# Categorize Tryglicerides and assign missing values to "Normal" to stabilize the model
tri_cut <- cut(df_filtered$Tryglicerides,
               breaks = c(-Inf, 150, Inf),
               labels = c("Normal", "High"),
               include.lowest = TRUE)
df_filtered$Tryglicerides <- tri_cut
df_filtered$Tryglicerides[is.na(df_filtered$Tryglicerides)] <- "Normal"
df_filtered$Tryglicerides <- factor(df_filtered$Tryglicerides, levels = c("Normal", "High"))

# Platelets: <150 = Low, 150–400 = Normal, >400 = High
# Categorize Platelets into Low, Normal, and High based on medical thresholds,
# and assign missing values directly to the "Normal" group to avoid model instability.
df_filtered$Platelets <- cut(df_filtered$Platelets,
                             breaks = c(-Inf, 150, 400, Inf),
                             labels = c("Low", "Normal", "High"),
                             right = FALSE)

df_filtered$Platelets[is.na(df_filtered$Platelets)] <- "Normal"
df_filtered$Platelets <- factor(df_filtered$Platelets, levels = c("Normal", "Low", "High"))

# Combine 'S' and 'Y' into "Present" and overwrite the Edema variable
df_filtered$Edema <- as.character(df_filtered$Edema)
df_filtered$Edema[df_filtered$Edema %in% c("S", "Y")] <- "Present"
df_filtered$Edema[df_filtered$Edema == "N"] <- "None"
df_filtered$Edema <- factor(df_filtered$Edema, levels = c("None", "Present"))

# Define a list of variables for univariate analysis
vars <- c("Drug", "Age", "Sex", "Hepatomegaly", "Spiders", 
          "Bilirubin", "Cholesterol", "Albumin", "Copper", "Alk_Phos", "Edema", 
          "SGOT", "Tryglicerides", "Platelets", "Prothrombin")

# Only categorical variables
categorical_vars <- c("Drug", "Ascites", "Spiders", "Hepatomegaly",
                      "Cholesterol", "Copper", "Alk_Phos", "SGOT", 
                      "Tryglicerides", "Platelets")

df_filtered[categorical_vars] <- lapply(df_filtered[categorical_vars], as.factor)

# Create univariate logistic regression models for each variable
univ_models <- map(vars, ~ glm(reformulate(.x, response = "Status"), family = "binomial", data = df_filtered))

# Summarize the results from the univariate models
univ_results <- map2_dfr(univ_models, vars, ~ {
  tidy(.x, exponentiate = TRUE, conf.int = TRUE) %>%
    filter(term != "(Intercept)") %>%
    mutate(Variable = term) %>%
    select(Variable, OR = estimate, CI_low = conf.low, CI_high = conf.high, p.value)
})

lasso_data <- df_filtered[, c(vars, "Status")]
lasso_data <- na.omit(lasso_data)

x <- model.matrix(Status ~ ., data = lasso_data)[ , -1]
y <- as.numeric(lasso_data$Status == "D")


# Run LASSO with cross-validation
lasso_cv <- cv.glmnet(x, y, alpha = 1, family = "binomial", nfolds = 5)

# Extract coefficients at best lambda
lasso_coef <- coef(lasso_cv, s = "lambda.min")

# Filter non-zero coefficients
lasso_features <- as.matrix(lasso_coef)
lasso_features <- lasso_features[lasso_features[, 1] != 0, , drop = FALSE]
lasso_features_df <- data.frame(
  Variable = rownames(lasso_features),
  Coefficient = lasso_features[, 1]
)

# Remove intercept
lasso_features_df <- lasso_features_df[lasso_features_df$Variable != "(Intercept)", ]

# Save LASSO table
write.csv(lasso_features_df, "lasso_selected_variables.csv", row.names = FALSE)


# Create a multivariate logistic regression model using all variables
formula_multi <- reformulate(vars, response = "Status")
multi_model <- glm(formula_multi, family = "binomial", data = df_filtered)

# Summarize the results from the multivariate model
multi_results <- tidy(multi_model, exponentiate = TRUE, conf.int = TRUE) %>%
  filter(term != "(Intercept)") %>%
  mutate(Variable = term) %>%
  select(Variable, OR = estimate, CI_low = conf.low, CI_high = conf.high, p.value)

# Merge the univariate and multivariate results into one combined table
combined_table <- full_join(univ_results, multi_results, by = "Variable", suffix = c("_univ", "_multi")) %>%
  mutate(
    Univariate = sprintf("%.3f (%.3f–%.3f)", OR_univ, CI_low_univ, CI_high_univ),
    p_Univ = sprintf("%.3f", p.value_univ),
    Multivariate = ifelse(is.na(OR_multi), "NA (NA–NA)", sprintf("%.3f (%.3f–%.3f)", OR_multi, CI_low_multi, CI_high_multi)),
    p_Multi = ifelse(is.na(p.value_multi), "NA", sprintf("%.3f", p.value_multi))
  ) %>%
  select(Variable, Univariate, p_Univ, Multivariate, p_Multi)
# Force unstable rows to display NA (NA–NA) in Multivariate
combined_table$Multivariate[combined_table$Variable == "SGOTMissing"] <- "NA (NA–NA)"
combined_table$p_Multi[combined_table$Variable == "SGOTMissing"] <- "NA"

# Correcting non-standard dash characters (if needed)
combined_table[] <- lapply(combined_table, function(x) gsub("–", "-", x))
combined_table[] <- lapply(combined_table, function(x) gsub("–", "-", x))

# Save the combined table to a CSV file
write.csv(combined_table, "combined_table.csv", row.names = FALSE, fileEncoding = "UTF-8")

#### Forest Plot for Multivariate Logistic Regression ####


# Load combined table
combined_table <- read_csv("combined_table.csv")

# שלב 1: חילוץ ערכים מספריים מהעמודה Multivariate
ci_parts <- str_match(combined_table$Multivariate, "([0-9\\.]+) \\(([0-9\\.]+)-([0-9\\.]+)\\)")
combined_table$OR <- as.numeric(ci_parts[, 2])
combined_table$Lower_CI <- as.numeric(ci_parts[, 3])
combined_table$Upper_CI <- as.numeric(ci_parts[, 4])
combined_table$p_clean <- as.numeric(gsub("<", "", trimws(combined_table$p_Multi)))

# שלב 2: סינון שורות לא תקינות והסרת SGOTMissing
combined_table <- combined_table %>%
  filter(!is.na(OR) & !is.na(Lower_CI) & !is.na(Upper_CI)) %>%
  filter(Variable != "SGOTMissing")

# שלב 3: טבלת טקסט עבור תוויות הגרף
tabletext <- cbind(
  c("Variables", combined_table$Variable),
  c("Odds Ratio (95% CI)",
    paste0(round(combined_table$OR, 3), " (",
           round(combined_table$Lower_CI, 3), "–",
           round(combined_table$Upper_CI, 3), ")")),
  c("P Value",
    ifelse(combined_table$p_clean < 0.001, "<0.001", round(combined_table$p_clean, 3)))
)

# שלב 4: ערכים עבור הפורסט עצמו
mean  <- c(NA, combined_table$OR)
lower <- c(NA, combined_table$Lower_CI)
upper <- c(NA, combined_table$Upper_CI)

# שלב 5: פתיחת PDF לשמירה
pdf("forestplot_multivariate_labeled.pdf", width = 10, height = 7)

# שלב 6: ציור הגרף
forestplot(
  labeltext = tabletext,
  mean = mean,
  lower = lower,
  upper = upper,
  zero = 1,
  xlog = FALSE,
  xlim = c(0, 7),
  graph.pos = 3,
  boxsize = 0.2,
  col = fpColors(box = "black", line = "black", summary = "black"),
  xlab = "Odds Ratio (OR)",
  title = "Multivariate Logistic Regression",
  txt_gp = fpTxtGp(
    label = gpar(fontsize = 10),
    ticks = gpar(fontsize = 8),
    xlab = gpar(fontsize = 10),
    title = gpar(fontface = "bold")
  )
)

# שלב 7: סגירת קובץ ה-PDF
dev.off()

#### PART 3: Cox Regression Analysis

summary(multi_model)

df_filtered$Status_Binary <- ifelse(df_filtered$Status == "D", 1, 0)


# Step 1: Define variables after filtering out ID and Status
vars <- setdiff(colnames(df_filtered), c("N_Days", "Status_Binary", "ID", "Status"))

# Function for univariate Cox model
run_univ_cox <- function(var) {
  formula <- reformulate(var, response = "Surv(N_Days, Status_Binary)")
  model <- coxph(formula, data = df_filtered)
  tidy(model, exponentiate = TRUE, conf.int = TRUE) %>%
    filter(term != "(Intercept)") %>%
    mutate(Variable = term) %>%
    select(Variable, OR_univ = estimate, CI_low_univ = conf.low, CI_high_univ = conf.high, p.value_univ = p.value)
}

# Run univariate models and bind results into one table
univ_results <- bind_rows(lapply(vars, run_univ_cox))

# Step 2: Multivariate Cox model
formula_multi <- reformulate(vars, response = "Surv(N_Days, Status_Binary)")
multi_model <- coxph(formula_multi, data = df_filtered)

multi_results <- tidy(multi_model, exponentiate = TRUE, conf.int = TRUE) %>%
  filter(term != "(Intercept)") %>%
  mutate(Variable = term) %>%
  select(Variable, OR_multi = estimate, CI_low_multi = conf.low, CI_high_multi = conf.high, p.value_multi = p.value)

# Step 3: Merge univariate and multivariate results into a single table
combined_table <- full_join(univ_results, multi_results, by = "Variable") %>%
  mutate(
    Univariate = sprintf("%.3f (%.3f–%.3f)", OR_univ, CI_low_univ, CI_high_univ),
    p_Univ = sprintf("%.3f", p.value_univ),
    Multivariate = ifelse(is.na(OR_multi), "NA (NA–NA)", sprintf("%.3f (%.3f–%.3f)", OR_multi, CI_low_multi, CI_high_multi)),
    p_Multi = ifelse(is.na(p.value_multi), "NA", sprintf("%.3f", p.value_multi))
  ) %>%
  select(Variable, Univariate, p_Univ, Multivariate, p_Multi)

# Print full table
print(combined_table, n = Inf, row.names = FALSE)

# Export table to CSV
write.csv(combined_table, "combined_cox_table.csv", row.names = FALSE, fileEncoding = "UTF-8")

# -------- Forest Plot for Multivariate Model --------


# Extract HR and CI values from the Multivariate column
ci_parts <- str_match(combined_table$Multivariate, "([0-9\\.]+) \\(([0-9\\.]+)–([0-9\\.]+)\\)")
combined_table$HR <- as.numeric(ci_parts[, 2])
combined_table$Lower_CI <- as.numeric(ci_parts[, 3])
combined_table$Upper_CI <- as.numeric(ci_parts[, 4])
combined_table$p_clean <- as.numeric(gsub("<", "", trimws(combined_table$p_Multi)))

# Remove rows with missing HR or CI values
combined_table <- combined_table %>%
  filter(!is.na(HR) & !is.na(Lower_CI) & !is.na(Upper_CI))

# Table for labeling the forest plot
tabletext <- cbind(
  c("Variable", combined_table$Variable),
  c("Hazard Ratio (95% CI)",
    paste0(round(combined_table$HR, 3), " (",
           round(combined_table$Lower_CI, 3), "–",
           round(combined_table$Upper_CI, 3), ")")),
  c("P Value",
    ifelse(combined_table$p_clean < 0.001, "<0.001", round(combined_table$p_clean, 3)))
)

# Values for the plot
mean  <- c(NA, combined_table$HR)
lower <- c(NA, combined_table$Lower_CI)
upper <- c(NA, combined_table$Upper_CI)

# Save forest plot to file
pdf("forestplot_COX_multivariate.pdf", width = 8, height = 6)
forestplot(
  labeltext = tabletext,
  mean = mean,
  lower = lower,
  upper = upper,
  zero = 1,
  xlog = FALSE,
  xlim = c(0, max(upper, na.rm = TRUE) * 1.2),
  graph.pos = 3,
  boxsize = 0.2,
  col = fpColors(box = "black", line = "black", summary = "black"),
  xlab = "Hazard Ratio (HR)",
  title = "Multivariate Cox Regression",
  txt_gp = fpTxtGp(
    label = gpar(fontsize = 10),
    ticks = gpar(fontsize = 8),
    xlab = gpar(fontsize = 10),
    title = gpar(fontface = "bold")
  )
)
dev.off()

# -------- Kaplan-Meier Survival Curves --------

# Kaplan-Meier curve for all patients (no grouping)
km_all <- survfit(Surv(N_Days, Status_Binary) ~ 1, data = df_filtered)

pdf("kaplan_meier_COX_overall.pdf", width = 8, height = 6)
plot(km_all,
     ylim = c(0.5, 1),
     col = "darkgreen",
     lwd = 2,
     xlab = "Time (Days)",
     ylab = "Survival Probability",
     main = "Kaplan-Meier Estimate (Overall)")
dev.off()

# Kaplan-Meier curve by Age
df_filtered$AgeGroup <- cut(df_filtered$Age,
                            breaks = c(0, 45, 60, Inf),
                            labels = c("Young", "Middle", "Old"),
                            include.lowest = TRUE)

km_age <- survfit(Surv(N_Days, Status_Binary) ~ AgeGroup, data = df_filtered)
pdf("kaplan_meier_COX_by_age.pdf", width = 8, height = 6)
plot(km_age,
     ylim = c(0.5, 1),
     col = c("blue", "orange", "red"),
     lwd = 2,
     xlab = "Time (Days)",
     ylab = "Survival Probability",
     main = "Kaplan-Meier Estimate by Age Group")

legend("bottomleft",
       legend = levels(df_filtered$AgeGroup),
       col = c("blue", "orange", "red"),
       lwd = 2)
dev.off()

# Kaplan-Meier curve by Cholesterol
km_chol <- survfit(Surv(N_Days, Status_Binary) ~ Cholesterol, data = df_filtered)
pdf("kaplan_meier_COX_by_cholesterol.pdf", width = 8, height = 6)
plot(km_chol,
     ylim = c(0.5, 1),
     col = c("blue", "red"),
     lwd = 2,
     xlab = "Time (Days)",
     ylab = "Survival Probability",
     main = "Kaplan-Meier Estimate by Cholesterol")
legend("bottomleft",
       legend = levels(df_filtered$Cholesterol),
       col = c("blue", "red"),
       lwd = 2)
dev.off()

# Kaplan-Meier curve by SGOT
km_sgot <- survfit(Surv(N_Days, Status_Binary) ~ SGOT, data = df_filtered)
pdf("kaplan_meier_COX_by_sgot.pdf", width = 8, height = 6)
plot(km_sgot,
     ylim = c(0.5, 1),
     col = c("blue", "red", "gray"),
     lwd = 2,
     xlab = "Time (Days)",
     ylab = "Survival Probability",
     main = "Kaplan-Meier Estimate by SGOT")
legend("bottomleft",
       legend = levels(df_filtered$SGOT),
       col = c("blue", "red", "gray"),
       lwd = 2)
dev.off()


# Kaplan-Meier curve by Hepatomegaly
km_hepato <- survfit(Surv(N_Days, Status_Binary) ~ Hepatomegaly, data = df_filtered)
pdf("kaplan_meier_COX_by_hepatomegaly.pdf", width = 8, height = 6)
plot(km_hepato,
     ylim = c(0.5, 1),
     col = c("blue", "red", "gray"),
     lwd = 2,
     xlab = "Time (Days)",
     ylab = "Survival Probability",
     main = "Kaplan-Meier Estimate by Hepatomegaly")
legend("bottomleft",
       legend = levels(df_filtered$Hepatomegaly),
       col = c("blue", "red", "gray"),
       lwd = 2)
dev.off()

