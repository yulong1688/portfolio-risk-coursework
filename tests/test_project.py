"""Regression checks for portfolio calculations, price cleaning and SQLite caching."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
import numpy as np
import pandas as pd
from risk_core import (
    PriceStore,
    UserError,
    align_prices,
    allocations,
    clean_history,
    portfolio_risk,
    run_analysis,
    stress_tests,
)


ASSET = {
    "asset_id": "AAPL|XNGS",
    "symbol": "AAPL",
    "name": "Apple Inc",
    "exchange": "NASDAQ",
    "mic": "XNGS",
    "kind": "Common Stock",
    "currency": "USD",
}


def toy_prices(n=180):
    dates = pd.bdate_range("2024-01-01", periods=n + 1)
    # Deterministic synthetic fixture: varying but reproducible, not market data.
    x = np.arange(n)
    returns = pd.DataFrame(
        {"A": 0.001 + 0.01 * np.sin(x), "B": 0.0004 + 0.006 * np.cos(x * 0.7)}, index=dates[1:]
    )
    prices = pd.concat(
        [pd.DataFrame([[100, 100]], index=dates[:1], columns=returns.columns), 100 * (1 + returns).cumprod()]
    )
    return prices, returns


def payload(n=180):
    prices, _ = toy_prices(n)
    return {
        "meta": {"symbol": "AAPL", "currency": "USD", "mic_code": "XNGS"},
        "values": [{"datetime": str(d.date()), "close": str(v)} for d, v in prices["A"].items()],
    }


class FakeClient:
    def __init__(self):
        self.calls = 0

    def history(self, asset, start, end):
        self.calls += 1
        return payload()


def test_amount_weights_and_stress():
    weights, total = allocations(["A", "B"], [3000, 1000])
    np.testing.assert_allclose(weights, [0.75, 0.25])
    assert total == 4000
    table = stress_tests(weights, total, {"A": -0.2, "B": 0.1})
    assert table.iloc[0]["Loss (USD)"] == 200
    assert table.iloc[1]["Loss (USD)"] == 400
    assert table.iloc[2]["Remaining value (USD)"] == 3200
    assert table.iloc[3]["Portfolio return"] == pytest.approx(-0.125)
    assert table.iloc[3]["Loss (USD)"] == pytest.approx(500)


def test_covariance_identity_and_compounding():
    prices, returns = toy_prices()
    weights, _ = allocations(["A", "B"], [3, 1])
    result = portfolio_risk(prices, returns, weights)
    expected = 0.75 * returns["A"] + 0.25 * returns["B"]
    np.testing.assert_allclose(result["daily"], expected)
    assert result["wealth"].iloc[0] == 1
    assert result["wealth"].iloc[-1] == pytest.approx(np.prod(1 + expected))
    assert result["annual_volatility"] == pytest.approx(result["covariance_volatility"])


def test_initial_loss_is_in_drawdown():
    prices = pd.DataFrame({"A": [100, 80, 90]}, index=pd.date_range("2024-01-01", periods=3))
    result = portfolio_risk(prices, prices.pct_change().iloc[1:], pd.Series({"A": 1.0}))
    assert result["max_drawdown"] == pytest.approx(-0.2)


def test_cleaning_rejects_conflict_and_invalid_prices():
    body = {
        "values": [
            {"datetime": "2024-01-01", "close": "100"},
            {"datetime": "2024-01-01", "close": "100"},
            {"datetime": "bad", "close": "2"},
            {"datetime": "2024-01-02", "close": "-1"},
            {"datetime": "2024-01-03", "close": "inf"},
        ]
    }
    series, audit = clean_history(body, "2024-01-01", "2024-12-31")
    assert len(series) == 1 and audit["duplicates"] == 1 and audit["invalid"] == 3
    body["values"].append({"datetime": "2024-01-01", "close": "101"})
    with pytest.raises(UserError, match="Conflicting"):
        clean_history(body, "2024-01-01", "2024-12-31")


def test_missing_interior_selects_unbroken_daily_block():
    prices, _ = toy_prices()
    a = prices.A.copy()
    b = prices.B.copy()
    b.iloc[50] = np.nan
    clean, returns, audit = align_prices([a, b])
    assert clean.index[0] == prices.index[51]
    assert audit["interior_missing_dates"] == 1
    np.testing.assert_allclose(returns.A, clean.A.pct_change().iloc[1:])
    b.iloc[-10] = np.nan
    with pytest.raises(UserError, match="30 consecutive"):
        align_prices([a, b])


def test_sqlite_empty_fetch_cache_refresh_and_assets_update(tmp_path):
    store = PriceStore(tmp_path / "empty.sqlite")
    store.save_assets([ASSET])
    client = FakeClient()
    with store.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM prices").fetchone()[0] == 0
    first, audit = store.load(ASSET, "2024-01-01", "2024-12-31", client)
    assert audit["source"] == "REST API" and client.calls == 1
    second, cached = store.load(ASSET, "2024-01-01", "2024-12-31", client)
    pd.testing.assert_series_equal(first, second, check_freq=False)
    assert client.calls == 1 and cached["source"] == "SQLite cache"
    store.save_assets([ASSET])
    store.load(ASSET, "2024-01-01", "2024-12-31", client, refresh=True)
    assert client.calls == 2
    with store.connect() as c:
        assert c.execute("SELECT COUNT(*) FROM fetches").fetchone()[0] == 1
        assert c.execute("SELECT COUNT(*) FROM prices").fetchone()[0] == 181


@pytest.mark.parametrize("tag,wrong_id", [("PUBLIC", "AAPL|YAHOO_JSON"), ("YAHOO_JSON", "AAPL|PUBLIC")])
def test_two_source_namespaces_cannot_share_cached_prices(tmp_path, tag, wrong_id):
    client = FakeClient()
    client.source_tag = tag
    with pytest.raises(UserError, match="reselect"):
        run_analysis(
            PriceStore(tmp_path / "isolated.db"), client, [wrong_id], [1000], "2024-01-01", "2024-12-31"
        )
    assert client.calls == 0
