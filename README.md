# Portfolio Risk Analysis

A Dash application for analysing portfolios of US stocks and ETFs, with personal and professional views.

## Run locally

Use Python 3.11 or newer:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

Open [localhost:8060](http://127.0.0.1:8060/personal). On macOS/Linux, use `.venv/bin/python`.

## Usage

Search by company name or ticker, add up to 12 stocks/ETFs, enter investment amounts and select dates. Available years and source links appear with the selected assets.

The personal page explains the results in everyday language. The professional page retains the portfolio and adds PCA, volatility and stress parameters. Charts appear in both views. Download a self-contained HTML report, or click **Save analysis** to keep a local snapshot. **Saved reports & comparison** reopens reports and compares two to six saved portfolios. Saving is always manual.

## Data

- **[Kaggle stock-market dataset](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset):** default source, pinned to version 2, labeled CC0 by its publisher. The historical snapshot ends on 1 April 2020; start dates vary by asset. Only the catalog and selected CSVs are downloaded.
- **Yahoo Finance:** direct requests to the [search endpoint](https://query1.finance.yahoo.com/v1/finance/search) and `/v8/finance/chart/{symbol}` on `query1.finance.yahoo.com`. Actual adjusted prices are extracted from JSON. No API key is needed. These endpoints are unofficial and may deny or rate-limit access; automated-use permission and future availability are not guaranteed.

Both sources use closing prices adjusted for splits and cash dividends. Missing prices are not filled, and the latest continuous common period is used. Data and report snapshots are stored in SQLite under the ignored `data/` directory. Changing sources does not blend their observations.

Calculations assume constant target weights restored daily, without fees or taxes. PCA is fitted to the selected history; rolling/EWMA measures and stress scenarios describe historical or hypothetical risk.

## Development

`data_sources.py` retrieves data; `risk_core.py` cleans, stores and analyses it. `risk_charts.py` and `views.py` render results. `dashboard.py` handles controls and callbacks; `report_history.py` and `report_export.py` handle saved reports and downloads.

Core calculations, cleaning, SQLite caching and Yahoo JSON/error handling have focused regression tests:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest -q
```

![Personal view](docs/images/personal-dashboard.jpg)

![Professional view](docs/images/professional-dashboard.jpg)
