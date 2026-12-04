"""Nested Yahoo chart parsing and the live-adapter callback contract."""
import json
import requests
import pandas as pd
import pytest
import dashboard
from data_sources import YahooRequestsClient, yahoo_chart_frame, ADJUSTED_BASIS
from risk_core import PriceStore, UserError, run_analysis
from test_project import ASSET, toy_prices
from test_dashboard_workspaces import dispatch, walk


ASSET_JSON = {**ASSET, "asset_id": "AAPL|YAHOO_JSON", "mic": "YAHOO_JSON"}


def chart_payload():
    prices, _ = toy_prices()
    timestamps = [int(day.tz_localize("America/New_York").timestamp() + 14 * 3600) for day in prices.index]
    return {
        "chart": {
            "error": None,
            "result": [
                {
                    "meta": {
                        "symbol": "AAPL",
                        "currency": "USD",
                        "exchangeTimezoneName": "America/New_York",
                        "firstTradeDate": timestamps[0],
                    },
                    "timestamp": timestamps,
                    "indicators": {
                        "quote": [{"close": (prices.A * 2).tolist()}],
                        "adjclose": [{"adjclose": prices.A.tolist()}],
                    },
                }
            ],
        }
    }


class Session:
    def __init__(self, status=200, body=None):
        self.headers = {}
        self.cookies = requests.cookies.RequestsCookieJar()
        self.status = status
        self.body = chart_payload() if body is None else body
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))

        class Response:
            status_code = self.status

            def raise_for_status(inner):
                if inner.status_code >= 400:
                    raise requests.HTTPError()

            def json(inner):
                return self.body

        return Response()


def test_actual_adjusted_field_flows_through_cleaning_sql_and_risk(tmp_path):
    session = Session()
    client = YahooRequestsClient(session)
    store = PriceStore(tmp_path / "json.sqlite")
    store.save_assets([ASSET_JSON])
    result = run_analysis(store, client, [ASSET_JSON["asset_id"]], [1000], "2024-01-01", "2024-12-31")
    expected, _ = toy_prices()
    pd.testing.assert_series_equal(
        result["prices"].iloc[:, 0], expected.A, check_names=False, check_freq=False
    )
    assert result["price_basis"] == ADJUSTED_BASIS
    assert result["audit"].iloc[0]["lineage"]["format"] == "nested JSON"
    assert result["audit"].iloc[0]["lineage"]["price_field"].endswith("adjclose[0].adjclose")
    assert session.calls[0][1]["params"]["period2"] == int(pd.Timestamp("2025-01-01", tz="UTC").timestamp())
    with store.connect() as connection:
        assert connection.execute("SELECT provider,COUNT(*) FROM prices GROUP BY provider").fetchone() == (
            client.provider,
            181,
        )


@pytest.mark.parametrize(
    "status,message",
    [
        (404, "couldn't find"),
        (429, "rate-limiting"),
        (401, "denied"),
        (403, "denied"),
        (503, "temporarily unavailable"),
    ],
)
def test_access_errors_stop_without_retry_or_identity_change(status, message):
    session = Session(status=status)
    with pytest.raises(UserError, match=message):
        YahooRequestsClient(session).search("Apple")
    assert len(session.calls) == 1
    assert "Authorization" not in session.headers


def test_missing_adjustment_field_is_never_replaced_with_raw_close():
    body = chart_payload()
    body["chart"]["result"][0]["indicators"].pop("adjclose")
    with pytest.raises(UserError, match="no adjusted closing"):
        yahoo_chart_frame(body, "AAPL")
    body = chart_payload()
    body["chart"]["result"][0]["meta"]["currency"] = "EUR"
    with pytest.raises(UserError, match="incompatible"):
        yahoo_chart_frame(body, "AAPL")
    body = chart_payload()
    body["chart"]["result"][0]["indicators"]["adjclose"][0]["adjclose"] = [100]
    with pytest.raises(UserError, match="incompatible"):
        yahoo_chart_frame(body, "AAPL")


def test_search_filters_foreign_listings_and_preserves_etfs():
    body = {
        "quotes": [
            {"symbol": "AAPL", "longname": "Apple Inc.", "quoteType": "EQUITY", "exchange": "NMS"},
            {"symbol": "SPY", "shortname": "SPDR S&P 500", "quoteType": "ETF", "exchange": "PCX"},
            {"symbol": "MSFT.TO", "quoteType": "EQUITY", "exchange": "TOR"},
            {"symbol": "BTC-USD", "quoteType": "CRYPTOCURRENCY", "exchange": "CCC"},
        ]
    }
    matches = YahooRequestsClient(Session(body=body)).search("portfolio")
    assert [row["asset_id"] for row in matches] == ["AAPL|YAHOO_JSON", "SPY|YAHOO_JSON"]
    assert matches[1]["kind"] == "ETF"


def test_yahoo_json_source_runs_through_the_existing_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard, "YahooRequestsClient", lambda: YahooRequestsClient(Session()))
    store = PriceStore(tmp_path / "app.sqlite")
    store.save_assets([ASSET_JSON])
    app = dashboard.create_app(store)
    rows = [{"asset_id": ASSET_JSON["asset_id"], "symbol": "AAPL", "amount": 1000, "shock": -10}]
    result = dispatch(
        app,
        "..professional-results.children",
        [("professional-run", "n_clicks", 1), ("professional-source", "value", "yahoo_json")],
        [
            ("professional-holdings", "data", rows),
            ("professional-dates", "start_date", "2024-01-01"),
            ("professional-dates", "end_date", "2024-12-31"),
            ("professional-window", "value", 20),
            ("professional-threshold", "value", 0.9),
            ("professional-decay", "value", 0.94),
            ("professional-refresh", "value", []),
        ],
        changed="professional-run.n_clicks",
    )
    assert "Yahoo Finance via requests/JSON" in result["professional-report-store"]["data"]
    assert (
        len(
            [node for node in walk(result["professional-results"]["children"]) if node.get("type") == "Graph"]
        )
        == 6
    )
    assert result["professional-download-button"]["disabled"] is False
