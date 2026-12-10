import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pm.trainer import load_artifact, predict_with_artifact

MODEL_PATH = Path("models/best_random_forest.joblib")
SAMPLE_PATH = Path("demo_data/sample_features.parquet")

st.set_page_config(page_title="Azure Predictive Maintenance", layout="wide")


@st.cache_resource
def get_model():
    return load_artifact(MODEL_PATH)


@st.cache_data
def get_sample_data():
    df = pd.read_parquet(SAMPLE_PATH)
    df["prediction_time"] = pd.to_datetime(df["prediction_time"])
    return df


st.title("Azure Predictive Maintenance — V2 Historical Sample Demo")
st.caption(
    "Historical replay using the standard temporal Random Forest (`rf_02`) trained on the original chronological split. "
    "This is a historical sample demo, not unseen-machine inference or live industrial monitoring."
)

if not MODEL_PATH.is_file() or not SAMPLE_PATH.is_file():
    st.error("Required model artifact or demo sample file is missing.")
    st.stop()

pipeline, meta = get_model()
df = get_sample_data()
if df.empty:
    st.error("Demo sample dataset is empty.")
    st.stop()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Model Version", meta["model_version"])
col2.metric("Prediction Horizon", f"{meta['horizon_hours']}h")
col3.metric("Frozen Threshold", f"{meta['threshold']:.4f}")
col4.metric("Sample Machines", int(df["machineID"].nunique()))

st.subheader("Quick Single-Timestamp Check")
timestamps = sorted(df["prediction_time"].unique())
selected_ts = st.select_slider("Select observation timestamp", options=timestamps, value=timestamps[-1])

slice_df = df[df["prediction_time"] == selected_ts].copy()
scores, alerts = predict_with_artifact(pipeline, meta, slice_df)
slice_df["risk_score"] = scores
slice_df["alert"] = alerts

st.metric("Machines Flagged at Selected Hour", int(slice_df["alert"].sum()))
st.dataframe(
    slice_df[["machineID", "prediction_time", "risk_score", "alert", "volt", "rotate", "pressure", "vibration"]]
    .sort_values("risk_score", ascending=False),
    use_container_width=True,
    hide_index=True,
)
