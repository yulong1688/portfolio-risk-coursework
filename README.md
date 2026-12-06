# Portfolio Risk Analysis — Coursework Edition

A Programming for Data Science final project: public web data → cleaning → SQLite → portfolio analysis → Plotly → Dash.

[Read the executed notebook](https://github.com/yulong1688/portfolio-risk-coursework/blob/main/Portfolio_Risk_Analysis.ipynb) · [Open in Google Colab](https://colab.research.google.com/github/yulong1688/portfolio-risk-coursework/blob/main/Portfolio_Risk_Analysis.ipynb)

## Questions and audiences

How did a selected portfolio perform? How large were its price swings and drawdown? How much movement did its assets share? What changed recently, and what losses follow from assumed shocks?

The personal page explains these questions in everyday English. The professional page shows concise text, selectable model parameters and all available charts. Both use one portfolio form and the same financial functions. Choose Professional Analysis explicitly after the personal report; assets, amounts and dates remain selected.

## Run locally

Open a terminal in this project, with Python 3.11 or newer:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8060/personal or http://127.0.0.1:8060/professional. On macOS/Linux use `.venv/bin/python`. Internet access is needed for downloads and Yahoo requests. Valid file/SQL caches are reused. No personal API key is required.

Type a company name or ticker, click **+ Add**, and continue searching for up to 12 stocks/ETFs. Edit each investment amount and choose historical dates. The source note links to its publisher and shows each selected asset's years and shared bounds. Run the report, then optionally save or download it. Missing assets display **Sorry, we couldn't find that asset.**

Successful analysis does not save automatically. **Save analysis** stores an immutable local snapshot. **Saved reports & comparison** reopens either written report with its original charts, and its dropdown compares two to six saved portfolios immediately from SQLite. Different dates/sources are flagged. All downloads use self-contained HTML: text first, original charts last. There is no account synchronization.

## Exactly two sources

| Source | Requests endpoints | Coverage and access |
|---|---|---|
| Kaggle public snapshot, version 2 | `https://www.kaggle.com/api/v1/datasets/view/jacksoncrow/stock-market-dataset`; `https://www.kaggle.com/api/v1/datasets/download/jacksoncrow/stock-market-dataset/{filename}?datasetVersionNumber=2` | CC0 label; source ends 1 April 2020. Download the catalog and selected CSVs only. |
| Yahoo Finance requests/JSON | `https://query1.finance.yahoo.com/v1/finance/search`; `https://query1.finance.yahoo.com/v8/finance/chart/{symbol}` | Anonymous, unofficial JSON endpoints; actual adjusted daily prices. Can deny or rate-limit access. |

Kaggle is the default reproducible example for 2015–2019. Its publisher identifies Yahoo Finance upstream. `Adj Close` includes splits and cash dividends. The Yahoo example uses 2024–2025 and extracts `chart.result[0].indicators.adjclose[0].adjclose` alongside timestamps. CSV prices are not described as JSON. No yfinance, Mix mode, API-key UI or automatic provider switching remains. See [DATA_SOURCES.md](DATA_SOURCES.md).

Yahoo access success does not establish automated-use permission or guarantee availability. Yahoo data are not labeled CC0. HTTP 401/403/429 stops the request; the project does not rotate identities or retry around access restrictions. Managed Google Colab execution remains unverified.

## Pipeline and database

```mermaid
flowchart LR
  API[Kaggle CSV / Yahoo JSON] --> Requests[requests + HTTP checks]
  Requests --> Clean[pandas cleaning]
  Clean --> SQL[SQLite assets / prices / fetches]
  SQL --> Math[NumPy portfolio calculations]
  Math --> Charts[Plotly line / bar / heatmap]
  Charts --> Dash[Dash personal / professional pages]
  Dash --> Saved[Explicit SQLite report snapshots]
  Saved --> Compare[Reactive report and comparison dropdowns]
```

`assets` has a source-specific primary key. `prices` has an asset/date key, positive prices, a foreign key, provider and price basis. `fetches` records coverage, retrieval time, response hash and cleaning audit. `analysis_history` stores only explicitly saved report snapshots. SQL uses parameters; SELECT/WHERE feed prices to the app, and the notebook demonstrates JOIN/GROUP BY summaries.

The app creates ignored `data/portfolio.db`; the notebook uses separate example databases. [examples/Portfolio_Risk_Demo.db](examples/Portfolio_Risk_Demo.db) contains only reviewed public AAPL/MSFT/SPY data. Personal runtime histories, caches and Yahoo databases are excluded from Git.

## Reading the code

The original statistical methods are retained. Refactoring shares controls and callbacks instead of copying separate personal/professional forms.

| File | Main responsibility |
|---|---|
| `data_sources.py` | Kaggle downloads and Yahoo requests/JSON parsing |
| `risk_core.py` | Cleaning, SQLite, weights, portfolio risk, PCA, volatility and stress |
| `risk_charts.py` | Shared labeled Plotly figures |
| `views.py` | Personal/professional wording and chart arrangement |
| `dashboard.py` | One portfolio form, page navigation and callbacks |
| `report_history.py` / `report_export.py` | Explicit snapshots and complete HTML downloads |
| `app.py` / `assets/style.css` | Server entry point and readable stylesheet |

The notebook contains these implementations in teaching order and runs both real-data examples. Constants and functions use explicit imports; comments explain price handling, model assumptions and save boundaries. [MIGRATION.md](MIGRATION.md) identifies the original project and preserved commit history.

## Methods and checks

Input amounts define constant daily-rebalanced weights. Volatility uses sample standard deviation × √252; maximum drawdown includes initial wealth. PCA standardizes returns. EWMA uses a zero-mean assumption and a 20-return initialization. Recent/prior windows do not overlap. Missing prices are not imputed; an interrupted common sample is shortened and disclosed. Costs, taxes, survivorship bias and absent exchange-calendar checks remain limitations. Stress scenarios are hypothetical.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

Tests use labeled synthetic numerical fixtures, separate from financial examples. [VALIDATION.md](VALIDATION.md) records actual checks; [RUBRIC_CHECKLIST.md](RUBRIC_CHECKLIST.md) maps the official requirements. A public GitHub link shares source and saved outputs, not a permanently running Dash service.

## Working dashboard

![Personal report](docs/images/personal-dashboard.jpg)

![Professional analysis](docs/images/professional-dashboard.jpg)

![Yahoo JSON data through the interface](docs/images/yahoo-json-personal.jpg)

## Presentation stage

The instructor also requires a poster PDF, three presenters with two topics each in ten minutes, Colab/GitHub QR codes, and a group reflection. Those presentation deliverables remain deferred; see [PRESENTATION_GUIDE.md](PRESENTATION_GUIDE.md). Completing the technical pipeline does not complete the poster category.
