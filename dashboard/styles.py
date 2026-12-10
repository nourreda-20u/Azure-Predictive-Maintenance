import streamlit as st

from dashboard.config import COLORS

CUSTOM_CSS = f"""
<style>
.stApp {{
    background-color: {COLORS["bg"]};
    color: {COLORS["text"]};
}}

/* Soft light-slate sidebar */
section[data-testid="stSidebar"] {{
    background-color: {COLORS["sidebar_bg"]};
    border-right: 1px solid {COLORS["sidebar_border"]};
}}
section[data-testid="stSidebar"] * {{
    color: {COLORS["text"]};
}}
section[data-testid="stSidebar"] a {{
    border-radius: 8px;
    padding: 7px 11px;
    margin-bottom: 3px;
    transition: background-color 0.15s ease;
}}
section[data-testid="stSidebar"] a:hover {{
    background-color: {COLORS["sidebar_hover"]};
}}
section[data-testid="stSidebar"] [aria-current="page"] {{
    background-color: {COLORS["sidebar_active"]} !important;
    color: {COLORS["primary"]} !important;
    font-weight: 600;
    border-left: 3px solid {COLORS["primary"]};
}}

/* Main content headers & cards */
.page-title {{
    font-size: 1.75rem;
    font-weight: 700;
    color: {COLORS["text"]};
    margin: 0 0 2px 0;
    line-height: 1.2;
}}
.page-subtitle {{
    color: {COLORS["muted"]};
    font-size: 0.92rem;
    margin: 0 0 18px 0;
}}

.kpi-card {{
    background-color: {COLORS["card"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 10px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    margin-bottom: 12px;
    height: 100%;
}}
.kpi-top {{
    display: flex;
    align-items: center;
    gap: 10px;
}}
.kpi-icon {{
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background-color: {COLORS["light_blue"]};
    color: {COLORS["primary"]};
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.05rem;
    font-weight: 700;
    flex-shrink: 0;
}}
.kpi-label {{
    color: {COLORS["muted"]};
    font-size: 0.80rem;
    font-weight: 500;
    margin-bottom: 2px;
}}
.kpi-value {{
    font-size: 1.50rem;
    font-weight: 700;
    color: {COLORS["text"]};
    line-height: 1.15;
}}
.kpi-sub {{
    color: {COLORS["muted"]};
    font-size: 0.76rem;
    margin-top: 4px;
}}

.panel-card {{
    background-color: {COLORS["card"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 10px;
    padding: 16px 18px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    margin-bottom: 14px;
}}
.panel-title {{
    font-size: 1.02rem;
    font-weight: 700;
    color: {COLORS["text"]};
    margin: 0 0 10px 0;
}}

.pill-alert {{
    display: inline-block;
    background-color: {COLORS["alert_bg"]};
    color: {COLORS["alert"]};
    font-weight: 600;
    font-size: 0.76rem;
    padding: 2px 9px;
    border-radius: 999px;
}}
.pill-below {{
    display: inline-block;
    background-color: {COLORS["below_bg"]};
    color: {COLORS["below"]};
    font-weight: 600;
    font-size: 0.76rem;
    padding: 2px 9px;
    border-radius: 999px;
}}
.pill-watch {{
    display: inline-block;
    background-color: {COLORS["warning_bg"]};
    color: {COLORS["warning"]};
    font-weight: 600;
    font-size: 0.76rem;
    padding: 2px 9px;
    border-radius: 999px;
}}
.pill-blue {{
    display: inline-block;
    background-color: {COLORS["light_blue"]};
    color: {COLORS["primary"]};
    font-weight: 600;
    font-size: 0.76rem;
    padding: 2px 9px;
    border-radius: 999px;
}}

.priority-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 9px 10px;
    border-bottom: 1px solid {COLORS["border"]};
    font-size: 0.88rem;
}}
.priority-row:last-child {{
    border-bottom: none;
}}
.priority-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background-color: {COLORS["primary"]};
    color: #FFFFFF;
    font-size: 0.75rem;
    font-weight: 700;
    margin-right: 10px;
    flex-shrink: 0;
}}

.styled-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.86rem;
}}
.styled-table th {{
    text-align: left;
    color: {COLORS["muted"]};
    font-weight: 600;
    padding: 8px 10px;
    border-bottom: 1px solid {COLORS["border"]};
    background-color: #F8FAFC;
}}
.styled-table td {{
    padding: 8px 10px;
    border-bottom: 1px solid {COLORS["border"]};
    color: {COLORS["text"]};
}}

.pill-best {{
    display: inline-block;
    background-color: {COLORS["primary"]};
    color: #FFFFFF;
    font-weight: 600;
    font-size: 0.72rem;
    padding: 2px 8px;
    border-radius: 999px;
    margin-left: 6px;
    vertical-align: middle;
}}
.row-highlight {{
    background-color: {COLORS["light_blue"]};
    font-weight: 600;
}}
.sidebar-brand {{
    padding: 6px 4px 12px 4px;
    border-bottom: 1px solid {COLORS["sidebar_border"]};
    margin-bottom: 10px;
}}
.sidebar-brand-title {{
    font-size: 1.02rem;
    font-weight: 700;
    color: {COLORS["text"]} !important;
    margin: 0;
}}
.sidebar-brand-sub {{
    font-size: 0.78rem;
    color: {COLORS["muted"]} !important;
    margin: 2px 0 0 0;
}}
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
