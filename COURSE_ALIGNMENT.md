# Course alignment and development decisions

The initial materials were inspected before implementation on 2 December 2026. The additional Week 13 callback lecture was supplied and reviewed on 3 December. Lecture PDFs were extracted with Poppler; tutorial notebook Markdown and Python cells were inspected. Duplicate copies of the arXiv tutorial and Week 8 practice notebooks have identical SHA-256 digests; they were treated as duplicate sources.

| Course material | Application in this project |
|---|---|
| Week 1: Python and Google Colab | Sequential notebook cells, readable imports, Colab setup and Secrets |
| Week 2: control flow and loops | Validation, API error handling, deterministic conditional report templates |
| Week 3: collections and tutorial | Asset dictionaries, selected-asset lists, unique listing identifiers |
| Week 4: reusable code, Git and GitHub; tutorial | Small functions, local commits, private remote checkpoints, ignored secrets |
| Week 6: APIs and JSON; REST and arXiv tutorials | `requests.get`, parameters, HTTP status checks, JSON parsing, bounded requests |
| Week 7: NumPy; both tutorial variants | Vectorized weighted returns, covariance calculations, scenario arithmetic |
| Week 8: pandas; tutorial and practice files | Coerced dates/numbers, missing-value checks, duplicates, sorting, aligned DataFrames |
| Week 9: SQLite and SQL | Visible schema, parameterized inserts, filtered retrieval and SQL verification |
| Week 11: visualization; tutorial | Purposeful time series, comparisons and correlation heatmaps |
| Week 12: Plotly and Dash | Python component tree, dropdowns, date range, editable inputs and callbacks |
| Week 13: Dash callbacks | Decorators, several inputs/outputs, buttons with State, chained callbacks, empty-value handling, and professional allocation-chart clickData; see `WEEK_13_CALLBACKS.md` |
| Unit 15 screenshot | One end-to-end pipeline, database verification, secure version control, working dashboard and a presentation walkthrough |

PCA, finance formulas and EWMA are project-specific extensions rather than claims that those methods appeared in the supplied introductory tutorials. No separate grading rubric, presentation duration, repository submission rule or hosting provider was supplied. The Unit 15 screenshot mentions final project presentations and deployment but does not specify a public hosting requirement. The delivered app runs locally and includes Colab launch instructions; it is not claimed to be a permanently hosted public service.

## Data source decision

The user's revised requirement prioritizes freely accessible historical public data and keeps yfinance/API-key options. The default is the original `jacksoncrow/stock-market-dataset` on Kaggle, pinned to version 2, ending 1 April 2020 and labeled CC0. Its catalog and per-security CSVs support name/ticker search, stocks and ETFs, and reproducible multi-asset analysis without paid subscriptions or financial API credentials. No second public dataset is necessary. The app uses requests for JSON source metadata and selected CSV downloads, then pandas/NumPy and SQLite as taught.

The user-named AlanWangyl repository contains a README and a yfinance downloader notebook, rather than the advertised CSV database. Its README points to the selected Kaggle original. The user-named Boris Marjanovic dataset is a valid CC0 alternative but ends in 2017 and is unnecessary for the selected 2015–2019 example. Details, exact URLs and actual download checks are recorded in `PUBLIC_DATA_SOURCES.md`.

Public data and optional yfinance use adjusted closes accounting for splits and cash dividends. Optional Twelve Data remains a requests/JSON source with `adjust=splits` (dividends excluded). The interface includes a password field to change that optional key for the running server; it does not save or return the key. Source-specific identifiers, per-price provider/basis columns, and a source-change reset prevent cache mixing. Optional live sources are explicit choices rather than silent fallbacks.

The personal interface uses plain English, daily price-swing measures and monetary scenarios. Its report offers an explicit Continue to Professional Analysis choice. The professional interface inherits the portfolio inputs, lets the user choose advanced parameters and requires Run Analysis. Its concise written report precedes all eight available charts; the downloadable HTML embeds both. Both modes use the same analysis functions. Scientific formulas and implementation explanations remain visible in the notebook.

Report history is a user-requested SQLite extension: Save analysis explicitly stores a snapshot; successful analysis alone never inserts a history record. Users can reopen both reports and their original charts or compare two to six saved portfolios. Date/source differences are disclosed. Local history databases are excluded from Git. Twelve Data's key field appears only when that source is selected in the active workspace. Mix is an explicit public-first/yfinance choice with an overlap and adjustment-scale check; the default remains one pinned public dataset.

References checked on 2 December 2026 include the linked source cards, yfinance documentation, and [Dash in Jupyter](https://dash.plotly.com/dash-in-jupyter). Use `app.run(jupyter_mode='inline')` or `'external'`; the Week 12 page 18 suggestion of `'tab'` conflicts with current Dash documentation for Colab. A live Colab proxy session is not claimed as tested.

## Statistical design

Amounts define constant target weights in a daily-rebalanced illustration; no prediction or optimization is performed. A baseline wealth of one is included before the first return so an initial loss is not omitted from maximum drawdown. Standard deviations use `ddof=1`; annualisation assumes 252 trading days. The sample covariance identity independently checks portfolio volatility.

Across assets, dates are joined without filling prices. After trimming unequal endpoints, an interior missing observation causes selection of the latest uninterrupted common block; the effective period and exclusion count are disclosed. This avoids treating a multi-session price change as a one-day return, but a short remaining block can make analysis unavailable. Entirely missing market-wide dates cannot be identified without a separate exchange calendar, which is a documented limitation.

PCA standardizes each varying return series, reports eigenvector coefficients and retains the smallest component count reaching the selected threshold. Coefficient signs are arbitrary; no economic labels or portfolio-risk-contribution claims are assigned.

EWMA uses zero-mean squared returns, initialized from the first 20 returns, with subsequent updates incorporating the return observed on each chart date. It estimates next-session volatility as of that date. The recent comparison uses the latest 20 versus the preceding 126 nonoverlapping returns, and is descriptive rather than a significance test.
