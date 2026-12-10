import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pm.trainer import load_artifact, predict_with_artifact

MODEL_PATH = Path("models/best_random_forest.joblib")
SAMPLE_PATH = Path("demo_data/sample_features.parquet")

st.set_page_config(page_title="Fleet Overview", layout="wide")
st.title("01 / Fleet Overview")
st.caption("Historical sample replay scored by the standard temporal Random Forest (`rf_02`).")

if not MODEL_PATH.is_file() or not SAMPLE_PATH.is_file():
    st.error("Required model artifact or demo sample file is missing.")
    st.stop()


@st.cache_resource
def get_model():
    return load_artifact(MODEL_PATH)


@st.cache_data
def get_scored_data():
    pipeline, meta = get_model()
    df = pd.read_parquet(SAMPLE_PATH)
    df["prediction_time"] = pd.to_datetime(df["prediction_time"])
    scores, alerts = predict_with_artifact(pipeline, meta, df)
    df["risk_score"] = scores
    df["alert"] = alerts
    return df, meta


df, meta = get_scored_data()
if df.empty:
    st.error("Demo sample dataset is empty.")
    st.stop()

timestamps = sorted(df["prediction_time"].unique())
selected_ts = st.select_slider("Observation timestamp", options=timestamps, value=timestamps[-24])

current = df[df["prediction_time"] == selected_ts].sort_values("risk_score", ascending=False)

c1, c2, c3 = st.columns(3)
c1.metric("Sampled Machines", int(current["machineID"].nunique()))
c2.metric("High-Risk Alerts", int(current["alert"].sum()))
c3.metric("Frozen Threshold", f"{meta['threshold']:.4f}")

fig = px.bar(
    current,
    x="machineID",
    y="risk_score",
    color=current["alert"].map({0: "Normal", 1: "Alert"}),
    title=f"Machine Risk Scores at {selected_ts}",
    labels={"risk_score": "Risk Score", "color": "Status"},
)
fig.add_hline(y=meta["threshold"], line_dash="dash", line_color="red")
st.plotly_chart(fig, use_container_width=True)

st.dataframe(
    current[["machineID", "risk_score", "alert", "hours_since_maint_comp1", "hours_since_maint_comp2", "error1_count_24h", "error2_count_24h"]],
    use_container_width=True,
    hide_index=True,
)
