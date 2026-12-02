# Public source selection and provenance

Reviewed on 2 December 2026 for reproducible US stock/ETF portfolio risk analysis. The default uses **one** stable public dataset, with Python requests for both JSON metadata and selected historical CSVs. Optional live sources are separate choices; no hidden blending or synthetic financial fallback is used.

## Selected: Stock Market Dataset, version 2

- Source: https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset
- Publisher: Oleh Onyshchak / jacksoncrow. The publisher identifies Yahoo Finance via yfinance as the upstream source.
- License reported by Kaggle metadata: **CC0: Public Domain**. The project retains attribution, version, response hashes and retrieval information.
- Snapshot cutoff: **1 April 2020**. Each security has a different first available date. This is historical data, not current market prices.
- Catalog: `symbols_valid_meta.csv`, 8,049 records (5,884 non-ETF entries and 2,165 ETF entries before application filtering). The application excludes test listings and unsupported non-common-stock instruments.
- Per-asset files: `stocks/<SYMBOL>.csv` and `etfs/<SYMBOL>.csv`, containing Date, Open, High, Low, Close, Adj Close and Volume.
- Price definition selected by this project: **Adj Close**, reported as adjusted for splits and dividends. Returns are a total-return proxy, with the assumptions of the data vendor's adjustment procedure. They are not raw current share prices.
- Anonymous requests successfully downloaded metadata, AAPL, MSFT and SPY on the review date. No paid subscription or financial API key was used. Ordinary network/service availability still applies.
- Download only the small catalog and selected asset files. Dataset version 2 is pinned; HTTP responses are cached under ignored `data/public_cache/`. The complete 2.75 GB market archive is not downloaded.

The actual sample checks found no duplicate dates, invalid dates, missing adjusted closes or nonpositive adjusted closes for AAPL, MSFT and SPY. Their 2015–2019 shared sample has **1,258 price dates and 1,257 daily returns**. Three-asset portfolio risk, PCA, rolling/EWMA volatility and stress functions executed on those real observations.

## User-suggested candidates

| Candidate | Verification | Selection decision |
|---|---|---|
| [AlanWangyl/NASDAQ_Historical_Daily_Prices_Dataset](https://github.com/AlanWangyl/NASDAQ_Historical_Daily_Prices_Dataset) | Repository contents are `.gitignore`, `README.md` and `downloading-data.ipynb`; actual price CSVs are absent. The README refers to the selected Kaggle original and describes yfinance downloading. It claims a January 2025 cutoff and MIT licensing, but no standalone LICENSE file or dated price files were available to establish those claims for a distributed dataset. | Use its cited original public dataset directly. Do not treat this downloader repository as an independently verified 2025 database. |
| [Boris Marjanovic: Huge Stock Market Dataset](https://www.kaggle.com/datasets/borismarjanovic/price-volume-data-for-all-us-stocks-etfs) | Public metadata reports CC0, US stocks/ETFs and OHLCV prices adjusted for splits and dividends; the data card says last data update 10 November 2017. Its files were listed successfully. | Valid older alternative, but unnecessary alongside the selected 2020 source and less convenient for company-name search. |
| [S&P 500 Stocks](https://www.kaggle.com/datasets/andrewmvd/sp-500-stocks) | Public metadata reports CC0 and last update 23 December 2024. An index sample ends 20 December 2024. Stock/company files are present; it is not a general ETF universe. | Not integrated: newer dates are unnecessary for this historical project. Avoid an extra download, a second adjustment vintage and extra reconciliation logic. |

## Optional sources retained

- **yfinance:** a user-selectable alternative for Yahoo Finance daily adjusted closes and search, with no API key. Real AAPL search and 252 daily prices for 2024 were retrieved in validation. This does not guarantee uninterrupted future availability or every symbol's coverage. Its cache namespace is separate from the public snapshot. [Documentation](https://ranaroussi.github.io/yfinance/).
- **Twelve Data:** a user-selectable requests/JSON source. Keys may be configured through environment/Colab Secrets or the password field in the local application. A UI replacement is held in server memory only; the field is cleared and no secret enters SQLite, local storage, reports or Git. Applying a key does not claim its entitlement has been verified; the next request verifies access. The selected API endpoint uses split-adjusted closes excluding cash dividends. [Documentation](https://twelvedata.com/docs/market-data/time-series).

## Source separation and methodological limits

Public identifiers end with `|PUBLIC`, yfinance identifiers with `|YFINANCE`; Twelve Data retains its exchange listing identifier. SQLite stores the provider and price definition for each price row, and fetch audit records preserve dataset version and origin. Changing the source clears selected assets and results, resets the appropriate date range, and prevents an old cache from being interpreted as a different price definition.

A second public price source is deliberately unnecessary in the current implementation. If one is added for a genuinely unavailable asset, match instrument identity, currency, adjusted-price convention and common-date returns before filling missing dates. Do not splice different adjustment vintages without reconciliation, and never fill unavailable financial data with invented prices.

The fixed universe has survivorship bias and incomplete coverage of delisted/newer securities. An unavailable asset displays “Sorry, we couldn't find that asset.” These limitations are suitable for a clearly identified historical academic demonstration, not a claim of complete contemporary market coverage.
