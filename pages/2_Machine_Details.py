import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pm.trainer import load_artifact, predict_with_artifact

MODEL_PATH = Path("models/best_random_forest.joblib")
SAMPLE_PATH = Path("demo_data/sample_features.parquet")

st.set_page_config(page_title="Machine Details", layout="wide")
st.title("02 / Machine Details")
st.caption("Historical sensor trace and risk score from the standard temporal Random Forest (`rf_02`).")

if not MODEL_PATH.is_file() or not SAMPLE_PATH.is_file():
    st.error("Required model artifact or demo sample file is missing.")
    st.stop()


@st.cache_resource
def get_model():
    return load_artifact(MODEL_PATH)


@st.cache_data
def get_sample_data():
    df = pd.read_parquet(SAMPLE_PATH)
    df["prediction_time"] = pd.to_datetime(df["prediction_time"])
    return df


pipeline, meta = get_model()
df = get_sample_data()
if df.empty:
    st.error("Demo sample dataset is empty.")
    st.stop()

machine_id = st.selectbox("Select Machine ID", sorted(df["machineID"].unique().tolist()))
m_df = df[df["machineID"] == machine_id].sort_values("prediction_time").copy()
scores, alerts = predict_with_artifact(pipeline, meta, m_df)
m_df["risk_score"] = scores
m_df["alert"] = alerts

c1, c2, c3 = st.columns(3)
c1.metric("Latest Risk Score", f"{m_df['risk_score'].iloc[-1]:.4f}")
c2.metric("Alert Hours in Window", int(m_df["alert"].sum()))
c3.metric("Frozen Threshold", f"{meta['threshold']:.4f}")

fig_risk = px.line(m_df, x="prediction_time", y="risk_score", title=f"Machine {machine_id} — Risk Score Over Time")
fig_risk.add_hline(y=meta["threshold"], line_dash="dash", line_color="red")
st.plotly_chart(fig_risk, use_container_width=True)

sensor = st.selectbox("Inspect Sensor", ["volt", "rotate", "pressure", "vibration"])
fig_sensor = px.line(m_df, x="prediction_time", y=[sensor, f"{sensor}_mean_24h"], title=f"Machine {machine_id} — {sensor} vs 24h Mean")
st.plotly_chart(fig_sensor, use_container_width=True)

shap_path = Path("figures/shap_summary_rf.png")
if shap_path.is_file():
    st.subheader("Global SHAP Summary (Random Forest — 300-Row Test Sample)")
    st.caption("Global model-level feature impact across a balanced 300-row test sample, not a local explanation for the selected machine or hour.")
    st.image(str(shap_path), use_container_width=True)
