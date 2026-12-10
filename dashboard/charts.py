import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from dashboard.config import COLORS


def _style_figure(fig: go.Figure, height: int = 310, has_legend: bool = True) -> go.Figure:
    bottom_margin = 72 if has_legend else 34
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": COLORS["text"], "family": "Segoe UI, sans-serif", "size": 12},
        title={"font": {"size": 14, "color": COLORS["text"]}, "x": 0.01, "xanchor": "left", "y": 0.96, "yanchor": "top"},
        height=height,
        margin={"l": 20, "r": 20, "t": 48, "b": bottom_margin},
        legend={
            "orientation": "h",
            "yanchor": "top",
            "y": -0.28,
            "xanchor": "center",
            "x": 0.5,
            "title_text": "",
            "font": {"color": COLORS["muted"]},
        },
    )
    fig.update_xaxes(
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["grid"],
        linecolor=COLORS["border"],
        tickfont={"color": COLORS["muted"]},
    )
    fig.update_yaxes(
        gridcolor=COLORS["grid"],
        zerolinecolor=COLORS["grid"],
        linecolor=COLORS["border"],
        tickfont={"color": COLORS["muted"]},
    )
    return fig


def plot_risk_distribution(snapshot_df: pd.DataFrame, threshold: float) -> go.Figure:
    fig = go.Figure(
        data=go.Histogram(
            x=snapshot_df["risk_score"],
            xbins={"start": 0.0, "end": 1.0, "size": 0.05},
            marker_color=COLORS["primary"],
            marker_line_color=COLORS["bg"],
            marker_line_width=1,
            name="Machines",
            showlegend=False,
        )
    )
    fig.add_vline(
        x=threshold,
        line_dash="dash",
        line_color=COLORS["alert"],
        line_width=2,
        annotation_text=f"Threshold ({threshold:.3f})",
        annotation_position="top left" if threshold >= 0.60 else "top right",
        annotation_font_color=COLORS["alert"],
    )
    fig.update_layout(title="Fleet Risk Distribution", xaxis_title="Risk Score", yaxis_title="Machines")
    fig.update_xaxes(range=[0, 1.02])
    fig.update_yaxes(rangemode="tozero")
    return _style_figure(fig, height=300, has_legend=False)


def plot_fleet_status_donut(above: int, below: int, watchlist: int = 0) -> go.Figure:
    if watchlist > 0:
        labels = ["Below Threshold", "Watchlist", "Above Threshold"]
        values = [max(below - watchlist, 0), watchlist, above]
        colors = [COLORS["primary"], COLORS["warning"], COLORS["alert"]]
    else:
        labels = ["Below Threshold", "Above Threshold"]
        values = [below, above]
        colors = [COLORS["primary"], COLORS["alert"]]

    total = above + below
    pct_texts = [f"{100.0 * v / total:.0f}%" if total > 0 and v > 0 else "" for v in values]
    fig = go.Figure(
        data=[
            go.Pie(
                labels=labels,
                values=values,
                hole=0.64,
                marker={"colors": colors, "line": {"color": COLORS["card"], "width": 2}},
                text=pct_texts,
                textinfo="text",
                textposition="inside",
                insidetextorientation="horizontal",
                textfont={"color": COLORS["bg"], "size": 12},
                hovertemplate="%{label}<br>%{value} (%{percent})<extra></extra>",
            )
        ]
    )
    fig.update_layout(
        title="Machine Status Distribution",
        annotations=[
            {
                "text": f"<b>{total}</b><br>Machines",
                "x": 0.5,
                "y": 0.5,
                "font_size": 14,
                "showarrow": False,
                "font": {"color": COLORS["text"]},
            }
        ],
    )
    fig = _style_figure(fig, height=300, has_legend=True)
    fig.update_layout(
        margin={"l": 16, "r": 16, "t": 48, "b": 48},
        legend={"orientation": "h", "yanchor": "top", "y": -0.06, "xanchor": "center", "x": 0.5},
    )
    return fig


def plot_alert_trend(trend_df: pd.DataFrame, as_rate: bool = True) -> go.Figure:
    fig = go.Figure()
    if not trend_df.empty:
        if as_rate:
            y_vals = 100.0 * trend_df["flagged_machines"] / trend_df["observed_machines"].clip(lower=1)
            y_title = "Alert Rate (%)"
        else:
            y_vals = trend_df["flagged_machines"]
            y_title = "Flagged Machines"
        fig.add_trace(
            go.Scatter(
                x=trend_df["prediction_time"],
                y=y_vals,
                mode="lines+markers",
                line={"color": COLORS["primary"], "width": 2.4},
                marker={"size": 5, "color": COLORS["primary"]},
                fill="tozeroy",
                fillcolor="rgba(56, 189, 248, 0.14)",
                name=y_title,
            )
        )
    else:
        y_title = "Alert Rate (%)" if as_rate else "Flagged Machines"

    fig.update_layout(title="Historical Alert Trend", yaxis_title=y_title, showlegend=False)
    fig.update_yaxes(rangemode="tozero")
    return _style_figure(fig, height=280, has_legend=False)


def plot_risk_ranking_bar(df: pd.DataFrame, threshold: float, max_machines: int = 15) -> go.Figure:
    is_capped = len(df) > max_machines
    top_df = df.sort_values(["risk_score", "machineID"], ascending=[False, True]).head(max_machines)
    ordered = top_df.sort_values("risk_score", ascending=True).copy()
    ordered["machine_label"] = ordered["machineID"].apply(lambda m: f"M-{int(m)}")
    title = f"Fleet Risk Ranking (Top {max_machines})" if is_capped else "Fleet Risk Ranking"
    fig = px.bar(
        ordered,
        x="risk_score",
        y="machine_label",
        orientation="h",
        color="status",
        color_discrete_map={"Alert": COLORS["alert"], "Below threshold": COLORS["primary"]},
        title=title,
        labels={"risk_score": "Risk Score", "machine_label": "Machine", "status": ""},
        text=[f"{v:.2f}" for v in ordered["risk_score"]],
    )
    fig.update_traces(textposition="outside")
    fig.add_vline(
        x=threshold,
        line_dash="dash",
        line_color=COLORS["alert"],
        annotation_text=f"thr {threshold:.3f}",
        annotation_position="bottom right" if threshold < 0.85 else "bottom left",
        annotation_font_color=COLORS["alert"],
    )
    fig.update_xaxes(range=[0, 1.18])
    return _style_figure(fig, height=360, has_legend=True)


def plot_score_heatmap(df: pd.DataFrame, end_ts: pd.Timestamp, window_hours: int = 24, max_machines: int = 15) -> go.Figure:
    start_ts = end_ts - pd.Timedelta(hours=window_hours)
    window = df[(df["prediction_time"] >= start_ts) & (df["prediction_time"] <= end_ts)].copy()
    if window.empty:
        return _style_figure(go.Figure().update_layout(title="Fleet Risk Heatmap (No data)"), height=340, has_legend=False)

    is_capped = window["machineID"].nunique() > max_machines
    if is_capped:
        top_ids = (
            window.groupby("machineID")["risk_score"]
            .max()
            .sort_values(ascending=False)
            .head(max_machines)
            .index
        )
        window = window[window["machineID"].isin(top_ids)]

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
            colorscale=[[0.0, "#131C2E"], [0.45, "#0284C7"], [0.72, "#F59E0B"], [1.0, "#F43F5E"]],
            colorbar={"title": "Risk"},
        )
    )
    title = f"Fleet Risk Heatmap — Top {max_machines} (Last {window_hours}h)" if is_capped else f"Fleet Risk Heatmap (Last {window_hours}h)"
    fig.update_layout(title=title)
    return _style_figure(fig, height=340, has_legend=False)


def plot_machine_risk_trace(m_df: pd.DataFrame, threshold: float, machine_id: int) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=m_df["prediction_time"],
            y=m_df["risk_score"],
            mode="lines+markers",
            line={"color": COLORS["primary"], "width": 2.4},
            marker={"size": 4},
            fill="tozeroy",
            fillcolor="rgba(56, 189, 248, 0.12)",
            name="Risk Score",
            showlegend=False,
        )
    )
    fig.add_hline(
        y=threshold,
        line_dash="dash",
        line_color=COLORS["alert"],
        annotation_text=f"Threshold ({threshold:.3f})",
        annotation_font_color=COLORS["alert"],
    )
    fig.update_layout(title=f"Machine M-{machine_id} — Risk Score Over Time", yaxis_title="Risk Score")
    fig.update_yaxes(range=[0, 1.06])
    return _style_figure(fig, height=290, has_legend=False)


def plot_sensor_vs_mean(m_df: pd.DataFrame, sensor: str, machine_id: int) -> go.Figure:
    mean_col = f"{sensor}_mean_24h"
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=m_df["prediction_time"],
            y=m_df[sensor],
            mode="lines",
            line={"color": COLORS["primary"], "width": 2.2},
            name=f"{sensor.capitalize()} Reading",
        )
    )
    if mean_col in m_df.columns:
        fig.add_trace(
            go.Scatter(
                x=m_df["prediction_time"],
                y=m_df[mean_col],
                mode="lines",
                line={"color": COLORS["warning"], "width": 2, "dash": "dot"},
                name="24h Mean",
            )
        )
    fig.update_layout(title=f"Machine M-{machine_id} — {sensor.capitalize()} vs 24h Mean", yaxis_title="Dataset Units")
    return _style_figure(fig, height=290)


def plot_current_sensor_comparison(latest_row: pd.Series) -> go.Figure:
    sensors = ["volt", "rotate", "pressure", "vibration"]
    labels = ["Voltage", "Rotate", "Pressure", "Vibration"]
    pct_deltas = []
    for s in sensors:
        cur = float(latest_row[s]) if pd.notna(latest_row.get(s)) else 0.0
        mean_val = float(latest_row[f"{s}_mean_24h"]) if pd.notna(latest_row.get(f"{s}_mean_24h")) else 0.0
        delta = ((cur - mean_val) / mean_val * 100.0) if mean_val != 0 else 0.0
        pct_deltas.append(delta)

    colors = [COLORS["alert"] if abs(d) >= 10 else COLORS["primary"] for d in pct_deltas]
    max_abs = max([abs(d) for d in pct_deltas] + [5.0])
    fig = go.Figure(
        data=go.Bar(
            x=pct_deltas,
            y=labels,
            orientation="h",
            marker_color=colors,
            text=[f"{d:+.1f}%" for d in pct_deltas],
            textposition="outside",
            showlegend=False,
        )
    )
    fig.add_vline(x=0, line_color=COLORS["muted"], line_width=1)
    fig.update_xaxes(range=[-max_abs * 1.42, max_abs * 1.42])
    fig.update_layout(title="Latest Sensor Deviation vs 24h Mean (%)", xaxis_title="% Deviation from 24h Mean")
    fig = _style_figure(fig, height=270, has_legend=False)
    fig.update_layout(margin={"l": 76, "r": 24, "t": 48, "b": 42})
    return fig


def plot_error_counts_trend(m_df: pd.DataFrame) -> go.Figure:
    err_cols = [f"error{i}_count_24h" for i in range(1, 6) if f"error{i}_count_24h" in m_df.columns]
    total_err = m_df[err_cols].sum(axis=1) if err_cols else pd.Series(0, index=m_df.index)
    fig = go.Figure(
        data=go.Bar(
            x=m_df["prediction_time"],
            y=total_err,
            marker_color=COLORS["primary"],
            name="24h Error Count",
            showlegend=False,
        )
    )
    fig.update_layout(title="Total 24h Error Counts Over Time", yaxis_title="Error Count")
    fig.update_yaxes(rangemode="tozero")
    return _style_figure(fig, height=260, has_legend=False)


def plot_grouped_model_comparison(test_df: pd.DataFrame) -> go.Figure:
    metrics = [("pr_auc", "PR-AUC"), ("f1", "F1"), ("recall", "Recall")]
    palette = {
        "Random Forest": COLORS["primary"],
        "Decision Tree": "#0284C7",
        "SVM": "#64748B",
        "Dummy (Most Frequent)": "#334155",
    }
    fig = go.Figure()
    for _, row in test_df.iterrows():
        m_name = row["model"]
        fig.add_trace(
            go.Bar(
                name=m_name,
                x=[label for _, label in metrics],
                y=[float(row[col]) for col, _ in metrics],
                marker_color=palette.get(m_name, COLORS["primary"]),
                text=[f"{float(row[col]):.2f}" for col, _ in metrics],
                textposition="outside",
                textfont={"size": 10},
            )
        )
    fig.update_layout(
        barmode="group",
        bargap=0.24,
        bargroupgap=0.08,
        title="Model Comparison (Temporal Test)",
        yaxis_title="Score",
    )
    fig.update_yaxes(range=[0, 1.18])
    return _style_figure(fig, height=340, has_legend=True)
