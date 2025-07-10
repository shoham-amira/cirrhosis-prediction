# Cirrhosis AI Diagnosis

This project focuses on identifying clinical and biochemical predictors of mortality in patients with cirrhosis, using both statistical analysis in R and predictive modeling in Python.

The work includes data preprocessing, exploratory analysis, feature engineering, and the development of predictive models such as logistic regression, Cox proportional hazards model, and machine learning classifiers (Random Forest, SVM, Gradient Boosting, etc.).

## Files

- `eda_cleaning_modeling.ipynb`: Full Python notebook containing data analysis, feature engineering, model comparison and evaluation.
- `eda_cleaning_modeling.py`: Python script version of the notebook.
- `cirrhosis_analysis.R`: R script for statistical analysis including logistic regression, LASSO, Cox regression, and Kaplan-Meier survival curves.
- `mechkar_reduced.R`: Utility functions for generating descriptive tables 
- `Cirrhosis_Diagnosis_Report.pdf`: Final summary report written in scientific style, including interpretation of results and visual outputs.

## Summary

The report explores key factors affecting patient survival, compares treatment groups, and evaluates model performance using AUC. The best-performing model was a tuned logistic regression with an AUC of 0.845 on the test set, balancing predictive power and interpretability.

The R section provides robust statistical backing using univariate and multivariate models, while the Python section demonstrates a practical machine learning pipeline for clinical prediction tasks.

## Notes

- The dataset is not included in this repository due to privacy considerations.
- The project is part of an academic research methods workshop.

