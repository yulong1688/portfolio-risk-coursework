"""Public datasets first, with explicit optional live-data sources."""
# %% Public historical dataset with pinned version
import io
import zipfile
from urllib.parse import quote
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import requests
import numpy as np
import pandas as pd
from risk_core import UserError, validate_dates

ADJUSTED_BASIS = "adjusted close (splits and cash dividends)"
PUBLIC_DATASETS = {
    "market": ("jacksoncrow", "stock-market-dataset"),
}


def dataset_versions(body):
    """Flatten real nested API version records; historical prices remain CSV."""
    if not isinstance(body, dict) or body.get("isPrivate"):
        raise UserError("The selected dataset is not publicly accessible.")
    records = [
        {
            "dataset": body.get("ref", "jacksoncrow/stock-market-dataset"),
            "version": row.get("versionNumber"),
            "created_at": row.get("creationDate"),
            "status": row.get("status", ""),
            "notes": row.get("versionNotes", ""),
        }
        for row in body.get("versions", [])
        if isinstance(row, dict)
    ]
    frame = pd.DataFrame(records, columns=["dataset", "version", "created_at", "status", "notes"])
    frame["version"] = pd.to_numeric(frame["version"], errors="coerce")
    frame["created_at"] = pd.to_datetime(frame["created_at"], errors="coerce", utc=True)
    frame = frame.dropna(subset=["version", "created_at"])
    frame = frame.loc[(frame["version"] > 0) & (frame["version"] % 1 == 0)].copy()
    frame["version"] = frame["version"].astype(int)
    frame["status"] = frame["status"].astype(str).str.strip()
    frame["notes"] = frame["notes"].fillna("").astype(str).str.strip()
    return frame.drop_duplicates(["dataset", "version"]).sort_values("version").reset_index(drop=True)


class PublicDatasetClient:
    provider = "Kaggle public datasets"
    basis = ADJUSTED_BASIS
    source_tag = "PUBLIC"

    def __init__(self, cache="data/public_cache"):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.calls = 0
        self.catalog = None
        self.metadata = {}
        self.sources = {}

    def _metadata(self, group="market"):
        owner, slug = PUBLIC_DATASETS[group]
        if group not in self.metadata:
            path = self.cache / (group + "_metadata.json")
            if not path.exists():
                try:
                    response = requests.get(
                        f"https://www.kaggle.com/api/v1/datasets/view/{owner}/{slug}", timeout=40
                    )
                    response.raise_for_status()
                    body = response.json()
                    self.calls += 1
                except (requests.RequestException, ValueError):
                    raise UserError(
                        "The public dataset is temporarily unavailable. Try again later or select yfinance."
                    ) from None
                path.write_text(json.dumps(body), encoding="utf-8")
            self.metadata[group] = json.loads(path.read_text(encoding="utf-8"))
        body = self.metadata[group]
        if not isinstance(body, dict) or body.get("isPrivate"):
            raise UserError("The selected dataset is not publicly accessible.")
        return body

    def dataset_versions(self):
        return dataset_versions(self._metadata())

    def _download(self, group, filename):
        owner, slug = PUBLIC_DATASETS[group]
        self._metadata(group)
        version = 2  # Pin the reviewed public snapshot.
        target = self.cache / (group + "_" + str(version) + "_" + filename.replace("/", "_"))
        if not target.exists():
            url = f'https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}/{quote(filename,safe="")}'
            try:
                with requests.get(
                    url, params={"datasetVersionNumber": version}, timeout=60, stream=True
                ) as response:
                    if response.status_code == 404:
                        raise UserError("Sorry, we couldn't find that asset.")
                    response.raise_for_status()
                    self.calls += 1
                    raw = bytearray()
                    for block in response.iter_content(262144):
                        raw.extend(block)
                        if len(raw) > 140_000_000:
                            raise UserError("The public dataset download exceeded the supported size.")
                content = bytes(raw)
                if content[:2] == b"PK":
                    with zipfile.ZipFile(io.BytesIO(content)) as archive:
                        entries = archive.infolist()
                        if len(entries) != 1 or entries[0].file_size > 140_000_000:
                            raise UserError("The public dataset returned an unexpected archive.")
                        content = archive.read(entries[0])
                # Reject an HTML error page rather than caching it as market observations.
                if content.lstrip().startswith(b"<"):
                    raise UserError(
                        "The public dataset download is unavailable. Please try another data source."
                    )
                temporary = target.with_suffix(".part")
                temporary.write_bytes(content)
                temporary.replace(target)
            except (requests.RequestException, zipfile.BadZipFile):
                raise UserError(
                    "The public dataset is temporarily unavailable. Try again later or select yfinance."
                ) from None
        return target

    def _catalog(self):
        if self.catalog is not None:
            return self.catalog
        market = pd.read_csv(self._download("market", "symbols_valid_meta.csv"))
        records = {}
        for row in market.to_dict("records"):
            symbol = str(row.get("Symbol", ""))
            name = str(row.get("Security Name", ""))
            is_etf = row.get("ETF") == "Y"
            if row.get("Test Issue") == "Y" or not re.fullmatch(r"[A-Z0-9.\-]+", symbol):
                continue
            if not is_etf and not any(
                word in name.lower() for word in ("common stock", "common shares", "ordinary shares")
            ):
                continue
            records[symbol] = {
                "asset_id": symbol + "|PUBLIC",
                "symbol": symbol,
                "name": name,
                "exchange": str(row.get("Listing Exchange", "US")),
                "mic": "PUBLIC",
                "kind": "ETF" if is_etf else "Common Stock",
                "currency": "USD",
            }
            self.sources[symbol] = True
        self.catalog = list(records.values())
        return self.catalog

    def search(self, query):
        query = query.strip().casefold()
        if len(query) < 2:
            return []
        return [
            asset
            for asset in self._catalog()
            if query in asset["symbol"].casefold() or query in asset["name"].casefold()
        ][:120]

    def _prices(self, group, asset):
        symbol = asset["symbol"]
        if group == "market":
            path = self._download(group, ("etfs/" if asset["kind"] == "ETF" else "stocks/") + symbol + ".csv")
            frame = pd.read_csv(path)
        if frame.empty:
            return pd.Series(dtype=float)
        if "Adj Close" not in frame:
            raise UserError("This public dataset has no compatible adjusted price field.")
        index = pd.to_datetime(frame["Date"], errors="coerce")
        values = pd.to_numeric(frame["Adj Close"], errors="coerce")
        series = pd.Series(values.to_numpy(), index=index)
        series = series.loc[series.index.notna() & np.isfinite(series) & (series > 0)]
        if (series.groupby(level=0).nunique() > 1).any():
            raise UserError("A public dataset contains conflicting prices for the same date.")
        return series.loc[~series.index.duplicated()].sort_index()

    def history(self, asset, start, end):
        self._catalog()
        if asset["symbol"] not in self.sources:
            raise UserError("Sorry, we couldn't find that asset.")
        prices = self._prices("market", asset)
        prices = prices.loc[pd.Timestamp(start) : pd.Timestamp(end)]
        if prices.empty:
            raise UserError(
                "Not enough historical data for those dates. This public dataset ends on 1 April 2020."
            )
        origin = "Kaggle: jacksoncrow/stock-market-dataset"
        return {
            "meta": {"symbol": asset["symbol"], "currency": "USD"},
            "values": [
                {"datetime": day.strftime("%Y-%m-%d"), "close": float(value)} for day, value in prices.items()
            ],
            "origins": {day.strftime("%Y-%m-%d"): origin for day in prices.index},
            "lineage": {
                "dataset": origin,
                "version": 2,
                "license": "CC0: Public Domain",
                "available_through": "2020-04-01",
            },
        }

    def coverage(self, asset):
        series = self._prices("market", asset)
        if series.empty:
            raise UserError("Sorry, we couldn't find that asset.")
        return series.index.min(), series.index.max()


# %% Yahoo Finance requests and nested JSON prices
def yahoo_chart_frame(body, symbol):
    """Extract adjusted observations from Yahoo's actual nested chart payload."""
    chart = body.get("chart", {})
    error = chart.get("error")
    if error or not chart.get("result"):
        if error and error.get("code") == "Not Found":
            raise UserError("Sorry, we couldn't find that asset.")
        raise UserError("Yahoo Finance returned no daily prices for this asset.")
    result = chart["result"][0]
    meta = result.get("meta", {})
    if meta.get("symbol") != symbol or meta.get("currency") != "USD":
        raise UserError("Yahoo Finance returned an incompatible asset or currency.")
    adjusted = result.get("indicators", {}).get("adjclose") or []
    if not adjusted or "adjclose" not in adjusted[0]:
        raise UserError("Yahoo Finance returned no adjusted closing prices.")
    try:
        dates = pd.to_datetime(result.get("timestamp", []), unit="s", utc=True, errors="coerce")
        dates = (
            dates.tz_convert(meta.get("exchangeTimezoneName", "America/New_York"))
            .normalize()
            .tz_localize(None)
        )
        frame = pd.DataFrame({"date": dates, "adjusted_close": adjusted[0]["adjclose"]})
        frame["adjusted_close"] = pd.to_numeric(frame["adjusted_close"], errors="coerce")
    except (ValueError, TypeError, KeyError):
        raise UserError("Yahoo Finance returned an incompatible daily-price response.") from None
    return frame, meta


class YahooRequestsClient:
    provider = "Yahoo Finance via requests/JSON"
    basis = ADJUSTED_BASIS
    source_tag = "YAHOO_JSON"
    search_url = "https://query1.finance.yahoo.com/v1/finance/search"
    chart_url = "https://query1.finance.yahoo.com/v8/finance/chart/"

    def __init__(self, session=None):
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "PortfolioRiskExplorer/1.0 (Python requests; academic project)",
                "Accept": "application/json",
            }
        )
        self.calls = 0
        self.bounds = {}
        self.last_chart = None

    def get(self, url, params):
        self.session.cookies.clear()
        self.calls += 1
        try:
            response = self.session.get(url, params=params, timeout=25)
            if response.status_code == 429:
                raise UserError(
                    "Yahoo Finance is rate-limiting requests. Wait before trying again or select the public dataset."
                )
            if response.status_code == 404:
                raise UserError("Sorry, we couldn't find that asset.")
            if response.status_code in (401, 403):
                raise UserError(
                    "Yahoo Finance denied this request. Select the public dataset or try again later."
                )
            response.raise_for_status()
            body = response.json()
        except UserError:
            raise
        except (requests.RequestException, ValueError):
            raise UserError(
                "Yahoo Finance is temporarily unavailable. Check network access or select the public dataset."
            ) from None
        if not isinstance(body, dict):
            raise UserError("Yahoo Finance returned an unexpected JSON response.")
        return body

    def search(self, query):
        if len(query.strip()) < 2:
            return []
        body = self.get(
            self.search_url,
            {"q": query.strip()[:80], "quotesCount": 30, "newsCount": 0, "lang": "en-US", "region": "US"},
        )
        exchanges = {"NMS", "NGM", "NCM", "NYQ", "ASE", "PCX", "BTS", "BATS", "NAS", "NYS"}
        return [
            {
                "asset_id": row["symbol"] + "|YAHOO_JSON",
                "symbol": row["symbol"],
                "name": row.get("longname", row.get("shortname", row["symbol"])),
                "exchange": row.get("exchDisp", row.get("exchange", "US")),
                "mic": "YAHOO_JSON",
                "kind": "ETF" if row.get("quoteType") == "ETF" else "Common Stock",
                "currency": "USD",
            }
            for row in body.get("quotes", [])
            if row.get("quoteType") in ("EQUITY", "ETF")
            and row.get("exchange") in exchanges
            and re.fullmatch(r"[A-Z0-9.\-]+", row.get("symbol", ""))
        ]

    def history(self, asset, start, end):
        start, end = validate_dates(start, end)
        params = {
            "period1": int(pd.Timestamp(start, tz="UTC").timestamp()),
            "period2": int((pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)).timestamp()),
            "interval": "1d",
            "includeAdjustedClose": "true",
            "events": "div,splits",
        }
        body = self.get(self.chart_url + quote(asset["symbol"], safe=""), params)
        frame, meta = yahoo_chart_frame(body, asset["symbol"])
        self.last_chart = body
        # Shared clean_history performs duplicate, missing, positive-price and range checks.
        values = [
            {
                "datetime": row.date.strftime("%Y-%m-%d") if pd.notna(row.date) else None,
                "close": row.adjusted_close,
            }
            for row in frame.itertuples(index=False)
        ]
        return {
            "meta": meta,
            "values": values,
            "lineage": {
                "endpoint": "Yahoo Finance chart",
                "format": "nested JSON",
                "interval": "1d",
                "price_field": "chart.result[0].indicators.adjclose[0].adjclose",
                "raw_response_sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest(),
            },
        }

    def coverage(self, asset):
        symbol = asset["symbol"]
        if symbol not in self.bounds:
            body = self.get(
                self.chart_url + quote(symbol, safe=""),
                {"range": "1mo", "interval": "1d", "includeAdjustedClose": "true"},
            )
            frame, meta = yahoo_chart_frame(body, symbol)
            completed = frame.loc[frame["date"] < pd.Timestamp(datetime.now(timezone.utc).date())]
            if completed.empty or not meta.get("firstTradeDate"):
                raise UserError("Available dates could not be verified for this asset.")
            first = (
                pd.to_datetime(meta["firstTradeDate"], unit="s", utc=True)
                .tz_convert(meta.get("exchangeTimezoneName", "America/New_York"))
                .tz_localize(None)
                .normalize()
            )
            self.bounds[symbol] = (first, completed["date"].max())
        return self.bounds[symbol]


# %% Optional yfinance source
class YFinanceClient:
    provider = "Yahoo Finance via yfinance"
    basis = ADJUSTED_BASIS
    source_tag = "YFINANCE"

    def __init__(self):
        self.calls = 0
        self.frames = {}

    def search(self, query):
        try:
            import yfinance as yf

            yf.set_tz_cache_location("data/yfinance_cache")
            matches = yf.Search(query, max_results=30, news_count=0).quotes
            self.calls += 1
        except Exception:
            raise UserError(
                "Yahoo Finance search is temporarily unavailable. Select public datasets or try again later."
            ) from None
        exchanges = {"NMS", "NGM", "NCM", "NYQ", "PCX", "BTS", "ASE", "NAS", "NYS"}
        return [
            {
                "asset_id": row["symbol"] + "|YFINANCE",
                "symbol": row["symbol"],
                "name": row.get("longname", row.get("shortname", row["symbol"])),
                "exchange": row.get("exchDisp", row.get("exchange", "US")),
                "mic": "YFINANCE",
                "kind": "ETF" if row.get("quoteType") == "ETF" else "Common Stock",
                "currency": "USD",
            }
            for row in matches
            if row.get("quoteType") in ("EQUITY", "ETF") and row.get("exchange") in exchanges
        ]

    def full_history(self, asset):
        if asset["symbol"] in self.frames:
            return self.frames[asset["symbol"]]
        try:
            import yfinance as yf

            yf.set_tz_cache_location("data/yfinance_cache")
            ticker = yf.Ticker(asset["symbol"])
            frame = ticker.history(period="max", interval="1d", auto_adjust=False, raise_errors=True)
            self.calls += 1
            currency = ticker.history_metadata.get("currency")
            if currency != "USD" or "Adj Close" not in frame:
                raise UserError("Yahoo Finance returned an incompatible currency or price definition.")
            if frame.empty:
                raise UserError("Not enough historical data for this analysis.")
            frame.index = frame.index.tz_localize(None).normalize()
            frame = frame.loc[frame.index < pd.Timestamp(datetime.now(timezone.utc).date())]
            self.frames[asset["symbol"]] = frame
            return frame
        except UserError:
            raise
        except Exception:
            raise UserError(
                "Yahoo Finance prices are temporarily unavailable. Select public datasets or try again later."
            ) from None

    def history(self, asset, start, end):
        frame = self.full_history(asset).loc[start:end]
        return {
            "meta": {"symbol": asset["symbol"], "currency": "USD"},
            "values": [
                {"datetime": day.strftime("%Y-%m-%d"), "close": float(value)}
                for day, value in frame["Adj Close"].items()
            ],
        }

    def coverage(self, asset):
        frame = self.full_history(asset)
        return frame.index.min(), frame.index.max()


# %% Explicit public-first mix mode
def align_adjustment_vintages(primary, secondary):
    """Fill absent dates only after an overlap-based adjusted-price scale check."""
    primary = primary.dropna().sort_index()
    secondary = secondary.dropna().sort_index()
    if primary.empty:
        return secondary, {"scale": 1.0, "overlap": 0, "filled": len(secondary)}
    if secondary.empty:
        return primary, {"scale": 1.0, "overlap": 0, "filled": 0}
    common = primary.index.intersection(secondary.index)[-252:]
    if len(common) < 20:
        raise UserError(
            "Not enough overlap to combine these histories safely. Please use a single data source."
        )
    ratios = primary.loc[common] / secondary.loc[common]
    scale = float(ratios.median())
    if not np.isfinite(scale) or scale <= 0 or float((ratios / scale - 1).abs().max()) > 0.005:
        raise UserError(
            "The price sources disagree. Their histories were not mixed; please select a single data source."
        )
    filled = secondary.index.difference(primary.index)
    return primary.combine_first(secondary * scale).sort_index(), {
        "scale": scale,
        "overlap": len(common),
        "filled": len(filled),
    }


class MixDataClient:
    provider = "Mix: public snapshot + yfinance"
    basis = ADJUSTED_BASIS
    source_tag = "MIX"

    def __init__(self, public=None, yahoo=None):
        self.public = public or PublicDatasetClient()
        self.yahoo = yahoo or YFinanceClient()
        self.calls = 0

    def dataset_versions(self):
        # Metadata is supplementary when only Yahoo supplies an asset.
        return dataset_versions(getattr(self.public, "metadata", {}).get("market", {}))

    def search(self, query):
        try:
            matches = self.public.search(query)
        except UserError:
            matches = []
        if not matches:
            matches = self.yahoo.search(query)
        return [{**asset, "asset_id": asset["symbol"] + "|MIX", "mic": "MIX"} for asset in matches]

    def _primary(self, asset):
        try:
            match = next(
                (a for a in self.public.search(asset["symbol"]) if a["symbol"] == asset["symbol"]), None
            )
            return self.public._prices("market", match) if match else pd.Series(dtype=float)
        except UserError:
            return pd.Series(dtype=float)

    def coverage(self, asset):
        primary = self._primary(asset)
        try:
            a, b = self.yahoo.coverage(asset)
        except UserError:
            if primary.empty:
                raise
            return primary.index.min(), primary.index.max()
        return (min(a, primary.index.min()), max(b, primary.index.max())) if not primary.empty else (a, b)

    def history(self, asset, start, end):
        primary = self._primary(asset)
        secondary = pd.Series(dtype=float)
        needs_more = (
            primary.empty
            or pd.Timestamp(start) < primary.index.min()
            or pd.Timestamp(end) > primary.index.max()
        )
        if needs_more:
            secondary = self.yahoo.full_history(asset)["Adj Close"]
        combined, audit = align_adjustment_vintages(primary, secondary)
        combined = combined.loc[start:end]
        if combined.empty:
            raise UserError("Not enough historical data for this analysis.")
        public_label = "Kaggle: jacksoncrow/stock-market-dataset"
        origins = {
            day.strftime("%Y-%m-%d"): (public_label if day in primary.index else "Yahoo Finance via yfinance")
            for day in combined.index
        }
        return {
            "meta": {"symbol": asset["symbol"], "currency": "USD"},
            "values": [
                {"datetime": day.strftime("%Y-%m-%d"), "close": float(value)}
                for day, value in combined.items()
            ],
            "origins": origins,
            "lineage": {"sources": sorted(set(origins.values())), "reconciliation": audit},
        }
