<div align="center">

# Azure Predictive Maintenance

**End-to-End Industrial Failure Risk Prediction & Monitoring Platform**

[![Python checks](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml)
[![Live Demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://azure-predictive-maintenance.streamlit.app/)
[![Release](https://img.shields.io/badge/release-v1.0.0-38BDF8?style=flat)](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/releases/tag/v1.0.0)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-3776AB?style=flat&logo=python&logoColor=white)](pyproject.toml)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-1.9-F7931E?style=flat&logo=scikitlearn&logoColor=white)](requirements.txt)
[![SQL Server](https://img.shields.io/badge/SQL%20Server-T--SQL-CC2927?style=flat&logo=microsoftsqlserver&logoColor=white)](sql/)

Predicts whether industrial equipment will experience an **any-component failure within the next 24 hours** — combining point-in-time SQL Server feature engineering, leakage-safe temporal evaluation, config-driven `scikit-learn` modeling, SHAP explainability, and a live 6-page dark industrial Streamlit dashboard.

[**Launch Live Dashboard**](https://azure-predictive-maintenance.streamlit.app/) · [**Full Evaluation Report**](reports/final_evaluation.md) · [**Unseen-Machine Holdout**](reports/machine_holdout_evaluation.md) · [**SQL Pipeline**](sql/README.md)

**Try the dashboard.** Explore seven days of historical readings from 100 machines. Pick an hour in **Executive Overview**, inspect a high-risk machine’s sensor trends in **Machine Details**, then open **Maintenance Alerts** to review the inspection queue.

</div>

---

## Key Engineering Highlights

- **Point-in-Time SQL Feature Engineering:** T-SQL view (`vw_pit_features`) constructs **39 strictly causal features** (rolling 24h sensor statistics, 24h error counts, and hours since last component maintenance) using only history available at or before prediction instant `T`.
- **Leakage-Safe Temporal Validation:** Chronological **70 / 15 / 15** train / validation / test split with a **strict >24-hour purge gap** matching the `(T, T + 24h]` label horizon — eliminating boundary label leakage.
- **Unseen-Machine Generalization:** Separate **80-dev / 20-held-out-machine** experiment validates performance on equipment never seen during training (`97.73%` PR-AUC, `100%` event recall).
- **Event-Level Early Warning Metrics:** Evaluated beyond row-level classification using **Event Recall (`100%`)**, **Mean Warning Lead Time (`22.81h`)**, and **False-alert machine-hours per 1,000 machine-hours (`0.93`)**.
- **Training and inference checks:** YAML-driven experiments, versioned `joblib` + JSON feature-contract artifacts, automated `pytest` checks (data contracts, leakage guards, inference parity, 6-page Streamlit reactivity), and dual-Python GitHub Actions CI.

---

## Model Benchmark Results

All thresholds are frozen on the validation split and evaluated once on the untouched test split (`126,700` eligible machine-hours, `1.91%` positive prevalence, `102` failure events).

### Temporal Test Split (100 Machines)

| Model | Frozen Thr | PR-AUC | ROC-AUC | F1 | Precision | Recall | Event Recall | Mean Lead Time | False-alert machine-hours / 1k machine-hours |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Random Forest (`rf_02`)** ⭐ | `0.7220` | **0.9847** | **0.9997** | **0.9515** | **0.9513** | **0.9517** | **100%** (102/102) | **22.81 h** | **0.93** |
| Decision Tree (`dt_04`) | `0.9626` | 0.9681 | 0.9921 | 0.9257 | 0.9044 | 0.9480 | 100% (102/102) | 22.93 h | 1.92 |
| SVM (`svm_nystroem_04`) | `0.7879` | 0.8960 | 0.9975 | 0.8776 | 0.8638 | 0.8919 | 100% (102/102) | 22.63 h | 2.69 |
| Dummy (Most Frequent) | `0.0000` | 0.0191 | 0.5000 | 0.0375 | 0.0191 | 1.0000 | 100% (102/102) | 23.76 h | 980.87 |

**Why Random Forest?** All four models flagged all 102 failures. Random Forest gave an average of 22.81 hours of warning with 0.93 false-alert machine-hours per 1,000 machine-hours, compared with 980.87 for the dummy baseline. Each hour that a machine stays in false alert counts separately.

**What to expect on a rerun.** The table reports the published temporal test (126,700 machine-hours). The current preparation code computes split cutoffs after excluding rows without a complete label window and applies a strict gap greater than 24 hours. The verified rerun had 128,700 test machine-hours and Random Forest test PR-AUC of 0.9845, compared with 0.9847 in the published evaluation. [Split counts and rerun results](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/pull/18)

### Separate 20-Machine Unseen Holdout (80 Dev / 20 Held-Out)

| Protocol | Model | PR-AUC | ROC-AUC | F1 | Precision | Recall | Event Recall | Mean Lead Time |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 80 Dev / 20 Unseen Machines | **Random Forest (`rf_02`)** | **0.9773** | **0.9997** | **0.9211** | **0.9596** | **0.8856** | **100%** (17/17) | **22.0 h** |

> **Metric Note:** Under `~1.9%` positive prevalence, **PR-AUC (Average Precision)** is the primary ranking metric — not accuracy. Full details are documented in [reports/final_evaluation.md](reports/final_evaluation.md) and [reports/machine_holdout_evaluation.md](reports/machine_holdout_evaluation.md).

---

## Visual Diagnostics

<details open>
<summary><strong>Precision–Recall Curves (Temporal Test Split)</strong></summary>
<br>

![Precision–recall curves for the temporal test split](figures/roc_pr_confusion/pr_curves_test.png)

</details>

<details>
<summary><strong>Global SHAP Feature Influence (Random Forest — 300-Row Balanced Test Sample)</strong></summary>
<br>

![Global SHAP summary for Random Forest](figures/shap_summary_rf.png)

</details>

---

## System Architecture

`T` denotes an hourly prediction timestamp. Features strictly aggregate history at or before `T`; the binary label covers `(T, T + 24h]`, and the purge gap removes boundary hours between chronological splits.

```mermaid
flowchart LR
    A["5 Raw CSVs<br/>(Telemetry, Errors,<br/>Maint, Failures, Machines)"] --> B["SQL Server<br/>vw_pit_features<br/>(39 Causal Features)"]
    B --> C["Python Data Contract<br/>24h Labels & Purged<br/>70/15/15 Splits"]
    C --> D["YAML-Driven Trainer<br/>DT / RF / SVM<br/>(Scikit-learn Pipelines)"]
    D --> E["Frozen-Threshold Eval<br/>Event Metrics, 80/20<br/>Holdout & SHAP"]
    E --> F["Live Streamlit App<br/>6-Page Dark UI<br/>(100-Machine Replay)"]
```

---

## Interactive Web Dashboard

**Live URL:** https://azure-predictive-maintenance.streamlit.app/

The repository ships with the saved Random Forest artifact (`models/best_random_forest.joblib`), its JSON metadata contract, and a 7-day historical test replay covering **all 100 machines** (`16,800` machine-hours).

| Page | Purpose |
|---|---|
| **Executive Overview** | Fleet-wide KPIs (`100` machines), risk distribution histogram, status donut, Top 5 high-risk machines, inspection priorities, and 24h–7d alert trend |
| **Fleet Overview** | Searchable 100-machine table with progress bars & CSV export, Top-15 risk ranking bar, 24h–7d risk heatmap, and status mix |
| **Machine Details** | Single-machine risk trajectory, sensor vs. 24h mean, latest sensor deviation (%), 24h error counts, maintenance recency, and global SHAP |
| **Model Performance** | Interactive switching across all 4 models and the 20-machine unseen holdout, grouped comparison chart, Confusion Matrix, and PR/ROC curves |
| **Maintenance Alerts** | Actionable queue of machines exceeding the frozen `0.7220` threshold with severity classification and CSV export |
| **About** | Platform overview, pipeline metadata (`39` point-in-time signals), core stack, and scope limitations |

### Run Locally

```bash
git clone https://github.com/nourreda-20u/Azure-Predictive-Maintenance.git
cd Azure-Predictive-Maintenance
python -m venv .venv
# PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install --no-deps -e .
python -m streamlit run app.py
```

---

## Reproduce Training & Evaluation

Raw and full processed training datasets are intentionally excluded from Git to keep the repository lightweight. To reproduce end-to-end training:

1. Install development & training extras: `python -m pip install -e ".[dev,training]"`
2. Download the five Microsoft Azure Predictive Maintenance CSVs and verify checksums per [data/README.md](data/README.md).
3. Run the SQL Server pipeline in [sql/README.md](sql/README.md) to export `data/interim/source_extract.csv`.
4. Build the leakage-safe feature table and purged split manifest:
   ```bash
   python -m pm.prepare_training_data
   ```
5. Train models and regenerate all evaluation reports and figures:
   ```bash
   python src/train_trees.py
   python src/train_svm.py
   python src/evaluate_models.py
   python src/evaluate_machine_holdout.py
   ```

---

## Quality Assurance & CI

GitHub Actions ([ci.yml](.github/workflows/ci.yml)) runs two automated jobs on pushes to `main` and pull requests targeting `main`. [Latest CI runs](https://github.com/nourreda-20u/Azure-Predictive-Maintenance/actions/workflows/ci.yml)

- **`test` (Python 3.11):** Ruff linting + core data contract, leakage-prevention, and evaluation tests.
- **`app-runtime` (Python 3.12):** Pinned `requirements.txt` verification + full test suite including inference parity and live `AppTest` interactivity checks across all 6 Streamlit pages.

```bash
ruff check src tests app.py pages dashboard
pytest -q
```

---

## Repository Structure

| Path | Description |
|---|---|
| [`sql/`](sql/) | SQL Server schema, bulk ingestion, constraints, validation, and point-in-time feature view |
| [`src/pm/`](src/pm/) | Reusable Python package: labeling, split/feature contracts, trainer, artifacts, evaluation |
| [`src/`](src/) | CLI entry points for tree/SVM training, model evaluation, and unseen-machine holdout |
| [`configs/`](configs/) | YAML hyperparameter search definitions (`tree_search.yaml`, `svm_search.yaml`) |
| [`notebooks/`](notebooks/) | Exploratory analysis, preprocessing audit, and model walk-through notebooks |
| [`app.py`](app.py), [`pages/`](pages/), [`dashboard/`](dashboard/) | Modular 6-page dark industrial Streamlit app (config, styles, components, Plotly charts, cached inference service) |
| [`models/`](models/) & [`demo_data/`](demo_data/) | Committed Random Forest artifact (`joblib` + JSON contract) and 100-machine 7-day replay parquet |
| [`reports/`](reports/) & [`figures/`](figures/) | Verified CSV benchmarks, evaluation reports, ROC/PR/confusion plots, and SHAP summary |
| [`tests/`](tests/) | Automated unit, leakage, artifact compatibility, and Streamlit UI reactivity tests |

---

## Scope & Limitations

- **Synthetic Dataset:** The Microsoft Azure Predictive Maintenance dataset is synthetic; physical sensor units, real-world noise, and maintenance dollar costs are unspecified.
- **Historical Replay Mode:** The hosted Streamlit dashboard runs real-time inference over a precomputed 7-day historical feature sample rather than live IoT telemetry streaming or automated CMMS work-order dispatch.
- **Holdout Scope:** The 20-machine holdout verifies cross-machine generalization within the same synthetic dataset, not external industrial deployment.

---

## Team (DEPI × AMIT)

| Member | Contribution |
|---|---|
| **Mohamed Ahmed Mostafa** | Data Engineering & SQL Server Pipeline |
| **Abdelaziz Eid Abdelaziz** | Exploratory Data Analysis & Preprocessing |
| **Hamza Mostafa Ali** | Decision Tree & Random Forest Modeling |
| **Nour Reda Ramadan** | SVM Modeling, Evaluation, Software Engineering & Web Dashboard |
