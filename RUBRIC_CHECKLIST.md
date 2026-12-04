# Official final-project requirements (29 points)

The official rubric was supplied on 3 December 2026. This maps requirements to evidence; it does not predict a grade or claim every PPT exercise is included.

| Criterion | Points | Evidence |
|---|---:|---|
| API ingestion and cleaning | 4 | Anonymous requests with status/error checks. Actual Yahoo nested JSON prices -> pandas cleaning -> SQLite -> financial analysis/charts. The public snapshot also demonstrates nested version metadata and selected CSV downloads. NumPy vectorized calculations. |
| SQLite integration | 5 | `PriceStore` schema/transactions, reviewed public sample `.db`, SELECT/WHERE/JOIN/GROUP BY in the notebook. SQL supplies dashboard prices and saved reports. |
| Visualization and layout | 5 | Plotly line, bar and heatmap types, color/labels/hover, separate audience layouts and multiple input controls. |
| Callback interactivity | 5 | Multiple inputs/outputs and chained selections. Saved-report/comparison dropdowns immediately query SQLite and redraw charts; cleared selections handled. Professional chart clickData inspects allocations. Run buttons submit financial inputs together using State. |
| GitHub and documentation | 5 | Public repository and incremental history, modular code, executed notebook, requirements, public example database, endpoint/dataflow/setup documentation and actual dashboard screenshots. |
| Poster and presentation | 5 | Six-topic, ten-minute guide for three members. **Poster PDF and author details are deferred.** A walkthrough guide or HTML risk report is not the poster. |

## Approved retained scope

Keep both interfaces, portfolio risk, multi-asset PCA, rolling/EWMA analysis, stress tests, complete HTML reports, manual saves and portfolio comparisons. These analytical features extend the rubric's core technical pipeline. Simplification removes the keyed provider and credential controls; public data, Yahoo requests/JSON, yfinance and explicit Mix remain.

## Remaining submission checks

- Complete author names and a high-resolution poster PDF: Colab/GitHub QR codes, problem, pipeline/schema, 2–3 chart findings and live UI screenshots.
- Verify the actual Google Colab runtime/proxy and classroom network; local HTTP success does not establish Colab success.
- Rehearse three members presenting two topics each in ten minutes, and complete the instructor's group reflection honestly.

The project demonstrates the main technologies in the supplied course. It need not reproduce every lecture example, SQL command or plot. Public GitHub shares code and saved notebook outputs; Dash needs a running Python process.
