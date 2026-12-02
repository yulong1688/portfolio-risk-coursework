# Final project presentation walkthrough

The Unit 15 outline mentions final project presentations but supplies no duration or slide template. This is a concise speaking and demonstration guide rather than an invented course requirement.

1. **Problem and audiences.** Explain that users build a portfolio once, then choose either professional controls or an automatic plain-English risk report.
2. **Pipeline.** Trace one selected asset from `requests.get` and JSON through coercion, duplicate checks, SQLite insertion and SQL retrieval to daily returns and a Plotly chart.
3. **Portfolio assumptions.** Define positive input amounts, target weights, daily rebalancing, split-adjusted price returns and exclusion of cash dividends and trading costs.
4. **Risk evidence.** Show cumulative return, volatility and drawdown. Explain why initial wealth is included in drawdown and reconcile sample-return volatility with the covariance calculation.
5. **PCA and time variation.** With an entitled personal key and multiple assets, show explained variance, retained component count and coefficients. Explain standardization and arbitrary signs. Show rolling and EWMA volatility and the nonoverlapping recent/prior comparison. With only the public demo key, explicitly show PCA's unavailable state rather than claiming a financial result.
6. **Scenarios and personal report.** Show the 5%, 10% and 20% shocks, one custom asset shock, monetary loss and remaining value. Open the separate Personal Risk Report interface and generate its inline charts and four report answers. Explain that each workspace preserves its own portfolio and results during navigation, using shared calculation functions and database access.
7. **Reproducibility and testing.** Show the executed notebook, initial database count, SQL summary, cache-hit evidence and test results. Explain restricted API access, local-versus-Colab validation and the educational purpose.

## Suggested live demonstration

- Start with an empty `data/portfolio.sqlite` in a fresh copy of the project.
- Type Apple or AAPL, click **+ Add** on a matching suggestion, enter $10,000 and run the default date range. Add multiple assets by continuing to search and clicking **+ Add** for each one.
- Edit the amount and observe updated weights and total before running again.
- In Professional Analysis, change the rolling window and enter a custom shock, then run.
- In the separate Personal Risk Report interface, build its portfolio, click **Generate My Report**, inspect the charts shown directly above the report, and download the generated report.
- With a configured personal key, add MSFT and SPY with $5,000/$3,000/$2,000 amounts, verify actual price entitlement, then demonstrate PCA and correlation. This multi-asset step is pending personal-key access in the recorded development run.
- Try an empty portfolio or invalid amount and show the friendly validation message.

Do not describe the saved HTML notebook as a permanently running dashboard. The live Dash interface needs a running Python process or notebook kernel.
