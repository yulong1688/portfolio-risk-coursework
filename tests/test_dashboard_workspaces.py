"""Shared-form callbacks use disclosed synthetic fixtures; no market requests."""
import json
from pathlib import Path
import pytest
from dashboard import create_app
from risk_core import PriceStore
from report_history import ReportHistory
from test_project import ASSET, toy_prices


class WorkspaceClient:
    source_tag = "PUBLIC"

    def __init__(self):
        self.calls = 0
        self.assets = [
            {**ASSET, "asset_id": "AAPL|PUBLIC", "mic": "PUBLIC"},
            {**ASSET, "asset_id": "MSFT|PUBLIC", "symbol": "MSFT", "name": "Microsoft", "mic": "PUBLIC"},
        ]

    def search(self, query):
        return [asset for asset in self.assets if query.lower() in (asset["symbol"] + asset["name"]).lower()]

    def coverage(self, asset):
        prices, _ = toy_prices()
        return prices.index.min(), prices.index.max()

    def history(self, asset, start, end):
        self.calls += 1
        prices, _ = toy_prices()
        series = prices.A if asset["symbol"] == "AAPL" else prices.B
        return {"values": [{"datetime": str(day.date()), "close": value} for day, value in series.items()]}


def dispatch(app, prefix, values=None, changed=None):
    """Exercise Dash's actual callback HTTP contract in metadata order."""
    values = values or {}
    callback_id = next(key for key in app.callback_map if key.startswith(prefix))
    callback = app.callback_map[callback_id]

    def arguments(items):
        return [{**item, "value": values.get((item["id"], item["property"]))} for item in items]

    output = callback["output"]

    def describe(item):
        return {"id": item.component_id, "property": item.component_property}

    response = app.server.test_client().post(
        "/_dash-update-component",
        json={
            "output": callback_id,
            "outputs": [describe(item) for item in output] if isinstance(output, list) else describe(output),
            "inputs": arguments(callback["inputs"]),
            "state": arguments(callback["state"]),
            "changedPropIds": [
                changed or callback["inputs"][0]["id"] + "." + callback["inputs"][0]["property"]
            ],
        },
    )
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.json["response"]


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


@pytest.fixture
def workspace(tmp_path):
    client = WorkspaceClient()
    store = PriceStore(tmp_path / "test.db")
    store.save_assets(client.assets)
    return create_app(store, {"public": client}), store, client


def analyze(app, client, mode="personal", amounts=(3000, 1000)):
    rows = [
        {"asset_id": asset["asset_id"], "symbol": asset["symbol"], "amount": amount, "shock": -10}
        for asset, amount in zip(client.assets, amounts)
    ]
    response = dispatch(
        app,
        "..personal-run.data",
        {
            ("run", "n_clicks"): 1,
            ("source", "value"): "public",
            ("url", "pathname"): "/" + mode,
            ("holdings", "data"): rows,
            ("dates", "start_date"): "2024-01-01",
            ("dates", "end_date"): "2024-12-31",
            ("window", "value"): 30,
            ("threshold", "value"): 0.9,
            ("decay", "value"): 0.94,
            ("refresh", "value"): [],
        },
        "run.n_clicks",
    )
    return response[mode + "-run"]["data"]


def test_two_sources_and_separate_pages_share_inputs(workspace):
    app, _, _ = workspace
    layout = app.server.test_client().get("/_dash-layout").json
    nodes = list(walk(layout))
    source = next(node for node in nodes if node.get("props", {}).get("id") == "source")
    assert {option["value"] for option in source["props"]["options"]} == {"public", "yahoo_json"}
    assert sum(node.get("props", {}).get("id") == "holdings" for node in nodes) == 1
    page = dispatch(app, "..page-title.children", {("url", "pathname"): "/professional"})
    assert page["advanced"]["style"] == {"display": "block"}
    assert page["holdings"]["hidden_columns"] == []
    assert "assets" not in page


@pytest.mark.parametrize("mode,count", [("personal", 4), ("professional", 8)])
def test_complete_analysis_is_unsaved_and_preserves_all_charts(workspace, mode, count):
    app, store, client = workspace
    pending = analyze(app, client, mode)
    graphs = [node for node in walk(pending["snapshot"]["views"][mode]) if node.get("type") == "Graph"]
    assert len(graphs) == count
    assert not ReportHistory(store).list()
    assert pending["snapshot"]["parameters"]["window"] == (30 if mode == "professional" else 20)


def test_source_switch_and_empty_input_do_not_crash(workspace):
    app, _, _ = workspace
    result = dispatch(app, "..personal-run.data", {("source", "value"): "yahoo_json"}, "source.value")
    assert result["personal-run"]["data"] is None and result["professional-run"]["data"] is None
    result = dispatch(
        app,
        "..personal-run.data",
        {
            ("source", "value"): "public",
            ("run", "n_clicks"): 1,
            ("holdings", "data"): [],
            ("url", "pathname"): "/personal",
        },
        "run.n_clicks",
    )
    assert "at least one" in result["analysis-message"]["children"]


def test_explicit_save_reopen_compare_and_html_export(workspace):
    app, store, client = workspace
    first = analyze(app, client)
    saved = dispatch(
        app,
        "..save-message.children",
        {
            ("save", "n_clicks"): 1,
            ("url", "pathname"): "/personal",
            ("personal-run", "data"): first,
            ("name", "value"): "First",
            ("saved-run", "data"): {},
        },
        "save.n_clicks",
    )
    saved_map = saved["saved-run"]["data"]
    ident = saved_map[first["run_id"]]
    dispatch(
        app,
        "..save-message.children",
        {
            ("save", "n_clicks"): 2,
            ("url", "pathname"): "/personal",
            ("personal-run", "data"): first,
            ("saved-run", "data"): saved_map,
        },
        "save.n_clicks",
    )
    assert len(ReportHistory(store).list()) == 1
    second = analyze(app, client, amounts=(1000, 3000))
    second_id = ReportHistory(store).save_prepared(second, "Second")
    calls = client.calls
    reopened = dispatch(
        app,
        "history-view.children",
        {("history-open", "value"): ident, ("history-audience", "value"): "professional"},
    )
    assert len([node for node in walk(reopened) if node.get("type") == "Graph"]) == 8
    compared = dispatch(
        app, "history-comparison.children", {("history-compare", "value"): [ident, second_id]}
    )
    assert "Saved portfolio cumulative returns" in json.dumps(compared)
    assert client.calls == calls
    exported = dispatch(
        app,
        "download.data",
        {
            ("download-button", "n_clicks"): 1,
            ("url", "pathname"): "/personal",
            ("personal-run", "data"): first,
        },
    )
    assert exported["download"]["data"]["filename"].endswith(".html")
    assert exported["download"]["data"]["content"].count('<section class="chart">') == 4
