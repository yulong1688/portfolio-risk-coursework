# Coursework validation

Checks completed locally on 5 December 2026. This edition starts from the original project and retains its analysis functions, financial reports, Plotly charts and explicit report snapshots.

## Code and automated checks

`python -m pytest -q`: **41 passed**. Focused tests cover cleaning, missing-date alignment, weights and compounding, initial-loss drawdown, covariance/volatility, standardized PCA, rolling/EWMA calculations, SQLite persistence/cache and source separation. Yahoo fixtures exercise actual nested adjusted-close fields, invalid payloads and HTTP 401/403/404/429/503 handling. Synthetic fixtures are software tests, not observed market data.

Workspace checks cover the two-source menu, shared portfolio controls, four/eight chart outputs, empty selections and invalid inputs, source resets, explicit saves, repeat-save protection, reopening/comparison without new market requests, and HTML downloads. Dash DataTable gives a future-deprecation warning in the tested version; it currently works.

The runtime Python and separate CSS contain **1,982 physical lines**, including blank lines and comments, compared with **2,985** in the original runtime files: **33.6% fewer**. The executed notebook has **2,069 code-cell lines**, including its self-contained implementation and examples. Supporting modules repeat the implementation for local use; these are two delivery formats, not two separate analysis systems. Comments and descriptive names remain.

AST comparisons confirm that `clean_history`, `allocations`, `align_prices`, `portfolio_risk`, `pca_analysis`, `time_risk`, `stress_tests` and `risk_report` match the original. The chart, history and export functions are also retained. Every implementation definition in the notebook matches its supporting module.

## Real data and SQLite

- The public example uses Kaggle's pinned v2 stock-market dataset, marked CC0 by its publisher. The snapshot ends on 1 April 2020. Dates vary by asset; adjusted close includes splits and dividends. Sources and limitations are documented in `DATA_SOURCES.md` and shown in the interface.
- AAPL/MSFT/SPY for 2015–2019 yield **1,258 price dates per asset, 3,774 SQLite price rows and 1,257 daily returns**, effective 2 January 2015–31 December 2019. USD 5,000/3,000/2,000 produces approximately **192.66% cumulative return, 19.57% annualised volatility and -27.87% maximum drawdown**. PCA retains 2/3 components, explaining about 92.5% of standardized variance.
- The Yahoo example uses direct Python requests and nested JSON adjusted closing prices for 2024–2025. AAPL/MSFT/SPY yield **502 dates per asset, 1,506 SQLite price rows and 501 common daily returns**. The same example weights produce approximately **45.26% cumulative return, 20.79% annualised volatility and -25.94% maximum drawdown**. This is actual price JSON, not metadata substituted for price ingestion.
- The reviewed `examples/Portfolio_Risk_Demo.db` contains only three public assets, 3,774 public prices and fetch audits. It excludes personal report history, Yahoo runtime data and the retired metadata-version table. Integrity and foreign-key checks pass. SELECT/WHERE and JOIN/GROUP BY results appear in the notebook.

## Executed notebook and reports

The saved notebook contains **67 cells, including 34 code cells**, executed sequentially without error outputs. Ten static PNGs accompany interactive Plotly figures. Both real-data sources pass through pandas cleaning, SQLite, risk calculations, reports and figures. Local Dash endpoint and inline notebook launch checks returned HTTP 200. This does not establish execution in a managed Google Colab runtime.

The personal and professional example exports use self-contained HTML with written reports followed by **four and eight charts** respectively. The download callbacks use the same exporter; automated checks inspect their complete HTML content. Plotly is embedded for offline viewing. The browser automation's download-event check did not complete, so a native browser-file download is not claimed as an observed result.

## Browser workflows

Actual searches and additions of AAPL/MSFT/SPY were exercised for both sources. Coverage links and per-asset years were visible. Both personal and professional pages displayed four and eight charts, with the same portfolio inputs carried between pages and advanced parameters shown on the professional page.

The public equal-weight USD 3,000 example returned **174.99%**, with **18.03% annualised volatility and -24.87% drawdown**. It was saved manually as report #1. Increasing AAPL to USD 2,000 (USD 4,000 total) returned **181.32%**, with **19.18% volatility and -27.93% drawdown**, saved as report #2. Reopening #1 in professional mode displayed all eight graphs; selecting both records immediately displayed their SQL-backed comparison curve and table. These test snapshots stay in the ignored local runtime database.

The Yahoo equal-weight 2024–2025 interface run displayed **501 returns, 44.59% cumulative return, 19.10% annualised volatility and -23.67% drawdown**. It also generated all eight professional graphs. README screenshots come from this coursework edition.

## Limits and remaining presentation work

Yahoo's endpoint is unofficial and can deny or throttle access. No API key, retry evasion or silent source substitution is used. Current results do not establish unlimited access, a redistribution licence or permission for every automated use. The default Kaggle snapshot remains the reproducible source.

The managed Colab proxy/runtime and classroom network remain unverified. GitHub shares source and saved outputs; a live Dash app requires a running Python process. Runtime caches and personal histories are ignored by Git.

Survivorship bias, missing shared market dates, daily rebalancing without costs, in-sample PCA and hypothetical stress assumptions remain documented methodological limits. The **poster PDF, author details, presentation and actual group reflection remain deferred**. The implementation covers the technical evidence; it does not complete the five-point presentation category or guarantee a grade.
