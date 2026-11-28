# Azure Predictive Maintenance

A team repository for studying early industrial component-failure prediction using the Microsoft Azure Predictive Maintenance synthetic dataset. The project combines SQL Server data engineering, time-safe feature engineering, exploratory analysis, and planned scikit-learn baseline experiments.

**Current status:** source ingestion and SQL data-quality work are implemented. An EDA notebook and draft target, temporal split, and train-only preprocessing workflow are available. Target/split policy remains unapproved; model experiments have not been completed.

No model performance, production deployment, or business impact is claimed.

## Project overview

The dataset contains hourly machine telemetry plus error, maintenance, and component-failure events. The project is structured to separate source-audit evidence, machine-learning data contracts, model experiments, and shared temporal evaluation.

## Business problem

Use historical and event data to identify machine-hours that may require component-maintenance attention before an industrial failure is recorded. The dataset is synthetic and the target is a research decision, not an operational intervention policy.

## Project objectives

- Validate source keys, timestamps, row counts, and referential integrity.
- Build a point-in-time feature extract without using future or failure information as predictors.
- Define an approved target horizon and chronological train/validation/test strategy.
- Compare interpretable and nonlinear classifiers on identical temporal splits.
- Document assumptions, limitations, data lineage, and handover evidence.

## System architecture

```text
Kaggle source CSVs
        |
        v
SQL Server PdM database
  schema -> load -> validation -> constraints
        |
        v
vw_pit_features -> source_extract_v1
        |
        v
PowerShell CSV export
        |
        v
Python EDA / proposed target / split / preprocessing prototype
        |
        v
Modeling and evaluation (planned)
```

The implemented SQL stage produces a modeling-grain table with one row per machine-hour. The EDA and preprocessing notebooks and helper modules are prototypes; target and split choices remain subject to the shared draft contract.

## Technology stack

- SQL Server Express and T-SQL
- Windows PowerShell
- Python 3.11
- pandas, NumPy, scikit-learn
- pytest
- Kaggle-hosted source dataset

## Repository structure

| Path | Purpose |
|---|---|
| [`sql/`](sql/) | SQL Server schema, loading, validation, constraints, feature view, and export scripts |
| [`docs/`](docs/) | Data dictionary, target/split protocol, handover contract, and decisions |
| [`data/`](data/) | Local-only raw/interim/processed data directories |
| [`reports/`](reports/) | Reviewed quality evidence and future experiment reports |
| [`notebooks/`](notebooks/) | EDA and preprocessing prototype notebooks |
| [`src/pm/`](src/pm/) | Reusable Python contract helpers |
| [`tests/`](tests/) | Python contract tests |
| [`configs/`](configs/) | Experiment configuration examples |
| [`.github/`](.github/) | Issue/PR templates and CI |

## Data sources and data model

Source files:

- `PdM_machines.csv`
- `PdM_telemetry.csv`
- `PdM_errors.csv`
- `PdM_maint.csv`
- `PdM_failures.csv`

The database grain and column definitions are documented in [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md). Raw and derived datasets are not committed; follow [`data/README.md`](data/README.md) for authorized access.

## SQL pipeline

Run the scripts in [`sql/`](sql/) from `01_schema.sql` through `05_exports.sql`, then `export_extract.ps1`. The pipeline implements:

- Source table creation and bulk loading
- Key, missing-hour, duplicate, orphan, and timestamp validation
- Primary and foreign key constraints
- 24-hour rolling sensor features
- Strictly pre-prediction error counts
- Strictly pre-prediction maintenance history
- `source_extract_v1` and feature-lineage metadata

See [`sql/README.md`](sql/README.md) for execution details.

## Data quality and validation

The implemented audit confirms:

- 876,100 telemetry rows across 100 machines
- No duplicate telemetry keys or missing hourly rows
- 3,919 error rows, 3,286 maintenance rows, and 761 failure rows
- No orphan machine references
- No fully duplicated source rows
- 873,800 complete 24-hour telemetry windows

Results are documented in [`reports/sql_quality_report.md`](reports/sql_quality_report.md). Some source maxima and unresolved domain assumptions remain intentionally unmodified.

## Point-in-time feature engineering

At prediction timestamp `T`, the extract:

- uses current-hour telemetry for `volt`, `rotate`, `pressure`, and `vibration`;
- calculates row-based 24-hour sensor statistics over `T-23h..T`;
- counts errors over `[T-24h, T)`;
- calculates hours since the latest maintenance strictly before `T`;
- excludes failures from predictor features.

The strict feature boundaries and export grain are detailed in [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md). The scripts retain the first 23 incomplete machine-hours and do not generate a label.

## EDA, labeling, and preprocessing

[`notebooks/01_eda.ipynb`](notebooks/01_eda.ipynb) checks the feature extract schema, missingness, key uniqueness, time range, and feature distributions. [`notebooks/02_preprocessing.ipynb`](notebooks/02_preprocessing.ipynb) demonstrates a proposed any-component failure label over `(T, T+24h]`, a global chronological split with a purged boundary, and train-only preprocessing in [`src/pm/labeling.py`](src/pm/labeling.py) and [`src/pm/preprocessing.py`](src/pm/preprocessing.py).

The target horizon, split proportions, purge rule, repeated/simultaneous failure handling, and eligible rows remain unapproved. The code is a reproducible prototype, not an accepted project definition. See [`docs/TARGET_AND_SPLIT_SPEC.md`](docs/TARGET_AND_SPLIT_SPEC.md) and [`reports/quality_and_eda.md`](reports/quality_and_eda.md). Model training and evaluation remain future work.

## Setup and installation

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
pytest -q
```

SQL Server requirements are described in [`sql/README.md`](sql/README.md). The source and derived CSV files must be available locally but are excluded from Git.

## Running the project

1. Download the five source CSV files.
2. Place raw CSV files in `data/raw/` locally.
3. Update the SQL Server path in `sql/02_load.sql` if it differs from `C:\project\data\raw\`.
4. Run `01_schema.sql` through `05_exports.sql` in order.
5. Adjust and run `sql/export_extract.ps1` to produce `source_extract.csv`.
6. Use the downstream notebooks or scripts after the target/split policy is approved.

Python contract checks can be run with `pytest -q`.

## Data access instructions

The raw source files and generated extracts are intentionally absent from GitHub. Authorized contributors obtain them from Kaggle or the team's approved storage, place them under the ignored `data/` directories, and verify versions and checksums. `source_extract_readable.xlsx` is not part of the repository workflow.

## Testing and reproducibility

- `pytest -q` runs the implemented Python contract tests.
- `sql/03_validation.sql` performs SQL source-integrity checks.
- `sql/04_point_in_time_features.sql` includes an explicit-time-range recomputation check for machines 1–3.
- `sql/05_exports.sql` provides extract row, key, coverage, and lineage checks.

GitHub Actions runs the pytest suite for pushes to `main` and pull requests.

## Current project status

Implemented:

- SQL source schema and loader
- Source quality audit
- Constraints and referential checks
- Point-in-time sensor, error, and maintenance features
- Feature lineage and CSV export support
- Repository data protection instructions

Pending:

- Approved label and eligibility policy
- Final review of EDA and preprocessing prototype
- Approved chronological split manifest
- Model training and validation
- Reproducible model comparison

## Limitations and future work

- The dataset is synthetic and may not represent production operating conditions.
- Sensor units, timezone, and `age` semantics are unspecified.
- The final 24-hour forward horizon and simultaneous component failures need explicit policy decisions.
- Holdout-machine generalization is not yet evaluated.
- Dashboard, deployment, monitoring, and production integrations are outside the current scope.

## Team responsibilities

| Role | Responsibility |
|---|---|
| Data Engineering & SQL Server | SQL schema, ingestion, integrity checks, time-safe extracts |
| EDA & Data Preprocessing | EDA, cleaning decisions, label and feature policy, temporal splitting |
| Decision Tree & Random Forest | Baseline and tuned tree/forest experiments |
| SVM & Model Evaluation | SVM scaling/trials and shared comparable evaluation |

Cross-role decisions are recorded in [`docs/HANDOVER_CONTRACT.md`](docs/HANDOVER_CONTRACT.md) and [`docs/TARGET_AND_SPLIT_SPEC.md`](docs/TARGET_AND_SPLIT_SPEC.md).
