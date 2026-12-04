"""Week 13 chart-as-input callback, including empty and stale click payloads."""
import json
import pytest
from plotly.utils import PlotlyJSONEncoder
from test_project import ASSET, FakeClient
from test_dashboard_workspaces import dispatch, walk
from risk_core import PriceStore, run_analysis
from report_history import ReportHistory
from dashboard import create_app, render_results


@pytest.mark.parametrize("click_data", [None, {}, {"points": []}, {"points": [None]}])
def test_allocation_click_handles_empty_values(tmp_path, click_data):
    app = create_app(PriceStore(tmp_path / "x.sqlite"), FakeClient())
    response = dispatch(
        app,
        "professional-allocation-detail.children",
        [("professional-allocation-graph", "clickData", click_data)],
        [("professional-pending-analysis", "data", None)],
    )
    assert "Click a holding" in response["professional-allocation-detail"]["children"]


def test_allocation_click_uses_current_snapshot_amount_not_client_supplied_values(tmp_path):
    store = PriceStore(tmp_path / "x.sqlite")
    store.save_assets([ASSET])
    result = run_analysis(store, FakeClient(), [ASSET["asset_id"]], [3000], "2024-01-01", "2024-12-31")
    views = {audience: render_results(result, audience) for audience in ("personal", "professional")}
    pending = ReportHistory(store).prepare(result, views=views)
    app = create_app(store, FakeClient())
    response = dispatch(
        app,
        "professional-allocation-detail.children",
        [
            (
                "professional-allocation-graph",
                "clickData",
                {"points": [{"customdata": ASSET["asset_id"], "x": 0.001, "y": "wrong label"}]},
            )
        ],
        [("professional-pending-analysis", "data", pending)],
    )
    text = response["professional-allocation-detail"]["children"]
    assert "AAPL" in text and "100.0%" in text and "3,000.00" in text
    stale = dispatch(
        app,
        "professional-allocation-detail.children",
        [("professional-allocation-graph", "clickData", {"points": [{"customdata": "OLD|PUBLIC"}]})],
        [("professional-pending-analysis", "data", pending)],
    )
    assert "current analysis" in stale["professional-allocation-detail"]["children"]
    live = list(
        walk(
            json.loads(
                json.dumps(render_results(result, "professional", interactive=True), cls=PlotlyJSONEncoder)
            )
        )
    )
    assert any(node.get("props", {}).get("id") == "professional-allocation-graph" for node in live)
    assert "professional-allocation-graph" not in json.dumps(
        pending
    )  # Saved views have no live callback IDs.
