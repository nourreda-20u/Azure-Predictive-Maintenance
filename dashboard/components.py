import pandas as pd
import streamlit as st

from dashboard.config import COLORS
from dashboard.styles import inject_styles


def init_page(title: str) -> None:
    st.set_page_config(page_title=title, layout="wide")
    inject_styles()


def sync_session_defaults(df: pd.DataFrame) -> tuple[list[pd.Timestamp], list[int]]:
    timestamps = sorted(df["prediction_time"].unique().tolist())
    machines = sorted(df["machineID"].unique().tolist())

    if "selected_ts" not in st.session_state or st.session_state["selected_ts"] not in timestamps:
        alert_times = df.loc[df["alert"] == 1, "prediction_time"]
        st.session_state["selected_ts"] = alert_times.max() if not alert_times.empty else timestamps[-1]

    if "selected_machine" not in st.session_state or st.session_state["selected_machine"] not in machines:
        st.session_state["selected_machine"] = machines[0]

    return timestamps, machines


def render_sidebar_context(meta: dict, df: pd.DataFrame) -> None:
    with st.sidebar:
        st.markdown("### AZURE / PdM")
        st.markdown('<span class="mode-badge">Historical replay</span>', unsafe_allow_html=True)
        st.caption(
            f"Model: Random Forest `{meta['model_version']}`  \n"
            f"Frozen threshold: `{meta['threshold']:.4f}`  \n"
            f"Horizon: `{meta['horizon_hours']}h`  \n"
            f"Sampled machines: `{int(df['machineID'].nunique())}`"
        )
        st.divider()
        st.caption("Synthetic source dataset. Scores reflect offline temporal Random Forest outputs, not live IoT monitoring.")


def render_kpi_cards(cards: list[dict]) -> None:
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        accent = card.get("color", COLORS["text"])
        sub = card.get("sub", "")
        col.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">{card["label"]}</div>
                <div class="kpi-value" style="color: {accent};">{card["value"]}</div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def download_csv_button(df: pd.DataFrame, filename: str, label: str = "Download filtered CSV") -> None:
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(label=label, data=csv_bytes, file_name=filename, mime="text/csv")
