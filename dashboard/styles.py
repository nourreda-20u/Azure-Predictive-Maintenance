import streamlit as st

from dashboard.config import COLORS

CUSTOM_CSS = f"""
<style>
.stApp {{
    background-color: {COLORS["bg"]};
    color: {COLORS["text"]};
}}
.kpi-card {{
    background-color: {COLORS["card"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 10px;
}}
.kpi-label {{
    color: {COLORS["muted"]};
    font-size: 0.80rem;
    margin-bottom: 4px;
}}
.kpi-value {{
    font-size: 1.55rem;
    font-weight: 700;
    line-height: 1.2;
}}
.kpi-sub {{
    color: {COLORS["muted"]};
    font-size: 0.75rem;
    margin-top: 4px;
}}
.mode-badge {{
    display: inline-block;
    background-color: #1E3A5F;
    color: #93C5FD;
    border: 1px solid #3B82F6;
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 0.78rem;
    font-weight: 600;
}}
.guidance-box {{
    background-color: {COLORS["card"]};
    border-left: 3px solid {COLORS["primary"]};
    border-radius: 8px;
    padding: 14px 16px;
}}
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
