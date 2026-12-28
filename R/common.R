# Shared data loading and formatting for the R analyses.
# Run the scripts from the repository root, after run_pipeline.py has
# downloaded the data (or pass the CSV path as the first argument).

library(survival)

args <- commandArgs(trailingOnly = TRUE)
data_path <- if (length(args) >= 1) args[1] else file.path("data", "cirrhosis.csv")
table_dir <- file.path("results", "tables")
figure_dir <- file.path("results", "figures")
for (d in c(table_dir, figure_dir)) dir.create(d, recursive = TRUE, showWarnings = FALSE)

SEED <- 42
DAYS_PER_YEAR <- 365.25
LAB_LOG2 <- c("Bilirubin", "Cholesterol", "Copper", "Alk_Phos", "SGOT",
              "Tryglicerides")

load_data <- function(path = data_path) {
  # "NaNN" is a malformed missing-value token present in the UCI file.
  df <- read.csv(path, na.strings = c("NA", "NaNN", ""))
  stopifnot(nrow(df) == 418, all(df$Status %in% c("C", "CL", "D")))
  df$Age <- df$Age / DAYS_PER_YEAR
  df$Years <- df$N_Days / DAYS_PER_YEAR
  df$Death <- as.integer(df$Status == "D")
  df$Randomised <- !is.na(df$Drug)
  df$Drug <- factor(df$Drug, levels = c("Placebo", "D-penicillamine"))
  df$Sex <- factor(df$Sex, levels = c("F", "M"))
  for (v in c("Ascites", "Hepatomegaly", "Spiders")) df[[v]] <- factor(df[[v]], levels = c("N", "Y"))
  # Mayo coding: 0 = none, 0.5 = untreated or resolved, 1 = despite diuretics
  df$EdemaScore <- unname(c(N = 0, S = 0.5, Y = 1)[df$Edema])
  df$Edema <- factor(df$Edema, levels = c("N", "S", "Y"))
  # Effects of skewed laboratory values are expressed per doubling.
  for (v in LAB_LOG2) df[[paste0("log2_", v)]] <- log2(df[[v]])
  # Prothrombin time spans only 9-18 s, so a doubling is not a realistic contrast.
  df$PT10 <- log(df$Prothrombin) / log(1.1)
  df
}

FULL_COVARIATES <- c("Drug", "Age", "Sex", "Ascites", "Hepatomegaly", "Spiders", "EdemaScore",
                     "log2_Bilirubin", "log2_Cholesterol", "Albumin", "log2_Copper",
                     "log2_Alk_Phos", "log2_SGOT", "log2_Tryglicerides", "Platelets100",
                     "PT10", "Stage")
MAYO_COVARIATES <- c("Age", "log2_Bilirubin", "Albumin", "PT10", "EdemaScore")

LABELS <- c(`DrugD-penicillamine` = "D-penicillamine vs placebo",
            Age = "Age (per year)", SexM = "Male sex", AscitesY = "Ascites",
            HepatomegalyY = "Hepatomegaly", SpidersY = "Spider angiomas",
            EdemaScore = "Edema (none to refractory)", log2_Bilirubin = "Bilirubin (per doubling)",
            log2_Cholesterol = "Cholesterol (per doubling)", Albumin = "Albumin (per g/dL)",
            log2_Copper = "Urine copper (per doubling)", log2_Alk_Phos = "Alk. phosphatase (per doubling)",
            log2_SGOT = "SGOT/AST (per doubling)", log2_Tryglicerides = "Triglycerides (per doubling)",
            Platelets100 = "Platelets (per 100)", PT10 = "Prothrombin time (per 10% increase)",
            Stage = "Histologic stage (per stage)")

pretty_term <- function(x) ifelse(x %in% names(LABELS), LABELS[x], x)

# Exponentiated coefficients with Wald 95% intervals, for glm or coxph.
effect_table <- function(model) {
  s <- summary(model)$coefficients
  s <- s[rownames(s) != "(Intercept)", , drop = FALSE]
  se <- s[, if (inherits(model, "coxph")) "se(coef)" else "Std. Error"]
  estimate <- s[, 1]
  data.frame(term = rownames(s), estimate = exp(estimate), low = exp(estimate - 1.96 * se),
             high = exp(estimate + 1.96 * se), p = s[, ncol(s)], row.names = NULL)
}

write_table <- function(x, name) {
  numeric <- vapply(x, is.numeric, logical(1))
  x[numeric] <- lapply(x[numeric], signif, digits = 5)
  write.csv(x, file.path(table_dir, paste0(name, ".csv")), row.names = FALSE)
}

open_png <- function(name, width, height) {
  png(file.path(figure_dir, paste0(name, ".png")), width = width, height = height,
      units = "in", res = 160)
}

BLUE <- "#257de0"; ORANGE <- "#f47230"; AQUA <- "#00b894"; MUTED <- "#666666"

forest_plot <- function(table, name, xlab, ticks) {
  n <- nrow(table)
  open_png(name, 8.5, 0.32 * n + 1.5)
  on.exit(dev.off())
  par(mar = c(4, 14, 1, 11), las = 1, cex = 0.85)
  plot(NA, xlim = range(ticks), ylim = c(0.5, n + 0.5), log = "x", axes = FALSE, xlab = xlab, ylab = "")
  abline(v = 1, col = MUTED, lty = 3)
  y <- n:1
  segments(pmax(table$low, min(ticks)), y, pmin(table$high, max(ticks)), y, col = BLUE, lwd = 2)
  points(table$estimate, y, pch = 19, col = BLUE)
  axis(1, at = ticks, labels = ticks, col = "#bdbdbd")
  mtext(pretty_term(table$term), side = 2, at = y, line = 13, adj = 0, cex = 0.8)
  p_text <- ifelse(table$p < 0.001, "p<0.001", sprintf("p=%.3f", table$p))
  mtext(sprintf("%.2f (%.2f-%.2f)  %s", table$estimate, table$low, table$high, p_text),
        side = 4, at = y, line = 0.5, cex = 0.75)
}
