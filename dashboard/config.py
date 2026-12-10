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
    "sidebar_bg": "#EBF0F6",
    "sidebar_hover": "#DFE7F1",
    "sidebar_active": "#D6E3F3",
    "sidebar_border": "#DCE4EE",
    "primary": "#3568A8",
    "primary_soft": "#6B95C9",
    "light_blue": "#EDF3FA",
    "bg": "#F6F8FB",
    "card": "#FFFFFF",
    "text": "#1E293B",
    "muted": "#64748B",
    "border": "#E5EAF1",
    "alert": "#C84B4B",
    "alert_bg": "#FDF0F0",
    "warning": "#B8822A",
    "warning_bg": "#FBF5E8",
    "below": "#2F856B",
    "below_bg": "#ECF6F2",
}

SENSORS = ("volt", "rotate", "pressure", "vibration")
HISTORY_WINDOWS = {"Last 24 hours": 24, "Last 72 hours": 72, "Last 7 days": 168}
