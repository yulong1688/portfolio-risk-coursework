# Week 13: Dash callback implementation

The supplied 45-page Week 13 lecture was reviewed on 3 December 2026. Its core callback techniques were already used by the application. The chart-click technique from page 44 is now applied to the professional allocation chart.

| Lecture topic | Pages | Application behavior | Implementation |
|---|---|---|---|
| Reactive Python callbacks; component IDs and properties | 8–13, 15–16 | Search suggestions and allocation summaries update when their inputs change | `search_assets`, `show_allocation` in `dashboard.py` |
| Several inputs | 19 | Search depends on query, selected assets and source; date limits depend on source and asset coverage | `search_assets`, `source_dates` |
| Several outputs, ordered returns | 20 | One analysis updates charts, messages, report data, download availability and the pending snapshot | `analyze` |
| Buttons and State | 21 | Run Analysis reads current holdings/dates/model parameters only when requested; save and download require explicit actions | `analyze`, `save_analysis`, `download_report` |
| Chained callbacks | 22 | Search → asset selection → holdings → weights; save → history options → report or comparison | Workspace callbacks and `refresh_history` / `open_history` |
| Empty values, types and debugging | 24–27 | Empty portfolios, cleared controls and invalid numeric inputs receive readable responses | Allocation validation; callback protocol and numerical tests |
| Shared helpers without changing a global dataset | 30, 39, 45 | Both audiences call the same analysis service; current form/results travel through callback arguments and per-page stores | `run_analysis`, `render_results`, `dcc.Store` |
| A chart becomes an Input | 35, 44–45 | Clicking a professional allocation bar updates the selected holding's weight and input amount | `inspect_allocation`: Graph `clickData` → Div `children` |

## Newly applied chart interaction

After running Professional Analysis, scroll to **Portfolio allocation** and click a bar. The note below the chart displays the symbol, allocation percentage and USD input amount. For example, a USD 3,000 AAPL holding in a USD 4,000 portfolio displays 75.0% and USD 3,000.00.

The callback reads `clickData['points'][0]['customdata']` to identify the asset, and reads the current analysis snapshot through `State`. Amounts come from that snapshot, rather than trusting a displayed point's numeric values. Initial `None`, empty payloads and stale asset identifiers are handled. The interaction performs no new price request and does not modify the portfolio or save a report.

Only the current professional result receives the live callback component IDs. Saved snapshots and HTML downloads retain their original charts without duplicate live IDs or a dependency on a Dash server. The standard eight professional charts and four personal charts are preserved.

## Deliberate application choices

Fast summaries and menu dependencies react immediately. Financial analysis uses the lecture's **button + State** pattern so users can finish choosing inputs before running calculations. Empty startup shows portfolio-building instructions; it does not fetch an unspecified portfolio. The restaurant/Gapminder examples demonstrate techniques rather than requiring those datasets or every optional exercise in this project.

`tests/test_week13_callbacks.py` checks empty click payloads, selection of a current holding, stale selections and separation of live component IDs from saved reports. Existing tests cover multi-input/multi-output flows, inherited portfolio inputs and chained selection behavior.

Reference: supplied `Week_#13_Interactive_Web_Interfaces_with_Dash_Callbacks.pdf`; [Dash basic callbacks](https://dash.plotly.com/basic-callbacks); [Graphs as interactive components](https://dash.plotly.com/interactive-graphing).
