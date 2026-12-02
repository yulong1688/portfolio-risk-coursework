# Validation record

Execution date: 2 December 2026. This document records observed results and separates local tests from checks requiring personal credentials or a live Colab session.

## Automated numerical and integration checks

`python -m pytest -q`: **36 passed**. Coverage includes positive allocations and rejected malformed inputs; weighted-return arithmetic and compounding; covariance/portfolio volatility identity; initial-loss drawdown; standardized PCA invariance and orthonormal coefficients; rolling-window sample variance; independent EWMA recursion and no use of future observations; cleaning and conflicting duplicates; missing-date alignment; empty SQLite initialization, insertion, reuse and refresh; safe API errors; report/result consistency; date boundaries; Dash routes; and a full two-asset service/Plotly rendering path. Workspace callback tests additionally cover independent routes, automatic search suggestions, two successive asset additions, retained investment amounts, asset removal, 75%/25% weights, graph outputs in both interfaces and PCA coefficients for both selected assets.

The two-asset fixture is synthetic and used solely for software and numerical testing. It is not presented as real portfolio evidence. Dash emits a deprecation warning for its built-in DataTable on the tested version; the current component works, and a future major Dash version may require migration. The supported dependency range is bounded.

## Real financial API and database checks

- Twelve Data symbol search returned actual US Apple matches. Both company-name search and exact ticker search were exercised.
- The public demo key retrieved AAPL daily prices. Requested period: 1 January 2023–31 December 2025 inclusive. The API request uses the following day as its upper bound, followed by an inclusive pandas filter, because the observed provider upper bound excluded the requested final day.
- The executed example contains **752 positive price rows and 751 daily returns**, effective period **3 January 2023–31 December 2025**.
- The initial notebook execution reported **0 price rows** before collection, then created and populated SQL tables automatically. A repeat run reused stored data. The explicit repeated price load added **0 API calls** and matched the initial loaded series.
- The app's separate initially empty SQLite database was populated by the actual browser workflow.
- MSFT and SPY daily requests returned HTTP 401 using the demo key. Search availability does not prove historical-price access. No second provider or fabricated data was introduced to hide that restriction.

## Notebook execution

The updated notebook contains **55 cells, including 36 code cells**. All code cells were executed sequentially in a fresh local Python kernel, with real API data or disclosed cache reuse. Outputs include tables, SQL queries, financial charts, automatic interpretations, a generated report, numerical assertions and both dashboard interfaces. The notebook executes its Dash inline launch and checks the running server over HTTP; saved frames require a live kernel to operate.

The HTML export and all six saved chart images were inspected for presentation. An observed title/legend overlap was repaired and the charts regenerated. Currency in Markdown reports uses the explicit USD prefix to avoid accidental MathJax parsing. The static HTML preview replaces the inactive notebook iframe with a launch explanation; the original notebook retains the actually executed launch output. PCA charts were additionally rendered and visually inspected using the clearly labeled synthetic validation fixture, without claiming real-data PCA access. A successful code run alone was not treated as a visual check.

## Browser workflow

Observed locally at http://127.0.0.1:8050, with separate `/personal` and `/professional` interfaces:

- Empty portfolio produces a friendly validation message.
- Typing **Apple** automatically shows clickable matching suggestions. Clicking **+ Add**, then searching **Microsoft** and adding MSFT, keeps both assets selected. Entering $3,000 for AAPL and $1,000 for MSFT produces $4,000 total and 75%/25% weights.
- The Professional Analysis interface retains both assets and their amounts when a real historical-data request encounters the provider's demo-key restriction. The friendly access message does not silently remove the unsupported stock or substitute a single-asset portfolio.
- Navigation switches between independent professional and personal forms. The professional two-stock portfolio remains present after visiting the personal interface and returning.
- In the personal interface, clicking **Generate My Report** for the entitled AAPL example retrieves real history and renders volatility, drawdown, cumulative return, scenario losses and four interactive Plotly charts directly on the page, before the report text. Successful analysis scrolls to the result area. Narrow and desktop layouts were visually checked.
- Professional multi-asset callback tests return eight graphs, including PCA explained variance and coefficient plots whose asset labels include both AAPL and MSFT. Those calculation inputs are disclosed synthetic fixtures; real multi-stock/PCA evidence still requires the user's personal API key.
- Report and summary values match: approximately **25.6% annualised volatility**, **−33.4% maximum drawdown**, **117.4% cumulative price return** for this AAPL sample. With $1,000 input capital, 5%/10%/20% scenarios show $50/$100/$200 losses and $950/$900/$800 remaining. A −10% custom shock shows $100 loss.
- The report download completed; the downloaded Markdown was read and verified to contain the executed values.
- Desktop and narrow layouts were inspected; chart labels, scenario units and percentage/currency table formats were visible. A temporary desktop test viewport was reset afterward.

## Explicit remaining checks and limitations

1. **Personal-key multi-asset real-data validation:** a personal Twelve Data key with stock/ETF history access is required. Rerun the notebook's AAPL/MSFT/SPY example and browser flow; verify financial PCA, cross-asset correlation and actual ETF entitlement. These provider-dependent checks are not complete.
2. **Live Google Colab launch:** inline launch was executed locally; a live Colab proxy/session was not available in this development run. Use the notebook's documented inline/external launch and verify the frame in Colab. Local `python app.py` is the tested alternative.
3. **Permanent hosting:** no public production deployment was requested or created. The private GitHub repository is version-controlled source storage, not a running application host. The local academic server and notebook kernel must remain running for their interfaces to operate.
4. **Method limits:** price returns exclude cash dividends; daily rebalancing ignores costs; missing-date block selection can shorten the sample; no exchange calendar detects market-wide missing sessions; PCA is in sample; EWMA and stress assumptions are not future-market guarantees.
