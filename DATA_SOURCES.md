# Data provenance

## Kaggle: reproducible archive

- Publisher: Oleh Onyshchak / jacksoncrow; [dataset page](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset).
- Pinned version: 2. Kaggle metadata labels it **CC0: Public Domain**. The publisher identifies Yahoo Finance via yfinance as its original collection method; this coursework does not depend on that library.
- Snapshot cutoff: 1 April 2020. Catalog: `symbols_valid_meta.csv`. Prices: selected `stocks/{symbol}.csv` or `etfs/{symbol}.csv`; the full market archive is not downloaded.
- Use `Adj Close`, described by the publisher as adjusted for splits and cash dividends. The universe has survivorship bias and incomplete current/delisted coverage.

## Yahoo: actual nested JSON prices

- Search and chart endpoints are listed in the README. US exchange/type filters keep listed equities and ETFs; historical responses must match the selected symbol and USD currency.
- Extract adjusted closes and timestamps, normalize exchange-local dates, and pass observations to the shared cleaning/SQL pipeline. A missing adjustment field stops the request.
- Coverage bounds use first-trade metadata and the latest returned completed date. The requested historical sample is separately validated on retrieval.
- No key, cookie or crumb is required by the tested path. There is no guaranteed quota or future availability. Access restrictions and provider terms still apply; automated-use permission has not been established. Yahoo observations are not CC0.

## Common quality rules

Standardize symbols/names; explicitly cast dates and prices; remove invalid/nonpositive observations and identical duplicates; reject conflicting duplicates. Do not fill missing market prices. Keep the latest uninterrupted common sample and disclose exclusions. Use source-specific asset IDs (`|PUBLIC`, `|YAHOO_JSON`) and record provider, basis, response hashes and cleaning audits in SQLite.

The distributed example database contains only the reviewed public snapshot. Runtime databases/caches and personal saved reports are ignored. Source changes clear the selected assets and pending results; observations from different sources are never silently blended.
