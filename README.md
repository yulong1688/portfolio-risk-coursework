# Interactive Portfolio Risk Analysis Platform

Graduate Programming for Data Science final project. The primary deliverable is an English, executable Google Colab notebook; supporting Python files use the same implementation.

This repository is private. Credentials, API caches and local databases are excluded from Git.

## Scope

US stocks and ETFs, daily split-adjusted prices, requests/JSON, pandas/NumPy cleaning, SQLite caching, portfolio risk, standardized PCA, rolling/EWMA volatility, hypothetical stress tests, and two independent Dash interfaces backed by the same data and statistical functions.

## Start with the notebook

1. Upload `Portfolio_Risk_Analysis.ipynb` to Google Colab or open it in Jupyter.
2. In Colab Secrets, add `TWELVE_DATA_API_KEY` and enable notebook access. Locally, set that environment variable. Never place a key in a saved cell or output.
3. Run all cells in order. The setup cell installs missing required libraries. The notebook displays the implementation, formulas, outputs, interpretations and the live Dash launch.
4. With no personal key, the notebook explicitly runs the real AAPL demo; financial PCA is unavailable. With a personal key it defaults to AAPL/MSFT/SPY with $5,000/$3,000/$2,000 allocations, subject to actual plan entitlement.

`Portfolio_Risk_Analysis.html` is a saved reading preview with tables and static chart images. A saved HTML export cannot operate the live Dash application; that requires a running Python process or notebook kernel. Colab inline/external launch instructions are supplied, but a live Google Colab session was not tested here.

## Run the dashboard locally

Python 3.11 or newer is recommended. In a terminal opened in this project:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
```

Configure `TWELVE_DATA_API_KEY` in the operating system environment or use a hidden prompt in the current PowerShell session:

```powershell
$riskApiSecret = Read-Host 'Twelve Data API key' -AsSecureString
$env:TWELVE_DATA_API_KEY = [System.Net.NetworkCredential]::new('', $riskApiSecret).Password
.venv\Scripts\python.exe app.py
```

Open either interface:

- **Personal Risk Report:** http://127.0.0.1:8050/personal — simplified inputs, inline risk charts and an automatic English report.
- **Professional Analysis:** http://127.0.0.1:8050/professional — portfolio charts, multi-asset PCA, rolling/EWMA volatility and asset-level stress controls.

Type a company name or ticker. Matching suggestions appear automatically after a short typing pause; click **+ Add**, then keep searching to add more stocks or ETFs, up to 12 assets. Each asset has its own editable investment amount. Total capital and percentage weights update automatically; remove assets using the selector's ×. PCA processes all selected varying assets together, requiring at least two.

Choose dates and click **Generate My Report** or **Run Analysis**. Interactive charts appear directly on the same page, before the personal report's longer text, and successful runs scroll to the results. Each interface retains its own portfolio and results when using the navigation links. Both share the SQLite cache and calculation functions. Rerun after changing inputs. The generated report can also be downloaded as Markdown.

For macOS/Linux, use `.venv/bin/python` and configure the same environment variable. The `.env.example` file documents the variable; the app deliberately does not read `.env` automatically.

SQLite creates `data/portfolio.sqlite` automatically when the app starts. No dataset upload or manual SQL operation is needed. A repeated valid historical request uses the 24-hour cache. Select **Refresh cached prices from API** to refresh a selected portfolio. Local databases and the notebook's separate `data/notebook_demo.sqlite` are ignored by Git.

## Methods

Amounts define constant weights in a daily-rebalanced historical illustration. Volatility uses sample daily standard deviation × √252; maximum drawdown includes the initial wealth baseline. PCA standardizes asset returns and labels explained variance accurately. EWMA is zero-mean, initialized over 20 returns. The report compares the latest 20 returns with the preceding 126. Stress scenarios apply simultaneous shocks to user-entered capital. Split-adjusted prices exclude cash dividends, fees and taxes. See the notebook and `COURSE_ALIGNMENT.md` for formulas and assumptions.

## Validation and presentation

```powershell
.venv\Scripts\python.exe -m pytest -q
```

`VALIDATION.md` records actual local execution, numerical tests, API access, UI checks and remaining limitations. Numerical tests use clearly labeled synthetic fixtures, not fabricated financial evidence. `PRESENTATION_GUIDE.md` provides a classroom walkthrough aligned to the supplied Unit 15 outline.

The notebook includes an automatically generated example risk report and real financial outputs. The platform is for educational analysis, without investment recommendations or price predictions. It is not permanently hosted and has no authentication; the default local server is intended for an individual academic demonstration.

## Current access

Twelve Data's public demonstration key returned actual AAPL daily history. Arbitrary symbols require a personal key; the demo key rejected MSFT and SPY. No personal key is included.

The multi-asset real-data/PCA demonstration and ETF historical entitlement remain pending a personal key. Do not interpret successful synthetic numerical tests as verification of these provider-dependent cases.
