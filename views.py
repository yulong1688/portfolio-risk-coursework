"""Audience-specific views, reused from the original project."""
# %% Shared report and chart views
from dash import html, dcc, dash_table
import numpy as np
from risk_core import PRICE_BASIS, PROVIDER, TRADING_DAYS, risk_report
from risk_charts import analysis_figures


def metric(label, value, explanation=None):
    children = [html.Span(label, className="muted"), html.Strong(value)]
    if explanation:
        children.append(html.P(explanation, className="muted", style={"marginBottom": 0}))
    return html.Div(children, className="metric")


def graph_card(fig, graph_id=None, detail_id=None):
    children = [
        dcc.Graph(
            figure=fig,
            style={"height": int(fig.layout.height or 390)},
            config={"displaylogo": False, "responsive": True},
            **({"id": graph_id} if graph_id else {}),
        )
    ]
    if detail_id:
        children.append(
            html.Div(
                "Click a holding to inspect its allocation and input amount.",
                id=detail_id,
                className="note",
                role="status",
            )
        )
    return html.Div(children, className="chart")


def render_results(result, mode):
    """Use the original calculations and figures, with concise audience-specific labels."""
    figures = analysis_figures(result)
    risk = result["risk"]
    personal = mode == "personal"
    if personal:
        figures["cumulative"].update_layout(title="How your portfolio changed")
        figures["weights"].update_layout(title="Where your money is invested")
        figures["stress"].update_layout(title="What a market fall could cost")
        figures["volatility"].update_layout(title="Have daily swings become larger?")
        figures["volatility"].update_yaxes(title="Size of daily price swings")
        for trace in figures["volatility"].data:
            trace.y = np.asarray(trace.y, dtype=float) / np.sqrt(TRADING_DAYS)
        figures["volatility"].data[0].name = f"Last {result['time']['window']} trading days"
        figures["volatility"].data[1].name = "Recent-weighted measure"
        # Personal reports use the three parallel market scenarios.
        for key in ("x", "y", "text", "customdata"):
            values = getattr(figures["stress"].data[0], key)
            if values is not None:
                setattr(figures["stress"].data[0], key, values[:3])
    metrics = html.Div(
        [
            metric(
                "Size of daily price swings" if personal else "Annualised volatility",
                f"{risk['annual_volatility'] / np.sqrt(TRADING_DAYS):.2%}"
                if personal
                else f"{risk['annual_volatility']:.2%}",
            ),
            metric(
                "Biggest fall from an earlier high" if personal else "Maximum drawdown",
                f"{abs(risk['max_drawdown']):.2%}" if personal else f"{risk['max_drawdown']:.2%}",
            ),
            metric(
                "Change over the period" if personal else "Cumulative return",
                f"{risk['cumulative_return']:+.2%}",
            ),
        ],
        className="metrics",
    )
    keys = (
        ["cumulative", "stress", "weights", "volatility"]
        if personal
        else [
            "cumulative",
            "drawdown",
            "weights",
            "correlation",
            "pca_variance",
            "pca_coefficients",
            "volatility",
            "stress",
        ]
    )
    charts = html.Div([graph_card(figures[key]) for key in keys if key in figures], className="charts")
    report = html.Div(dcc.Markdown(risk_report(result, mode)), className="report")
    start, end = result["prices"].index[[0, -1]]
    source = result.get("provider", PROVIDER)
    basis = result.get("price_basis", PRICE_BASIS)
    content = [
        html.Div(
            f"{start.date()}–{end.date()} · {len(result['returns'])} daily returns · {source}",
            className="note",
        ),
        metrics,
    ]
    content += [charts, report] if personal else [report, charts]
    if personal:
        content.append(dcc.Link("Continue to Professional Analysis", href="/professional"))
    content.append(
        html.Details(
            [
                html.Summary("Data and calculation details"),
                html.P(
                    f"{source}; {basis}. Constant target weights; daily rebalancing; fees and taxes excluded."
                ),
                html.P(
                    f"Excluded dates: {result['alignment']['excluded_dates']}. Missing prices are not filled; the latest continuous common period is used."
                ),
            ]
        )
    )
    return content


def ranked_matches(assets, query):
    """Rank textual matches and prefer the primary US listing for each symbol."""
    query = query.strip().casefold()

    def relevance(asset):
        symbol = asset["symbol"].casefold()
        name = asset["name"].casefold()
        match = (
            0 if symbol == query else 1 if name.startswith(query) else 2 if symbol.startswith(query) else 3
        )
        primary = asset["mic"] in ("XNGS", "XNYS", "ARCX", "XNAS", "BATS", "XCBO")
        return match, not primary, symbol, asset["name"]

    unique = {}
    for asset in sorted(assets, key=relevance):
        unique.setdefault(asset["symbol"], asset)
    return list(unique.values())[:8]


def add_selection(selected, asset_id):
    selected = list(selected or [])
    if asset_id in selected:
        return selected
    if len(selected) >= 12:
        raise UserError("Please select up to 12 distinct assets.")
    return selected + [asset_id]


def suggestion_cards(matches, selected, mode):
    return [
        html.Button(
            [
                html.Span(
                    [html.Strong(asset["symbol"]), html.Small(f"{asset['name']} · {asset['exchange']}")]
                ),
                html.Span("Added" if asset["asset_id"] in selected else "+ Add", className="add-label"),
            ],
            id={"type": mode + "-suggestion", "asset": asset["asset_id"]},
            n_clicks=0,
            disabled=asset["asset_id"] in selected,
            className="suggestion",
        )
        for asset in matches
    ]
