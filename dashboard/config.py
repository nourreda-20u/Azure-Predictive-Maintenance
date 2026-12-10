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
    "navy": "#142338",
    "navy_secondary": "#1C2E45",
    "primary": "#2867B2",
    "light_blue": "#E8F1FC",
    "bg": "#F3F6FB",
    "card": "#FFFFFF",
    "text": "#172337",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "alert": "#DC5555",
    "alert_bg": "#FEE2E2",
    "warning": "#D99A35",
    "warning_bg": "#FEF3C7",
    "below": "#299B72",
    "below_bg": "#DCFCE7",
}

SENSORS = ("volt", "rotate", "pressure", "vibration")
HISTORY_WINDOWS = {"Last 24 hours": 24, "Last 72 hours": 72, "Last 7 days": 168}
