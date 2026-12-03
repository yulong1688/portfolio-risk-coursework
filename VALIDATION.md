# Validation record

Development and final verification: 2–3 December 2026. Observed local results are distinguished from live-Colab and personal-key checks.

## Automated checks

`python -m pytest -q`: **58 passed**. Tests cover allocations, weighted compounding, covariance/volatility identity, initial-loss drawdown, standardized PCA invariance/orthonormality, rolling sample variance, independent EWMA recursion without future observations, cleaning/conflicts, common-date alignment, SQLite initialization/reuse/refresh, API errors, source namespaces and report consistency.

Callback checks cover suggestions, multiple additions/removal, retained amounts, graph counts, professional text, per-asset years/date bounds, all four source modes, conditional key visibility, secret clearing/non-persistence, personal-to-professional input transfer and atomic selection/options updates. The Week 13 clickData callback is checked for empty/malformed values, current-snapshot weights, stale identifiers and separation of live IDs from saved views. History checks verify no insertion merely from analysis/preparation, explicit saving, repeat-click protection, snapshot durability, reopening without market requests, and the shared HTML export for both audiences in current and saved reports.

Synthetic fixtures are used only for numerical/software tests, separately from real financial examples. The tested Dash version warns that its current built-in DataTable is deprecated for a future major release; the component works within the bounded dependency range.

## Real sources and database

- Anonymous requests downloaded Kaggle JSON metadata, its catalog and AAPL/MSFT/SPY CSVs without a financial API key. Version 2 is pinned; metadata labels CC0 and identifies Yahoo Finance upstream. Public history ends on **1 April 2020** and the selected adjusted-close basis includes splits and cash dividends.
- Actual raw availability: AAPL starts **12 December 1980**, MSFT **13 March 1986**, SPY **29 January 1993**. Checked samples had no duplicate/invalid dates, missing adjusted closes or nonpositive adjusted closes.
- The 2015–2019 common sample has **1,258 prices per asset, 3,774 SQL price rows and 1,257 daily returns**, effective **2 January 2015–31 December 2019**. Real PCA retains **2 of 3** components at the 90% target, capturing approximately **92.5%** of standardized variance.
- A fresh notebook execution began with **0 SQLite price rows** and created/populated tables automatically. The final saved rerun reports **3,774 existing price rows** and uses their valid cache. Selected CSV disk caches from a prior successful anonymous retrieval may also be reused. The explicit repeat price load adds **0 API calls** and reproduces the first series.
- The notebook's USD 5,000/3,000/2,000 AAPL/MSFT/SPY example has approximately **19.57% annualised volatility, −27.87% maximum drawdown and 192.66% cumulative return**. All four modules use these real observations.
- Optional yfinance search and **252 AAPL price dates in 2024** were retrieved. Real AAPL/MSFT/SPY Mix for 2015–2024 yields **2,515 common returns**, two retained PCA components and 252 overlap observations per source pair. Adjustment-scale factors are approximately 4.1492/1.0590/1.0934. Supplemental observations retain their per-date origins. Tested availability ends on 1 December 2026.
- Twelve Data demo access retrieved AAPL but returned HTTP 401 for MSFT/SPY. A personal key was not provided or validated. A placeholder key tested safe UI replacement only. The default real multi-asset workflow does not need Twelve Data.

## Notebook and artifacts

The notebook contains **63 cells, including 44 code cells**, executed sequentially in a fresh local kernel without error. Financial methods, data-source adapters, SQL, history, export and Dash callbacks are visible in the notebook. It displays real source/audit tables, SQL verification, eight static charts, interpretations, both written reports and numerical assertions. Preparing the example history snapshot is checked not to insert a saved record.

Local inline Dash launch executes and the notebook verifies **HTTP 200** from the running server. The saved notebook HTML is a reading preview, with an inactive iframe replaced by launch guidance. Both report examples now use the same HTML format: personal text followed by four charts and professional text followed by eight charts, with Plotly embedded for offline use. Canonical code/source consistency is checked during artifact inspection. A repeated-browser startup timeout during static PNG export was addressed by reusing one Kaleido Chrome instance with a per-image render limit.

Charts were visually inspected during development and title/legend overlap corrected. Reports use USD labels to avoid accidental math parsing. Real browser rendering is checked separately from successful Python execution.

## Observed browser workflows

- Separate `/personal`, `/professional` and `/history` routes run locally on port 8050. Real search suggestions, successive additions, editable amounts and inline charts were exercised.
- Equal AAPL/MSFT/SPY allocations over 2015–2019 show **18.03% annualised volatility, −24.87% drawdown and 174.99% cumulative return**, distinct from the notebook's 50%/30%/20% allocation. Professional text appears before all **eight** graphs and includes risk, concentration, PCA, volatility dynamics and stress. Personal results use everyday wording, daily swing measures and four graphs.
- A successful analysis initially leaves history empty. Explicit Save analysis clicks saved an equal-weight portfolio and a second run with a higher Apple weight. Opening the first preserved its original USD 3,000 capital, 33.3% weights, both reports and eight professional charts.
- Comparing the two snapshots rendered their original cumulative-return curves and capital/return/volatility/drawdown table, identifying matching source/date ranges. Different-source/period warnings are additionally tested through callbacks.
- Selecting Twelve Data revealed its password input; selecting Mix hid it. The menu exposed all Single/Mix options, published source links and per-asset years. No personal secret was entered in the browser.
- Personal AAPL/MSFT inputs of USD 3,000/1,000, dates 2016–2019 and a portfolio name transferred without reselection. A dropdown timing issue was observed, fixed and retested. Setting the professional rolling window to **30**, visiting the unchanged personal form and returning preserved that setting. Running produced **1,005 real returns** and all eight professional graphs.
- Actual Download report with charts completed, producing a roughly **5 MB** self-contained HTML file with the full written report followed by eight charts. Downloading does not require saving to history.
- After unifying formats, actual browser downloads of a current personal report, a current professional report and a previously saved personal report all produced HTML. File inspection verified four, eight and four original charts respectively, after the written report.
- Clicking AAPL's allocation bar in a real equal-weight AAPL/MSFT analysis displayed **AAPL · Allocation: 50.0% · Input amount: USD 1,000.00**. The callback used the current snapshot and made no new financial-data request.
- Desktop/narrow personal layouts were checked during development; viewport overrides were reset. Professional text and history comparison were checked on desktop.

## Remaining environment checks and limits

1. Local notebook execution and inline launch passed; a live **Google Colab proxy/session was not tested**. Inline/external launch guidance is supplied. Local `python app.py` is tested.
2. Personal Twelve Data entitlement remains unverified; real public multi-asset analysis is complete independently of that optional source.
3. History is saved only explicitly to local SQLite. Unsaved results disappear on reload; Colab runtime deletion removes temporary files unless downloaded or stored persistently. There is no account synchronization/authentication.
4. The user authorized public GitHub sharing on 3 December 2026. GitHub is public source/notebook storage, not permanent application hosting. The local server/notebook kernel must run for the interface to operate. Before publication, reachable Git history was checked for credential patterns and tracked local-data files; none were found.
5. Public data have a historical cutoff and survivorship bias. Yahoo availability/revisions are external. Daily rebalancing excludes fees/taxes; missing dates can shorten the sample; no exchange calendar detects market-wide missing sessions. PCA is in sample; EWMA and stress are descriptive. Twelve Data excludes dividends; public/yfinance adjusted prices include them.
