# Notebooks

Run notebooks from the repository root, in order:

1. `01_eda.ipynb` — inspect the SQL feature extract from `data/interim/source_extract.csv`.
2. `02_preprocessing.ipynb` — prototype the proposed target and chronological split, then demonstrate train-only preprocessing. It also requires `data/raw/PdM_failures.csv`.

The 24-hour target, split proportions, and eligibility rules remain unapproved; see [`docs/TARGET_AND_SPLIT_SPEC.md`](../docs/TARGET_AND_SPLIT_SPEC.md). Reusable code belongs in `src/pm/`. Notebooks should not write generated source files or commit outputs, extracts, split manifests, or model artifacts.

No model experiments or results are included yet.
