# Course alignment and development decisions

The supplied materials were inspected before implementation on 2 December 2026. Lecture PDFs were extracted with Poppler; tutorial notebook Markdown and Python cells were inspected. Duplicate copies of the arXiv tutorial and Week 8 practice notebooks have identical SHA-256 digests; they were treated as duplicate sources.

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
| Unit 15 screenshot | One end-to-end pipeline, database verification, secure version control, working dashboard and a presentation walkthrough |

PCA, finance formulas and EWMA are project-specific extensions rather than claims that those methods appeared in the supplied introductory tutorials. No separate grading rubric, presentation duration, repository submission rule or hosting provider was supplied. The Unit 15 screenshot mentions final project presentations and deployment but does not specify a public hosting requirement. The delivered app runs locally and includes Colab launch instructions; it is not claimed to be a permanently hosted public service.

## Provider choice

Use Twelve Data only: symbol search and daily JSON time series meet the required workflow without a second provider. Prices explicitly use `adjust=splits`; dividends are excluded, so this is price-return analysis rather than total-return analysis. The cache preserves provider and basis and replaces asset history upon refresh to avoid mixing adjustment vintages.

On the development date the public `demo` key returned AAPL history and US asset search results but rejected MSFT and SPY with HTTP 401. A user key and its actual plan entitlements are required to verify arbitrary multi-asset portfolios and ETF history. This restriction is not hidden by synthetic financial examples or an additional data provider.

Provider references checked on 2 December 2026:

- [Twelve Data symbol search](https://twelvedata.com/docs/discovery/symbol-search)
- [Twelve Data time series](https://twelvedata.com/docs/market-data/time-series)
- [Twelve Data pricing](https://twelvedata.com/pricing): Basic has a daily credit cap; actual plan limits and entitlements apply.
- [Alpha Vantage documentation](https://www.alphavantage.co/documentation/) and [support](https://www.alphavantage.co/support/): considered but not integrated; daily adjusted history is a premium endpoint and standard free volume is limited.
- [Dash in Jupyter](https://dash.plotly.com/dash-in-jupyter): use `app.run(jupyter_mode='inline')` or `'external'`. The Week 12 page 18 suggestion of `'tab'` in Colab conflicts with current official documentation; `'tab'` and `'jupyterlab'` are unsupported there.

## Statistical design

Amounts define constant target weights in a daily-rebalanced illustration; no prediction or optimization is performed. A baseline wealth of one is included before the first return so an initial loss is not omitted from maximum drawdown. Standard deviations use `ddof=1`; annualisation assumes 252 trading days. The sample covariance identity independently checks portfolio volatility.

Across assets, dates are joined without filling prices. After trimming unequal endpoints, an interior missing observation causes selection of the latest uninterrupted common block; the effective period and exclusion count are disclosed. This avoids treating a multi-session price change as a one-day return, but a short remaining block can make analysis unavailable. Entirely missing market-wide dates cannot be identified without a separate exchange calendar, which is a documented limitation.

PCA standardizes each varying return series, reports eigenvector coefficients and retains the smallest component count reaching the selected threshold. Coefficient signs are arbitrary; no economic labels or portfolio-risk-contribution claims are assigned.

EWMA uses zero-mean squared returns, initialized from the first 20 returns, with subsequent updates incorporating the return observed on each chart date. It estimates next-session volatility as of that date. The recent comparison uses the latest 20 versus the preceding 126 nonoverlapping returns, and is descriptive rather than a significance test.
