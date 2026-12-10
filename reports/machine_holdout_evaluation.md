# Unseen-Machine Generalization & SHAP Analysis

## Protocol
- **Split:** 80 development machines / 20 held-out machines (stratified by `model1`–`model4`, seed=42).
- **Time discipline:** Fitted on `train` rows of the 80 development machines (490,640 rows), threshold selected on `val` rows of those 80 machines (`thr = 0.7158`), evaluated on `test` rows of the 20 unseen machines (25,340 rows).
- **Held-out machine IDs:** `[20, 22, 25, 27, 28, 30, 45, 48, 49, 50, 57, 58, 60, 71, 75, 80, 84, 86, 90, 95]`

## Unseen-Machine Test Results (`rf_02`)

| protocol                       |   threshold |   precision |   recall |     f1 |   roc_auc |   pr_auc |    tn |   fp |   fn |   tp |   total_failure_events |   detected_events |   event_recall |   mean_lead_time_hours |   median_lead_time_hours |   false_alert_hours |   false_alerts_per_1k_hours |
|:-------------------------------|------------:|------------:|---------:|-------:|----------:|---------:|------:|-----:|-----:|-----:|-----------------------:|------------------:|---------------:|-----------------------:|-------------------------:|--------------------:|----------------------------:|
| 80_dev_20_unseen_machines_test |      0.7158 |      0.9596 |   0.8856 | 0.9211 |    0.9997 |   0.9773 | 24923 |   15 |   46 |  356 |                     17 |                17 |         1.0000 |                22.0000 |                  23.0000 |                  15 |                      0.5919 |

## Local Explanations (SHAP)
- Computed `TreeExplainer` SHAP values on a balanced 300-row test sample (150 positive, 150 negative) from `models/best_random_forest.joblib`.
- Saved plot: `figures/shap_summary_rf.png`.
