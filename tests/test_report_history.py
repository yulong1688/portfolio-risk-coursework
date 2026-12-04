"""Saved reports are durable snapshots, independent of future requests."""
import json
import pytest
from test_project import ASSET, FakeClient
from test_dashboard_workspaces import dispatch, walk
from risk_core import PriceStore, UserError, run_analysis, risk_report
from report_history import ReportHistory
from dashboard import create_app, render_results


def saved_example(tmp_path):
    store = PriceStore(tmp_path / "history.sqlite")
    store.save_assets([ASSET])
    result = run_analysis(store, FakeClient(), [ASSET["asset_id"]], [1000], "2024-01-01", "2024-12-31")
    views = {mode: render_results(result, mode) for mode in ("personal", "professional")}
    history = ReportHistory(store)
    ident = history.save(result, "First portfolio", {"window": 20, "threshold": 0.9, "decay": 0.94}, views)
    return store, result, ident


def test_saved_report_survives_new_store_and_original_result_changes(tmp_path):
    store, result, ident = saved_example(tmp_path)
    original = risk_report(result, "professional")
    result["risk"]["annual_volatility"] = 0.99
    history = ReportHistory(PriceStore(store.path))
    record = history.get(ident)
    snapshot = record["snapshot"]
    assert record["name"] == "First portfolio" and history.list()[0]["id"] == ident
    assert snapshot["professional_report"] == original
    assert snapshot["metrics"]["annual_volatility"] != 0.99
    assert snapshot["holdings"] == [{"asset": "AAPL", "amount": 1000.0, "weight": 1.0}]
    assert snapshot["wealth"]["values"][0] == 1.0
    with pytest.raises(UserError, match="could not be found"):
        history.get(99999)


@pytest.mark.parametrize(
    "audience,chart_count,title,section",
    [
        ("professional", 6, "Professional analysis report", "Volatility dynamics"),
        ("personal", 4, "Your portfolio risk report", "How much has my portfolio moved?"),
    ],
)
def test_history_opens_text_and_downloads_html_with_charts_without_market_calls(
    tmp_path, audience, chart_count, title, section
):
    store, result, ident = saved_example(tmp_path)

    class NoNetwork:
        def history(self, *args):
            raise AssertionError("Saved views must not fetch history")

        def search(self, *args):
            raise AssertionError("Saved views must not search")

    app = create_app(store, NoNetwork())
    opened = dispatch(
        app,
        "history-snapshot.children",
        [("history-open", "value", ident), ("history-audience", "value", audience)],
    )
    nodes = list(walk(opened))
    markdown = [node["props"]["children"] for node in nodes if node.get("type") == "Markdown"]
    assert any(title in text and section in text for text in markdown)
    assert len([node for node in nodes if node.get("type") == "Graph"]) == chart_count
    downloaded = dispatch(
        app,
        "history-download.data",
        [("history-download-button", "n_clicks", 1)],
        [("history-open", "value", ident), ("history-audience", "value", audience)],
    )
    exported = downloaded["history-download"]["data"]
    assert exported["filename"].endswith(".html")
    assert exported["type"] == "text/html" and title in exported["content"]
    assert exported["content"].count('<section class="chart">') == chart_count
    assert exported["content"].index(section) < exported["content"].index(f"Charts ({chart_count})")


@pytest.mark.parametrize(
    "audience,chart_count,title",
    [("professional", 6, "Professional analysis report"), ("personal", 4, "Your portfolio risk report")],
)
def test_current_report_download_uses_same_html_format_and_keeps_audience_charts(
    tmp_path, audience, chart_count, title
):
    store, result, _ = saved_example(tmp_path)
    history = ReportHistory(store)
    pending = history.prepare(
        result, views={mode: render_results(result, mode) for mode in ("personal", "professional")}
    )
    app = create_app(store, FakeClient())
    downloaded = dispatch(
        app,
        audience + "-download.data",
        [(audience + "-download-button", "n_clicks", 1)],
        [
            (audience + "-report-store", "data", risk_report(result, audience)),
            (audience + "-pending-analysis", "data", pending),
        ],
    )
    exported = downloaded[audience + "-download"]["data"]
    assert exported["filename"] == audience + "_portfolio_report.html" and exported["type"] == "text/html"
    assert (
        title in exported["content"] and exported["content"].count('<section class="chart">') == chart_count
    )


def test_comparison_discloses_different_periods_and_preserves_original_curves(tmp_path):
    store, result, first = saved_example(tmp_path)
    history = ReportHistory(store)
    result["provider"] = "Different source"
    second = history.save(result, "Second portfolio")
    app = create_app(store, FakeClient())
    compared = dispatch(app, "history-comparison.children", [("history-compare", "value", [first, second])])
    assert "Periods or sources differ" in json.dumps(compared)
    graphs = [node for node in walk(compared) if node.get("type") == "Graph"]
    assert len(graphs) == 1 and len(graphs[0]["props"]["figure"]["data"]) == 2
    table = next(node for node in walk(compared) if node.get("type") == "DataTable")
    assert [row["Capital (USD)"] for row in table["props"]["data"]] == [1000, 1000]
    same = history.save({**result, "provider": history.get(first)["source"]}, "Same source")
    compared = dispatch(app, "history-comparison.children", [("history-compare", "value", [first, same])])
    assert "same source and historical period" in json.dumps(compared)


def test_prepare_does_not_save_and_manual_click_saves_exactly_once(tmp_path):
    store = PriceStore(tmp_path / "manual.sqlite")
    store.save_assets([ASSET])
    result = run_analysis(store, FakeClient(), [ASSET["asset_id"]], [1000], "2024-01-01", "2024-12-31")
    history = ReportHistory(store)
    pending = history.prepare(result)
    assert history.list() == []
    app = create_app(store, FakeClient())
    inputs = [("personal-save-button", "n_clicks", 1), ("personal-pending-analysis", "data", pending)]
    saved = dispatch(
        app,
        "..personal-save-message.children",
        inputs,
        [("personal-portfolio-name", "value", "Manually named"), ("personal-saved-run", "data", None)],
        changed="personal-save-button.n_clicks",
    )
    record = saved["personal-saved-run"]["data"]
    assert history.get(record["id"])["name"] == "Manually named"
    disabled = dispatch(
        app,
        "personal-save-button.disabled",
        [("personal-pending-analysis", "data", pending), ("personal-saved-run", "data", record)],
    )
    assert disabled["personal-save-button"]["disabled"] is True
    dispatch(
        app,
        "..personal-save-message.children",
        inputs,
        [("personal-portfolio-name", "value", "Duplicate"), ("personal-saved-run", "data", record)],
        changed="personal-save-button.n_clicks",
    )
    assert len(history.list()) == 1
