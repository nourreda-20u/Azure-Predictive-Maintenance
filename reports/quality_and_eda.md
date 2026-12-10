# EDA and Preprocessing Status

## Scope and evidence

The feature extract contains 876,100 rows and 41 columns spanning 2015-01-01 06:00 through 2016-01-01 06:00. Source CSV and Parquet files are excluded from Git via `.gitignore` and reproduced locally from the SQL pipeline and `notebooks/01_eda.ipynb`.

The EDA notebook provides reproducible schema, missingness, key-uniqueness, time-coverage, and distribution checks.

## Preprocessing and split implementation

The approved baseline protocol (`docs/TARGET_AND_SPLIT_SPEC.md`, `docs/DECISION_LOG.md`) uses a 70%/15%/15% global chronological split with a 24-hour purge gap (`613,300` train / `129,100` validation / `129,100` raw test keys, or `126,700` eligible test rows after excluding the 2,400 unlabeled tail rows without a full 24-hour forward horizon). The generated split manifest contains 871,500 machine-hour keys and remains local (excluded from Git).

For the inclusive `(T, T+24h]` target, `create_temporal_split_manifest()` purges timestamps exactly 24 hours after a cutoff as well, preventing any training label from reaching into the validation or test splits. Downstream model training and shared evaluation are implemented in `src/train_trees.py`, `src/train_svm.py`, and `src/evaluate_models.py`, with results in [`reports/final_evaluation.md`](final_evaluation.md).

## Limitations

- The original EDA notebook performed basic schema, missingness, error-count, model-count, and time-range inspection; it did not persist analytical outputs or a full EDA result.
- The original preprocessing notebook used backward filling across the full dataset, which can leak future information. The integrated workflow replaces this with train-only imputers and scalers inside scikit-learn `Pipeline`s.
- Early rows with incomplete 24-hour historical sensor windows (`has_full_window = 0`, first 23 hours per machine) are retained and handled via train-only median imputation.
- Holdout-machine generalization and production deployment remain outside the current baseline study.
