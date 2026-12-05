# Tree Feature Importance Analysis

- **Best Decision Tree:** `dt_04` (Val PR-AUC = 0.9754)
- **Best Random Forest:** `rf_02` (Val PR-AUC = 0.9868)
- **Permutation importance** was computed on a 15,000-row held-out validation sample using `average_precision` (3 repeats).

## Top Random Forest Features (Permutation Importance on Validation)

| feature                 |   impurity_importance |   perm_importance_mean |   perm_importance_std |
|:------------------------|----------------------:|-----------------------:|----------------------:|
| hours_since_maint_comp2 |             0.0581222 |              0.0880557 |           0.0113617   |
| hours_since_maint_comp4 |             0.0532621 |              0.0711587 |           0.000728149 |
| rotate_mean_24h         |             0.0514419 |              0.0553336 |           0.00099022  |
| error3_count_24h        |             0.0660233 |              0.0450755 |           0.00109231  |
| hours_since_maint_comp3 |             0.0374506 |              0.0441096 |           0.004427    |
| vibration_mean_24h      |             0.0539872 |              0.0438085 |           0.00156244  |
| hours_since_maint_comp1 |             0.0358032 |              0.042485  |           0.00514771  |
| volt_mean_24h           |             0.0762125 |              0.0376616 |           0.00159314  |
| error2_count_24h        |             0.0346464 |              0.0327348 |           0.00080305  |
| pressure_min_24h        |             0.0468824 |              0.0282853 |           0.000792084 |
| error5_count_24h        |             0.0569522 |              0.0237437 |           0.00055731  |
| error1_count_24h        |             0.0829222 |              0.0187356 |           0.00135691  |

## Top Decision Tree Features (Entropy Impurity Reduction)

| feature            |   dt_impurity_importance |
|:-------------------|-------------------------:|
| pressure_mean_24h  |                0.221542  |
| error5_count_24h   |                0.205058  |
| error3_count_24h   |                0.164718  |
| volt_mean_24h      |                0.160015  |
| error1_count_24h   |                0.0366327 |
| error4_count_24h   |                0.0301481 |
| error2_count_24h   |                0.0271844 |
| rotate_max_24h     |                0.0257355 |
| vibration_min_24h  |                0.0250631 |
| vibration_mean_24h |                0.023905  |

## Interpretation and Limitations

- Impurity-based feature importance favors high-cardinality continuous features and is measured on training splits; permutation importance on held-out validation data gives a more honest measure of predictive contribution.
- Correlated 24h rolling features (e.g., `volt_mean_24h` and `volt`) share importance when permuted individually, so individual permutation drops may underestimate a sensor group's total contribution.
- Feature importance reflects association within this synthetic dataset and should not be interpreted as causal root-cause proof.
