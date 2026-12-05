# Decision Log

| Date | Decision | Status | Owner | Evidence |
|---|---|---|---|---|
| 2026-11-04 | Evaluate Azure PdM synthetic dataset | Under review | All roles | Kaggle source |
| 2026-11-04 | Predict any component failure within 24h | Approved for baseline study | All roles | `src/pm/labeling.py`, `reports/final_evaluation.md` |
| 2026-11-04 | Postpone deployment | Agreed | All roles | Team scope |
| 2026-12-05 | Global 70/15/15 chronological split with 24h purge | Approved for model comparison | All roles | `src/pm/preprocessing.py`, `reports/model_comparison.csv` |
| 2026-12-05 | Shared evaluation with val-only thresholding and event-level metrics | Implemented | Role 4 | `src/evaluate_models.py`, `reports/final_evaluation.md` |
