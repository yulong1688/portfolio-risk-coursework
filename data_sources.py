"""Public datasets first, with explicit optional live-data sources."""
# %% Public historical dataset with pinned version
import io
import zipfile
from urllib.parse import quote
from risk_core import *

ADJUSTED_BASIS='adjusted close (splits and cash dividends)'
PUBLIC_DATASETS={
    'market':('jacksoncrow','stock-market-dataset'),
}


class PublicDatasetClient:
    provider='Kaggle public datasets'
    basis=ADJUSTED_BASIS
    source_tag='PUBLIC'

    def __init__(self,cache='data/public_cache'):
        self.cache=Path(cache);self.cache.mkdir(parents=True,exist_ok=True)
        self.calls=0; self.catalog=None;self.metadata={};self.sources={}

    def _download(self,group,filename):
        owner,slug=PUBLIC_DATASETS[group]
        if group not in self.metadata:
            path=self.cache/(group+'_metadata.json')
            if not path.exists():
                try:
                    response=requests.get(f'https://www.kaggle.com/api/v1/datasets/view/{owner}/{slug}',timeout=40)
                    response.raise_for_status();body=response.json();self.calls+=1
                except (requests.RequestException,ValueError):
                    raise UserError('The public dataset is temporarily unavailable. Try again later or select yfinance.') from None
                path.write_text(json.dumps(body),encoding='utf-8')
            self.metadata[group]=json.loads(path.read_text(encoding='utf-8'))
        version=2  # Pin the reviewed public snapshot.
        target=self.cache/(group+'_'+str(version)+'_'+filename.replace('/','_'))
        if not target.exists():
            url=f'https://www.kaggle.com/api/v1/datasets/download/{owner}/{slug}/{quote(filename,safe="")}'
            try:
                with requests.get(url,params={'datasetVersionNumber':version},timeout=60,stream=True) as response:
                    if response.status_code==404: raise UserError("Sorry, we couldn't find that asset.")
                    response.raise_for_status();self.calls+=1;raw=bytearray()
                    for block in response.iter_content(262144):
                        raw.extend(block)
                        if len(raw)>140_000_000: raise UserError('The public dataset download exceeded the supported size.')
                content=bytes(raw)
                if content[:2]==b'PK':
                    with zipfile.ZipFile(io.BytesIO(content)) as archive:
                        entries=archive.infolist()
                        if len(entries)!=1 or entries[0].file_size>140_000_000:
                            raise UserError('The public dataset returned an unexpected archive.')
                        content=archive.read(entries[0])
                # Reject an HTML error page rather than caching it as market observations.
                if content.lstrip().startswith(b'<'):
                    raise UserError('The public dataset download is unavailable. Please try another data source.')
                temporary=target.with_suffix('.part');temporary.write_bytes(content);temporary.replace(target)
            except (requests.RequestException,zipfile.BadZipFile):
                raise UserError('The public dataset is temporarily unavailable. Try again later or select yfinance.') from None
        return target

    def _catalog(self):
        if self.catalog is not None: return self.catalog
        market=pd.read_csv(self._download('market','symbols_valid_meta.csv'))
        records={}
        for row in market.to_dict('records'):
            symbol=str(row.get('Symbol',''));name=str(row.get('Security Name',''))
            is_etf=row.get('ETF')=='Y'
            if row.get('Test Issue')=='Y' or not re.fullmatch(r'[A-Z0-9.\-]+',symbol): continue
            if not is_etf and not any(word in name.lower() for word in ('common stock','common shares','ordinary shares')): continue
            records[symbol]={'asset_id':symbol+'|PUBLIC','symbol':symbol,'name':name,
                'exchange':str(row.get('Listing Exchange','US')),'mic':'PUBLIC',
                'kind':'ETF' if is_etf else 'Common Stock','currency':'USD'}
            self.sources[symbol]=True
        self.catalog=list(records.values())
        return self.catalog

    def search(self,query):
        query=query.strip().casefold()
        if len(query)<2: return []
        return [asset for asset in self._catalog() if query in asset['symbol'].casefold() or query in asset['name'].casefold()][:120]

    def _prices(self,group,asset):
        symbol=asset['symbol']
        if group=='market':
            path=self._download(group,('etfs/' if asset['kind']=='ETF' else 'stocks/')+symbol+'.csv')
            frame=pd.read_csv(path)
        if frame.empty: return pd.Series(dtype=float)
        if 'Adj Close' not in frame: raise UserError('This public dataset has no compatible adjusted price field.')
        index=pd.to_datetime(frame['Date'],errors='coerce')
        values=pd.to_numeric(frame['Adj Close'],errors='coerce')
        series=pd.Series(values.to_numpy(),index=index)
        series=series.loc[series.index.notna() & np.isfinite(series) & (series>0)]
        if (series.groupby(level=0).nunique()>1).any():
            raise UserError('A public dataset contains conflicting prices for the same date.')
        return series.loc[~series.index.duplicated()].sort_index()

    def history(self,asset,start,end):
        self._catalog()
        if asset['symbol'] not in self.sources:
            raise UserError("Sorry, we couldn't find that asset.")
        prices=self._prices('market',asset)
        prices=prices.loc[pd.Timestamp(start):pd.Timestamp(end)]
        if prices.empty:
            raise UserError('Not enough historical data for those dates. This public dataset ends on 1 April 2020.')
        origin='Kaggle: jacksoncrow/stock-market-dataset'
        return {'meta':{'symbol':asset['symbol'],'currency':'USD'},
                'values':[{'datetime':day.strftime('%Y-%m-%d'),'close':float(value)} for day,value in prices.items()],
                'origins':{day.strftime('%Y-%m-%d'):origin for day in prices.index},
                'lineage':{'dataset':origin,'version':2,
                           'license':'CC0: Public Domain','available_through':'2020-04-01'}}


# %% Optional yfinance source
class YFinanceClient:
    provider='Yahoo Finance via yfinance'
    basis=ADJUSTED_BASIS
    source_tag='YFINANCE'

    def __init__(self): self.calls=0

    def search(self,query):
        try:
            import yfinance as yf
            yf.set_tz_cache_location('data/yfinance_cache')
            matches=yf.Search(query,max_results=30,news_count=0).quotes;self.calls+=1
        except Exception:
            raise UserError('Yahoo Finance search is temporarily unavailable. Select public datasets or try again later.') from None
        exchanges={'NMS','NGM','NCM','NYQ','PCX','BTS','ASE','NAS','NYS'}
        return [{'asset_id':row['symbol']+'|YFINANCE','symbol':row['symbol'],
                 'name':row.get('longname',row.get('shortname',row['symbol'])),
                 'exchange':row.get('exchDisp',row.get('exchange','US')),'mic':'YFINANCE',
                 'kind':'ETF' if row.get('quoteType')=='ETF' else 'Common Stock','currency':'USD'}
                for row in matches if row.get('quoteType') in ('EQUITY','ETF') and row.get('exchange') in exchanges]

    def history(self,asset,start,end):
        try:
            import yfinance as yf
            yf.set_tz_cache_location('data/yfinance_cache')
            ticker=yf.Ticker(asset['symbol'])
            frame=ticker.history(start=start,end=(pd.Timestamp(end)+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),
                                 interval='1d',auto_adjust=False,raise_errors=True)
            self.calls+=1
            currency=ticker.history_metadata.get('currency')
            if currency!='USD' or 'Adj Close' not in frame:
                raise UserError('Yahoo Finance returned an incompatible currency or price definition.')
            if frame.empty: raise UserError('Not enough historical data for this analysis.')
            return {'meta':{'symbol':asset['symbol'],'currency':'USD'},
                    'values':[{'datetime':day.strftime('%Y-%m-%d'),'close':float(value)} for day,value in frame['Adj Close'].items()]}
        except UserError: raise
        except Exception:
            raise UserError('Yahoo Finance prices are temporarily unavailable. Select public datasets or try again later.') from None
