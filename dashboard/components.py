import pandas as pd
import streamlit as st

from dashboard.config import COLORS
from dashboard.styles import inject_styles


def init_page(title: str) -> None:
    st.set_page_config(page_title=title, layout="wide")
    inject_styles()


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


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
        st.markdown(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-title">Azure Predictive Maintenance</div>
                <div class="sidebar-brand-sub">Industrial Fleet Risk Analytics</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
            <div class="sidebar-box">
                <strong>Historical Replay Mode</strong><br>
                Model: Random Forest (<code>{meta['model_version']}</code>)<br>
                Frozen Threshold: <strong>{meta['threshold']:.4f}</strong><br>
                Horizon: <strong>{meta['horizon_hours']}h</strong><br>
                Sampled Fleet: <strong>{int(df['machineID'].nunique())} machines</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="sidebar-box">
                <strong>Data Scope</strong><br>
                Synthetic Kaggle Azure PdM historical sample. Scores are offline model outputs, not live IoT streaming.
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_kpi_cards(cards: list[dict]) -> None:
    cols = st.columns(len(cards))
    for col, card in zip(cols, cards):
        accent = card.get("color", COLORS["text"])
        icon = card.get("icon", "●")
        icon_bg = card.get("icon_bg", COLORS["light_blue"])
        icon_color = card.get("icon_color", COLORS["primary"])
        sub = card.get("sub", "")
        col.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-top">
                    <div class="kpi-icon" style="background-color:{icon_bg}; color:{icon_color};">{icon}</div>
                    <div>
                        <div class="kpi-label">{card["label"]}</div>
                        <div class="kpi-value" style="color:{accent};">{card["value"]}</div>
                    </div>
                </div>
                <div class="kpi-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def status_pill_html(status: str) -> str:
    if status == "Alert":
        return '<span class="pill-alert">Alert</span>'
    if status == "Watchlist":
        return '<span class="pill-watch">Watchlist</span>'
    return '<span class="pill-below">Below Threshold</span>'


def download_csv_button(df: pd.DataFrame, filename: str, label: str = "Download filtered CSV") -> None:
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(label=label, data=csv_bytes, file_name=filename, mime="text/csv")
