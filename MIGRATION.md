# Coursework edition

This edition starts from commit `9b79d06374decb1fc0b0b5d960c43493aa65afb3` of [portfolio-risk-final-project](https://github.com/yulong1688/portfolio-risk-final-project). Its original commit history is preserved.

The refactor keeps the existing analysis formulas, audience reports and Plotly figures. It restricts data acquisition to the pinned Kaggle historical dataset and direct Yahoo requests/JSON. Shared portfolio controls replace duplicate page forms; only professional parameters differ between the two analysis pages. Manual SQLite snapshots and comparison remain.

The original repository remains the full development edition. This repository is the smaller course submission, with the notebook, example database, requirements and documentation mapped to the official rubric. A public repository shares source and saved outputs; running Dash still requires a Python process.
