# Changelog

All notable releases of this project are documented here.

## v1.0.0

- **SQL Server Data Pipeline (`sql/`):** Schema definition, ingestion, integrity constraints, validation checks, and point-in-time feature view (`vw_pit_features`).
- **Leakage-Safe ML Pipeline (`src/pm/`, `src/`, `configs/`):** 24-hour any-component failure labeling over `(T, T + 24h]`, 70/15/15 chronological split with a strict >24-hour purge gap, YAML-driven scikit-learn experiments, and versioned model artifacts (`models/best_random_forest.joblib` + metadata contract).
- **Evaluation & Explainability (`reports/`, `figures/`):** Frozen validation thresholds, untouched temporal test evaluation (`98.47%` PR-AUC, `95.15%` F1, `100%` event recall, `22.81h` mean lead time), separate 80/20 unseen-machine holdout (`97.73%` PR-AUC, `92.11%` F1), and global SHAP analysis.
- **Interactive Web Dashboard (`app.py`, `pages/`, `dashboard/`):** Six-page minimalist dark industrial Streamlit application (Executive Overview, Fleet Overview, Machine Details, Model Performance, Maintenance Alerts, About) replaying all 100 machines across a 7-day historical test window, deployed live at https://azure-predictive-maintenance.streamlit.app/.
- **Quality Assurance (`tests/`, `.github/workflows/ci.yml`):** Automated Ruff linting, data-contract/leakage tests, artifact inference parity checks, and full 6-page Streamlit interactivity tests on Python 3.11 and 3.12.
