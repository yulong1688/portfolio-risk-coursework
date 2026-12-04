"""Browser-protocol regressions using disclosed synthetic calculation fixtures."""
import json
import pytest
from test_project import ASSET, payload, toy_prices
from risk_core import PriceStore, UserError
from dashboard import create_app, ranked_matches, add_selection

MSFT = {**ASSET, "asset_id": "MSFT|XNGS", "symbol": "MSFT", "name": "Microsoft Corporation"}


class WorkspaceClient:
    def __init__(self):
        self.search_calls = 0

    def search(self, query):
        self.search_calls += 1
        return [
            asset
            for asset in [ASSET, MSFT]
            if query.casefold() in (asset["symbol"] + " " + asset["name"]).casefold()
        ]

    def history(self, asset, start, end):
        prices, _ = toy_prices()
        series = prices.A if asset["symbol"] == "AAPL" else prices.B
        return {
            "values": [{"datetime": str(day.date()), "close": str(value)} for day, value in series.items()]
        }

    def coverage(self, asset):
        prices, _ = toy_prices()
        return prices.index.min(), prices.index.max()


def dispatch(app, prefix, inputs, state=(), changed=None):
    callback_id = next(name for name in app.callback_map if name.startswith(prefix))
    output = app.callback_map[callback_id]["output"]

    def serialize(item):
        return {"id": item.component_id, "property": item.component_property}

    outputs = [serialize(item) for item in output] if isinstance(output, list) else serialize(output)
    inputs = list(inputs)
    state = list(state)
    for item in app.callback_map[callback_id]["state"]:
        if item["id"].endswith("-portfolio-name") and not any(i == item["id"] for i, _, _ in state):
            state.append((item["id"], item["property"], None))
    # Workspace fixtures use the injected public-data test client.
    for item in app.callback_map[callback_id]["inputs"]:
        if item["id"].endswith("-incoming") and not any(i == item["id"] for i, _, _ in inputs):
            inputs.append((item["id"], item["property"], None))
        if item["id"].endswith("-source") and not any(i == item["id"] for i, _, _ in inputs):
            inputs.append((item["id"], item["property"], "public"))
    response = app.server.test_client().post(
        "/_dash-update-component",
        json={
            "output": callback_id,
            "outputs": outputs,
            "inputs": [{"id": i, "property": p, "value": v} for i, p, v in inputs],
            "state": [{"id": i, "property": p, "value": v} for i, p, v in state],
            "changedPropIds": [changed or inputs[0][0] + "." + inputs[0][1]],
        },
    )
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.json["response"]


def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def test_routes_are_independent_and_state_is_preserved(tmp_path):
    app = create_app(PriceStore(tmp_path / "x.sqlite"), WorkspaceClient())
    for route in ["/personal", "/professional", "/history"]:
        assert app.server.test_client().get(route).status_code == 200
    for route, shown, hidden in [
        ("/professional", "professional", "personal"),
        ("/personal", "personal", "professional"),
    ]:
        result = dispatch(app, "..personal-page.style", [("page-url", "pathname", route)])
        assert result[shown + "-page"]["style"]["display"] == "block"
        assert result[hidden + "-page"]["style"]["display"] == "none"
        # Navigation changes visibility, without replacing input/output components.
        assert set(result) == {
            "personal-page",
            "professional-page",
            "personal-link",
            "professional-link",
            "history-page",
            "history-link",
        }


def test_search_suggestions_add_two_assets_and_keep_investment_amounts(tmp_path):
    client = WorkspaceClient()
    store = PriceStore(tmp_path / "x.sqlite")
    app = create_app(store, client)
    mode = "professional"

    def search(query, selected):
        return dispatch(
            app,
            "..professional-assets.options",
            [(mode + "-search-query", "value", query), (mode + "-assets", "value", selected)],
        )

    found = search("Apple", [])
    assert found[mode + "-suggestions"]["children"][0]["props"]["id"]["asset"] == ASSET["asset_id"]
    assert client.search_calls == 1
    found = search("Apple", [])
    assert client.search_calls == 1  # Repeated typing/selection reuses search results.

    def add(ident, selected):
        pattern = json.dumps(
            {"asset": ["ALL"], "type": mode + "-suggestion"}, sort_keys=True, separators=(",", ":")
        )
        button = json.dumps(
            {"asset": ident, "type": mode + "-suggestion"}, sort_keys=True, separators=(",", ":")
        )
        return dispatch(
            app,
            "..professional-assets.value",
            [(pattern, "n_clicks", [1])],
            [(mode + "-assets", "value", selected)],
            button + ".n_clicks",
        )[mode + "-assets"]["value"]

    selected = add(ASSET["asset_id"], [])
    search("Microsoft", selected)
    selected = add(MSFT["asset_id"], selected)
    assert selected == [ASSET["asset_id"], MSFT["asset_id"]]
    rows = dispatch(
        app,
        mode + "-holdings.data",
        [(mode + "-assets", "value", selected)],
        [
            (
                mode + "-holdings",
                "data",
                [{"asset_id": ASSET["asset_id"], "symbol": "AAPL", "amount": 3000, "shock": -20}],
            )
        ],
    )[mode + "-holdings"]["data"]
    assert [row["amount"] for row in rows] == [3000, 1000]
    summary = dispatch(app, mode + "-allocation-summary.children", [(mode + "-holdings", "data", rows)])
    text = json.dumps(summary)
    assert "2 asset(s) selected" in text and "75.0%" in text and "25.0%" in text
    remaining = dispatch(
        app,
        mode + "-holdings.data",
        [(mode + "-assets", "value", [MSFT["asset_id"]])],
        [(mode + "-holdings", "data", rows)],
    )[mode + "-holdings"]["data"]
    assert [row["symbol"] for row in remaining] == ["MSFT"]


@pytest.mark.parametrize("mode,graph_count", [("professional", 8), ("personal", 4)])
def test_multi_asset_results_include_visible_graphs_and_actual_pca(mode, graph_count, tmp_path):
    store = PriceStore(tmp_path / "x.sqlite")
    store.save_assets([ASSET, MSFT])
    app = create_app(store, WorkspaceClient())
    rows = [
        {"asset_id": asset["asset_id"], "symbol": asset["symbol"], "amount": amount, "shock": shock}
        for asset, amount, shock in [(ASSET, 3000, -20), (MSFT, 1000, 10)]
    ]
    result = dispatch(
        app,
        ".." + mode + "-results.children",
        [(mode + "-run", "n_clicks", 1)],
        [
            (mode + "-holdings", "data", rows),
            (mode + "-dates", "start_date", "2024-01-01"),
            (mode + "-dates", "end_date", "2024-12-31"),
            (mode + "-window", "value", 20),
            (mode + "-threshold", "value", 0.9),
            (mode + "-decay", "value", 0.94),
            (mode + "-refresh", "value", []),
        ],
    )
    graphs = [node for node in walk(result[mode + "-results"]["children"]) if node.get("type") == "Graph"]
    assert len(graphs) == graph_count
    assert "Click Save analysis" in result[mode + "-analysis-message"]["children"]
    with store.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM analysis_history").fetchone()[0] == 0
    assert "2 assets" in result[mode + "-report-store"]["data"]
    assert result[mode + "-download-button"]["disabled"] is False
    assert not any(other + "-results" in result for other in ("personal", "professional") if other != mode)
    if mode == "professional":
        report = next(
            node for node in walk(result[mode + "-results"]["children"]) if node.get("type") == "Markdown"
        )
        assert "Professional analysis report" in report["props"]["children"]
        assert "Volatility dynamics" in report["props"]["children"]
        assert any(
            graph["props"]["figure"]["layout"]["title"]["text"] == "PCA explained variance"
            for graph in graphs
        )
        pca = next(
            graph
            for graph in graphs
            if graph["props"]["figure"]["layout"]["title"]["text"]
            == "Retained principal component coefficients"
        )
        assert pca["props"]["figure"]["data"][0]["y"] == ["AAPL", "MSFT"]
    else:
        children = result[mode + "-results"]["children"]
        position = next(
            i
            for i, node in enumerate(children)
            if isinstance(node, dict) and node.get("props", {}).get("className") == "report"
        )
        assert any(node.get("type") == "Graph" for node in walk(children[:position]))


def test_suggestion_ranking_and_duplicate_limit():
    alternate = {**ASSET, "asset_id": "AAPL|IEXG", "mic": "IEXG", "exchange": "IEX"}
    assert ranked_matches([alternate, MSFT, ASSET], "AAPL")[0]["asset_id"] == ASSET["asset_id"]
    assert len(ranked_matches([alternate, ASSET], "Apple")) == 1
    assert add_selection([ASSET["asset_id"]], MSFT["asset_id"]) == [ASSET["asset_id"], MSFT["asset_id"]]
    assert add_selection([ASSET["asset_id"]], ASSET["asset_id"]) == [ASSET["asset_id"]]
    with pytest.raises(UserError):
        add_selection(list(map(str, range(12))), "extra")


def test_personal_portfolio_transfers_to_professional_without_reselection(tmp_path):
    store = PriceStore(tmp_path / "transfer.sqlite")
    store.save_assets([ASSET, MSFT])
    app = create_app(store, WorkspaceClient())
    identifiers = [ASSET["asset_id"], MSFT["asset_id"]]
    rows = [
        {"asset_id": ident, "symbol": ident.split("|")[0], "amount": amount, "shock": -10}
        for ident, amount in zip(identifiers, [3000, 1000])
    ]
    transferred = dispatch(
        app,
        "..professional-incoming.data",
        [("page-url", "pathname", "/professional")],
        [
            ("personal-assets", "value", identifiers),
            ("personal-holdings", "data", rows),
            ("personal-source", "value", "public"),
            ("personal-dates", "start_date", "2024-02-01"),
            ("personal-dates", "end_date", "2024-08-30"),
            ("personal-window", "value", 20),
            ("personal-threshold", "value", 0.9),
            ("personal-decay", "value", 0.94),
            ("personal-portfolio-name", "value", "Shared portfolio"),
            ("personal-refresh", "value", []),
            ("personal-transfer-signature", "data", None),
        ],
    )
    incoming = transferred["professional-incoming"]["data"]
    assert incoming["holdings"] == rows and transferred["professional-source"]["value"] == "public"
    pattern = json.dumps(
        {"asset": ["ALL"], "type": "professional-suggestion"}, sort_keys=True, separators=(",", ":")
    )
    selected = dispatch(
        app,
        "..professional-assets.value",
        [
            (pattern, "n_clicks", []),
            ("professional-source", "value", "public"),
            ("professional-incoming", "data", incoming),
        ],
        [("professional-assets", "value", [])],
        changed="professional-incoming.data",
    )
    assert selected["professional-assets"]["value"] == identifiers
    assert [option["value"] for option in selected["professional-assets"]["options"]] == identifiers
    copied = dispatch(
        app,
        "professional-holdings.data",
        [("professional-assets", "value", identifiers), ("professional-incoming", "data", incoming)],
        [("professional-holdings", "data", [])],
        changed="professional-incoming.data",
    )
    assert copied["professional-holdings"]["data"] == rows
    dates = dispatch(
        app,
        "..professional-source-note.children",
        [
            ("professional-source", "value", "public"),
            ("professional-assets", "value", identifiers),
            ("professional-incoming", "data", incoming),
        ],
        [
            ("professional-dates", "start_date", "2015-01-01"),
            ("professional-dates", "end_date", "2019-12-31"),
        ],
        changed="professional-incoming.data",
    )
    assert (
        dates["professional-dates"]["start_date"] == "2024-02-01"
        and dates["professional-dates"]["end_date"] == "2024-08-30"
    )
