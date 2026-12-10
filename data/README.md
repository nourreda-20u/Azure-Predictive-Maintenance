# Dataset instructions

Download the original Microsoft Azure Predictive Maintenance dataset from [Kaggle](https://www.kaggle.com/datasets/arnabbiswas1/microsoft-azure-predictive-maintenance/data).

The repository expects the following source files:

- `PdM_telemetry.csv`
- `PdM_errors.csv`
- `PdM_maint.csv`
- `PdM_failures.csv`
- `PdM_machines.csv`

Store local downloads in `data/raw/`, point-in-time or intermediate extracts in `data/interim/`, and generated modeling datasets in `data/processed/`. These paths are ignored by Git.

The SQL pipeline also produces `source_extract.csv`; it is a large derived dataset and must not be committed. `source_extract_readable.xlsx` is not required for the repository workflow and must not be added to Git.

For the EDA notebooks, place the SQL-exported feature table at `data/interim/source_extract.csv`. For model training, also place `PdM_failures.csv` under `data/raw/`, then run `python -m pm.prepare_training_data` from the repository root. The command converts the SQL extract's categorical `model` column to the three model indicator features expected by the trainer, validates the feature schema, creates `data/processed/ml_features.parquet`, and writes the target-aware, purged `data/processed/split_manifest.csv` used by the training scripts. The split manifest is reproducible and is not a distributable dataset.

The SQL export script writes to `data/staging/source_extract.csv` in its default Windows configuration. Copy that file to `data/interim/source_extract.csv` before running the preparation command, or edit the export destination in `sql/export_extract.ps1` to match your checkout.

Share large data only through an approved team storage location. Authorized team members should download the source files and verify the file version and SHA256 checksums before loading them. Never commit personal credentials, SQL backups, or dataset copies containing sensitive information.

The audited source-file checksums are:

| File | SHA256 |
|---|---|
| `PdM_errors.csv` | `9C2A2A010AD77227E2BB0C94E7971BCA78810790DDD1F28A8BEE4F12C2F62370` |
| `PdM_failures.csv` | `0C6C31A4FD52EF2DF95AD7C44E8B0C8C32917BCEF29BA5A1BA3BA45531DED3B7` |
| `PdM_machines.csv` | `5E8E1571C4999BF88ABB7CAE3925964C218D946FE851A9A100BB3D19330652BC` |
| `PdM_maint.csv` | `481ED4E155F609E6CA6130754D2C035453093902A507CCE5B3F3E235995F1DB6` |
| `PdM_telemetry.csv` | `D957F3C45BB83416B716600DA8CFFD72F4B6961DB89867D9696AD19F7CB1BD4E` |
