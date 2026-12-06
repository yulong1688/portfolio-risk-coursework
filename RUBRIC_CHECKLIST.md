# Official rubric coverage

The seven technical components are grouped into five technical scoring categories (24 points), with a separate poster/presentation category (5 points). This is evidence mapping, not a predicted grade.

| Category | Points | Inspectable evidence |
|---|---:|---|
| API ingestion and cleaning | 4 | requests with HTTP/error checks; actual nested Yahoo JSON → typed pandas prices → cleaning → SQL → financial calculations and charts. The public snapshot is independently reproducible. |
| SQLite integration | 5 | Appropriate keys/types, foreign keys, transactional persistence, example `.db`; SELECT/WHERE feed the app, JOIN/GROUP BY appear in the notebook. |
| Plotly and Dash layout | 5 | Line, bar and heatmap types; titles/axes/hover/series colors; separate audiences, a shared control panel, organized chart grid, readable CSS and multiple controls. |
| Callback interactivity | 5 | Multi-input/multi-output callbacks, chained search → assets → holdings → weights/dates, explicit buttons with State, and saved-report/comparison dropdowns that immediately query SQLite and redraw charts. Empty selections/invalid inputs are tested. |
| Public GitHub and documentation | 5 | Preserved real incremental history; modular code, complete executed notebook, requirements, public example database, endpoint/dataflow/setup documentation and real UI screenshots. |
| Poster and presentation | 5 | **Deferred:** poster PDF/authors/QR codes, ten-minute three-person presentation and actual group reflection. The guide is not the poster. |

## Minimum live demonstration

1. Choose a source, search/add several assets, edit amounts and show actual coverage bounds.
2. Run the personal report; choose Professional Analysis and optional parameters, then run all four modules.
3. Save two analyses explicitly. Change the saved-report and comparison dropdowns to demonstrate immediate SQL-backed chart updates. Clear the selections and show the handled empty state.
4. Show the notebook's actual JSON fields, cleaned frame, SQL summary and financial outputs; open the public repository and example database.

The requirement for a public repository does not require a fabricated development duration or permanent public app hosting. A running Python process/kernel is needed. The actual Google Colab proxy/runtime and classroom network remain separate environment checks.
