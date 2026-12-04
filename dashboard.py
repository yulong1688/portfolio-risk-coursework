"""Two independent Dash workspaces with shared data and analysis functions."""
# %% Dashboard imports
from datetime import date, timedelta
from dash import Dash, html, dcc, dash_table, Input, Output, State, ALL, ctx, no_update
import logging
import json
import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from risk_core import (
    PRICE_BASIS,
    PROVIDER,
    TRADING_DAYS,
    PriceStore,
    UserError,
    allocations,
    risk_report,
    run_analysis,
    utc_now,
)
from risk_charts import analysis_figures
from data_sources import PublicDatasetClient, YahooRequestsClient, YFinanceClient, MixDataClient
from report_history import ReportHistory, history_label
from report_export import report_html


# %% Dashboard presentation helpers
CSS = """
*{
    box-sizing:border-box}
    body{
        margin:0;
        background:#f3f6fa;
        color:#223249;
        font-family:Arial,sans-serif;
        font-size:15px}
        .shell{
            max-width:1440px;
            margin:auto;
            padding:28px}
            .top{
                display:flex;
                justify-content:space-between;
                align-items:center;
                gap:24px;
                margin-bottom:24px}
                h1{
                    font-size:28px;
                    letter-spacing:-.6px;
                    margin:0 0 8px}
                    h2{
                        font-size:21px;
                        margin:0 0 18px}
                        h3{
                            font-size:17px;
                            margin:18px 0 12px}
                            p{
                                line-height:1.65}
                                .muted{
                                    color:#5c6d82;
                                    font-size:13px;
                                    line-height:1.6}
                                    .workspace{
                                        display:grid;
                                        grid-template-columns:365px minmax(0,1fr);
                                        gap:24px;
                                        align-items:start}
                                        .panel,.card{
                                            background:white;
                                            border:1px solid #dce4ee;
                                            border-radius:12px;
                                            padding:22px}
                                            .panel{
                                                position:sticky;
                                                top:18px;
                                                max-height:calc(100vh - 36px);
                                                overflow-y:auto}
                                                label{
                                                    display:block;
                                                    font-size:13px;
                                                    font-weight:bold;
                                                    margin:20px 0 8px}
                                                    button{
                                                        cursor:pointer;
                                                        background:#1756a9;
                                                        color:white;
                                                        border:0;
                                                        border-radius:7px;
                                                        padding:12px 18px;
                                                        font-size:14px;
                                                        font-weight:bold}
                                                        button:hover{
                                                            background:#103f7e}
                                                            button:disabled{
                                                                opacity:.55;
                                                                cursor:wait}
                                                                .primary{
                                                                    width:100%;
                                                                    margin-top:22px}
                                                                    .search{
                                                                        display:flex;
                                                                        gap:8px}
                                                                        .search input{
                                                                            width:100%;
                                                                            min-width:0}
                                                                            input{
                                                                                border:1px solid #b9c7d9;
                                                                                border-radius:5px;
                                                                                padding:10px;
                                                                                font-size:14px}
                                                                                .charts{
                                                                                    display:grid;
                                                                                    grid-template-columns:repeat(2,minmax(0,1fr));
                                                                                    gap:18px}
                                                                                    .chart{
                                                                                        min-width:0;
                                                                                        background:white;
                                                                                        border:1px solid #dce4ee;
                                                                                        border-radius:10px;
                                                                                        overflow:hidden}
                                                                                        .metrics{
                                                                                            display:grid;
                                                                                            grid-template-columns:repeat(3,minmax(0,1fr));
                                                                                            gap:14px;
                                                                                            margin:18px 0}
                                                                                            .metric{
                                                                                                padding:18px;
                                                                                                background:white;
                                                                                                border:1px solid #dce4ee;
                                                                                                border-radius:10px}
                                                                                                .metric strong{
                                                                                                    display:block;
                                                                                                    font-size:26px;
                                                                                                    margin-top:12px}
                                                                                                    .note{
                                                                                                        padding:14px 16px;
                                                                                                        background:#eef4fd;
                                                                                                        border-radius:8px;
                                                                                                        line-height:1.6;
                                                                                                        font-size:13px;
                                                                                                        margin:14px 0}
                                                                                                        .error{
                                                                                                            color:#923b19;
                                                                                                            line-height:1.6;
                                                                                                            margin-top:12px}
                                                                                                            .report{
                                                                                                                background:white;
                                                                                                                border:1px solid #dce4ee;
                                                                                                                border-radius:12px;
                                                                                                                padding:28px;
                                                                                                                margin:18px 0}
                                                                                                                .report h1{
                                                                                                                    font-size:24px}
                                                                                                                    .report h2{
                                                                                                                        font-size:18px;
                                                                                                                        margin-top:25px}
                                                                                                                        .report p{
                                                                                                                            line-height:1.75}
                                                                                                                            .params{
                                                                                                                                border-top:1px solid #e1e8f0;
                                                                                                                                margin-top:22px;
                                                                                                                                padding-top:8px}
                                                                                                                                .download{
                                                                                                                                    background:#eaf1fb;
                                                                                                                                    color:#1756a9}
                                                                                                                                    .status{
                                                                                                                                        margin:12px 0;
                                                                                                                                        font-size:13px}
                                                                                                                                        .empty{
                                                                                                                                            min-height:430px;
                                                                                                                                            display:flex;
                                                                                                                                            align-items:center;
                                                                                                                                            justify-content:center;
                                                                                                                                            text-align:center;
                                                                                                                                            padding:35px}
                                                                                                                                            .DateInput_input{
                                                                                                                                                font-size:13px!important}
                                                                                                                                                .DateInput{
                                                                                                                                                    width:123px!important}
                                                                                                                                                    .DateRangePickerInput{
                                                                                                                                                        border-radius:5px}
                                                                                                                                                        .dash-table-container{
                                                                                                                                                            margin-top:16px}
                                                                                                                                                            footer{
                                                                                                                                                                margin-top:24px}
                                                                                                                                                                .navigation{
                                                                                                                                                                    display:flex;
                                                                                                                                                                    gap:8px;
                                                                                                                                                                    border-bottom:1px solid #dce4ee;
                                                                                                                                                                    margin-bottom:24px;
                                                                                                                                                                    padding-bottom:12px}
                                                                                                                                                                    .navigation a{
                                                                                                                                                                        padding:13px 20px;
                                                                                                                                                                        border-radius:8px;
                                                                                                                                                                        text-decoration:none;
                                                                                                                                                                        color:#475c77;
                                                                                                                                                                        font-weight:bold}
                                                                                                                                                                        .navigation a.active{
                                                                                                                                                                            background:#1756a9;
                                                                                                                                                                            color:white}
                                                                                                                                                                            .page-heading{
                                                                                                                                                                                margin-bottom:20px}
                                                                                                                                                                                .page-heading h2{
                                                                                                                                                                                    font-size:25px;
                                                                                                                                                                                    margin-bottom:8px}
                                                                                                                                                                                    .search-field{
                                                                                                                                                                                        width:100%}
                                                                                                                                                                                        .suggestions{
                                                                                                                                                                                            display:grid;
                                                                                                                                                                                            gap:6px;
                                                                                                                                                                                            margin:10px 0 16px}
                                                                                                                                                                                            .suggestion{
                                                                                                                                                                                                background:#f7f9fc;
                                                                                                                                                                                                color:#223249;
                                                                                                                                                                                                border:1px solid #dce4ee;
                                                                                                                                                                                                text-align:left;
                                                                                                                                                                                                padding:10px 12px;
                                                                                                                                                                                                font-weight:normal;
                                                                                                                                                                                                display:flex;
                                                                                                                                                                                                align-items:center;
                                                                                                                                                                                                justify-content:space-between;
                                                                                                                                                                                                gap:10px;
                                                                                                                                                                                                width:100%}
                                                                                                                                                                                                .suggestion:hover{
                                                                                                                                                                                                    background:#eaf1fb;
                                                                                                                                                                                                    border-color:#8aa9d4}
                                                                                                                                                                                                    .suggestion strong{
                                                                                                                                                                                                        font-size:14px}
                                                                                                                                                                                                        .suggestion small{
                                                                                                                                                                                                            display:block;
                                                                                                                                                                                                            color:#5c6d82;
                                                                                                                                                                                                            font-size:12px;
                                                                                                                                                                                                            margin-top:4px;
                                                                                                                                                                                                            line-height:1.4}
                                                                                                                                                                                                            .suggestion .add-label{
                                                                                                                                                                                                                color:#1756a9;
                                                                                                                                                                                                                font-weight:bold;
                                                                                                                                                                                                                font-size:13px;
                                                                                                                                                                                                                white-space:nowrap}
                                                                                                                                                                                                                .suggestion:disabled{
                                                                                                                                                                                                                    opacity:.7;
                                                                                                                                                                                                                    background:#eef4fd;
                                                                                                                                                                                                                    cursor:default}
                                                                                                                                                                                                                    .examples{
                                                                                                                                                                                                                        display:flex;
                                                                                                                                                                                                                        gap:5px;
                                                                                                                                                                                                                        flex-wrap:wrap;
                                                                                                                                                                                                                        margin:10px 0}
                                                                                                                                                                                                                        .examples button{
                                                                                                                                                                                                                            padding:5px 8px;
                                                                                                                                                                                                                            background:#eaf1fb;
                                                                                                                                                                                                                            color:#1756a9;
                                                                                                                                                                                                                            font-size:12px;
                                                                                                                                                                                                                            font-weight:normal}
                                                                                                                                                                                                                            .section-heading{
                                                                                                                                                                                                                                margin-top:25px}
                                                                                                                                                                                                                                .results-area{
                                                                                                                                                                                                                                    min-width:0}
                                                                                                                                                                                                                                    .report h1{
                                                                                                                                                                                                                                        font-size:24px}
                                                                                                                                                                                                                                        .empty-preview{
                                                                                                                                                                                                                                            display:grid;
                                                                                                                                                                                                                                            grid-template-columns:1fr 1fr;
                                                                                                                                                                                                                                            gap:12px;
                                                                                                                                                                                                                                            margin-top:22px}
                                                                                                                                                                                                                                            .empty-preview div{
                                                                                                                                                                                                                                                padding:14px;
                                                                                                                                                                                                                                                border:1px dashed #c8d5e7;
                                                                                                                                                                                                                                                border-radius:8px;
                                                                                                                                                                                                                                                color:#5c6d82;
                                                                                                                                                                                                                                                font-size:13px}
                                                                                                                                                                                                                                                .empty{
                                                                                                                                                                                                                                                    min-height:350px}
                                                                                                                                                                                                                                                    .empty h3{
                                                                                                                                                                                                                                                        margin-top:0}
                                                                                                                                                                                                                                                        .status{
                                                                                                                                                                                                                                                            min-height:18px}
                                                                                                                                                                                                                                                            .results-area .note:first-child{
                                                                                                                                                                                                                                                                margin-top:0}
                                                                                                                                                                                                                                                                @media(max-width:1050px){
                                                                                                                                                                                                                                                                    .workspace{
                                                                                                                                                                                                                                                                        grid-template-columns:310px minmax(0,1fr)}
                                                                                                                                                                                                                                                                        .charts{
                                                                                                                                                                                                                                                                            grid-template-columns:1fr}
                                                                                                                                                                                                                                                                            .shell{
                                                                                                                                                                                                                                                                                padding:18px}
                                                                                                                                                                                                                                                                                .panel{
                                                                                                                                                                                                                                                                                    padding:16px}
                                                                                                                                                                                                                                                                                    .metrics{
                                                                                                                                                                                                                                                                                        grid-template-columns:1fr}
                                                                                                                                                                                                                                                                                    }
                                                                                                                                                                                                                                                                                    @media(max-width:740px){
                                                                                                                                                                                                                                                                                        .workspace{
                                                                                                                                                                                                                                                                                            grid-template-columns:1fr}
                                                                                                                                                                                                                                                                                            .panel{
                                                                                                                                                                                                                                                                                                position:static;
                                                                                                                                                                                                                                                                                                max-height:none;
                                                                                                                                                                                                                                                                                                overflow:visible}
                                                                                                                                                                                                                                                                                                .top{
                                                                                                                                                                                                                                                                                                    display:block}
                                                                                                                                                                                                                                                                                                    .charts{
                                                                                                                                                                                                                                                                                                        grid-template-columns:1fr}
                                                                                                                                                                                                                                                                                                        .metrics{
                                                                                                                                                                                                                                                                                                            grid-template-columns:1fr}
                                                                                                                                                                                                                                                                                                            .shell{
                                                                                                                                                                                                                                                                                                                padding:12px}
                                                                                                                                                                                                                                                                                                                h1{
                                                                                                                                                                                                                                                                                                                    font-size:24px}
                                                                                                                                                                                                                                                                                                                    .navigation a{
                                                                                                                                                                                                                                                                                                                        flex:1;
                                                                                                                                                                                                                                                                                                                        text-align:center;
                                                                                                                                                                                                                                                                                                                        padding:12px 8px;
                                                                                                                                                                                                                                                                                                                        font-size:13px}
                                                                                                                                                                                                                                                                                                                        .page-heading h2{
                                                                                                                                                                                                                                                                                                                            font-size:22px}
                                                                                                                                                                                                                                                                                                                        }
"""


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


def render_results(result, mode, interactive=False):
    """Build the selected audience's report and charts from one completed analysis."""
    figs = analysis_figures(result)
    r, t, w = result["risk"], result["time"], result["weights"]
    start, end = result["prices"].index[[0, -1]]
    basis = result.get("price_basis", PRICE_BASIS)
    provider = result.get("provider", PROVIDER)
    if mode == "personal":
        figs["cumulative"].update_layout(title_text="How your portfolio changed")
        figs["cumulative"].update_yaxes(title_text="Change since the start")
        figs["weights"].update_layout(title_text="Where your money is invested")
        figs["weights"].update_xaxes(title_text="Share of your money")
        figs["stress"].update_layout(title_text="What a market fall could cost")
        figs["stress"].update_xaxes(title_text="Share of your money lost")
        figs["volatility"].update_layout(title_text="Have daily swings become larger?")
        for trace in figs["volatility"].data:
            trace.y = np.asarray(trace.y, dtype=float) / np.sqrt(TRADING_DAYS)
        figs["volatility"].data[0].name = "Last 20 trading days"
        figs["volatility"].data[1].name = "Recent-weighted measure"
        figs["volatility"].update_yaxes(title_text="Size of daily price swings", tickformat=".1%")
        notes = [
            html.Div(f"Your mix, viewed from {start.date()} to {end.date()} · {provider}", className="note")
        ]
        if result["alignment"]["excluded_dates"]:
            notes.append(
                html.Div(
                    "The selected investments do not all have prices for every requested date. The results use their latest continuous shared history, shown above.",
                    className="note",
                )
            )
        daily = r["annual_volatility"] / np.sqrt(TRADING_DAYS)
        return notes + [
            html.Div(
                [
                    metric(
                        "Size of daily price swings",
                        f"{daily:.2%}",
                        "Measures how spread out daily changes were. Some days moved more.",
                    ),
                    metric(
                        "Biggest fall from an earlier high",
                        f"{abs(r['max_drawdown']):.1%}",
                        "The deepest drop seen during this period.",
                    ),
                    metric(
                        "Change over the full period",
                        f"{r['cumulative_return']:+.1%}",
                        "For the mix and historical dates you selected.",
                    ),
                ],
                className="metrics",
            ),
            html.H3("Your portfolio at a glance"),
            html.Div(
                [graph_card(figs[k]) for k in ("cumulative", "stress", "weights", "volatility")],
                className="charts",
            ),
            html.Div(dcc.Markdown(result["report"]), className="report"),
            html.Div(
                [
                    html.H3("Explore the professional analysis"),
                    html.P(
                        "Continue with this portfolio, choose professional parameters, then run the analysis."
                    ),
                    dcc.Link(
                        "Continue to Professional Analysis",
                        href="/professional",
                        style={
                            "display": "inline-block",
                            "background": "#1756a9",
                            "color": "white",
                            "padding": "12px 18px",
                            "borderRadius": "7px",
                            "textDecoration": "none",
                            "fontWeight": "bold",
                        },
                    ),
                ],
                className="card",
            ),
            html.Details(
                [
                    html.Summary("Data and calculation details"),
                    html.P(
                        f'{len(result["returns"])} daily changes; {basis}. The daily swing measure is standard deviation. The chart compares a 20-day measure with one that gives more weight to recent days.'
                    ),
                ]
            ),
        ]
    common = [
        html.Div(
            f'{start.date()}–{end.date()} · {len(result["returns"]):,} observations · {len(w)} assets · USD',
            className="note",
        ),
        html.Div(
            [
                metric("Annualised volatility", f"{r['annual_volatility']:.2%}"),
                metric("Maximum drawdown", f"{r['max_drawdown']:.2%}"),
                metric("Cumulative return", f"{r['cumulative_return']:.2%}"),
            ],
            className="metrics",
        ),
    ]
    if result["alignment"]["excluded_dates"]:
        common.append(
            html.Div(
                f"Excluded dates: {result['alignment']['excluded_dates']}. Latest continuous common sample used.",
                className="note",
            )
        )
    p = result["pca"]
    if p["available"]:
        achieved = p["table"]["Cumulative variance"].iloc[p["retained"] - 1]
        pca_content = [
            html.Div(
                f"Retained: {p['retained']}/{len(p['table'])} · Target: {p['threshold']:.0%} · Cumulative variance: {achieved:.1%}",
                className="note",
            ),
            html.Div(
                [graph_card(figs["pca_variance"]), graph_card(figs["pca_coefficients"])], className="charts"
            ),
        ]
    else:
        pca_content = [html.Div(p["reason"], className="note")]
    time_caption = f"Rolling: {t['window']} sessions · EWMA λ: {t['decay']:.2f}"
    if t["previous"] is not None:
        time_caption += f" · Latest 20d: {t['recent']:.1%} · Prior 126d: {t['previous']:.1%} (annualised)"
    if t["rolling"].dropna().empty:
        time_caption += " · Rolling estimate unavailable: sample shorter than window."
    if interactive:
        figs["weights"].update_traces(customdata=list(w.index))
        figs["weights"].update_layout(clickmode="event")
    portfolio_cards = [
        graph_card(
            figs[k], graph_id="professional-allocation-graph", detail_id="professional-allocation-detail"
        )
        if interactive and k == "weights"
        else graph_card(figs[k])
        for k in ("cumulative", "drawdown", "weights", "correlation")
    ]
    return common + [
        html.Div(dcc.Markdown(risk_report(result, "professional")), className="report"),
        html.H3("Portfolio"),
        html.Div(portfolio_cards, className="charts"),
        html.H3("PCA"),
        *pca_content,
        html.H3("Time-varying volatility"),
        html.Div(time_caption, className="note"),
        graph_card(figs["volatility"]),
        html.H3("Stress scenarios"),
        html.Div(
            "Parallel: −5%, −10%, −20%. Custom shocks: input table. Hypothetical scenarios.", className="note"
        ),
        graph_card(figs["stress"]),
        dash_table.DataTable(
            data=result["stress"].reset_index().to_dict("records"),
            columns=[
                {
                    "name": x,
                    "id": x,
                    **(
                        {
                            "type": "numeric",
                            "format": {"specifier": ".1%" if x == "Portfolio return" else "$,.2f"},
                        }
                        if x != "Scenario"
                        else {}
                    ),
                }
                for x in result["stress"].reset_index().columns
            ],
            style_table={"overflowX": "auto"},
            style_cell={"textAlign": "left", "padding": "10px", "fontFamily": "Arial", "fontSize": 13},
        ),
        html.Details(
            [
                html.Summary("Methodology and provenance"),
                html.P(
                    f"{provider}; {basis}. Constant target weights; daily rebalancing; fees/taxes excluded. Volatility annualised using 252 sessions."
                ),
                html.P(
                    "PCA: standardized returns; arbitrary coefficient signs; explained variance is not portfolio risk contribution. EWMA: zero mean, 20-session initialization. Recent/prior windows do not overlap."
                ),
                html.Pre(
                    result["audit"].to_string(index=False),
                    style={"whiteSpace": "pre-wrap", "overflowWrap": "anywhere"},
                ),
            ]
        ),
    ]


# %% Search suggestions and independent page layouts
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


def workspace_layout(mode):
    key = lambda name: mode + "-" + name
    professional = mode == "professional"
    title = "Professional Analysis" if professional else "Personal Risk Report"
    subtitle = (
        "Risk · PCA · Volatility · Stress"
        if professional
        else "See how your mix has behaved, what could fall together, and what a market drop could cost you."
    )
    parameters = html.Div(
        [
            html.H3("Model parameters"),
            html.Label("Rolling window (trading days)", htmlFor=key("window")),
            dcc.Input(id=key("window"), type="number", min=5, max=252, step=1, value=20),
            html.Label("PCA cumulative variance threshold"),
            dcc.Slider(
                id=key("threshold"),
                min=0.5,
                max=1,
                step=0.05,
                value=0.9,
                marks={0.5: "50%", 0.75: "75%", 1: "100%"},
            ),
            html.Label("EWMA decay", htmlFor=key("decay")),
            dcc.Input(id=key("decay"), type="number", min=0.8, max=0.99, step=0.01, value=0.94),
        ],
        className="params",
        style={"display": "block" if professional else "none"},
    )
    chart_names = (
        ["Cumulative return", "Maximum drawdown", "Asset correlations", "Time-varying risk"]
        if professional
        else ["Portfolio growth", "Hypothetical losses", "Your allocation", "Changes in risk"]
    )
    return html.Section(
        [
            html.Div([html.H2(title), html.Div(subtitle, className="muted")], className="page-heading"),
            html.Div(
                [
                    html.Aside(
                        [
                            html.H3("Portfolio" if professional else "Choose your investments"),
                            dcc.Input(
                                id=key("portfolio-name"),
                                placeholder="Portfolio name (optional)",
                                maxLength=80,
                                className="search-field",
                            ),
                            html.Div(
                                "Up to 12 assets."
                                if professional
                                else "Add the stocks or funds you own, then enter how much money you have in each one.",
                                className="muted",
                            ),
                            html.Label("Data source"),
                            dcc.Dropdown(
                                id=key("source"),
                                options=[
                                    {
                                        "label": "Single: public historical dataset (default)",
                                        "value": "public",
                                    },
                                    {"label": "Mix: public first + yfinance supplement", "value": "mix"},
                                    {
                                        "label": "Single: Yahoo Finance (requests / JSON)",
                                        "value": "yahoo_json",
                                    },
                                    {"label": "Single: Yahoo Finance (yfinance)", "value": "yfinance"},
                                ],
                                value="public",
                                clearable=False,
                            ),
                            html.Div(id=key("source-note"), className="muted", style={"marginTop": "10px"}),
                            html.Label(
                                "Symbol / issuer" if professional else "Find a stock or fund",
                                htmlFor=key("search-query"),
                            ),
                            dcc.Input(
                                id=key("search-query"),
                                placeholder="Type Apple, AAPL or an ETF name",
                                debounce=0.6,
                                className="search-field",
                            ),
                            html.Div(
                                [
                                    html.Button(
                                        text, id={"type": mode + "-example", "query": text}, n_clicks=0
                                    )
                                    for text in ("Apple", "Microsoft", "SPY")
                                ],
                                className="examples",
                            ),
                            dcc.Loading(
                                html.Div(
                                    [
                                        html.Div(
                                            "Start typing to see matching assets.",
                                            id=key("search-message"),
                                            className="status",
                                            role="status",
                                        ),
                                        html.Div(id=key("suggestions"), className="suggestions"),
                                    ]
                                ),
                                type="circle",
                                delay_show=300,
                            ),
                            html.Label("Selected assets"),
                            dcc.Dropdown(
                                id=key("assets"),
                                multi=True,
                                options=[],
                                placeholder="Add assets from the suggestions",
                                searchable=True,
                            ),
                            html.Div(id=key("selection-message"), className="status", role="status"),
                            html.Div(
                                "Use × to remove an asset. Edit investment amounts below.", className="muted"
                            ),
                            dash_table.DataTable(
                                id=key("holdings"),
                                data=[],
                                columns=[
                                    {"name": "Asset", "id": "symbol", "editable": False},
                                    {"name": "Amount ($)", "id": "amount", "type": "numeric"},
                                    {"name": "Shock (%)", "id": "shock", "type": "numeric"},
                                ],
                                hidden_columns=[] if professional else ["shock"],
                                editable=True,
                                style_table={"overflowX": "auto"},
                                style_cell={
                                    "textAlign": "left",
                                    "padding": "9px",
                                    "fontSize": 13,
                                    "fontFamily": "Arial",
                                    "minWidth": "75px",
                                },
                                style_header={"fontWeight": "bold", "backgroundColor": "#f2f5fa"},
                            ),
                            html.Div(id=key("allocation-summary"), className="note"),
                            html.Label("Sample period" if professional else "Dates to look back at"),
                            dcc.DatePickerRange(
                                id=key("dates"),
                                start_date="2015-01-01",
                                end_date="2019-12-31",
                                max_date_allowed="2020-04-01",
                                display_format="YYYY-MM-DD",
                                minimum_nights=0,
                            ),
                            parameters,
                            html.Label("Data refresh"),
                            dcc.Checklist(
                                id=key("refresh"),
                                options=[{"label": " Refresh cached prices from API", "value": "yes"}],
                                value=[],
                            ),
                            html.Button(
                                "Run Analysis" if professional else "Generate My Report",
                                id=key("run"),
                                n_clicks=0,
                                className="primary",
                            ),
                            html.Div(
                                "Rerun after editing inputs."
                                if professional
                                else "Your charts and explanation will appear here when the analysis finishes.",
                                className="muted",
                                style={"marginTop": "10px"},
                            ),
                            html.Div(id=key("analysis-message"), className="status", role="status"),
                            html.Button(
                                "Save analysis", id=key("save-button"), className="primary", disabled=True
                            ),
                            html.Div(id=key("save-message"), className="status", role="status"),
                            html.Button(
                                "Download report with charts",
                                id=key("download-button"),
                                className="download primary",
                                disabled=True,
                            ),
                            dcc.Download(id=key("download")),
                            html.Div(
                                "All source options work without a key. Yahoo access may be unavailable or rate-limited.",
                                className="muted",
                                style={"marginTop": "18px"},
                            ),
                        ],
                        className="panel",
                    ),
                    html.Main(
                        dcc.Loading(
                            html.Div(
                                id=key("results"),
                                children=html.Div(
                                    [
                                        html.Div(
                                            [
                                                html.H3("Your results will appear here"),
                                                html.P(
                                                    "Add assets from the search suggestions, enter your amounts and run the analysis."
                                                ),
                                                html.Div(
                                                    [html.Div(name) for name in chart_names],
                                                    className="empty-preview",
                                                ),
                                            ]
                                        )
                                    ],
                                    className="card empty",
                                ),
                            ),
                            type="circle",
                        ),
                        className="results-area",
                    ),
                ],
                className="workspace",
            ),
            dcc.Store(id=key("report-store")),
            dcc.Store(id=key("pending-analysis")),
            dcc.Store(id=key("saved-run")),
            dcc.Store(id=key("incoming")),
            dcc.Store(id=key("completed-run")),
            html.Div(id=key("scroll-status"), style={"display": "none"}),
        ],
        id=key("page"),
        style={"display": "none" if professional else "block"},
    )


# %% Two page application and shared backend
def create_app(store=None, client=None):
    """Connect the analysis workspaces and saved reports to one shared data store."""
    store = store or PriceStore()
    public_client = client or PublicDatasetClient()
    yahoo_client = YFinanceClient()
    clients = {
        "public": public_client,
        "yahoo_json": YahooRequestsClient(),
        "yfinance": yahoo_client,
        "mix": MixDataClient(public_client, yahoo_client),
    }
    history = ReportHistory(store)
    search_cache = {}
    app = Dash(__name__, title="Portfolio Risk Analysis", suppress_callback_exceptions=True)
    app.index_string = (
        "<!DOCTYPE html><html><head>{%metas%}<title>{%title%}</title>{%favicon%}{%css%}<style>"
        + CSS
        + "</style></head><body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body></html>"
    )
    app.layout = html.Div(
        [
            dcc.Location(id="page-url", refresh=False),
            html.Header(
                [
                    html.Div(
                        [
                            html.H1("Portfolio Risk Analysis"),
                            html.Div("US stocks & ETFs · Daily data · USD", className="muted"),
                        ]
                    )
                ],
                className="top",
            ),
            html.Nav(
                [
                    dcc.Link(
                        "Personal Risk Report", href="/personal", id="personal-link", className="active"
                    ),
                    dcc.Link("Professional Analysis", href="/professional", id="professional-link"),
                    dcc.Link("Saved reports & comparison", href="/history", id="history-link"),
                ],
                className="navigation",
                **{"aria-label": "Analysis workspaces"},
            ),
            workspace_layout("personal"),
            workspace_layout("professional"),
            dcc.Store(id="personal-transfer-signature"),
            html.Section(
                [
                    html.H2("Saved reports & comparison"),
                    html.P(
                        "Click Save analysis after a run to store its charts, inputs and reports locally. Analyses are not saved automatically. Stored reports can be opened without fetching prices again.",
                        className="muted",
                    ),
                    html.Div(
                        [
                            html.Label("Open a saved report"),
                            dcc.Dropdown(
                                id="history-open", options=[], placeholder="Choose a saved analysis"
                            ),
                            dcc.RadioItems(
                                id="history-audience",
                                options=[
                                    {"label": " Plain-English report", "value": "personal"},
                                    {"label": " Professional report & diagnostics", "value": "professional"},
                                ],
                                value="personal",
                                inline=True,
                            ),
                            html.Button(
                                "Download saved report",
                                id="history-download-button",
                                className="download",
                                style={"marginTop": "16px"},
                            ),
                            dcc.Download(id="history-download"),
                            html.Div(id="history-snapshot", style={"marginTop": "20px"}),
                        ],
                        className="card",
                    ),
                    html.Div(
                        [
                            html.H3("Compare portfolios"),
                            html.Div(
                                "Select two to six saved analyses. Their original dates and data sources remain visible.",
                                className="muted",
                            ),
                            dcc.Dropdown(
                                id="history-compare",
                                multi=True,
                                options=[],
                                placeholder="Choose saved analyses",
                            ),
                            html.Div(id="history-comparison", style={"marginTop": "20px"}),
                        ],
                        className="card",
                        style={"marginTop": "22px"},
                    ),
                ],
                id="history-page",
                style={"display": "none"},
            ),
            html.Footer(
                "Educational analysis only. Historical observations and hypothetical scenarios do not predict future performance.",
                className="muted",
            ),
        ],
        className="shell",
    )

    @app.callback(
        Output("personal-page", "style"),
        Output("professional-page", "style"),
        Output("personal-link", "className"),
        Output("professional-link", "className"),
        Output("history-page", "style"),
        Output("history-link", "className"),
        Input("page-url", "pathname"),
    )
    def navigate(pathname):
        professional = pathname == "/professional"
        archived = pathname == "/history"
        return (
            {"display": "none" if professional or archived else "block"},
            {"display": "block" if professional else "none"},
            "" if professional or archived else "active",
            "active" if professional else "",
            {"display": "block" if archived else "none"},
            "active" if archived else "",
        )

    @app.callback(
        Output("professional-incoming", "data"),
        Output("professional-source", "value"),
        Output("professional-window", "value"),
        Output("professional-threshold", "value"),
        Output("professional-decay", "value"),
        Output("professional-portfolio-name", "value"),
        Output("professional-refresh", "value"),
        Output("personal-transfer-signature", "data"),
        Input("page-url", "pathname"),
        State("personal-assets", "value"),
        State("personal-holdings", "data"),
        State("personal-source", "value"),
        State("personal-dates", "start_date"),
        State("personal-dates", "end_date"),
        State("personal-window", "value"),
        State("personal-threshold", "value"),
        State("personal-decay", "value"),
        State("personal-portfolio-name", "value"),
        State("personal-refresh", "value"),
        State("personal-transfer-signature", "data"),
        prevent_initial_call=True,
    )
    def inherit_personal(
        pathname, selected, rows, source, start, end, window, threshold, decay, name, refresh, previous
    ):
        if pathname != "/professional" or not selected:
            return (no_update,) * 8
        incoming = {
            "assets": selected,
            "holdings": rows,
            "source": source,
            "start": start,
            "end": end,
            "window": window,
            "threshold": threshold,
            "decay": decay,
            "name": name,
            "refresh": refresh,
        }
        signature = json.dumps(incoming, sort_keys=True)
        if signature == previous:
            return (no_update,) * 8
        incoming["run_id"] = utc_now()
        return incoming, source, window, threshold, decay, name, refresh, signature

    @app.callback(
        Output("history-open", "options"),
        Output("history-compare", "options"),
        Input("personal-saved-run", "data"),
        Input("professional-saved-run", "data"),
    )
    def refresh_history(personal, professional):
        options = [{"label": history_label(row), "value": row["id"]} for row in history.list()]
        return options, options

    @app.callback(
        Output("history-snapshot", "children"),
        Input("history-open", "value"),
        Input("history-audience", "value"),
    )
    def open_history(ident, audience):
        if ident is None:
            return "No saved report selected."
        try:
            record = history.get(ident)
            snapshot = record["snapshot"]
            return [
                html.Div(history_label(record) + " · " + record["source"], className="note"),
                html.Div(
                    "Saved inputs: "
                    + " · ".join(
                        f"{holding['asset']} USD {holding['amount']:,.2f} ({holding['weight']:.1%})"
                        for holding in snapshot.get("holdings", [])
                    ),
                    className="note",
                ),
                html.Div(
                    f"Rolling window: {snapshot['parameters'].get('window',20)} · PCA target: {snapshot['parameters'].get('threshold',.9):.0%} · EWMA decay: {snapshot['parameters'].get('decay',.94):.2f}",
                    className="muted",
                ),
                *(snapshot["views"].get(audience) or [dcc.Markdown(snapshot[audience + "_report"])]),
            ]
        except UserError as error:
            return str(error)

    @app.callback(
        Output("history-download", "data"),
        Input("history-download-button", "n_clicks"),
        State("history-open", "value"),
        State("history-audience", "value"),
        prevent_initial_call=True,
    )
    def download_saved_report(clicks, ident, audience):
        if ident is None:
            return no_update
        record = history.get(ident)
        return {
            "content": report_html(record["snapshot"], audience),
            "filename": f"portfolio_report_{ident}_{audience}.html",
            "type": "text/html",
        }

    @app.callback(
        Output("professional-allocation-detail", "children"),
        Input("professional-allocation-graph", "clickData"),
        State("professional-pending-analysis", "data"),
    )
    def inspect_allocation(click_data, pending):
        points = click_data.get("points") if isinstance(click_data, dict) else None
        if not points or not isinstance(points[0], dict) or not pending:
            return "Click a holding to inspect its allocation and input amount."
        ident = points[0].get("customdata")
        snapshot = pending["snapshot"]
        if not isinstance(ident, str) or ident not in snapshot["weights"]:
            return "Select a holding from the current analysis."
        weight = snapshot["weights"][ident]
        return f"{ident.split('|')[0]} · Allocation: {weight:.1%} · Input amount: USD {weight*snapshot['capital']:,.2f}"

    @app.callback(Output("history-comparison", "children"), Input("history-compare", "value"))
    def compare_history(identifiers):
        if len(identifiers or []) < 2:
            return "Choose at least two saved analyses."
        if len(identifiers) > 6:
            return "Please compare up to six analyses at a time."
        records = [history.get(ident) for ident in identifiers]
        rows = []
        figure = go.Figure()
        for record in records:
            snapshot = record["snapshot"]
            metrics = snapshot["metrics"]
            rows.append(
                {
                    "Analysis": f"#{record['id']} {record['name']}",
                    "Source": record["source"],
                    "Dates": record["start_date"] + " – " + record["end_date"],
                    "Capital (USD)": snapshot["capital"],
                    "Return": metrics["cumulative_return"],
                    "Annualised volatility": metrics["annual_volatility"],
                    "Maximum drawdown": metrics["max_drawdown"],
                }
            )
            figure.add_scatter(
                x=snapshot["wealth"]["dates"],
                y=np.asarray(snapshot["wealth"]["values"]) - 1,
                mode="lines",
                name=f"#{record['id']} {record['name']}",
            )
        figure.update_layout(
            template="plotly_white",
            title="Saved portfolio cumulative returns",
            height=440,
            legend={"orientation": "h", "y": -0.2},
            margin={"l": 55, "r": 25, "t": 70, "b": 110},
        )
        figure.update_yaxes(tickformat=".0%", title="Return from each analysis start")
        different = len({(row["Source"], row["Dates"]) for row in rows}) > 1
        notes = (
            "Periods or sources differ. These stored results are descriptive; use matching dates and price definitions for a direct comparison."
            if different
            else "All selected analyses use the same source and historical period."
        )
        return [
            html.Div(notes, className="note"),
            graph_card(figure),
            dash_table.DataTable(
                data=rows,
                columns=[
                    {
                        "name": column,
                        "id": column,
                        **(
                            {
                                "type": "numeric",
                                "format": {
                                    "specifier": ".1%"
                                    if column in ("Return", "Annualised volatility", "Maximum drawdown")
                                    else "$,.2f"
                                },
                            }
                            if column
                            in ("Return", "Annualised volatility", "Maximum drawdown", "Capital (USD)")
                            else {}
                        ),
                    }
                    for column in rows[0]
                ],
                style_table={"overflowX": "auto"},
                style_cell={"textAlign": "left", "padding": "10px", "fontFamily": "Arial", "fontSize": 13},
            ),
        ]

    # Each page has independent form and result state. Financial data and methods are shared.
    def register_workspace(mode):
        key = lambda name: mode + "-" + name

        @app.callback(
            Output(key("source-note"), "children"),
            Output(key("dates"), "start_date"),
            Output(key("dates"), "end_date"),
            Output(key("dates"), "max_date_allowed"),
            Output(key("dates"), "min_date_allowed"),
            Input(key("source"), "value"),
            Input(key("assets"), "value"),
            Input(key("incoming"), "data"),
            State(key("dates"), "start_date"),
            State(key("dates"), "end_date"),
        )
        def source_dates(source, selected, incoming, current_start, current_end):
            public_link = html.A(
                "Kaggle: Stock Market Dataset v2",
                href="https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset",
                target="_blank",
            )
            notes = (
                [html.Div(["Source: ", public_link, " · CC0 · snapshot through 1 April 2020."])]
                if source in ("public", "mix")
                else []
            )
            if source == "mix":
                notes.append(
                    html.Div(
                        "Mix uses public history first; yfinance supplies uncovered dates after an overlap check."
                    )
                )
            if source == "yfinance":
                notes.append(
                    html.Div(
                        [
                            "Source: ",
                            html.A(
                                "Yahoo Finance via yfinance",
                                href="https://ranaroussi.github.io/yfinance/",
                                target="_blank",
                            ),
                            ". Adjusted daily prices; no key.",
                        ]
                    )
                )
            if source == "yahoo_json":
                notes.append(
                    html.Div(
                        [
                            "Source: ",
                            html.A(
                                "Yahoo Finance chart JSON", href="https://finance.yahoo.com/", target="_blank"
                            ),
                            ". Direct requests, adjusted daily prices; no key. Unofficial endpoint; availability may vary.",
                        ]
                    )
                )
            lower = pd.Timestamp("1900-01-01")
            upper = (
                pd.Timestamp("2020-04-01")
                if source == "public"
                else pd.Timestamp(date.today() - timedelta(days=1))
            )
            if selected:
                try:
                    intervals = []
                    for ident in selected:
                        asset = store.asset(ident)
                        if callable(getattr(clients[source], "coverage", None)):
                            first, last = clients[source].coverage(asset)
                            intervals.append((asset["symbol"], pd.Timestamp(first), pd.Timestamp(last)))
                    if intervals:
                        lower = max(first for _, first, _ in intervals)
                        upper = min(last for _, _, last in intervals)
                        notes.append(
                            html.Div(
                                "Available years: "
                                + " · ".join(
                                    f"{symbol}: {first.year}–{last.year}" for symbol, first, last in intervals
                                )
                            )
                        )
                        notes.append(html.Div(f"Shared available dates: {lower.date()}–{upper.date()}."))
                except UserError as error:
                    notes.append(html.Div(str(error)))
            else:
                notes.append(html.Div("Select assets to check their available years and shared date range."))
            default_start, default_end = (
                ("2015-01-01", "2019-12-31") if source in ("public", "mix") else ("2023-01-01", "2025-12-31")
            )
            reset = ctx.triggered_id == key("source")
            if incoming and key("incoming") + ".data" in ctx.triggered_prop_ids:
                current_start, current_end = incoming["start"], incoming["end"]
                reset = False
            start = max(pd.Timestamp(default_start if reset or not current_start else current_start), lower)
            end = min(pd.Timestamp(default_end if reset or not current_end else current_end), upper)
            if start > end:
                start = max(lower, upper - pd.DateOffset(years=5))
                end = upper
            return (
                notes,
                start.date().isoformat(),
                end.date().isoformat(),
                upper.date().isoformat(),
                lower.date().isoformat(),
            )

        @app.callback(
            Output(key("search-query"), "value"),
            Input({"type": mode + "-example", "query": ALL}, "n_clicks"),
            prevent_initial_call=True,
        )
        def use_example(clicks):
            return (
                ctx.triggered_id["query"] if any(clicks) and isinstance(ctx.triggered_id, dict) else no_update
            )

        @app.callback(
            Output(key("assets"), "options", allow_duplicate=True),
            Output(key("suggestions"), "children"),
            Output(key("search-message"), "children"),
            Input(key("search-query"), "value"),
            Input(key("assets"), "value"),
            Input(key("source"), "value"),
            Input(key("incoming"), "data"),
            prevent_initial_call=True,
        )
        def search_assets(query, selected, source, incoming):
            client = clients[source]
            selected = selected or []
            if incoming and key("incoming") + ".data" in ctx.triggered_prop_ids:
                selected = incoming["assets"]
            kept = [store.asset(ident) for ident in selected]
            query = (query or "").strip()
            found = []
            message = "Type at least two characters to see matching assets."
            try:
                if len(query) >= 2:
                    cache_key = (source, query.casefold())
                    cached = search_cache.get(cache_key)
                    if cached and time.monotonic() - cached[0] < 1800:
                        found = cached[1]
                    else:
                        found = store.local_search(query)
                        found = [
                            asset
                            for asset in found
                            if asset["asset_id"].endswith(
                                "|"
                                + {
                                    "public": "PUBLIC",
                                    "yahoo_json": "YAHOO_JSON",
                                    "yfinance": "YFINANCE",
                                    "mix": "MIX",
                                }[source]
                            )
                        ]
                        if not found:
                            found = client.search(query)
                            store.save_assets(found)
                        found = ranked_matches(found, query)
                        search_cache[cache_key] = (time.monotonic(), found)
                    message = (
                        f"{len(found)} matching asset(s). Click + Add to include one."
                        if found
                        else "Sorry, we couldn't find that asset."
                    )
                matches = {asset["asset_id"]: asset for asset in kept + found}
                options = [
                    {
                        "label": f"{asset['symbol']} — {asset['name']} ({asset['exchange']})",
                        "value": asset["asset_id"],
                    }
                    for asset in matches.values()
                ]
                return options, suggestion_cards(found, selected, mode), message
            except UserError as exc:
                return no_update, [], str(exc)
            except Exception:
                logging.exception("Asset search failed")
                return no_update, [], "Data is temporarily unavailable. Please try again later."

        @app.callback(
            Output(key("assets"), "value"),
            Output(key("selection-message"), "children"),
            Output(key("assets"), "options"),
            Input({"type": mode + "-suggestion", "asset": ALL}, "n_clicks"),
            Input(key("source"), "value"),
            Input(key("incoming"), "data"),
            State(key("assets"), "value"),
            prevent_initial_call=True,
        )
        def add_asset(clicks, source, incoming, selected):
            if incoming and key("incoming") + ".data" in ctx.triggered_prop_ids:
                options = [
                    {
                        "label": f"{asset['symbol']} — {asset['name']} ({asset['exchange']})",
                        "value": asset["asset_id"],
                    }
                    for asset in (store.asset(ident) for ident in incoming["assets"])
                ]
                return (
                    incoming["assets"],
                    "Portfolio copied from Personal Risk Report. Adjust professional parameters and run the analysis.",
                    options,
                )
            if ctx.triggered_id == key("source"):
                return [], "", []
            if not any(clicks) or not isinstance(ctx.triggered_id, dict):
                return no_update, no_update, no_update
            try:
                return add_selection(selected, ctx.triggered_id["asset"]), "", no_update
            except UserError as exc:
                return no_update, str(exc), no_update

        @app.callback(
            Output(key("holdings"), "data"),
            Input(key("assets"), "value"),
            Input(key("incoming"), "data"),
            State(key("holdings"), "data"),
        )
        def update_holdings(selected, incoming, old):
            if incoming and key("incoming") + ".data" in ctx.triggered_prop_ids:
                old = incoming["holdings"]
            previous = {row["asset_id"]: row for row in (old or [])}
            return [
                previous.get(
                    ident,
                    {"asset_id": ident, "symbol": store.asset(ident)["symbol"], "amount": 1000, "shock": -10},
                )
                for ident in (selected or [])
            ]

        @app.callback(Output(key("allocation-summary"), "children"), Input(key("holdings"), "data"))
        def show_allocation(rows):
            try:
                w, total = allocations(
                    [row["asset_id"] for row in (rows or [])], [row.get("amount") for row in (rows or [])]
                )
                summary = [
                    html.Strong(f"{len(w)} asset(s) selected · Total: ${total:,.2f}"),
                    html.Div(" · ".join(f"{ident.split('|')[0]} {value:.1%}" for ident, value in w.items())),
                ]
                if mode == "professional":
                    if len(w) < 2:
                        summary.append(html.Div("PCA requires at least two varying return series."))
                return summary
            except UserError as exc:
                return str(exc)

        @app.callback(
            Output(key("results"), "children"),
            Output(key("analysis-message"), "children"),
            Output(key("report-store"), "data"),
            Output(key("download-button"), "disabled"),
            Output(key("completed-run"), "data"),
            Output(key("pending-analysis"), "data"),
            Input(key("run"), "n_clicks"),
            Input(key("source"), "value"),
            Input(key("incoming"), "data"),
            State(key("holdings"), "data"),
            State(key("dates"), "start_date"),
            State(key("dates"), "end_date"),
            State(key("window"), "value"),
            State(key("threshold"), "value"),
            State(key("decay"), "value"),
            State(key("refresh"), "value"),
            State(key("portfolio-name"), "value"),
            prevent_initial_call=True,
            running=[(Output(key("run"), "disabled"), True, False)],
        )
        def analyze(
            clicks, source, incoming, rows, start, end, window, threshold, decay, refresh, portfolio_name
        ):
            if ctx.triggered_id in (key("source"), key("incoming")):
                return (
                    html.Div(
                        "Select investments and run an analysis with this data source.", className="note"
                    ),
                    "",
                    None,
                    True,
                    no_update,
                    None,
                )
            client = clients[source]
            try:
                ids = [row["asset_id"] for row in (rows or [])]
                amounts = [row.get("amount") for row in (rows or [])]
                if mode == "personal":
                    window, threshold, decay, custom = 20, 0.9, 0.94, None
                else:
                    if window is None or int(window) != window:
                        raise UserError("Please choose a whole-number rolling window.")
                    window = int(window)
                    custom = {row["asset_id"]: float(row["shock"]) / 100 for row in (rows or [])}
                result = run_analysis(
                    store,
                    client,
                    ids,
                    amounts,
                    start,
                    end,
                    window,
                    threshold,
                    decay,
                    custom,
                    refresh="yes" in (refresh or []),
                )
                views = {
                    audience: render_results(result, audience) for audience in ("personal", "professional")
                }
                pending = history.prepare(
                    result,
                    {"window": window, "threshold": threshold, "decay": decay, "custom_shocks": custom},
                    views,
                )
                return (
                    render_results(result, mode, interactive=True),
                    "Analysis ready. Click Save analysis to keep this result.",
                    risk_report(result, mode),
                    False,
                    pending["run_id"],
                    pending,
                )
            except (UserError, TypeError, ValueError) as exc:
                message = (
                    str(exc)
                    if isinstance(exc, UserError)
                    else "Please check all investment amounts and model parameters."
                )
                return (
                    html.Div("Analysis could not be completed for these inputs.", className="note"),
                    message,
                    None,
                    True,
                    no_update,
                    None,
                )
            except Exception:
                logging.exception("Portfolio analysis failed")
                return (
                    html.Div("Please try again.", className="note"),
                    "Data is temporarily unavailable. Please try again later.",
                    None,
                    True,
                    no_update,
                    None,
                )

        @app.callback(
            Output(key("save-button"), "disabled"),
            Input(key("pending-analysis"), "data"),
            Input(key("saved-run"), "data"),
        )
        def save_enabled(pending, saved):
            return not pending or bool(saved and saved["run_id"] == pending["run_id"])

        @app.callback(
            Output(key("save-message"), "children"),
            Output(key("saved-run"), "data"),
            Input(key("save-button"), "n_clicks"),
            Input(key("pending-analysis"), "data"),
            State(key("portfolio-name"), "value"),
            State(key("saved-run"), "data"),
            prevent_initial_call=True,
        )
        def save_analysis(clicks, pending, name, saved):
            if ctx.triggered_id != key("save-button"):
                return "", no_update
            if not pending:
                return "Run an analysis before saving.", no_update
            if saved and saved["run_id"] == pending["run_id"]:
                return f"Already saved as analysis #{saved['id']}.", no_update
            ident = history.save_prepared(pending, name)
            return f"Saved as analysis #{ident}. Open Saved reports & comparison to revisit it.", {
                "id": ident,
                "run_id": pending["run_id"],
            }

        @app.callback(
            Output(key("download"), "data"),
            Input(key("download-button"), "n_clicks"),
            State(key("report-store"), "data"),
            State(key("pending-analysis"), "data"),
            prevent_initial_call=True,
        )
        def download_report(clicks, report, pending):
            if not report and not pending:
                return no_update
            snapshot = pending["snapshot"] if pending else {mode + "_report": report}
            return {
                "content": report_html(snapshot, mode),
                "filename": mode + "_portfolio_report.html",
                "type": "text/html",
            }

        # Bring the inline result charts into view after a successful analysis, including on mobile.
        app.clientside_callback(
            '''function(completed) {
            if (!completed) return window.dash_clientside.no_update;
            requestAnimationFrame(function() {
                const panel = document.getElementById("'''
            + key("results")
            + """");
                if (panel) panel.scrollIntoView({behavior: 'smooth', block: 'start'});
            });
            return completed;
        }""",
            Output(key("scroll-status"), "children"),
            Input(key("completed-run"), "data"),
            prevent_initial_call=True,
        )

    register_workspace("personal")
    register_workspace("professional")
    return app
