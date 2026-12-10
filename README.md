# Portfolio Risk Analysis

Explore historical risk, diversification and hypothetical losses for portfolios of US stocks and ETFs.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/yulong1688/portfolio-risk-coursework/blob/main/Portfolio_Risk_Analysis.ipynb)

**[Explore the notebook](Portfolio_Risk_Analysis.ipynb)** · **[Sample database](examples/Portfolio_Risk_Demo.db)** · **[Dependencies](requirements.txt)**

Public financial data flows through requests, pandas/NumPy cleaning, SQLite storage and portfolio calculations into an interactive Plotly/Dash application. A personal view explains the results in everyday language; a professional view adds model parameters and detailed reports. Both share the same portfolio inputs.

![Personal portfolio report with investment controls and four interactive charts](docs/images/personal-dashboard.jpg)

## Questions the dashboard answers

- How did a selected portfolio perform, and how large were its volatility and drawdown?
- How concentrated are its weights, and how much movement do its assets share?
- How has portfolio volatility changed over time?
- What losses follow from a market decline or custom asset shocks?

## Run in Google Colab

1. Click **Open in Colab** above and sign in to Google.
2. Choose **Runtime → Run all**. The first cell installs the required packages.
3. The notebook loads the verified Kaggle historical snapshot, displays its charts and report, and runs the optional Yahoo JSON example. If an external service is unavailable, a readable message replaces that example and the dashboard can still launch.
4. Use the dashboard in the final **Launch the portfolio dashboard** cell.
5. Choose a source, search by company name or ticker, add holdings, enter amounts and select dates. Click **Generate My Report**.
6. Open **Professional Analysis** to retain the portfolio, choose additional parameters and click **Run Analysis**.

Click **Save analysis** to keep a report snapshot, or download a self-contained HTML report. **Saved reports & comparison** reopens saved reports and compares two to six portfolios. Saving is manual.

The live interface needs an active Colab runtime. Saved notebook charts and reports remain readable after the session ends; runtime databases and manually saved portfolios are temporary, so download reports before disconnecting. GitHub displays the source and saved outputs, rather than hosting a permanent Dash service.

<details>
<summary>Optional: open the same notebook in local Jupyter</summary>

Install Python 3.11 or newer, download this repository, and open a terminal in its directory:

```bash
python -m pip install -r requirements.txt jupyterlab
jupyter lab Portfolio_Risk_Analysis.ipynb
```

Choose **Run → Run All Cells**. The final cell starts the inline Dash interface. If your Jupyter environment does not display the Colab chart renderer, set `pio.renderers.default = "notebook_connected"` in the chart setup cell. Google Colab is the primary runtime for this project.

</details>

## Dashboard views

| View | What it shows | Controls |
|---|---|---|
| Personal report | Four charts and a plain-language report covering performance, allocation, changing risk and hypothetical losses | Asset search with recommendations, multiple holdings, amounts, dates and source selection |
| Professional analysis | Written analysis followed by up to eight charts: return, drawdown, allocation, correlation, PCA variance, PCA coefficients, volatility and stress | Shared portfolio inputs, rolling window, PCA threshold, EWMA decay and per-asset shocks |
| Saved reports & comparison | Original reports and chart snapshots, plus a comparison curve and metrics table | Saved-report selection, report audience and two-to-six-portfolio selection |

Search, allocations and available dates respond while inputs are edited. Analysis buttons submit the current portfolio parameters together. Saved-report and comparison dropdowns read SQLite and update their charts immediately. Empty selections and unavailable assets produce readable messages.

<details>
<summary>Professional analysis: report, parameters and charts</summary>

![Professional view with model controls, written analysis and portfolio charts](docs/images/professional-dashboard.jpg)

</details>

<details>
<summary>Saved portfolios: report history and comparison</summary>

![Saved portfolio comparison with a return curve and summary table](docs/images/portfolio-comparison.jpg)

</details>

## Data sources and API endpoints

| Source | Access | Historical coverage |
|---|---|---|
| [Kaggle stock-market dataset](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset), publisher jacksoncrow | Anonymous CSV downloads and a verified copy of version 2; labeled **CC0: Public Domain** by its publisher | Snapshot ends **1 April 2020**; start dates vary by security. Default example: **2015–2019**. |
| [Yahoo Finance](https://finance.yahoo.com/) | Direct requests and nested JSON responses; no personal API key | Availability varies by symbol. Notebook example: **2024–2025**. |

```text
Kaggle selected-file download:
https://www.kaggle.com/api/v1/datasets/download/jacksoncrow/stock-market-dataset/{file}?datasetVersionNumber=2

Yahoo asset search:
https://query1.finance.yahoo.com/v1/finance/search

Yahoo daily prices:
https://query1.finance.yahoo.com/v8/finance/chart/{symbol}
```

Kaggle supplies the catalog and selected CSVs using `Adj Close`; its publisher identifies Yahoo Finance as the upstream source. CSV downloads do not depend on Kaggle's metadata endpoint. The Yahoo adapter extracts timestamps and actual adjusted prices from `chart.result[0].indicators.adjclose[0].adjclose`, converts them to a pandas DataFrame, cleans them and stores them in SQLite. Both sources use prices adjusted for splits and cash dividends. Source links, each asset's available years and their shared date bounds appear in the interface.

Requests use connection/read timeouts and HTTP checks. One retry is allowed for a timeout, connection error or HTTP 500/502/503/504; access denials and rate limits are not retried. Yahoo's endpoints are unofficial and may deny or throttle access. Successful access does not establish automated-use permission or guaranteed availability. Yahoo observations are not labeled CC0.

### Historical snapshot and service interruptions

The [public snapshot](examples/public_snapshot.zip) contains the original Kaggle v2 asset catalog and daily-price CSVs for AAPL, MSFT, NVDA, SPY and QQQ. The notebook verifies the archive's SHA-256 before copying these files into its runtime cache. A fresh Colab session downloads this archive from this repository; a downloaded repository can use the included archive directly. Other assets still use Kaggle's selected-file endpoint. This copy preserves the original source and adjustment basis.

| Bundled asset | Available daily observations |
|---|---|
| AAPL | 12 December 1980–1 April 2020 |
| MSFT | 13 March 1986–1 April 2020 |
| NVDA | 22 January 1999–1 April 2020 |
| SPY | 29 January 1993–1 April 2020 |
| QQQ | 10 March 1999–1 April 2020 |

Pinned Kaggle prices remain reusable without a daily expiry. Yahoo observations use a 24-hour SQLite cache. If a refresh fails, an intact cache covering the requested interval may be reused, with the failure and original retrieval time included in the report. An incomplete cache is rejected. Failed requests do not replace stored prices or clear the last completed report. Sources are kept separate.

External services can still be unavailable. A first download needs network access; an uncached asset cannot be analysed during a source outage. Saved reports and already loaded historical files remain usable within the runtime. No prices are invented or silently replaced by another provider.

## Data pipeline

```mermaid
flowchart TD
    A["Kaggle CSV / Yahoo JSON"] --> B["requests + HTTP checks"]
    B --> C["pandas / NumPy cleaning"]
    C --> D[(SQLite)]
    D --> E["Portfolio calculations"]
    E --> F["Plotly + Dash"]
    F --> G["HTML reports"]
    F -->|Save analysis| H[(Report snapshots)]
    H --> F
```

**Cleaning:** standardize asset identifiers, filter US stocks/ETFs, cast dates and prices, exclude invalid or nonpositive values, drop identical duplicates and reject conflicting duplicate prices. Missing market prices are not imputed. The analysis uses the latest continuous common sample and discloses excluded dates. Portfolio returns and covariance calculations use vectorized pandas/NumPy operations.

**Storage:** source-specific asset IDs keep datasets separate. Prices have an asset/date primary key, a foreign key to asset metadata, positive-price checks, provider and adjustment basis. Fetch records retain response hashes and cleaning audits. The dashboard reads ordered prices using parameterized SQL:

```sql
SELECT date, close
FROM prices
WHERE asset_id = ? AND date BETWEEN ? AND ?
ORDER BY date;
```

| Table | Main fields | Purpose |
|---|---|---|
| `assets` | `asset_id TEXT` primary key; symbol, name, exchange, kind, currency | Security metadata |
| `prices` | `asset_id TEXT`, `date TEXT`, `close REAL`, provider, basis | Cleaned daily prices; composite asset/date key |
| `fetches` | Asset and requested period, retrieval time, response hash, audit JSON | Coverage and cleaning provenance |
| `analysis_history` | ID, name, time, source, dates, snapshot JSON | Runtime-only, manually saved reports and charts |

The supplied [example database](examples/Portfolio_Risk_Demo.db) contains three public assets and **3,774 price rows**, covering 2 January 2015–31 December 2019, with retrieval audits. It includes the three market-data tables; report history is created by the running application. The notebook also shows `JOIN`/`GROUP BY` summaries and the effective common sample.

## Findings from the included example

**Portfolio:** AAPL USD 5,000, MSFT USD 3,000, SPY USD 2,000. **Effective period:** 2 January 2015–31 December 2019; **1,257 daily returns**. Weights are restored daily.

| Measure | Result |
|---|---:|
| Cumulative return | +192.66% |
| Annualised volatility | 19.57% |
| Maximum drawdown | −27.87% |
| PCA components retained at a 90% threshold | 2 of 3 |
| Standardized variance captured | 92.5% |

- The positive cumulative return includes a **27.87% decline from an earlier peak**; the end result does not describe the entire investment path.
- Two principal components capture **92.5%** of standardized return variance, showing substantial shared movement. This is not an attribution of portfolio risk to individual assets.
- A hypothetical parallel 20% decline implies a **USD 2,000 loss** on the USD 10,000 input capital. It is a scenario, not a probability estimate.

Line charts show performance and changing risk, bars show allocations and hypothetical losses, and heatmaps show correlations and PCA coefficients. Series colors, axes, legends and hover details identify the measures and units.

## Repository guide

| File | Contents |
|---|---|
| [Portfolio_Risk_Analysis.ipynb](Portfolio_Risk_Analysis.ipynb) | Complete implementation: setup, API adapters, cleaning, SQLite, risk models, Plotly figures, report snapshots and Dash callbacks; saved analysis outputs |
| [requirements.txt](requirements.txt) | Runtime dependency ranges matching the notebook setup |
| [examples/Portfolio_Risk_Demo.db](examples/Portfolio_Risk_Demo.db) | Public historical sample and retrieval audits |
| [examples/public_snapshot.zip](examples/public_snapshot.zip) | Original Kaggle v2 catalog and five price files for reproducible loading |
| [docs/images](https://github.com/yulong1688/portfolio-risk-coursework/tree/main/docs/images) | Actual dashboard screenshots |

The notebook separates data ingestion, storage, analysis, charts, report handling and interface construction into named sections and reusable functions. Project changes are recorded in the repository's commit history.

## Interpretation limits

The public archive has historical and survivorship limitations. Missing shared market dates can shorten the sample. Returns assume daily rebalancing without trading costs or taxes. PCA is fitted to the selected history; rolling/EWMA estimates and stress scenarios do not forecast future outcomes. The two source examples cover different periods and should not be compared as a test of source quality.
