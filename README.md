# Azure Predictive Maintenance

**DEPI × AMIT**

An end-to-end machine-learning project that estimates whether industrial equipment will experience a component failure within the next 24 hours. It combines point-in-time SQL features, leakage-aware temporal evaluation, reusable scikit-learn training, and a Streamlit historical replay demo.

The Microsoft Azure Predictive Maintenance dataset is synthetic. The demo is historical replay, not live monitoring or an externally validated industrial system.

[![Python checks](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml)
[![Live Demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://azure-predictive-maintenance.streamlit.app/)

## Results

The two evaluations answer different questions. The temporal test measures performance on later timestamps from the original machine set. The separate machine holdout measures generalization to 20 machines held out from model development.

| Protocol | Model | Average Precision (PR-AUC) | F1 | Recall | Event recall | Mean warning lead |
|---|---|---:|---:|---:|---:|---:|
| Temporal test | Random Forest `rf_02` | **98.47%** | **95.15%** | 95.17% | 100% | 22.81h |
| 20-machine holdout | Random Forest `rf_02` | **97.73%** | **92.11%** | 88.56% | 100% | 22.0h |

These are repository-reported results. Average Precision is not accuracy. The machine holdout is an additional test on this known synthetic dataset, not external validation. See the [full evaluation](reports/final_evaluation.md) and [holdout protocol and results](reports/machine_holdout_evaluation.md).

![Precision–recall curves for the temporal test split](figures/roc_pr_confusion/pr_curves_test.png)

## Try the historical demo

**Live Demo:** https://azure-predictive-maintenance.streamlit.app/

The repository includes a fitted Random Forest artifact, metadata, and a 7-day historical feature sample covering all 100 machines. The Streamlit app applies that model to the sample; it does not retrain or access live sensor data.

```bash
python -m venv .venv
# PowerShell: ./.venv/Scripts/Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
python -m streamlit run app.py
```

The app has six views: Executive Overview, Fleet Monitoring, Machine Diagnostics, Maintenance Alerts, Model Performance, and About, replaying all 100 machines across a 7-day historical test window.

## Architecture

`T` is a machine-hour prediction time. Features use history available at or before `T`; the label covers `(T, T + 24h]`. The purge excludes timestamps at the exact 24-hour boundary.

```mermaid
flowchart TD
    A["Five source CSVs"] --> B["SQL point-in-time features"]
    B --> C["24h labels and purged temporal splits"]
    C --> D["YAML trials and shared scikit-learn trainer"]
    D --> E["Evaluation reports and saved artifacts"]
    E --> F["Streamlit historical replay"]
```

## Reproduce training and evaluation

Training data is intentionally not committed. To prepare it:

1. Install the training tools with `python -m pip install -e ".[dev,training]"`. Download the five source CSVs and verify their SHA256 values using [data/README.md](data/README.md).
2. Follow the SQL Server load and export steps in [sql/README.md](sql/README.md) to produce `data/interim/source_extract.csv`.
3. Run `python -m pm.prepare_training_data` from the repository root. It reads the SQL extract and failures CSV, then creates `data/processed/ml_features.parquet` and the purged `data/processed/split_manifest.csv`.
4. Run the scripts below.

```bash
python src/train_trees.py
python src/train_svm.py
python src/evaluate_models.py
python src/evaluate_machine_holdout.py
```

The machine-holdout script uses SHAP, supplied by the optional `training` dependency extra. The source CSVs and processed training files are not stored in this repository; provide the documented inputs under `data/raw/` and `data/processed/` before running training and evaluation.

## Validation

GitHub Actions runs package tests and Ruff on Python 3.11. A second job installs the pinned `requirements.txt` on Python 3.12 and runs the full test suite, including smoke and interactivity tests for all six Streamlit views (`app.py` and `pages/`) against the committed model and 100-machine demo sample.

```bash
ruff check src tests app.py pages dashboard
pytest -q
```

## Limitations

- The data is synthetic; sensor units, real-world noise, and maintenance costs are unspecified.
- `98.47%` is Average Precision (PR-AUC), not accuracy.
- The holdout is machine-disjoint but drawn from a dataset already used by the team; it is not external validation.
- The app replays precomputed historical features and does not process live IoT data.
- Baseline retraining from the raw CSVs and public hosting have not yet been independently verified.

## Project structure

| Path | Purpose |
|---|---|
| [`sql/`](sql/) | SQL Server ingestion, validation, constraints, point-in-time feature view |
| [`src/pm/`](src/pm/) | Labeling, split and feature contracts, trainer, artifacts, evaluation |
| [`src/`](src/) | Model training and evaluation entry points |
| [`configs/`](configs/) | YAML model trial definitions |
| [`app.py`](app.py), [`pages/`](pages/), and [`dashboard/`](dashboard/) | Six-page minimalist dark industrial Streamlit dashboard (Executive Overview, Fleet Monitoring, Machine Diagnostics, Maintenance Alerts, Model Performance, About) + shared service/charts |
| [`reports/`](reports/) and [`figures/`](figures/) | Metrics, experiments, visual diagnostics, SHAP summary |
| [`tests/`](tests/) | Data contracts, model compatibility, and app smoke tests |

## Team

| Member | Contribution |
|---|---|
| Mohamed Ahmed Mostafa | Data engineering and SQL Server |
| Abdelaziz Eid Abdelaziz | EDA and preprocessing |
| Hamza Mostafa Ali | Decision Tree and Random Forest |
| Nour Reda Ramadan | SVM, evaluation, and dashboard engineering |
