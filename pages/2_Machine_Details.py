import pandas as pd
import streamlit as st

from dashboard.charts import plot_machine_risk_trace, plot_sensor_vs_mean
from dashboard.components import (
    init_page,
    render_kpi_cards,
    render_sidebar_context,
    sync_session_defaults,
)
from dashboard.config import COLORS, HISTORY_WINDOWS, SENSORS, SHAP_PATH
from dashboard.data_service import load_dashboard_data

init_page("Machine Diagnostics — Azure PdM")
df, meta = load_dashboard_data()
timestamps, machines = sync_session_defaults(df)
render_sidebar_context(meta, df)

st.title("03 / Machine Diagnostics")
st.caption("Inspect risk evolution, recorded telemetry, and maintenance context for a single sampled machine.")

c1, c2, c3 = st.columns([1.2, 1.2, 1.2])
machine_id = c1.selectbox(
    "Machine ID",
    options=machines,
    index=machines.index(st.session_state["selected_machine"]),
    format_func=lambda m: f"M-{m}",
)
st.session_state["selected_machine"] = machine_id

window_options = {**HISTORY_WINDOWS, "Full sample window": None}
window_label = c2.selectbox("Time range", list(window_options.keys()), index=1)
sensor = c3.selectbox("Sensor", list(SENSORS), format_func=str.capitalize)

m_df = df[df["machineID"] == machine_id].sort_values("prediction_time").copy()
window_hours = window_options[window_label]
if window_hours is not None and not m_df.empty:
    end_ts = st.session_state["selected_ts"]
    start_ts = end_ts - pd.Timedelta(hours=window_hours)
    sliced = m_df[(m_df["prediction_time"] >= start_ts) & (m_df["prediction_time"] <= end_ts)]
    if not sliced.empty:
        m_df = sliced

if m_df.empty:
    st.warning("No observations found for this machine in the selected time range.")
    st.stop()

latest = m_df.iloc[-1]
latest_score = float(latest["risk_score"])
peak_score = float(m_df["risk_score"].max())
alert_hours = int(m_df["alert"].sum())
is_alert = latest_score >= float(meta["threshold"])

render_kpi_cards(
    [
        {"label": "Latest score", "value": f"{latest_score:.3f}", "sub": "Alert" if is_alert else "Below threshold", "color": COLORS["alert"] if is_alert else COLORS["below"]},
        {"label": "Peak score", "value": f"{peak_score:.3f}", "sub": "Within selected window", "color": COLORS["primary"]},
        {"label": "Alert observations", "value": str(alert_hours), "sub": f"Out of {len(m_df)} hourly rows"},
        {"label": "Frozen threshold", "value": f"{meta['threshold']:.3f}", "sub": "Model metadata"},
    ]
)

left, right = st.columns([1.65, 1])
with left:
    st.plotly_chart(plot_machine_risk_trace(m_df, meta["threshold"], machine_id), use_container_width=True)
    st.plotly_chart(plot_sensor_vs_mean(m_df, sensor, machine_id), use_container_width=True)

with right:
    st.subheader("Sensor & Maintenance Context")
    st.caption(f"Latest observed row in window: `{latest['prediction_time']}`")

    def fmt_val(col: str, decimals: int = 1) -> str:
        if col not in latest.index or pd.isna(latest[col]):
            return "N/A (missing)"
        val = float(latest[col])
        return f"{int(val)}" if decimals == 0 else f"{val:.{decimals}f}"

    context_rows = [
        {"Signal": "Voltage", "Value": fmt_val("volt", 1)},
        {"Signal": "Rotation", "Value": fmt_val("rotate", 1)},
        {"Signal": "Pressure", "Value": fmt_val("pressure", 1)},
        {"Signal": "Vibration", "Value": fmt_val("vibration", 1)},
        {"Signal": "Errors (24h: e1..e5)", "Value": ", ".join(fmt_val(f"error{i}_count_24h", 0) for i in range(1, 6))},
        {"Signal": "Hours since maint (comp 1..4)", "Value": ", ".join(fmt_val(f"hours_since_maint_comp{i}", 0) for i in range(1, 5))},
    ]
    st.dataframe(pd.DataFrame(context_rows), use_container_width=True, hide_index=True)

    st.markdown(
        '<div class="guidance-box"><strong>Interpretation note:</strong> Sensor and maintenance values provide historical context, not proven root-cause diagnosis.</div>',
        unsafe_allow_html=True,
    )

if SHAP_PATH.is_file():
    with st.expander("Global SHAP Summary (Random Forest — 300-Row Test Sample)", expanded=False):
        st.caption("Global model-level feature impact across a balanced 300-row test sample; not a local explanation for the selected machine or hour.")
        st.image(str(SHAP_PATH), use_container_width=True)
