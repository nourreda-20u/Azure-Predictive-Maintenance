import streamlit as st

from dashboard.config import COLORS

CUSTOM_CSS = f"""
<style>
@keyframes fadeInUp {{
    from {{
        opacity: 0;
        transform: translateY(6px);
    }}
    to {{
        opacity: 1;
        transform: translateY(0);
    }}
}}

@keyframes pulseDot {{
    0% {{
        box-shadow: 0 0 0 0 rgba(56, 189, 248, 0.55);
    }}
    70% {{
        box-shadow: 0 0 0 7px rgba(56, 189, 248, 0);
    }}
    100% {{
        box-shadow: 0 0 0 0 rgba(56, 189, 248, 0);
    }}
}}

.stApp {{
    background-color: {COLORS["bg"]};
    color: {COLORS["text"]};
}}

/* Minimalist dark slate sidebar */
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
    transition: background-color 0.18s ease, color 0.18s ease;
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
    letter-spacing: -0.01em;
}}
.sidebar-brand-sub {{
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 0.76rem;
    color: {COLORS["muted"]} !important;
    margin: 4px 0 0 0;
}}
.status-dot {{
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background-color: {COLORS["primary"]};
    animation: pulseDot 2.4s infinite;
    flex-shrink: 0;
}}

/* Main content headers & animated cards */
.page-title {{
    font-size: 1.75rem;
    font-weight: 700;
    color: {COLORS["text"]};
    margin: 0 0 2px 0;
    line-height: 1.2;
    letter-spacing: -0.02em;
    animation: fadeInUp 0.3s ease-out both;
}}
.page-subtitle {{
    color: {COLORS["muted"]};
    font-size: 0.90rem;
    margin: 0 0 18px 0;
    animation: fadeInUp 0.35s ease-out both;
}}

.kpi-card {{
    background-color: {COLORS["card"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 10px;
    padding: 15px 16px;
    margin-bottom: 12px;
    height: 100%;
    animation: fadeInUp 0.35s ease-out both;
    transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}}
.kpi-card:hover {{
    transform: translateY(-2px);
    border-color: rgba(56, 189, 248, 0.35);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
}}
.kpi-top {{
    display: flex;
    align-items: center;
    gap: 11px;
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
    font-size: 1.02rem;
    font-weight: 700;
    flex-shrink: 0;
}}
.kpi-label {{
    color: {COLORS["muted"]};
    font-size: 0.78rem;
    font-weight: 500;
    margin-bottom: 2px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}}
.kpi-value {{
    font-size: 1.52rem;
    font-weight: 700;
    color: {COLORS["text"]};
    line-height: 1.15;
}}
.kpi-sub {{
    color: {COLORS["muted"]};
    font-size: 0.76rem;
    margin-top: 5px;
}}

.panel-card {{
    background-color: {COLORS["card"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 14px;
    animation: fadeInUp 0.4s ease-out both;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}}
.panel-card:hover {{
    border-color: rgba(56, 189, 248, 0.28);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.24);
}}
.panel-title {{
    font-size: 0.98rem;
    font-weight: 700;
    color: {COLORS["text"]};
    margin: 0 0 10px 0;
    letter-spacing: -0.01em;
}}

/* Semantic pills (strictly 3-color palette) */
.pill-alert {{
    display: inline-block;
    background-color: {COLORS["alert_bg"]};
    color: {COLORS["alert"]};
    border: 1px solid rgba(244, 63, 94, 0.28);
    font-weight: 600;
    font-size: 0.74rem;
    padding: 2px 9px;
    border-radius: 999px;
}}
.pill-below {{
    display: inline-block;
    background-color: {COLORS["below_bg"]};
    color: {COLORS["below"]};
    border: 1px solid rgba(56, 189, 248, 0.25);
    font-weight: 600;
    font-size: 0.74rem;
    padding: 2px 9px;
    border-radius: 999px;
}}
.pill-watch {{
    display: inline-block;
    background-color: {COLORS["warning_bg"]};
    color: {COLORS["warning"]};
    border: 1px solid rgba(245, 158, 11, 0.28);
    font-weight: 600;
    font-size: 0.74rem;
    padding: 2px 9px;
    border-radius: 999px;
}}
.pill-blue {{
    display: inline-block;
    background-color: {COLORS["light_blue"]};
    color: {COLORS["primary"]};
    border: 1px solid rgba(56, 189, 248, 0.22);
    font-weight: 600;
    font-size: 0.74rem;
    padding: 2px 9px;
    border-radius: 999px;
    margin: 2px 4px 2px 0;
}}
.pill-best {{
    display: inline-block;
    background-color: {COLORS["primary"]};
    color: #0B101B;
    font-weight: 700;
    font-size: 0.70rem;
    padding: 2px 8px;
    border-radius: 999px;
    margin-left: 7px;
    vertical-align: middle;
}}

.priority-row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 9px 10px;
    border-bottom: 1px solid {COLORS["border"]};
    font-size: 0.87rem;
    color: {COLORS["text"]};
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
    background-color: {COLORS["light_blue"]};
    color: {COLORS["primary"]};
    border: 1px solid rgba(56, 189, 248, 0.30);
    font-size: 0.74rem;
    font-weight: 700;
    margin-right: 10px;
    flex-shrink: 0;
}}

.styled-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
}}
.styled-table th {{
    text-align: left;
    color: {COLORS["muted"]};
    font-weight: 600;
    font-size: 0.76rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    padding: 9px 10px;
    border-bottom: 1px solid {COLORS["border"]};
    background-color: rgba(11, 16, 27, 0.45);
}}
.styled-table td {{
    padding: 9px 10px;
    border-bottom: 1px solid {COLORS["border"]};
    color: {COLORS["text"]};
}}
.row-highlight {{
    background-color: rgba(56, 189, 248, 0.10);
    font-weight: 600;
}}
div[data-testid="stImage"] img {{
    border-radius: 10px;
    border: 1px solid {COLORS["border"]};
}}
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
