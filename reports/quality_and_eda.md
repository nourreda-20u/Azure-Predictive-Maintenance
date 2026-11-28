# EDA and Preprocessing Status

## Scope and evidence

The incoming contribution describes an 876,100-row, 41-column feature extract spanning 2015-01-01 06:00 through 2016-01-01 06:00. These figures are reported by the source contribution; the corresponding CSV and Parquet files are intentionally excluded from Git, so they were not independently recomputed in this repository workspace.

The EDA notebook provides reproducible schema, missingness, key-uniqueness, time-coverage, and distribution checks. No notebook outputs, model metrics, or unverified experimental conclusions are committed.

## Preprocessing and split prototype

The source contribution reports a 70%/15%/15% chronological split with a 24-hour purge and 613,300/129,100/129,100 rows. The incoming split manifest contains 871,500 machine-hour keys and is 25.7 MB. It contains row-level machine identifiers and timestamps, so it remains local and is not committed; `notebooks/02_preprocessing.ipynb` reproduces a draft manifest from the local extract.

This split, the 24-hour target, and row eligibility are proposals only. The shared target/split contract remains a draft pending team approval. For an inclusive `(T, T+24h]` target, the prototype purges timestamps exactly 24 hours after a cutoff as well, to prevent a label at the cutoff from reaching into the next split.

## Limitations

- The original EDA notebook performed basic schema, missingness, error-count, model-count, and time-range inspection; it did not persist analytical outputs or a full EDA result.
- The original preprocessing notebook used backward filling across the full dataset, which can leak future information. The integrated workflow replaces this with train-only imputers and scalers.
- The source feature extract has early rows with incomplete historical sensor windows. Whether to exclude them remains a team decision.
- The forward target horizon, split proportions, purge policy, simultaneous failure handling, and label eligibility remain unapproved.
- No model training, validation metrics, or production-readiness claims are made.
