# Validation record

Local verification completed on 3 December 2026. Results below describe actual checks, with environment limits stated separately.

## Automated checks

`python -m pytest -q`: **68 passed**. Tests cover portfolio weights and compounding, initial-loss drawdown, covariance/volatility identity, PCA scaling and orthonormality, rolling/EWMA calculations, missing-date alignment, SQLite initialization/cache/refresh, separate source namespaces, reports and callbacks.

Public API checks cover HTTP failures, timeouts, invalid JSON and rejection of private metadata. Nested JSON version records are typed, cleaned, deduplicated, persisted and queried with SQL. A Mix regression verifies that supplemental metadata does not block Yahoo-only results during a public-source outage.

Workspace checks cover suggestions, multiple assets, retained amounts, source changes, dates/coverage, personal-to-professional transfer, four/eight charts, empty selections and allocation clickData. History checks verify explicit saving, repeat-click protection, durable snapshots, reopening without market requests, comparison and shared HTML downloads. No key fields or keyed providers remain.

Test fixtures are synthetic software inputs and are not presented as market observations. The bounded Dash version warns that built-in DataTable is deprecated for a future release; the tested component still works.

## Public data and SQL

- A fresh anonymous Kaggle REST metadata request returned **HTTP 200**, public access, **CC0: Public Domain**, current version **2** and **two nested version records**. No Authorization or Cookie header was sent.
- Previously retrieved public catalog and selected AAPL/MSFT/SPY CSVs are reused from disk. The source ends on **1 April 2020**; start dates differ by security. Adj Close includes splits and cash dividends.
- The real 2015–2019 sample contains **1,258 price dates per asset, 3,774 SQL price rows and 1,257 daily returns**, effective **2 January 2015–31 December 2019**. No prices are imputed.
- The notebook's USD 5,000/3,000/2,000 allocation produces approximately **19.57% annualised volatility, -27.87% maximum drawdown and 192.66% cumulative return**. PCA retains **2/3 components**, capturing approximately **92.5%** of standardized variance.
- A reviewed `examples/Portfolio_Risk_Demo.db` includes three public assets, 3,774 prices, fetch audits and two metadata-version rows. It contains no personal report-history table. SQLite integrity and foreign-key checks pass.
- Optional yfinance search/AAPL history and real AAPL/MSFT/SPY Mix were tested during development. Yahoo availability and revisions remain external; these sources are retained as explicit choices.

## Notebook and browser

The notebook executes **67 cells, including 46 code cells**, with no error outputs. It includes ten static PNG charts and matching interactive figures, full source implementation, SQL tables, interpretation and a local inline Dash launch with HTTP 200. Canonical code consistency is checked against the supporting modules.

Current personal and professional exports use self-contained HTML with written analysis followed by four and eight charts respectively. Saved-history downloads use the same format. Plotly is embedded for offline report viewing.

The public-only interface was exercised with actual AAPL/MSFT/SPY searches and additions. Per-asset years and source attribution appear, personal inputs transfer to professional analysis, and the professional result displays all eight charts. The equal-weight UI example has **18.03% annualised volatility, -24.87% drawdown and 174.99% cumulative return**, distinct from the notebook's weights.

A chart sizing issue affecting the allocation/correlation row was corrected with explicit graph heights. All eight professional charts were observed at **390 pixels** in the browser. Clicking AAPL displayed **33.3% allocation and USD 1,000.00** from the active snapshot. The README includes screenshots of the working interfaces.

## Limits and deferred work

- The actual managed Google Colab runtime/proxy and classroom network remain unverified. Local notebook execution does not establish those results.
- Dash requires a running Python process. Public GitHub shares the source and saved notebook outputs; it is not permanent live hosting.
- Runtime databases and personal saved reports remain local and ignored by Git. Only the reviewed public example is distributed.
- Historical coverage, survivorship bias, daily rebalancing without costs, sample instability, missing exchange-calendar checks and hypothetical stress assumptions remain documented limitations.
- Poster author details, poster PDF and team reflection are deferred. They are separate from this project implementation pass.


## Direct JSON and readability verification

- The new nested-JSON adapter is tested for adjusted-close selection, currency/shape mismatches, foreign-listing filtering, ETF support, SQL/risk integration and the existing workspace callback. HTTP 401/403/404/429/503 cases stop after one request.
- Actual AAPL/MSFT/SPY JSON prices for 2024-2025 produced 502 dates each, 1,506 SQL rows and 501 common returns. The USD 5,000/3,000/2,000 example produced 45.26% cumulative return, 20.79% annualised volatility and -25.94% maximum drawdown. PCA retained 2/3 components, capturing about 92.7% of standardized variance.
- In the browser, direct JSON search suggested Microsoft, Apple and SPY, displayed individual coverage, generated four personal charts, transferred the portfolio and generated all eight professional charts. The equal-weight 2023-2025 UI run contained 751 returns, with 18.37% annualised volatility, -23.67% drawdown and 108.30% cumulative return.
- The original yfinance issue was reproduced as a network connection failure in the restricted development process. After restarting with normal network access, MSFT search, coverage, historical data and a four-chart personal report completed in the browser.
- All project Python sources and tests were formatted consistently, notebook code cells use the same style, wildcard imports were removed and brief explanations were added to the core workflow. These changes preserve the existing modules and shared calculations. The complete test suite and notebook were rerun after dependency cleanup.
