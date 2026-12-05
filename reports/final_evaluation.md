# Final Model Evaluation Report

## Evaluation Protocol
- **Dataset:** `data/processed/ml_features.parquet` + `data/raw/PdM_failures.csv` + `data/processed/split_manifest.csv`
- **Eligible split sizes (after dropping 2,400 tail rows with incomplete 24h forward horizon in test):**
  - `train`: 613,300 rows (12,543 positive, 2.05%)
  - `val`: 129,100 rows (2,148 positive, 1.66%)
  - `test`: 126,700 rows (2,424 positive, 1.91%)
- **Leakage controls:** Preprocessing/imputation/scaling fitted on `train` only; 24-hour purge gap between splits; decision thresholds chosen exclusively on `val` (maximizing F1); `test` evaluated once.

## Validation Results (Threshold Selection Split)

| model                 |   threshold |   precision |   recall |     f1 |   roc_auc |   pr_auc |     tn |     fp |   fn |   tp |   total_failure_events |   detected_events |   event_recall |   mean_lead_time_hours |   median_lead_time_hours |   false_alert_hours |   false_alerts_per_1k_hours |
|:----------------------|------------:|------------:|---------:|-------:|----------:|---------:|-------:|-------:|-----:|-----:|-----------------------:|------------------:|---------------:|-----------------------:|-------------------------:|--------------------:|----------------------------:|
| Dummy (Most Frequent) |      0.0000 |      0.0166 |   1.0000 | 0.0327 |    0.5000 |   0.0166 |      0 | 126952 |    0 | 2148 |                     90 |                90 |         1.0000 |                23.8667 |                  24.0000 |              126952 |                    983.3617 |
| Decision Tree         |      0.9626 |      0.9459 |   0.9441 | 0.9450 |    0.9959 |   0.9754 | 126836 |    116 |  120 | 2028 |                     90 |                90 |         1.0000 |                22.7889 |                  23.0000 |                 116 |                      0.8985 |
| Random Forest         |      0.7220 |      0.9585 |   0.9581 | 0.9583 |    0.9998 |   0.9868 | 126863 |     89 |   90 | 2058 |                     90 |                90 |         1.0000 |                23.0444 |                  23.0000 |                  89 |                      0.6894 |
| SVM                   |      0.7879 |      0.8832 |   0.9227 | 0.9026 |    0.9978 |   0.9103 | 126690 |    262 |  166 | 1982 |                     90 |                90 |         1.0000 |                22.8667 |                  23.0000 |                 262 |                      2.0294 |

## Untouched Test Results (Final Comparison)

| model                 |   threshold |   precision |   recall |     f1 |   roc_auc |   pr_auc |     tn |     fp |   fn |   tp |   total_failure_events |   detected_events |   event_recall |   mean_lead_time_hours |   median_lead_time_hours |   false_alert_hours |   false_alerts_per_1k_hours |
|:----------------------|------------:|------------:|---------:|-------:|----------:|---------:|-------:|-------:|-----:|-----:|-----------------------:|------------------:|---------------:|-----------------------:|-------------------------:|--------------------:|----------------------------:|
| Dummy (Most Frequent) |      0.0000 |      0.0191 |   1.0000 | 0.0375 |    0.5000 |   0.0191 |      0 | 124276 |    0 | 2424 |                    102 |               102 |         1.0000 |                23.7647 |                  24.0000 |              124276 |                    980.8682 |
| Decision Tree         |      0.9626 |      0.9044 |   0.9480 | 0.9257 |    0.9921 |   0.9681 | 124033 |    243 |  126 | 2298 |                    102 |               102 |         1.0000 |                22.9314 |                  23.0000 |                 243 |                      1.9179 |
| Random Forest         |      0.7220 |      0.9513 |   0.9517 | 0.9515 |    0.9997 |   0.9847 | 124158 |    118 |  117 | 2307 |                    102 |               102 |         1.0000 |                22.8137 |                  23.0000 |                 118 |                      0.9313 |
| SVM                   |      0.7879 |      0.8638 |   0.8919 | 0.8776 |    0.9975 |   0.8960 | 123935 |    341 |  262 | 2162 |                    102 |               102 |         1.0000 |                22.6275 |                  23.0000 |                 341 |                      2.6914 |

## Selected Best Model: **Random Forest**
- Selected based on highest validation PR-AUC (`Average Precision`), which is more informative than accuracy or ROC-AUC under ~2% positive class prevalence.
- Decision threshold `0.7220` was fixed on validation before touching the test split.

## Error Analysis by Machine Model Cohort (Random Forest on Test)

| machine_model   |   rows |   positives |   precision |   recall |     f1 |   pr_auc |   roc_auc |
|:----------------|-------:|------------:|------------:|---------:|-------:|---------:|----------:|
| model1          |  20272 |         696 |      0.9585 |   0.9626 | 0.9606 |   0.9861 |    0.9996 |
| model2          |  21539 |         552 |      0.9596 |   0.9475 | 0.9535 |   0.9861 |    0.9997 |
| model3          |  44345 |         606 |      0.9586 |   0.9554 | 0.957  |   0.9882 |    0.9996 |
| model4          |  40544 |         570 |      0.9272 |   0.9386 | 0.9329 |   0.9806 |    0.9997 |

## Visual Diagnostics
- `figures/roc_pr_confusion/roc_curves_val.png` & `roc_curves_test.png`
- `figures/roc_pr_confusion/pr_curves_val.png` & `pr_curves_test.png`
- `figures/roc_pr_confusion/confusion_matrices_val.png` & `confusion_matrices_test.png`

## Limitations & Operational Tradeoffs
- **Missed failures vs. false alerts:** Lowering the threshold catches more failure events earlier (higher event recall and lead time) at the cost of more false-alert machine-hours.
- **Synthetic dataset:** Results reflect the Kaggle Azure Predictive Maintenance simulation; sensor units and real-world maintenance costs are not specified.
- **24-hour horizon:** Predictions indicate an increased risk of *any* component failing within `(T, T+24h]`, not exact failure hour or specific component diagnosis.
