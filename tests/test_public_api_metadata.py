"""Public REST failure handling and nested JSON-to-SQL integration."""
import json
import pandas as pd
import pytest
import requests
from data_sources import PublicDatasetClient, MixDataClient, dataset_versions
from risk_core import PriceStore, UserError
from dashboard import create_app
from test_dashboard_workspaces import walk
from test_project import ASSET, toy_prices
from risk_core import run_analysis


def test_nested_versions_are_cleaned_persisted_and_queried(tmp_path):
    body = {
        "ref": "jacksoncrow/stock-market-dataset",
        "isPrivate": False,
        "versions": [
            {
                "versionNumber": "2",
                "creationDate": "2020-04-02T10:55:57Z",
                "status": " Ready ",
                "versionNotes": " Snapshot ",
            },
            {"versionNumber": 2, "creationDate": "2020-04-02T10:55:57Z", "status": "Ready"},
            {"versionNumber": "bad", "creationDate": "invalid"},
            {"versionNumber": 1, "creationDate": "2020-03-05T11:54:22Z", "status": "Ready"},
        ],
    }
    frame = dataset_versions(body)
    assert frame["version"].tolist() == [1, 2]
    assert frame.iloc[1]["notes"] == "Snapshot"
    assert frame.iloc[1]["status"] == "Ready"
    store = PriceStore(tmp_path / "example.sqlite")
    store.save_dataset_versions(frame)
    store.save_dataset_versions(frame)
    with store.connect() as connection:
        selected = pd.read_sql_query(
            "SELECT version,status,notes FROM dataset_versions WHERE version=?", connection, params=(2,)
        )
        assert connection.execute("SELECT COUNT(*) FROM dataset_versions").fetchone()[0] == 2
    assert selected.to_dict("records") == [{"version": 2, "status": "Ready", "notes": "Snapshot"}]


@pytest.mark.parametrize("failure", ["429", "503", "invalid-json", "timeout"])
def test_public_requests_fail_safely_without_credentials(tmp_path, monkeypatch, failure):
    class Response:
        def raise_for_status(self):
            if failure in ("429", "503"):
                raise requests.HTTPError(failure)

        def json(self):
            raise ValueError("not JSON")

    def get(url, **kwargs):
        assert "kaggle.com/api/v1/datasets/view/" in url
        assert "auth" not in kwargs and "headers" not in kwargs
        if failure == "timeout":
            raise requests.Timeout()
        return Response()

    monkeypatch.setattr(requests, "get", get)
    client = PublicDatasetClient(tmp_path / "cache")
    with pytest.raises(UserError, match="temporarily unavailable"):
        client.dataset_versions()
    assert not (tmp_path / "cache/market_metadata.json").exists()


def test_private_dataset_metadata_is_rejected(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "market_metadata.json").write_text(json.dumps({"isPrivate": True}))
    with pytest.raises(UserError, match="not publicly accessible"):
        PublicDatasetClient(cache).dataset_versions()


def test_both_workspaces_have_only_keyless_sources(tmp_path):
    app = create_app(PriceStore(tmp_path / "app.sqlite"))
    nodes = list(walk(app.server.test_client().get("/_dash-layout").json))
    for mode in ("personal", "professional"):
        source = next(node for node in nodes if node.get("props", {}).get("id") == mode + "-source")
        assert {row["value"] for row in source["props"]["options"]} == {
            "public",
            "yahoo_json",
            "yfinance",
            "mix",
        }
    assert not any("api-key" in str(node.get("props", {}).get("id", "")) for node in nodes)
    assert not any("api-key" in name for name in app.callback_map)


def test_mix_keeps_yahoo_available_when_public_metadata_is_offline(tmp_path):
    class OfflinePublic:
        def search(self, query):
            raise UserError("Public source unavailable")

    class AvailableYahoo:
        def full_history(self, asset):
            prices, _ = toy_prices()
            return prices[["A"]].rename(columns={"A": "Adj Close"})

    client = MixDataClient(OfflinePublic(), AvailableYahoo())
    asset = {**ASSET, "asset_id": "AAPL|MIX"}
    store = PriceStore(tmp_path / "mix.sqlite")
    store.save_assets([asset])
    result = run_analysis(store, client, [asset["asset_id"]], [1000], "2024-01-01", "2024-12-31")
    assert len(result["returns"]) == 180
    assert result["audit"].iloc[0]["lineage"]["sources"] == ["Yahoo Finance via yfinance"]
    with store.connect() as connection:
        assert connection.execute("SELECT COUNT(*) FROM dataset_versions").fetchone()[0] == 0
