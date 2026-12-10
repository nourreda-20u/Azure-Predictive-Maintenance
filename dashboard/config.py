from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"

MODEL_PATH = REPO_ROOT / "models" / "best_random_forest.joblib"
SAMPLE_PATH = REPO_ROOT / "demo_data" / "sample_features.parquet"
COMPARISON_PATH = REPO_ROOT / "reports" / "model_comparison.csv"
HOLDOUT_PATH = REPO_ROOT / "reports" / "machine_holdout_metrics.csv"
SHAP_PATH = REPO_ROOT / "figures" / "shap_summary_rf.png"
ROC_PR_DIR = REPO_ROOT / "figures" / "roc_pr_confusion"

COLORS = {
    "bg": "#0B1120",
    "card": "#111C2E",
    "border": "#1E293B",
    "primary": "#3B82F6",
    "below": "#22C55E",
    "warning": "#F59E0B",
    "alert": "#EF4444",
    "text": "#F8FAFC",
    "muted": "#94A3B8",
}

SENSORS = ("volt", "rotate", "pressure", "vibration")
HISTORY_WINDOWS = {"Last 24 hours": 24, "Last 72 hours": 72, "Last 7 days": 168}
