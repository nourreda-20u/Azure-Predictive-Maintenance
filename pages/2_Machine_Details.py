import pandas as pd
import streamlit as st

from dashboard.charts import (
    plot_current_sensor_comparison,
    plot_error_counts_trend,
    plot_machine_risk_trace,
    plot_sensor_vs_mean,
)
from dashboard.components import (
    init_page,
    render_kpi_cards,
    render_page_header,
    render_sidebar_context,
    sync_session_defaults,
)
from dashboard.config import COLORS, HISTORY_WINDOWS, SENSORS, SHAP_PATH
from dashboard.data_service import load_dashboard_data

init_page("Machine Diagnostics — Azure Predictive Maintenance")
df, meta = load_dashboard_data()
timestamps, machines = sync_session_defaults(df)
render_sidebar_context(meta, df)

render_page_header(
    "Machine Diagnostics",
    "Detailed historical analysis for one selected machine across risk score, sensor behavior, errors, and maintenance recency.",
)

c1, c2, c3 = st.columns([1.2, 1.2, 1.2])
machine_id = c1.selectbox(
    "Machine ID",
    options=machines,
    index=machines.index(st.session_state["selected_machine"]),
    format_func=lambda m: f"M-{m}",
)
st.session_state["selected_machine"] = machine_id

window_options = {**HISTORY_WINDOWS, "Full sample window": None}
window_label = c2.selectbox("Time Range", list(window_options.keys()), index=1)
sensor = c3.selectbox("Primary Sensor", list(SENSORS), format_func=str.capitalize)

m_df = df[df["machineID"] == machine_id].sort_values("prediction_time").copy()
window_hours = window_options[window_label]
if window_hours is not None and not m_df.empty:
    end_ts = st.session_state["selected_ts"]
    if end_ts < m_df["prediction_time"].min() or end_ts > m_df["prediction_time"].max():
        end_ts = m_df["prediction_time"].max()
    start_ts = end_ts - pd.Timedelta(hours=window_hours)
    m_df = m_df[(m_df["prediction_time"] >= start_ts) & (m_df["prediction_time"] <= end_ts)]

if m_df.empty:
    st.warning("No observations found for this machine in the selected time range.")
    st.stop()

latest = m_df.iloc[-1]
thr = float(meta["threshold"])
latest_score = float(latest["risk_score"])
peak_score = float(m_df["risk_score"].max())
alert_hours = int(m_df["alert"].sum())
is_alert = latest_score >= thr

maint_vals = [float(latest[f"hours_since_maint_comp{i}"]) for i in range(1, 5) if f"hours_since_maint_comp{i}" in latest.index and pd.notna(latest[f"hours_since_maint_comp{i}"])]
min_maint_str = f"{int(min(maint_vals))}h" if maint_vals else "N/A"

render_kpi_cards(
    [
        {"label": "Selected Machine", "value": f"M-{machine_id}", "sub": f"{len(m_df)} hourly rows", "icon": "⚙"},
        {"label": "Latest Risk Score", "value": f"{latest_score:.3f}", "sub": "Alert" if is_alert else "Below threshold", "icon": "▲", "color": COLORS["alert"] if is_alert else COLORS["below"], "icon_bg": COLORS["alert_bg"] if is_alert else COLORS["below_bg"], "icon_color": COLORS["alert"] if is_alert else COLORS["below"]},
        {"label": "Alert Hours", "value": str(alert_hours), "sub": "In selected window", "icon": "!"},
        {"label": "Peak Risk Score", "value": f"{peak_score:.3f}", "sub": "Max in window", "icon": "★", "color": COLORS["primary"]},
        {"label": "Last Maintenance", "value": min_maint_str, "sub": "Min hours across comp 1–4", "icon": "⏱"},
        {"label": "Frozen Threshold", "value": f"{thr:.3f}", "sub": "Model metadata", "icon": "—"},
    ]
)

r1_left, r1_right = st.columns(2)
r1_left.plotly_chart(plot_machine_risk_trace(m_df, thr, machine_id), width="stretch", config={"displayModeBar": False})
r1_right.plotly_chart(plot_sensor_vs_mean(m_df, sensor, machine_id), width="stretch", config={"displayModeBar": False})

r2_left, r2_right = st.columns(2)
r2_left.plotly_chart(plot_current_sensor_comparison(latest), width="stretch", config={"displayModeBar": False})
r2_right.plotly_chart(plot_error_counts_trend(m_df), width="stretch", config={"displayModeBar": False})

def fmt_val(col: str, decimals: int = 1) -> str:
    if col not in latest.index or pd.isna(latest[col]):
        return "N/A (missing)"
    val = float(latest[col])
    return f"{int(val)}" if decimals == 0 else f"{val:.{decimals}f}"

b_left, b_right = st.columns([1.25, 1.0])
with b_left:
    st.subheader("Sensor & Maintenance Context")
    st.caption(f"Latest observation in window: `{latest['prediction_time']}`")
    context_rows = [
        {"Signal": "Voltage (current / 24h mean)", "Value": f"{fmt_val('volt', 1)} / {fmt_val('volt_mean_24h', 1)}"},
        {"Signal": "Rotation (current / 24h mean)", "Value": f"{fmt_val('rotate', 1)} / {fmt_val('rotate_mean_24h', 1)}"},
        {"Signal": "Pressure (current / 24h mean)", "Value": f"{fmt_val('pressure', 1)} / {fmt_val('pressure_mean_24h', 1)}"},
        {"Signal": "Vibration (current / 24h mean)", "Value": f"{fmt_val('vibration', 1)} / {fmt_val('vibration_mean_24h', 1)}"},
        {"Signal": "24h Error Counts (e1..e5)", "Value": ", ".join(fmt_val(f"error{i}_count_24h", 0) for i in range(1, 6))},
        {"Signal": "Hours Since Maint (comp 1..4)", "Value": ", ".join(fmt_val(f"hours_since_maint_comp{i}", 0) for i in range(1, 5))},
    ]
    st.dataframe(pd.DataFrame(context_rows), width="stretch", hide_index=True)

with b_right:
    err_total = sum(int(latest[f"error{i}_count_24h"]) for i in range(1, 6) if f"error{i}_count_24h" in latest.index and pd.notna(latest[f"error{i}_count_24h"]))
    status_note = "exceeds" if is_alert else "is below"
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-title">Diagnostic Context Notes</div>
            <div class="priority-row"><div><span class="priority-num">1</span>Latest risk score ({latest_score:.3f}) {status_note} the frozen threshold ({thr:.3f}).</div></div>
            <div class="priority-row"><div><span class="priority-num">2</span>Window recorded <strong>{alert_hours}</strong> alert hour(s) and <strong>{err_total}</strong> recent 24h error(s) at the latest row.</div></div>
            <div class="priority-row"><div><span class="priority-num">3</span>Sensor deviations and maintenance recency provide historical context, not proven root-cause diagnosis.</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

if SHAP_PATH.is_file():
    with st.expander("Global SHAP Summary (Random Forest — 300-Row Test Sample)", expanded=False):
        st.caption("Global model-level feature impact across a balanced 300-row test sample; not a local explanation for the selected machine or hour.")
        st.image(str(SHAP_PATH), width="stretch")
