"""Shared portfolio controls, two analysis pages and explicit SQLite report history."""
# %% Dash imports and layout helpers
from pathlib import Path
import logging
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, html, dcc, dash_table, Input, Output, State, ALL, ctx, no_update
from data_sources import PublicDatasetClient, YahooRequestsClient
from risk_core import PriceStore, UserError, allocations, run_analysis
from report_history import ReportHistory, history_label
from report_export import report_html
from views import render_results, ranked_matches, add_selection, suggestion_cards

SOURCE_OPTIONS = [
    {"label": "Kaggle public dataset (historical)", "value": "public"},
    {"label": "Yahoo Finance (requests / JSON)", "value": "yahoo_json"},
]


def audience(pathname):
    return "professional" if pathname == "/professional" else "personal"


def controls():
    """Keep one portfolio form mounted while the user changes analysis pages."""
    return html.Aside(
        [
            html.H3("Portfolio"),
            dcc.Input(
                id="name", placeholder="Portfolio name (optional)", className="search-field", maxLength=80
            ),
            html.Label("Data source"),
            dcc.Dropdown(id="source", options=SOURCE_OPTIONS, value="public", clearable=False),
            html.Div(id="coverage", className="muted"),
            html.Label("Find a stock or ETF"),
            dcc.Input(
                id="query", placeholder="Type Apple, MSFT or SPY", debounce=0.6, className="search-field"
            ),
            html.Div(
                [
                    html.Button(symbol, id={"type": "example", "query": symbol})
                    for symbol in ("Apple", "Microsoft", "SPY")
                ],
                className="examples",
            ),
            dcc.Loading(html.Div(id="suggestions", className="suggestions")),
            html.Div(id="search-message", className="status"),
            html.Label("Selected assets"),
            dcc.Dropdown(
                id="assets", multi=True, options=[], value=[], placeholder="Add assets from suggestions"
            ),
            html.Div(id="selection-message", className="status"),
            dash_table.DataTable(
                id="holdings",
                data=[],
                editable=True,
                columns=[
                    {"name": "Asset", "id": "symbol", "editable": False},
                    {"name": "Amount ($)", "id": "amount", "type": "numeric"},
                    {"name": "Shock (%)", "id": "shock", "type": "numeric"},
                ],
                hidden_columns=["shock"],
                style_cell={"textAlign": "left", "padding": "9px"},
            ),
            html.Div(id="allocation", className="note"),
            html.Label("Historical dates (up to 15 years)"),
            dcc.DatePickerRange(
                id="dates",
                start_date="2015-01-01",
                end_date="2019-12-31",
                display_format="YYYY-MM-DD",
                minimum_nights=0,
            ),
            html.Div(
                [
                    html.H3("Professional parameters"),
                    html.Label("Rolling window (trading days)"),
                    dcc.Input(id="window", type="number", min=5, max=252, step=1, value=20),
                    html.Label("PCA cumulative variance threshold"),
                    dcc.Slider(
                        id="threshold",
                        min=0.5,
                        max=1,
                        step=0.05,
                        value=0.9,
                        marks={0.5: "50%", 0.75: "75%", 1: "100%"},
                    ),
                    html.Label("EWMA decay"),
                    dcc.Input(id="decay", type="number", min=0.8, max=0.99, step=0.01, value=0.94),
                ],
                id="advanced",
                style={"display": "none"},
            ),
            dcc.Checklist(
                id="refresh", options=[{"label": " Refresh cached prices", "value": "yes"}], value=[]
            ),
            html.Button("Generate My Report", id="run", n_clicks=0, className="primary"),
            html.Div(id="analysis-message", className="status"),
            html.Button("Save analysis", id="save", n_clicks=0, disabled=True, className="primary"),
            html.Div(id="save-message", className="status"),
            html.Button(
                "Download report with charts",
                id="download-button",
                disabled=True,
                className="download primary",
            ),
            dcc.Download(id="download"),
            html.P("Results describe the last completed run. Rerun after editing inputs.", className="muted"),
        ],
        className="panel",
    )


# %% Application and shared page state
def create_app(store=None, clients=None):
    store = store or PriceStore("data/portfolio.db")
    clients = clients or {"public": PublicDatasetClient(), "yahoo_json": YahooRequestsClient()}
    history = ReportHistory(store)
    search_cache = {}
    app = Dash(
        __name__,
        title="Portfolio Risk Analysis",
        suppress_callback_exceptions=True,
        assets_folder=str(Path("assets").resolve()),
    )
    app.layout = html.Div(
        [
            dcc.Location(id="url", refresh=False),
            html.H1("Portfolio Risk Analysis"),
            html.Div("US stocks and ETFs · Adjusted daily prices · USD", className="muted"),
            html.Nav(
                [
                    dcc.Link("Personal Risk Report", href="/personal", id="personal-link"),
                    dcc.Link("Professional Analysis", href="/professional", id="professional-link"),
                    dcc.Link("Saved reports & comparison", href="/history", id="history-link"),
                ],
                className="navigation",
            ),
            html.H2(id="page-title"),
            html.Div(
                [controls(), html.Main(dcc.Loading(html.Div(id="results")))],
                id="workspace",
                className="workspace",
            ),
            html.Section(
                [
                    html.P(
                        "Reports are saved only when you click Save analysis. Reopening does not fetch market data."
                    ),
                    html.Label("Open a saved report"),
                    dcc.Dropdown(id="history-open", options=[], placeholder="Choose a saved analysis"),
                    dcc.RadioItems(
                        id="history-audience",
                        options=[
                            {"label": " Personal", "value": "personal"},
                            {"label": " Professional", "value": "professional"},
                        ],
                        value="personal",
                        inline=True,
                    ),
                    html.Button("Download saved report", id="history-download-button"),
                    dcc.Download(id="history-download"),
                    html.Div(id="history-view"),
                    html.H3("Compare portfolios"),
                    dcc.Dropdown(
                        id="history-compare",
                        options=[],
                        multi=True,
                        placeholder="Choose two to six saved analyses",
                    ),
                    html.Div(id="history-comparison"),
                ],
                id="history-page",
                className="card",
                style={"display": "none"},
            ),
            dcc.Store(id="personal-run"),
            dcc.Store(id="professional-run"),
            dcc.Store(id="saved-run"),
            html.Footer(
                "Educational analysis only. Historical results and stress scenarios do not predict future performance.",
                className="muted",
            ),
        ],
        className="shell",
    )

    @app.callback(
        Output("page-title", "children"),
        Output("workspace", "style"),
        Output("history-page", "style"),
        Output("advanced", "style"),
        Output("holdings", "hidden_columns"),
        Output("run", "children"),
        Output("results", "children"),
        Output("save", "disabled"),
        Output("download-button", "disabled"),
        Input("url", "pathname"),
        Input("personal-run", "data"),
        Input("professional-run", "data"),
        Input("saved-run", "data"),
    )
    def show_page(pathname, personal, professional, saved):
        mode = audience(pathname)
        pending = professional if mode == "professional" else personal
        archived = pathname == "/history"
        title = (
            "Saved reports & comparison"
            if archived
            else "Professional Analysis"
            if mode == "professional"
            else "Personal Risk Report"
        )
        view = (
            pending["snapshot"]["views"][mode]
            if pending
            else html.Div(
                "Choose assets, enter amounts and run an analysis. Professional parameters are optional.",
                className="note",
            )
        )
        already_saved = bool(pending and pending["run_id"] in (saved or {}))
        return (
            title,
            {"display": "none" if archived else "grid"},
            {"display": "block" if archived else "none"},
            {"display": "block" if mode == "professional" else "none"},
            [] if mode == "professional" else ["shock"],
            "Run Analysis" if mode == "professional" else "Generate My Report",
            view,
            not pending or already_saved,
            not pending,
        )

    @app.callback(
        Output("query", "value"),
        Input({"type": "example", "query": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def use_example(clicks):
        return ctx.triggered_id["query"] if any(clicks) else no_update

    @app.callback(
        Output("suggestions", "children"),
        Output("search-message", "children"),
        Input("query", "value"),
        Input("source", "value"),
        Input("assets", "value"),
    )
    def search_assets(query, source, selected):
        query = (query or "").strip()
        if len(query) < 2:
            return [], "Type at least two characters to see recommendations."
        try:
            cache_key = (source, query.casefold())
            if cache_key not in search_cache:
                matches = ranked_matches(clients[source].search(query), query)
                store.save_assets(matches)
                search_cache[cache_key] = matches
            matches = search_cache[cache_key]
            message = (
                f"{len(matches)} matching asset(s). Click + Add."
                if matches
                else "Sorry, we couldn't find that asset."
            )
            return suggestion_cards(matches, selected or [], "portfolio"), message
        except UserError as error:
            return [], str(error)

    @app.callback(
        Output("assets", "value"),
        Output("assets", "options"),
        Output("selection-message", "children"),
        Input({"type": "portfolio-suggestion", "asset": ALL}, "n_clicks"),
        Input("source", "value"),
        State("assets", "value"),
        prevent_initial_call=True,
    )
    def select_asset(clicks, source, selected):
        if ctx.triggered_id == "source":
            return [], [], ""
        if not any(clicks) or not isinstance(ctx.triggered_id, dict):
            return no_update, no_update, no_update
        try:
            selected = add_selection(selected, ctx.triggered_id["asset"])
            options = [
                {"label": f"{store.asset(ident)['symbol']} — {store.asset(ident)['name']}", "value": ident}
                for ident in selected
            ]
            return selected, options, "Up to 12 assets; use × to remove a holding."
        except UserError as error:
            return no_update, no_update, str(error)

    @app.callback(Output("holdings", "data"), Input("assets", "value"), State("holdings", "data"))
    def update_holdings(selected, old_rows):
        old = {row["asset_id"]: row for row in (old_rows or [])}
        return [
            {
                "asset_id": ident,
                "symbol": store.asset(ident)["symbol"],
                "amount": old.get(ident, {}).get("amount", 1000),
                "shock": old.get(ident, {}).get("shock", -10),
            }
            for ident in (selected or [])
        ]

    @app.callback(Output("allocation", "children"), Input("holdings", "data"))
    def show_allocation(rows):
        try:
            weights, capital = allocations(
                [row["asset_id"] for row in rows], [row.get("amount") for row in rows]
            )
            shares = " · ".join(f"{ident.split('|')[0]} {weight:.1%}" for ident, weight in weights.items())
            return f"{len(weights)} assets · Total USD {capital:,.2f} · {shares}"
        except (UserError, TypeError) as error:
            return str(error) if rows else "Select at least one asset and enter positive amounts."

    @app.callback(
        Output("coverage", "children"),
        Output("dates", "start_date"),
        Output("dates", "end_date"),
        Output("dates", "min_date_allowed"),
        Output("dates", "max_date_allowed"),
        Input("source", "value"),
        Input("assets", "value"),
        State("dates", "start_date"),
        State("dates", "end_date"),
    )
    def source_dates(source, selected, current_start, current_end):
        public = source == "public"
        link = (
            "https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset"
            if public
            else "https://finance.yahoo.com/"
        )
        text = (
            "Kaggle v2 · CC0 · snapshot through 1 April 2020"
            if public
            else "Yahoo JSON · adjusted daily prices · no key · unofficial endpoint"
        )
        notes = [html.A(text, href=link, target="_blank")]
        lower = pd.Timestamp("1900-01-01")
        upper = (
            pd.Timestamp("2020-04-01") if public else pd.Timestamp.now().normalize() - pd.Timedelta(days=1)
        )
        try:
            tag = "PUBLIC" if public else "YAHOO_JSON"
            bounds = [
                (store.asset(ident)["symbol"], *clients[source].coverage(store.asset(ident)))
                for ident in (selected or [])
                if ident.endswith("|" + tag)
            ]
            if bounds:
                lower = max(first for _, first, _ in bounds)
                upper = min(last for _, _, last in bounds)
                notes.append(
                    html.Div(
                        "Available years: "
                        + " · ".join(f"{symbol}: {first.year}–{last.year}" for symbol, first, last in bounds)
                    )
                )
                notes.append(html.Div(f"Shared dates: {lower.date()}–{upper.date()}"))
            if lower > upper:
                return notes + [html.Div("These assets have no common date range.")], *(no_update,) * 4
        except UserError as error:
            notes.append(html.Div(str(error)))
        if ctx.triggered_id == "source" or not current_start or not current_end:
            current_start, current_end = (
                ("2015-01-01", "2019-12-31") if public else ("2024-01-01", "2025-12-31")
            )
        start, end = max(pd.Timestamp(current_start), lower), min(pd.Timestamp(current_end), upper)
        if start > end:
            start, end = max(lower, upper - pd.DateOffset(years=2)), upper
        return notes, str(start.date()), str(end.date()), str(lower.date()), str(upper.date())

    @app.callback(
        Output("personal-run", "data"),
        Output("professional-run", "data"),
        Output("analysis-message", "children"),
        Input("run", "n_clicks"),
        Input("source", "value"),
        State("url", "pathname"),
        State("holdings", "data"),
        State("dates", "start_date"),
        State("dates", "end_date"),
        State("window", "value"),
        State("threshold", "value"),
        State("decay", "value"),
        State("refresh", "value"),
        prevent_initial_call=True,
        running=[(Output("run", "disabled"), True, False)],
    )
    def analyze(clicks, source, pathname, rows, start, end, window, threshold, decay, refresh):
        if ctx.triggered_id == "source":
            return None, None, "Choose assets and run an analysis with this source."
        mode = audience(pathname)
        try:
            rows = rows or []
            ids = [row["asset_id"] for row in rows]
            amounts = [row.get("amount") for row in rows]
            try:
                custom = {row["asset_id"]: float(row.get("shock", -10)) / 100 for row in rows}
            except (ValueError, TypeError):
                raise UserError("Please enter a numeric shock percentage for every asset.") from None
            window, threshold, decay = (
                (window, threshold, decay) if mode == "professional" else (20, 0.9, 0.94)
            )
            result = run_analysis(
                store,
                clients[source],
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
            views = {name: render_results(result, name) for name in ("personal", "professional")}
            pending = history.prepare(
                result, {"window": window, "threshold": threshold, "decay": decay, "shocks": custom}, views
            )
            # Running a model prepares a snapshot; it does not save to history.
            return (
                (pending, None, "Analysis ready. Click Save analysis to keep it.")
                if mode == "personal"
                else (no_update, pending, "Analysis ready. Click Save analysis to keep it.")
            )
        except (UserError, ValueError, TypeError) as error:
            return no_update, no_update, str(error)
        except Exception:
            logging.exception("Analysis failed")
            return (
                no_update,
                no_update,
                "The analysis could not be completed. Please check the inputs and source.",
            )

    @app.callback(
        Output("save-message", "children"),
        Output("saved-run", "data"),
        Input("save", "n_clicks"),
        State("url", "pathname"),
        State("personal-run", "data"),
        State("professional-run", "data"),
        State("name", "value"),
        State("saved-run", "data"),
        prevent_initial_call=True,
    )
    def save_analysis(clicks, pathname, personal, professional, name, saved):
        pending = professional if audience(pathname) == "professional" else personal
        if not pending:
            return "Run an analysis before saving.", no_update
        saved = saved or {}
        if pending["run_id"] in saved:
            return "This result is already saved.", no_update
        ident = history.save_prepared(pending, name)
        return f"Saved report #{ident}.", {**saved, pending["run_id"]: ident}

    @app.callback(
        Output("download", "data"),
        Input("download-button", "n_clicks"),
        State("url", "pathname"),
        State("personal-run", "data"),
        State("professional-run", "data"),
        prevent_initial_call=True,
    )
    def download_report(clicks, pathname, personal, professional):
        mode = audience(pathname)
        pending = professional if mode == "professional" else personal
        return (
            dcc.send_string(report_html(pending["snapshot"], mode), f"{mode}_portfolio_report.html")
            if pending
            else no_update
        )

    @app.callback(
        Output("history-open", "options"), Output("history-compare", "options"), Input("saved-run", "data")
    )
    def history_options(saved):
        options = [{"label": history_label(row), "value": row["id"]} for row in history.list()]
        return options, options

    # These dropdown callbacks query SQLite and update charts immediately, without Run.
    @app.callback(
        Output("history-view", "children"), Input("history-open", "value"), Input("history-audience", "value")
    )
    def open_history(ident, mode):
        if ident is None:
            return html.Div(
                "Choose a saved analysis to view its original report and charts.", className="note"
            )
        try:
            record = history.get(ident)
            return [
                html.Div(history_label(record) + " · " + record["source"], className="note"),
                *record["snapshot"]["views"][mode],
            ]
        except UserError as error:
            return html.Div(str(error), className="note")

    @app.callback(
        Output("history-download", "data"),
        Input("history-download-button", "n_clicks"),
        State("history-open", "value"),
        State("history-audience", "value"),
        prevent_initial_call=True,
    )
    def download_history(clicks, ident, mode):
        if ident is None:
            return no_update
        return dcc.send_string(
            report_html(history.get(ident)["snapshot"], mode), f"saved_report_{ident}_{mode}.html"
        )

    @app.callback(Output("history-comparison", "children"), Input("history-compare", "value"))
    def compare_history(identifiers):
        if not 2 <= len(identifiers or []) <= 6:
            return html.Div("Select two to six saved portfolios.", className="note")
        try:
            records = [history.get(ident) for ident in identifiers]
            figure = go.Figure()
            rows = []
            for record in records:
                snapshot = record["snapshot"]
                label = f"#{record['id']} {record['name']}"
                figure.add_scatter(
                    x=snapshot["wealth"]["dates"],
                    y=np.asarray(snapshot["wealth"]["values"]) - 1,
                    mode="lines",
                    name=label,
                    hovertemplate="%{x}<br>Return: %{y:.1%}<extra>%{fullData.name}</extra>",
                )
                rows.append(
                    {
                        "Portfolio": label,
                        "Source": record["source"],
                        "Dates": f"{record['start_date']}–{record['end_date']}",
                        "Capital (USD)": f"{snapshot['capital']:,.2f}",
                        "Return": f"{snapshot['metrics']['cumulative_return']:.2%}",
                        "Volatility": f"{snapshot['metrics']['annual_volatility']:.2%}",
                        "Drawdown": f"{snapshot['metrics']['max_drawdown']:.2%}",
                    }
                )
            figure.update_layout(
                title="Saved portfolio cumulative returns",
                xaxis_title="Date",
                yaxis_title="Cumulative return",
                template="plotly_white",
                height=420,
            )
            figure.update_yaxes(tickformat=".0%")
            different = len({(row["source"], row["start_date"], row["end_date"]) for row in records}) > 1
            note = (
                "Dates or sources differ; these stored results are not a like-for-like comparison."
                if different
                else "All selected portfolios use matching dates and sources."
            )
            return [
                html.Div(note, className="note"),
                dcc.Graph(figure=figure),
                dash_table.DataTable(
                    data=rows,
                    columns=[{"name": key, "id": key} for key in rows[0]],
                    style_table={"overflowX": "auto"},
                ),
            ]
        except UserError as error:
            return html.Div(str(error), className="note")

    return app
