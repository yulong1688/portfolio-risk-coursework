# Interactive Portfolio Risk Analysis Platform

Graduate Programming for Data Science final project. The primary deliverable is an English, executable Google Colab notebook; supporting Python files use the same implementation.

This repository is public. Credentials, API caches and local databases are excluded from Git.

Read the complete [model notebook on GitHub](https://github.com/yulong1688/portfolio-risk-final-project/blob/main/Portfolio_Risk_Analysis.ipynb), or [open it in Google Colab](https://colab.research.google.com/github/yulong1688/portfolio-risk-final-project/blob/main/Portfolio_Risk_Analysis.ipynb). Running a managed Colab session requires Google sign-in; live Colab execution remains unverified. GitHub displays the source and saved notebook outputs; the interactive Dash interface needs a running Python process or notebook kernel.

## Scope

US stocks and ETFs, daily adjusted prices, requests/JSON, pandas/NumPy cleaning, SQLite caching, portfolio risk, standardized PCA, rolling/EWMA volatility, hypothetical stress tests, two audience-specific Dash interfaces, manual report history and portfolio comparison.

## Start with the notebook

1. Upload `Portfolio_Risk_Analysis.ipynb` to Google Colab or open it in Jupyter.
2. All retained sources work without API keys. The default is a pinned public historical dataset; yfinance and public-first Mix remain optional.
3. Run all cells in order. The setup cell installs missing required libraries. The notebook displays the implementation, formulas, outputs, interpretations and the live Dash launch.
4. The notebook runs the real AAPL/MSFT/SPY portfolio with $5,000/$3,000/$2,000 allocations over 2015–2019. All four modules, including multi-asset PCA, use the free historical snapshot.

`Portfolio_Risk_Analysis.html` is a saved reading preview with tables and static chart images. A saved HTML export cannot operate the live Dash application; that requires a running Python process or notebook kernel. Colab inline/external launch instructions are supplied, but a live Google Colab session was not tested here.

## Run the dashboard locally

Python 3.11 or newer is recommended. In a terminal opened in this project:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
```

Start with the free public dataset:

```powershell
.venv\Scripts\python.exe app.py
```

Open either interface:

- **Personal Risk Report:** http://127.0.0.1:8050/personal — everyday English, daily swing measures, plain chart labels and monetary loss examples.
- **Professional Analysis:** http://127.0.0.1:8050/professional — concise written analysis, then all eight available charts, multi-asset PCA, rolling/EWMA volatility and stress tables.
- **Saved reports & comparison:** http://127.0.0.1:8050/history — reopen manually saved snapshots and compare two to six portfolios.

The source menu defaults to **Single: public historical dataset**, version 2 of `jacksoncrow/stock-market-dataset`, ending 1 April 2020. It retrieves metadata and selected CSVs using requests and creates SQLite data automatically. Default dates are 2015–2019. Other choices are **Single: Yahoo Finance (requests / JSON)**, **Single: Yahoo Finance (yfinance)** and **Mix: public first + yfinance supplement**. Mix reconciles adjustment scales using overlapping observations before filling uncovered dates. The UI links to source pages, shows available years for each selected asset, and bounds dates by shared coverage. Source changes clear old selections/results. See `PUBLIC_DATA_SOURCES.md` for provenance, licensing and reconciliation details.

Type a company name or ticker. Matching suggestions appear automatically after a short typing pause; click **+ Add**, then keep searching to add more stocks or ETFs, up to 12 assets. Each asset has its own editable investment amount. Total capital and percentage weights update automatically; remove assets using the selector's ×. PCA processes all selected varying assets together, requiring at least two.

Choose dates and click **Generate My Report** or **Run Analysis**. Personal charts precede its plain-English report. The professional page places the written report first and all eight available charts afterward. Successful runs scroll to results. Entering Professional Analysis imports the personal portfolio's source, assets, amounts, dates, name and default parameters; unchanged personal inputs do not repeatedly overwrite professional edits. Rerun after changing or importing inputs.

Both interfaces use **Download report with charts** and the same self-contained HTML format: written analysis first, all original charts at the end, with embedded Plotly for offline use. Personal exports retain plain-English wording and four charts; professional exports retain their concise wording and eight available charts. History downloads use the same format. `Example_Personal_Report.html` and `Example_Professional_Report.html` are the executed real-data examples.

In the current professional result, click a bar in **Portfolio allocation** to display that holding's weight and USD amount. This uses the Week 13 chart-as-input callback pattern; the complete course mapping is in `WEEK_13_CALLBACKS.md`.

After the personal report, choose **Continue to Professional Analysis**, select advanced parameters and click **Run Analysis**. This is an explicit user choice; generating the personal report leaves the personal workspace open.

Analysis is **not automatically saved**. Optionally name the portfolio, then click **Save analysis**. The history page reopens the original reports and charts, shows saved inputs and parameters, and downloads either version without new market requests. Comparison includes capital, dates, source, cumulative return, annualised volatility, maximum drawdown and cumulative-return curves. Differing periods or sources are flagged. Saved history persists in the local SQLite file across app restarts; unsaved results disappear on reload. Colab runtime deletion removes its temporary files unless the database is downloaded or stored persistently. There is no cloud synchronization.

For macOS/Linux, use `.venv/bin/python`. No key configuration is needed.

SQLite creates `data/portfolio.sqlite` automatically when the app starts. No dataset upload or manual SQL operation is needed. A repeated valid historical request uses the 24-hour cache. Select **Refresh cached prices from API** to refresh a selected portfolio. Local databases and the notebook's separate `data/notebook_demo.sqlite` are ignored by Git.

## Methods

Amounts define constant weights in a daily-rebalanced historical illustration. Annualised volatility is sample daily standard deviation × √252; the personal display also expresses daily volatility directly. Maximum drawdown includes the initial wealth baseline. PCA standardizes asset returns; EWMA is zero-mean and initialized over 20 returns. Recent/prior comparison windows are 20 and 126 nonoverlapping sessions. Public/yfinance adjusted prices account for splits and cash dividends. Fees and taxes are excluded. Every result records its source and basis.

## Validation and presentation

```powershell
.venv\Scripts\python.exe -m pytest -q
```

`VALIDATION.md` records actual local execution, numerical tests, API access, UI checks and remaining limitations. Numerical tests use clearly labeled synthetic fixtures, not fabricated financial evidence. `PRESENTATION_GUIDE.md` provides a classroom walkthrough aligned to the supplied Unit 15 outline.

The notebook includes an automatically generated example risk report and real financial outputs. The platform is for educational analysis, without investment recommendations or price predictions. It is not permanently hosted and has no authentication; the default local server is intended for an individual academic demonstration.

## Data access

Default public data and real multi-asset PCA were tested without a financial API key. yfinance search and AAPL history were also tested.

No retained source requires a personal key. A live Google Colab proxy launch remains a separate unverified environment check.


## Research questions and API pipeline

How have portfolio returns, drawdown and volatility varied? How much standardized co-movement do the selected assets share? Has recent volatility changed? What losses follow from explicitly assumed shocks?

Default Python requests endpoints, with status checks and readable errors:

- Nested JSON metadata: `https://www.kaggle.com/api/v1/datasets/view/jacksoncrow/stock-market-dataset`. Flatten, type and deduplicate the real `versions` array, then persist it in SQLite `dataset_versions`.
- CSV download: `https://www.kaggle.com/api/v1/datasets/download/jacksoncrow/stock-market-dataset/{filename}?datasetVersionNumber=2`. Download only `symbols_valid_meta.csv` and selected `stocks/{symbol}.csv` / `etfs/{symbol}.csv` files.

**Data flow:** requests -> nested JSON metadata / selected CSV observations -> pandas cleaning -> SQLite -> parameterized SQL -> NumPy risk calculations -> Plotly -> Dash callbacks. Price observations arrive as CSV; they are not misrepresented as a JSON price API. The Yahoo requests/JSON adapter parses actual adjusted daily prices from the nested chart response; yfinance remains a separate optional adapter.

The reviewed `examples/Portfolio_Risk_Demo.db` contains public AAPL/MSFT/SPY example data only. Runtime databases and personal saved reports under `data/` remain ignored.

## Working dashboard screenshots

![Personal interface with real public-data results](docs/images/personal-dashboard.jpg)

![Professional analysis and model controls](docs/images/professional-dashboard.jpg)

See [RUBRIC_CHECKLIST.md](RUBRIC_CHECKLIST.md) for the official requirements and remaining submission items. Public GitHub storage does not host a continuously running Dash server.


## Direct JSON prices

Select **Single: Yahoo Finance (requests / JSON)**, search by company name or ticker, add assets and run either report. This option uses Python requests directly, without yfinance or an API key:

- Search: `https://query1.finance.yahoo.com/v1/finance/search`
- Daily prices: `https://query1.finance.yahoo.com/v8/finance/chart/{symbol}`
- Price field: `chart.result[0].indicators.adjclose[0].adjclose`, aligned to the returned timestamps in the exchange timezone.

The notebook includes a complete AAPL/MSFT/SPY JSON-price example for 2024-2025: real API response, pandas cleaning, SQLite persistence/querying, all four analysis modules and charts. This financial-data pipeline is separate from the public dataset's JSON version metadata. Sources have distinct identifiers and their observations are not silently mixed. The distributed example database still contains only the reviewed public snapshot.

Yahoo's interfaces are unofficial and may deny or limit requests. HTTP 429 stops the request; no retry loop, identity rotation or hidden provider fallback is used. A successful response does not establish automated-use permission, guaranteed availability or a CC0 license. Google Colab execution remains unverified.

![Personal report generated from actual JSON prices](docs/images/yahoo-json-personal.jpg)

## Reading the code

Read the modules in this order. Each has one main responsibility; both audiences reuse the same calculations.

| File | Responsibility |
|---|---|
| `data_sources.py` | Search assets and retrieve public CSV or Yahoo adjusted prices. Start with `YahooRequestsClient.get`, `search` and `history` for the requests workflow. |
| `risk_core.py` | Clean observations, manage SQLite, align prices and run the four analysis modules through `run_analysis`. |
| `risk_charts.py` | Turn completed analysis results into Plotly figures. |
| `dashboard.py` | Arrange controls and connect user actions to the shared analysis functions. The stylesheet is expanded into readable rules. |
| `report_history.py` | Prepare snapshots and save only after an explicit Save action. |
| `report_export.py` | Export the same report and original charts as self-contained HTML. |
| `app.py` | Start the local Dash server. |

The notebook shows the same implementation in sequential sections. Project modules use explicit imports, consistent indentation and descriptive function names, with short explanations for the main cleaning and statistical steps. Tests live in `tests/`; numerical fixtures are clearly separated from actual financial observations.
