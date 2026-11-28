# Target & Split Protocol (DRAFT)

Proposed binary label: any component failure in the future interval `(t, t+24h]` for each eligible machine-hour.

**Not approved; team sign-off is pending.** The source audit is recorded in [`reports/sql_quality_report.md`](../reports/sql_quality_report.md). Establish prediction timestamp semantics, failure/maintenance downtime exclusions, completeness of forward horizon, repeated failure-event counting, and cases of preventive maintenance. Only use error/maintenance records known at prediction time for features.

Design global chronological train/validation/test cutoffs. Include a sufficient boundary gap/purge for overlapping 24-hour label horizons. Record number of independent failure events in every split. Fit imputation/scaling/selection only within training data and CV folds. Never use test data for tuning or threshold selection. Consider holdout-machine generalization only as a separate evaluation.

## Prototype implementation (not an approved policy)

`src/pm/labeling.py` implements the proposed any-component label over `(T, T + horizon]`. It leaves rows unlabeled when the complete forward horizon is not observed and treats simultaneous component failures as one positive machine-hour. This is a prototype of the draft definition above, not team approval.

`src/pm/preprocessing.py` provides a global chronological manifest prototype with 70%/15% train/validation cutoffs and a 24-hour purge. With the inclusive upper label boundary, timestamps exactly 24 hours after a cutoff are also purged; for the verified hourly grid, the next included timestamp is strictly beyond the horizon. The proportions, horizon, purge policy, and whether to exclude rows with incomplete *past* sensor windows still require team sign-off.

The preprocessing helper fits numeric median imputation/scaling and categorical imputation/one-hot encoding on training rows only. It rejects target/key columns in the feature list. No model training or performance evaluation is implemented by this contribution.
