# Notebooks

Run notebooks from the repository root (or inside `notebooks/`), in order:

1. `01_eda.ipynb` — inspect the SQL feature extract from `data/interim/source_extract.csv`.
2. `02_preprocessing.ipynb` — apply the 24-hour target and 70%/15%/15% chronological split with a 24-hour purge gap, and demonstrate train-only preprocessing (`data/raw/PdM_failures.csv` required).
3. `03_decision_tree.ipynb` — entropy/information gain worked example and Decision Tree pruning trials (`reports/tree_experiments.csv`).
4. `04_random_forest.ipynb` — bagging experiments and validation permutation importance (`reports/importance_analysis.md`).
5. `05_svm.ipynb` — `StandardScaler` inside pipelines, runtime scaling benchmark, and Linear/Nystroem/Exact RBF trials (`reports/svm_experiments.csv`).
6. `06_model_evaluation.ipynb` — shared comparable evaluation on validation and untouched test (`reports/model_comparison.csv` and `figures/roc_pr_confusion/`).

Reusable code belongs in `src/pm/`. Large datasets, split manifests, and `.joblib` model binaries are excluded from Git via `.gitignore`.
