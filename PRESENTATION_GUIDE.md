# Final project presentation walkthrough

The official rubric requires a three-person, ten-minute presentation, with two slides or topics per member. Submit the notebook and a separate digital poster PDF. This walkthrough is not the poster.

1. **Problem and audiences.** Explain that users build a portfolio once, then choose either professional controls or an automatic plain-English risk report.
2. **Pipeline.** Trace one selected asset from `requests.get` and JSON through coercion, duplicate checks, SQLite insertion and SQL retrieval to daily returns and a Plotly chart.
3. **Portfolio assumptions.** Define positive input amounts, target weights and daily rebalancing. Public/yfinance adjusted closes include splits and dividends. Costs and taxes are excluded.
4. **Risk evidence.** Show cumulative return, volatility and drawdown. Explain why initial wealth is included in drawdown and reconcile sample-return volatility with the covariance calculation.
5. **PCA and time variation.** With the default public dataset and multiple assets, show explained variance, retained component count and coefficients. Explain standardization and arbitrary signs. Show rolling and EWMA volatility and the nonoverlapping recent/prior comparison. If only one asset is selected, show PCA's unavailable state rather than claiming a financial result.
6. **Reports and saved comparisons.** Generate personal explanations, choose Continue to Professional Analysis, select advanced parameters and run. Show the professional written analysis followed by eight charts and download the complete HTML. Manually save two allocations, then reopen and compare their original reports. Disclose differences in dates or sources.
7. **Reproducibility and testing.** Show the executed notebook, initial database count, SQL summary, cache-hit evidence and test results. Explain restricted source coverage, optional live access, local-versus-Colab validation and the educational purpose.

## Suggested live demonstration

- Start with an empty `data/portfolio.sqlite` in a fresh copy of the project.
- Type Apple or AAPL, click **+ Add** on a matching suggestion, enter an amount and use the public 2015–2019 date range. Add multiple assets by continuing to search and clicking **+ Add** for each one.
- Edit the amount and observe updated weights and total before running again.
- In Personal Risk Report, click Generate My Report and inspect its charts and explanations. Choose Continue to Professional Analysis; assets, amounts, dates and source are inherited. Change the rolling window and a custom shock, then run.
- Inspect the professional report followed by all available charts; download the complete HTML. Click Save analysis explicitly, change weights and save another run, then reopen and compare both.
- Click a professional Portfolio allocation bar to display the selected symbol, weight and input amount. Explain the Week 13 `clickData` Input and snapshot State. Both personal and professional current/history downloads use the same HTML format.
- Use the default public source to add AAPL/MSFT/SPY with $5,000/$3,000/$2,000 amounts and demonstrate actual multi-asset PCA, correlation and risk outputs. Show the source link and available years. Explain the 1 April 2020 cutoff and Single/Mix choices. All retained sources work without a key.
- Try an empty portfolio or invalid amount and show the friendly validation message.

Do not describe the saved HTML notebook as a permanently running dashboard. The live Dash interface needs a running Python process or notebook kernel.


## Six topics in ten minutes

| Presenter | Two topics | Time |
|---|---|---|
| Member 1 | Problem and audiences; public API/source coverage | 3 minutes |
| Member 2 | Cleaning and SQLite verification; chart findings | 3 minutes |
| Member 3 | Live controls/callbacks; assumptions and reproducibility | 4 minutes |

Show the real nested JSON versions, normalized DataFrame and SQL query. Explain that price observations are downloaded as CSV. Demonstrate the saved-report and comparison dropdowns updating charts immediately from SQLite. The poster needs actual author names, Colab/GitHub QR codes, a pipeline/schema diagram, 2-3 supported chart takeaways and live interface screenshots. Complete the actual group reflection separately.
