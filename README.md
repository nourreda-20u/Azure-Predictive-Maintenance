# Azure Predictive Maintenance (V2.0)

End-to-end industrial component-failure prediction over 876,100 hourly telemetry records from the Microsoft Azure Predictive Maintenance synthetic dataset. Combines SQL Server point-in-time feature engineering, chronological splitting with 24-hour purge gaps, config-driven scikit-learn pipelines, unseen-machine generalization testing, SHAP explanations, and a lightweight Streamlit demo.

No live industrial deployment or business savings are claimed.

## Key Results

### Temporal Test Split (126,700 eligible machine-hours, 1.91% positive)

| Model | PR-AUC (AP) | ROC-AUC | F1 | Precision | Recall | Event Recall | Mean Lead Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dummy (Most Frequent) | 0.0191 | 0.5000 | 0.0375 | 0.0191 | 1.0000 | 100% | 23.76h |
| Decision Tree (`dt_04`) | 0.9681 | 0.9921 | 0.9257 | 0.9044 | 0.9480 | 100% | 22.93h |
| **Random Forest (`rf_02`)** | **0.9847** | **0.9997** | **0.9515** | **0.9513** | **0.9517** | **100%** | **22.81h** |
| SVM (`svm_nystroem_04`) | 0.8960 | 0.9975 | 0.8776 | 0.8638 | 0.8919 | 100% | 22.63h |

### Unseen-Machine Generalization (V2: 80 Dev / 20 Held-Out Machines)

- **Random Forest (`rf_02`) on 20 unseen machines (test period):** PR-AUC `0.9773`, ROC-AUC `0.9997`, F1 `0.9211`, Precision `0.9596`, Recall `0.8856`, Event Recall `100%` (22.0h mean lead time). See [`reports/machine_holdout_evaluation.md`](reports/machine_holdout_evaluation.md).

## Architecture

```text
Kaggle 5 CSVs -> SQL Server (01-05) -> vw_pit_features -> ml_features.parquet
    -> 24h target (T, T+24h] + 70/15/15 chronological split (strict >24h purge)
    -> Config-driven training (YAML + shared trainer + saved metadata JSON)
    -> Shared evaluation + 80/20 unseen-machine holdout + SHAP
    -> 3-page Streamlit MVP (app.py + pages/)
```

## Quick Start

The Streamlit deployment dependencies are pinned in `requirements.txt` and tested with Python 3.12. Install those exact app dependencies first, then add the development and optional SHAP training tools:

```bash
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e ".[dev,training]"
ruff check src tests
pytest -q
```

The CI workflow tests the general package on Python 3.11 and separately installs `requirements.txt` on Python 3.12 before running the UI smoke tests and full test suite.

### Run Modeling & Evaluation

```bash
python src/train_trees.py
python src/train_svm.py
python src/evaluate_models.py
python src/evaluate_machine_holdout.py
```

The machine-holdout script uses SHAP, supplied by the optional `training` extra. The source CSVs and processed training files are not stored in this repository; provide the documented inputs under `data/raw/` and `data/processed/` before running training and evaluation.

### Run the Streamlit Demo Locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

### Deploy on Streamlit Community Cloud

1. Open [share.streamlit.io](https://share.streamlit.io) and connect this repository.
2. Select branch `main` and entry point `app.py`.
3. The app reads `models/best_random_forest.joblib`, `models/best_random_forest_metadata.json`, and `demo_data/sample_features.parquet` directly without requiring a live SQL Server instance.

## Documentation & Reports

- [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md) & [`docs/TARGET_AND_SPLIT_SPEC.md`](docs/TARGET_AND_SPLIT_SPEC.md)
- [`docs/DECISION_LOG.md`](docs/DECISION_LOG.md) & [`docs/HANDOVER_CONTRACT.md`](docs/HANDOVER_CONTRACT.md)
- [`reports/sql_quality_report.md`](reports/sql_quality_report.md) & [`reports/quality_and_eda.md`](reports/quality_and_eda.md)
- [`reports/final_evaluation.md`](reports/final_evaluation.md) & [`reports/machine_holdout_evaluation.md`](reports/machine_holdout_evaluation.md)

## Repository Structure

| Path | Purpose |
|---|---|
| [`sql/`](sql/) | SQL Server schema, ingestion, validation, constraints, point-in-time feature view |
| [`src/pm/`](src/pm/) | Feature schema contracts, labeling, preprocessing, shared trainer/artifacts, evaluation |
| [`src/`](src/) | Config-driven training, shared evaluation, and unseen-machine holdout + SHAP scripts |
| [`configs/`](configs/) | YAML experiment configurations (`tree_search.yaml`, `svm_search.yaml`) |
| [`notebooks/`](notebooks/) | EDA, preprocessing, modeling, and evaluation notebooks (`01`–`06`) |
| [`app.py`](app.py) & [`pages/`](pages/) | 3-page Streamlit MVP (Fleet Overview, Machine Details, Model Performance) |
| [`reports/`](reports/) & [`figures/`](figures/) | Audit reports, experiment CSVs, evaluation summary, ROC/PR/CM & SHAP plots |
| [`tests/`](tests/) | Unit, artifact compatibility, Streamlit page smoke tests, and data-contract tests |

## Limitations

- The dataset is synthetic; sensor units, real-world noise, and maintenance costs are unspecified.
- `98.47%` is Average Precision (PR-AUC), not accuracy.
- Raw SVM `decision_function` scores are uncalibrated margin distances, not probabilities.
- The Streamlit app runs historical replay on a precomputed sample (`demo_data/sample_features.parquet`), not live IoT streaming.
- Training and public deployment have not been independently verified from a clean environment.

## Team

| Member | Role |
|---|---|
| Mohamed Ahmed Mostafa | Data Engineering & SQL Server |
| Abdelaziz Eid Abdelaziz | EDA & Data Preprocessing |
| Hamza Mostafa Ali | Decision Tree & Random Forest |
| Nour Reda Ramadan | SVM, Model Evaluation & V2 Engineering |
