# Public source selection and provenance

Reviewed on 2 December 2026 for reproducible US stock/ETF portfolio risk analysis. The default uses **one** stable public dataset, with Python requests for both JSON metadata and selected historical CSVs. Optional live sources and explicit Mix mode are user choices; no synthetic financial fallback is used.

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

## Other datasets reviewed

| Candidate | Verification | Selection decision |
|---|---|---|
| [AlanWangyl/NASDAQ_Historical_Daily_Prices_Dataset](https://github.com/AlanWangyl/NASDAQ_Historical_Daily_Prices_Dataset) | Repository contents are `.gitignore`, `README.md` and `downloading-data.ipynb`; actual price CSVs are absent. The README refers to the selected Kaggle original and describes yfinance downloading. It claims a January 2025 cutoff and MIT licensing, but no standalone LICENSE file or dated price files were available to establish those claims for a distributed dataset. | Use its cited original public dataset directly. Do not treat this downloader repository as an independently verified 2025 database. |
| [Boris Marjanovic: Huge Stock Market Dataset](https://www.kaggle.com/datasets/borismarjanovic/price-volume-data-for-all-us-stocks-etfs) | Public metadata reports CC0, US stocks/ETFs and OHLCV prices adjusted for splits and dividends; the data card says last data update 10 November 2017. Its files were listed successfully. | Valid older alternative, but unnecessary alongside the selected 2020 source and less convenient for company-name search. |
| [S&P 500 Stocks](https://www.kaggle.com/datasets/andrewmvd/sp-500-stocks) | Public metadata reports CC0 and last update 23 December 2024. An index sample ends 20 December 2024. Stock/company files are present; it is not a general ETF universe. | Not integrated: newer dates are unnecessary for this historical project. Avoid an extra download, a second adjustment vintage and extra reconciliation logic. |

## Optional sources retained

- **yfinance:** a user-selectable alternative for Yahoo Finance daily adjusted closes and search, with no API key. Real AAPL search and 252 daily prices for 2024 were retrieved in validation. This does not guarantee uninterrupted future availability or every symbol's coverage. Its cache namespace is separate from the public snapshot. [Documentation](https://ranaroussi.github.io/yfinance/).

## Source separation and methodological limits

Public identifiers end with `|PUBLIC`, yfinance with `|YFINANCE`, and explicit Mix with `|MIX`. SQLite stores the provider and price definition for each price row, and fetch audit records preserve dataset version and origin. Changing the source clears selected assets and results, resets the appropriate date range, and prevents an old cache from being interpreted as a different price definition. The UI shows the actual first/last dates for each selected asset and restricts the selectable dates to their shared bounds.

**Mix: public first + yfinance supplement** retains public observations and fetches only selected assets' Yahoo histories when the requested dates extend beyond the public range or the asset is unavailable there. Two adjustment vintages must have at least 20 common dates (up to the latest 252). Their median price ratio supplies a constant scaling factor; maximum relative ratio discrepancy above 0.5% rejects mixing. Only absent dates are filled after scaling. If only one source supplies the asset, it is used with explicit origin attribution. The audit records the overlap, scale, source list and number of supplemental dates; individual SQL price rows retain their actual origin. The scale is a historical adjustment normalization, not a market-price forecast.

Real AAPL/MSFT/SPY Mix retrieval for 2015–2024 produced 2,515 common daily returns and two retained PCA components. Their availability check ended on 1 December 2026, the most recent completed day during testing. These live-source dates may change, while the pinned public snapshot remains fixed. Yahoo service availability and upstream data revisions are outside the project.

A second public price dataset is unnecessary in the current implementation. The optional Mix supplement uses yfinance, whose Yahoo terms and service availability differ from the CC0-labeled archived dataset. The public-only default remains reproducible without this live supplement. No unavailable financial observation is filled with an invented price.

The fixed universe has survivorship bias and incomplete coverage of delisted/newer securities. An unavailable asset displays “Sorry, we couldn't find that asset.” These limitations are suitable for a clearly identified historical academic demonstration, not a claim of complete contemporary market coverage.


## Public-only policy (3 December 2026)

The platform provides the public Kaggle snapshot, Yahoo requests/JSON, yfinance and explicit Mix. No provider requires an API key. Existing saved snapshots keep their original provider labels.

The real nested metadata `versions` records become typed/deduplicated pandas rows, enter SQLite and are queried explicitly in the notebook. Historical price observations arrive as CSV. yfinance requires no key but is not labeled CC0 or guaranteed unlimited access; the CC0 label belongs to the archived Kaggle dataset. The previously tested direct Yahoo requests code is now integrated as an explicit option, with identifier suffix `|YAHOO_JSON`.


## Yahoo direct requests/JSON

`YahooRequestsClient` reuses the previously assessed search and chart endpoints. It sends bounded anonymous requests, checks HTTP status and JSON structure, filters search results to US equities/ETFs, and extracts the adjusted-close array with exchange-local trading dates. The requested end date is inclusive; current-day prices are excluded by the historical date controls. Missing adjusted fields stop the request rather than substituting unadjusted close.

The returned observations pass through the existing cleaning, SQLite and analysis functions. Source-specific SQL rows record `Yahoo Finance via requests/JSON`; lineage records the actual nested field and raw-response hash. Coverage bounds use the provider's first-trade metadata and latest returned completed date; the requested sample is separately validated when prices are loaded.

The executed notebook example has 502 common price dates per asset from 2 January 2024 to 31 December 2025, 1,506 SQL price rows and 501 returns. Raw Yahoo caches/databases remain excluded from Git; the reviewed public `.db` remains the archived dataset example. Yahoo data are not labeled CC0. Access may be denied or rate-limited, automated-use permission remains unestablished, and managed Google Colab execution is not claimed.
