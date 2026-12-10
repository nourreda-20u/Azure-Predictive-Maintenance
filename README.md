# Azure Predictive Maintenance

**DEPI × AMIT · Best Project**

An end-to-end machine-learning project that estimates whether industrial equipment will experience a component failure within the next 24 hours. It combines point-in-time SQL features, leakage-aware temporal evaluation, reusable scikit-learn training, and a Streamlit historical replay demo.

The Microsoft Azure Predictive Maintenance dataset is synthetic. The demo is historical replay, not live monitoring or an externally validated industrial system.

[![Python checks](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml)

## Results

The two evaluations answer different questions. The temporal test measures performance on later timestamps from the original machine set. The separate machine holdout measures generalization to 20 machines held out from model development.

| Protocol | Model | Average Precision (PR-AUC) | F1 | Recall | Event recall | Mean warning lead |
|---|---|---:|---:|---:|---:|---:|
| Temporal test | Random Forest \x60rf_02\x60 | **98.47%** | **95.15%** | 95.17% | 100% | 22.81h |
| 20-machine holdout | Random Forest \x60rf_02\x60 | **97.73%** | **92.11%** | 88.56% | 100% | 22.0h |

These are repository-reported results. Average Precision is not accuracy. The machine holdout is an additional test on this known synthetic dataset, not external validation. See the [full evaluation](reports/final_evaluation.md) and [holdout protocol and results](reports/machine_holdout_evaluation.md).

## Try the historical demo

The repository includes a fitted Random Forest artifact, metadata, and a small feature sample. The Streamlit app applies that model to the sample; it does not retrain or access live sensor data.

\x60\x60\x60bash
python -m venv .venv
# PowerShell: ./.venv/Scripts/Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e ".[dev,training]"
python -m streamlit run app.py
\x60\x60\x60

The app has three views: Fleet Overview, Machine Details, and Model Performance. There is no public hosted demo URL yet.

## Architecture

\x60T\x60 is a machine-hour prediction time. Features use history available at or before \x60T\x60; the label covers \x60(T, T + 24h]\x60. The purge excludes timestamps at the exact 24-hour boundary.

\x60\x60\x60mermaid
flowchart TD
    A["Five source CSVs"] --> B["SQL point-in-time features"]
    B --> C["24h labels and purged temporal splits"]
    C --> D["YAML trials and shared scikit-learn trainer"]
    D --> E["Evaluation reports and saved artifacts"]
    E --> F["Streamlit historical replay"]
\x60\x60\x60

## Reproduce training and evaluation

Training data is intentionally not committed. To prepare it:

1. Download the five source CSVs and verify their SHA256 values using [data/README.md](data/README.md).
2. Follow the SQL Server load and export steps in [sql/README.md](sql/README.md) to produce \x60data/interim/source_extract.csv\x60.
3. Run [notebooks/02_preprocessing.ipynb](notebooks/02_preprocessing.ipynb) to create the chronological split manifest. The training loader expects \x60data/processed/ml_features.parquet\x60, \x60data/processed/split_manifest.csv\x60, and \x60data/raw/PdM_failures.csv\x60.
4. Install the training tools, then run the scripts below.

\x60\x60\x60bash
python src/train_trees.py
python src/train_svm.py
python src/evaluate_models.py
python src/evaluate_machine_holdout.py
\x60\x60\x60

The machine-holdout script uses SHAP, supplied by the optional \x60training\x60 dependency extra. The source CSVs and processed training files are not stored in this repository; provide the documented inputs under \x60data/raw/\x60 and \x60data/processed/\x60 before running training and evaluation.

## Validation

GitHub Actions runs package tests and Ruff on Python 3.11. A second job installs the pinned \x60requirements.txt\x60 on Python 3.12 and runs the full test suite, including smoke tests for the app and all three pages against the committed model and demo sample.

\x60\x60\x60bash
ruff check src tests
pytest -q
\x60\x60\x60

## Limitations

- The data is synthetic; sensor units, real-world noise, and maintenance costs are unspecified.
- \x6098.47%\x60 is Average Precision (PR-AUC), not accuracy.
- The holdout is machine-disjoint but drawn from a dataset already used by the team; it is not external validation.
- The app replays precomputed historical features and does not process live IoT data.
- Baseline retraining from the raw CSVs and public hosting have not yet been independently verified.

## Project structure

| Path | Purpose |
|---|---|
| [\x60sql/\x60](sql/) | SQL Server ingestion, validation, constraints, point-in-time feature view |
| [\x60src/pm/\x60](src/pm/) | Labeling, split and feature contracts, trainer, artifacts, evaluation |
| [\x60src/\x60](src/) | Model training and evaluation entry points |
| [\x60configs/\x60](configs/) | YAML model trial definitions |
| [\x60app.py\x60](app.py) and [\x60pages/\x60](pages/) | Streamlit demo and three views |
| [\x60reports/\x60](reports/) and [\x60figures/\x60](figures/) | Metrics, experiments, visual diagnostics, SHAP summary |
| [\x60tests/\x60](tests/) | Data contracts, model compatibility, and app smoke tests |

## Team

| Member | Contribution |
|---|---|
| Mohamed Ahmed Mostafa | Data engineering and SQL Server |
| Abdelaziz Eid Abdelaziz | EDA and preprocessing |
| Hamza Mostafa Ali | Decision Tree and Random Forest |
| Nour Reda Ramadan | SVM, evaluation, and V2 engineering |
