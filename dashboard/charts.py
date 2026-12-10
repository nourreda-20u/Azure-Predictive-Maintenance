import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.config import COLORS


def _style_figure(fig: go.Figure, height: int = 320) -> go.Figure:
    fig.update_layout(
        paper_bgcolor=COLORS["card"],
        plot_bgcolor=COLORS["card"],
        font_color=COLORS["text"],
        height=height,
        margin={"l": 16, "r": 16, "t": 44, "b": 16},
        legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "xanchor": "right", "x": 1},
    )
    fig.update_xaxes(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"])
    fig.update_yaxes(gridcolor=COLORS["border"], zerolinecolor=COLORS["border"])
    return fig


def plot_alert_trend(trend_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if not trend_df.empty:
        fig.add_trace(
            go.Scatter(
                x=trend_df["prediction_time"],
                y=trend_df["flagged_machines"],
                mode="lines+markers",
                line={"color": COLORS["primary"], "width": 2.5},
                fill="tozeroy",
                fillcolor="rgba(59, 130, 246, 0.14)",
                name="Above threshold",
            )
        )
    fig.update_layout(title="Historical Alert Trend (Machines Above Threshold)", yaxis_title="Flagged machines")
    fig.update_yaxes(rangemode="tozero", dtick=1)
    return _style_figure(fig, height=300)


def plot_fleet_status_donut(above: int, below: int, threshold: float) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Pie(
                labels=["Above threshold", "Below threshold"],
                values=[above, below],
                hole=0.62,
                marker={"colors": [COLORS["alert"], COLORS["below"]]},
                textinfo="value",
            )
        ]
    )
    fig.update_layout(
        title=f"Fleet Status (Frozen threshold: {threshold:.3f})",
        annotations=[
            {
                "text": f"<b>{above + below}</b><br>observed",
                "x": 0.5,
                "y": 0.5,
                "font_size": 14,
                "showarrow": False,
                "font": {"color": COLORS["text"]},
            }
        ],
    )
    return _style_figure(fig, height=300)


def plot_risk_ranking_bar(df: pd.DataFrame, threshold: float) -> go.Figure:
    ordered = df.sort_values("risk_score", ascending=True).copy()
    ordered["machine_label"] = ordered["machineID"].apply(lambda m: f"M-{int(m)}")
    fig = px.bar(
        ordered,
        x="risk_score",
        y="machine_label",
        orientation="h",
        color="status",
        color_discrete_map={"Alert": COLORS["alert"], "Below threshold": COLORS["primary"]},
        title="Risk Ranking at Selected Hour",
        labels={"risk_score": "Risk score (0–1)", "machine_label": "Machine", "status": "Status"},
    )
    fig.add_vline(x=threshold, line_dash="dash", line_color=COLORS["warning"], annotation_text=f"thr {threshold:.3f}")
    fig.update_xaxes(range=[0, 1.05])
    return _style_figure(fig, height=340)


def plot_score_heatmap(df: pd.DataFrame, end_ts: pd.Timestamp, window_hours: int = 24) -> go.Figure:
    start_ts = end_ts - pd.Timedelta(hours=window_hours)
    window = df[(df["prediction_time"] >= start_ts) & (df["prediction_time"] <= end_ts)].copy()
    if window.empty:
        return _style_figure(go.Figure().update_layout(title="Historical Score Heatmap (No data)"), height=340)

    pivot = window.pivot(index="machineID", columns="prediction_time", values="risk_score").sort_index()
    y_labels = [f"M-{int(m)}" for m in pivot.index]
    x_labels = [pd.Timestamp(t).strftime("%m-%d %H:%M") for t in pivot.columns]

    fig = go.Figure(
        data=go.Heatmap(
            z=pivot.to_numpy(),
            x=x_labels,
            y=y_labels,
            zmin=0.0,
            zmax=1.0,
            colorscale=[[0.0, "#111C2E"], [0.5, "#1D4ED8"], [0.72, "#F59E0B"], [1.0, "#EF4444"]],
            colorbar={"title": "Score"},
        )
    )
    fig.update_layout(title=f"Historical Score Heatmap (Last {window_hours}h)")
    return _style_figure(fig, height=340)


def plot_machine_risk_trace(m_df: pd.DataFrame, threshold: float, machine_id: int) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=m_df["prediction_time"],
            y=m_df["risk_score"],
            mode="lines",
            line={"color": COLORS["primary"], "width": 2.2},
            name="Risk score",
        )
    )
    fig.add_hline(y=threshold, line_dash="dash", line_color=COLORS["alert"], annotation_text=f"Threshold {threshold:.3f}")
    fig.update_layout(title=f"Machine M-{machine_id} — Risk Score Over Time", yaxis_title="Risk score (0–1)")
    fig.update_yaxes(range=[0, 1.05])
    return _style_figure(fig, height=280)


def plot_sensor_vs_mean(m_df: pd.DataFrame, sensor: str, machine_id: int) -> go.Figure:
    mean_col = f"{sensor}_mean_24h"
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=m_df["prediction_time"],
            y=m_df[sensor],
            mode="lines",
            line={"color": COLORS["primary"], "width": 2},
            name=f"{sensor} reading",
        )
    )
    if mean_col in m_df.columns:
        fig.add_trace(
            go.Scatter(
                x=m_df["prediction_time"],
                y=m_df[mean_col],
                mode="lines",
                line={"color": COLORS["warning"], "width": 2, "dash": "dot"},
                name="24h mean",
            )
        )
    fig.update_layout(title=f"Machine M-{machine_id} — {sensor.capitalize()} vs 24h Mean", yaxis_title="Dataset units")
    return _style_figure(fig, height=280)


def plot_model_comparison_bar(test_df: pd.DataFrame, metric: str = "pr_auc") -> go.Figure:
    ordered = test_df.sort_values(metric, ascending=True)
    colors = [COLORS["below"] if "Random Forest" in m else COLORS["primary"] for m in ordered["model"]]
    fig = go.Figure(
        data=go.Bar(
            x=ordered[metric],
            y=ordered["model"],
            orientation="h",
            marker_color=colors,
            text=[f"{v:.4f}" for v in ordered[metric]],
            textposition="outside",
        )
    )
    fig.update_layout(title=f"Model Comparison — {metric.upper()} (Temporal Test)", xaxis_title=metric.upper())
    fig.update_xaxes(range=[0, 1.12])
    return _style_figure(fig, height=300)
