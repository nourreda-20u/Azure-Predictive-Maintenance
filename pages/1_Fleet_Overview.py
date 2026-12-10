import streamlit as st

from dashboard.charts import plot_risk_ranking_bar, plot_score_heatmap
from dashboard.components import (
    download_csv_button,
    init_page,
    render_sidebar_context,
    sync_session_defaults,
)
from dashboard.config import HISTORY_WINDOWS
from dashboard.data_service import filter_fleet_snapshot, load_dashboard_data

init_page("Fleet Monitoring — Azure PdM")
df, meta = load_dashboard_data()
timestamps, _ = sync_session_defaults(df)
render_sidebar_context(meta, df)

st.title("02 / Fleet Monitoring")
st.caption("Compare sampled machine risk scores and locate historical alert clusters.")

f1, f2, f3, f4, f5 = st.columns([2.2, 1.2, 1.2, 1.2, 1.1])
selected_ts = f1.select_slider(
    "Observation timestamp",
    options=timestamps,
    value=st.session_state["selected_ts"],
    format_func=lambda t: t.strftime("%Y-%m-%d %H:%M"),
)
st.session_state["selected_ts"] = selected_ts
machine_query = f2.text_input("Machine search", placeholder="e.g. 18 or M-18")
status_filter = f3.selectbox("Alert status", ["All", "Alert", "Below threshold"])
sort_by = f4.selectbox("Sort by", ["Highest risk", "Lowest risk", "Machine ID"])
window_label = f5.selectbox("Heatmap window", list(HISTORY_WINDOWS.keys()), index=0)

snapshot = df[df["prediction_time"] == selected_ts].copy()
filtered = filter_fleet_snapshot(snapshot, machine_query=machine_query, status_filter=status_filter, sort_by=sort_by)

if filtered.empty:
    st.warning("No observations match the selected filters at this timestamp.")
else:
    c_left, c_right = st.columns([1.05, 1.15])
    c_left.plotly_chart(plot_risk_ranking_bar(filtered, meta["threshold"]), use_container_width=True)
    c_right.plotly_chart(
        plot_score_heatmap(df, selected_ts, window_hours=HISTORY_WINDOWS[window_label]),
        use_container_width=True,
    )

    st.subheader(f"Fleet Observations ({len(filtered)} of {len(snapshot)} sampled machines)")
    display_cols = [
        "rank",
        "machineID",
        "prediction_time",
        "risk_score",
        "status",
        "volt",
        "rotate",
        "pressure",
        "vibration",
    ]
    st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)
    download_csv_button(
        filtered[display_cols],
        filename=f"fleet_snapshot_{selected_ts.strftime('%Y%m%d_%H%M')}.csv",
        label="Download filtered CSV",
    )
