"""Plotly views shared with the notebook and both dashboard modes."""
# %% Plotly imports and visual style
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

COLORS = ["#1756a9", "#b85f14", "#52724a", "#8b4f84", "#00838a", "#7157a0"]
TEMPLATE = "plotly_white"


def style(figure, title, ytitle=None, percent=False):
    figure.update_layout(
        template=TEMPLATE,
        title={"text": title, "font": {"size": 18}, "x": 0.04, "y": 0.98, "yanchor": "top"},
        font={"family": "Arial, sans-serif", "size": 13, "color": "#263547"},
        colorway=COLORS,
        margin={"l": 60, "r": 25, "t": 85, "b": 55},
        height=390,
        paper_bgcolor="white",
        plot_bgcolor="white",
        legend={"orientation": "h", "y": 1.01, "yanchor": "bottom", "x": 0},
    )
    figure.update_yaxes(title=ytitle, gridcolor="#e9edf3", zerolinecolor="#c7d1de")
    if percent:
        figure.update_yaxes(tickformat=".0%")
    figure.update_xaxes(title=None, gridcolor="#eef2f7")
    return figure


# %% Core portfolio and diversification views
def portfolio_figures(result):
    r, w = result["risk"], result["weights"]
    cumulative = go.Figure(
        go.Scatter(
            x=r["wealth"].index, y=r["wealth"] - 1, mode="lines", name="Portfolio", line={"color": COLORS[0]}
        )
    )
    style(cumulative, "Historical cumulative return", "Cumulative return", True)
    drawdown = go.Figure(
        go.Scatter(
            x=r["drawdown"].index,
            y=r["drawdown"],
            mode="lines",
            fill="tozeroy",
            name="Drawdown",
            line={"color": COLORS[1]},
        )
    )
    style(drawdown, "Decline from the previous peak", "Drawdown", True)
    weights = go.Figure(
        go.Bar(
            x=w.values,
            y=[x.split("|")[0] for x in w.index],
            orientation="h",
            text=[f"{v:.1%}" for v in w],
            textposition="auto",
            marker_color=COLORS[0],
        )
    )
    style(weights, "Portfolio allocation", "Asset")
    weights.update_xaxes(tickformat=".0%", title="Share of input capital", range=[0, max(1, w.max() * 1.1)])
    labels = [x.split("|")[0] for x in r["correlation"].columns]
    correlation = go.Figure(
        go.Heatmap(
            z=r["correlation"].values,
            x=labels,
            y=labels,
            zmin=-1,
            zmax=1,
            colorscale="RdBu",
            reversescale=True,
            colorbar={"title": "Correlation"},
            text=np.round(r["correlation"].values, 2),
            texttemplate="%{text}",
            hovertemplate="%{x} / %{y}: %{z:.3f}<extra></extra>",
        )
    )
    style(correlation, "Daily-return correlation")
    correlation.update_xaxes(type="category")
    correlation.update_yaxes(type="category")
    return {"cumulative": cumulative, "drawdown": drawdown, "weights": weights, "correlation": correlation}


# %% PCA, time-series and stress views
def analysis_figures(result):
    figures = portfolio_figures(result)
    t, p = result["time"], result["pca"]
    volatility = go.Figure()
    volatility.add_scatter(
        x=t["rolling"].index,
        y=t["rolling"],
        mode="lines",
        name=f"Rolling ({t['window']} days)",
        line={"color": COLORS[0]},
    )
    volatility.add_scatter(
        x=t["ewma"].index,
        y=t["ewma"],
        mode="lines",
        name=f"EWMA (decay {t['decay']:.2f})",
        line={"color": COLORS[1], "dash": "dash"},
    )
    style(volatility, "Historical changes in portfolio risk", "Annualised volatility", True)
    figures["volatility"] = volatility
    stress = result["stress"]
    stressfig = go.Figure(
        go.Bar(
            x=-stress["Portfolio return"],
            y=stress.index,
            orientation="h",
            text=[f"${v:,.0f}" for v in stress["Loss (USD)"]],
            textposition="auto",
            marker_color=COLORS[1],
            customdata=np.c_[stress["Loss (USD)"], stress["Remaining value (USD)"]],
            hovertemplate="%{y}<br>Loss: %{x:.1%}<br>USD loss: $%{customdata[0]:,.2f}<br>Remaining: $%{customdata[1]:,.2f}<extra></extra>",
        )
    )
    style(stressfig, "Hypothetical portfolio losses")
    stressfig.update_xaxes(title="Loss / gain as a share of input capital", tickformat=".0%")
    figures["stress"] = stressfig
    if p["available"]:
        table = p["table"]
        variance = go.Figure(
            go.Bar(x=table.index, y=table["Explained variance"], name="Individual", marker_color=COLORS[0])
        )
        variance.add_scatter(
            x=table.index,
            y=table["Cumulative variance"],
            mode="lines+markers",
            name="Cumulative",
            line={"color": COLORS[1]},
        )
        variance.add_hline(
            y=p["threshold"], line_dash="dot", annotation_text=f"Threshold {p['threshold']:.0%}"
        )
        style(variance, "PCA explained variance", "Share of standardized-return variance", True)
        coefficients = p["coefficients"].iloc[:, : p["retained"]]
        heatmap = go.Figure(
            go.Heatmap(
                z=coefficients.values,
                x=coefficients.columns,
                y=[x.split("|")[0] for x in coefficients.index],
                zmin=-1,
                zmax=1,
                colorscale="RdBu",
                reversescale=True,
                text=np.round(coefficients.values, 3),
                texttemplate="%{text}",
                colorbar={"title": "Coefficient"},
            )
        )
        style(heatmap, "Retained principal component coefficients")
        figures.update(pca_variance=variance, pca_coefficients=heatmap)
    return figures
