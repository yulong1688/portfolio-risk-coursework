"""Numerical fixtures are synthetic unit-test inputs, never financial evidence."""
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
    pca_analysis,
    portfolio_risk,
    run_analysis,
    stress_tests,
    time_risk,
    validate_dates,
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


@pytest.mark.parametrize(
    "ids,amounts",
    [
        ([], []),
        (["A"], [0]),
        (["A"], [-1]),
        (["A"], [np.nan]),
        (["A"], [np.inf]),
        (["A"], ["bad"]),
        (["A", "A"], [1, 2]),
        (["A", "B"], [1]),
        (["A"], [None]),
    ],
)
def test_invalid_allocations(ids, amounts):
    with pytest.raises(UserError):
        allocations(ids, amounts)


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


def test_pca_standardization_and_reconstruction():
    _, returns = toy_prices()
    original = pca_analysis(returns, 0.9)
    scaled = pca_analysis(returns.assign(A=returns.A * 100), 0.9)
    np.testing.assert_allclose(original["table"], scaled["table"], atol=1e-12)
    coefficients = original["coefficients"].values
    np.testing.assert_allclose(coefficients.T @ coefficients, np.eye(2), atol=1e-12)
    assert original["table"]["Explained variance"].sum() == pytest.approx(1)
    assert original["table"]["Cumulative variance"].iloc[original["retained"] - 1] >= 0.9 - 1e-12
    assert pca_analysis(returns, 1)["retained"] == 2
    assert not pca_analysis(returns[["A"]], 0.9)["available"]
    assert not pca_analysis(returns.assign(B=0), 0.9)["available"]


def test_rolling_and_ewma_recursion():
    _, returns = toy_prices()
    daily = returns["A"]
    t = time_risk(daily, 20, 0.94)
    assert t["rolling"].iloc[:19].isna().all()
    assert t["rolling"].iloc[-1] == pytest.approx(np.std(daily.iloc[-20:], ddof=1) * np.sqrt(252))
    variance = np.mean(daily.iloc[:20] ** 2)
    assert t["ewma"].iloc[19] == pytest.approx(np.sqrt(variance * 252))
    for r in daily.iloc[20:]:
        variance = 0.94 * variance + 0.06 * r * r
    assert t["ewma"].iloc[-1] == pytest.approx(np.sqrt(variance * 252))
    assert t["previous"] == pytest.approx(daily.iloc[-146:-20].std(ddof=1) * np.sqrt(252))
    assert time_risk(daily.iloc[:40], 252)["rolling"].isna().all()


def test_no_lookahead_in_ewma():
    _, returns = toy_prices()
    first = time_risk(returns.A)["ewma"]
    changed = returns.A.copy()
    changed.iloc[-1] = 0.9
    second = time_risk(changed)["ewma"]
    pd.testing.assert_series_equal(first.iloc[:-1], second.iloc[:-1])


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


def test_report_matches_results_and_partial_pca(tmp_path):
    store = PriceStore(tmp_path / "x.sqlite")
    store.save_assets([ASSET])
    result = run_analysis(store, FakeClient(), [ASSET["asset_id"]], [1000], "2024-01-01", "2024-12-31")
    assert not result["pca"]["available"]
    assert f"{result['risk']['annual_volatility']:.1%}" in result["report"]
    assert "USD 200.00 loss" in result["report"]
    assert "forecast" in result["report"]


@pytest.mark.parametrize(
    "start,end",
    [("bad", "2025-01-01"), ("2025-02-01", "2024-01-01"), ("2024-01-01", "2099-01-01"), (None, None)],
)
def test_dates(start, end):
    with pytest.raises(UserError):
        validate_dates(start, end)


def test_dash_layout_and_callback_result(tmp_path):
    from dashboard import create_app, render_results

    store = PriceStore(tmp_path / "app.sqlite")
    store.save_assets([ASSET])
    app = create_app(store, {"public": FakeClient(), "yahoo_json": FakeClient()})
    browser = app.server.test_client()
    for endpoint in ["/", "/_dash-layout", "/_dash-dependencies"]:
        assert browser.get(endpoint).status_code == 200
    result = run_analysis(store, FakeClient(), [ASSET["asset_id"]], [1000], "2024-01-01", "2024-12-31")
    assert render_results(result, "personal")
    assert render_results(result, "professional")


def test_multi_asset_full_service_and_all_plotly_views(tmp_path):
    from risk_charts import analysis_figures
    from dashboard import render_results

    other = {**ASSET, "asset_id": "MSFT|XNGS", "symbol": "MSFT", "name": "Microsoft"}
    store = PriceStore(tmp_path / "multi.sqlite")
    store.save_assets([ASSET, other])

    class MultiClient:
        def history(self, asset, start, end):
            prices, _ = toy_prices()
            series = prices.A if asset["symbol"] == "AAPL" else prices.B
            return {"values": [{"datetime": str(d.date()), "close": str(v)} for d, v in series.items()]}

    result = run_analysis(
        store,
        MultiClient(),
        [ASSET["asset_id"], other["asset_id"]],
        [3000, 1000],
        "2024-01-01",
        "2024-12-31",
        window=60,
        threshold=0.95,
        decay=0.97,
        custom={ASSET["asset_id"]: -0.2, other["asset_id"]: 0.1},
    )
    assert result["pca"]["available"]
    assert len(analysis_figures(result)) == 8
    assert result["stress"].iloc[-1]["Loss (USD)"] == pytest.approx(500)
    assert "co-movement score" in result["report"]
    assert render_results(result, "professional") and render_results(result, "personal")


def test_provider_date_boundary_is_filtered_inclusively():
    prices, _ = clean_history(
        {"values": [{"datetime": "2024-12-31", "close": "100"}, {"datetime": "2025-01-01", "close": "101"}]},
        "2024-01-01",
        "2024-12-31",
    )
    assert list(prices.index) == [pd.Timestamp("2024-12-31")]


@pytest.mark.parametrize("tag,wrong_id", [("PUBLIC", "AAPL|YAHOO_JSON"), ("YAHOO_JSON", "AAPL|PUBLIC")])
def test_two_source_namespaces_cannot_share_cached_prices(tmp_path, tag, wrong_id):
    client = FakeClient()
    client.source_tag = tag
    with pytest.raises(UserError, match="reselect"):
        run_analysis(
            PriceStore(tmp_path / "isolated.db"), client, [wrong_id], [1000], "2024-01-01", "2024-12-31"
        )
    assert client.calls == 0
