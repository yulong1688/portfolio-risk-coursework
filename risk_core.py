"""Shared implementation, also printed in full in the academic notebook."""
# %% Imports and settings
from pathlib import Path
from datetime import datetime, timezone
import os
import re
import json
import sqlite3
import hashlib
import time
from contextlib import contextmanager
import requests
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

TRADING_DAYS = 252
PRICE_BASIS = 'split-adjusted close; cash dividends excluded'
PROVIDER = 'Twelve Data'
MIN_RETURNS = 30


class UserError(ValueError):
    """A safe message that may be shown in the interface."""


def api_key():
    """Read a server-side environment variable or Colab Secret, never print it."""
    key = os.environ.get('TWELVE_DATA_API_KEY', '').strip()
    if not key:
        try:
            from google.colab import userdata
            key = userdata.get('TWELVE_DATA_API_KEY')
        except Exception:
            key = ''
    return key or 'demo'


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def validate_dates(start, end):
    try:
        start, end = pd.Timestamp(start), pd.Timestamp(end)
    except (ValueError, TypeError):
        raise UserError('Please select a valid historical date range.') from None
    if pd.isna(start) or pd.isna(end) or start.tzinfo or end.tzinfo or start > end:
        raise UserError('Please select a valid historical date range.')
    today = pd.Timestamp(datetime.now(timezone.utc).date())
    if end >= today:
        raise UserError('Please end the historical period before today to exclude incomplete daily prices.')
    if (end - start).days > 365 * 15:
        raise UserError('Please select a historical period of at most 15 years.')
    return start.strftime('%Y-%m-%d'), end.strftime('%Y-%m-%d')


# %% Financial REST API and JSON
class TwelveDataClient:
    """One provider, explicit price basis, bounded timeouts, no hidden fallback."""
    base_url = 'https://api.twelvedata.com'
    provider = PROVIDER
    basis = PRICE_BASIS
    source_tag = 'TWELVE'

    def __init__(self, key=None, session=None, pause=8.0):
        self.key = key or api_key()
        self.session = session or requests.Session()
        self.pause = pause
        self.last_request = 0.0
        self.calls = 0

    def get(self, endpoint, params):
        # Pace requests to stay within a typical Basic per-minute allowance.
        wait = self.pause - (time.monotonic() - self.last_request)
        if wait > 0:
            time.sleep(wait)
        self.last_request = time.monotonic()
        self.calls += 1
        try:
            response = self.session.get(self.base_url + '/' + endpoint,
                                        params={**params, 'apikey': self.key}, timeout=30)
            if response.status_code == 429:
                raise UserError('The API request limit has been reached. Please wait and try again later.')
            if response.status_code in (401, 403):
                raise UserError('This asset requires a personal API key or additional data access. Please check your Twelve Data settings.')
            response.raise_for_status()
            body = response.json()
        except UserError:
            raise
        except (requests.RequestException, ValueError):
            raise UserError('Data is temporarily unavailable. Please try again later.') from None
        if not isinstance(body, dict):
            raise UserError('Data is temporarily unavailable. Please try again later.')
        if body.get('status') == 'error':
            if body.get('code') == 429:
                raise UserError('The API request limit has been reached. Please wait and try again later.')
            if body.get('code') in (401, 403):
                raise UserError('This asset requires a personal API key or additional data access. Please check your Twelve Data settings.')
            raise UserError('Data is unavailable for this asset and period.')
        return body

    def search(self, query):
        if not query or len(query.strip()) < 2:
            return []
        body = self.get('symbol_search', {'symbol': query.strip()[:80], 'outputsize': 120})
        assets = []
        seen = set()
        for row in body.get('data', []):
            if row.get('country') != 'United States' or row.get('currency') != 'USD':
                continue
            kind = row.get('instrument_type', '')
            if kind.lower() not in ('common stock', 'etf'):
                continue
            symbol, exchange = row.get('symbol', ''), row.get('exchange', '')
            mic = row.get('mic_code') or exchange
            if not symbol or not exchange or not mic or not re.fullmatch(r'[A-Za-z0-9.\-^]+', symbol):
                continue
            ident = symbol + '|' + mic
            if ident in seen:
                continue
            seen.add(ident)
            assets.append({'asset_id': ident, 'symbol': symbol, 'name': row.get('instrument_name', symbol),
                           'exchange': exchange, 'mic': mic, 'kind': kind, 'currency': 'USD'})
        return assets[:40]

    def history(self, asset, start, end):
        body = self.get('time_series', {'symbol': asset['symbol'], 'exchange': asset['exchange'],
                                      'interval': '1day', 'start_date': start,
                                      'end_date': (pd.Timestamp(end)+pd.Timedelta(days=1)).strftime('%Y-%m-%d'),
                                      'outputsize': 5000, 'order': 'ASC', 'adjust': 'splits'})
        meta = body.get('meta', {})
        if meta.get('symbol') != asset['symbol'] or meta.get('currency') != 'USD':
            raise UserError('The API returned an incompatible asset or currency.')
        returned_mic = meta.get('mic_code')
        if returned_mic and returned_mic != asset['mic']:
            raise UserError('The API returned a different exchange listing.')
        if not body.get('values'):
            raise UserError('Not enough historical data for this analysis.')
        return body

    def coverage(self,asset):
        first=self.get('earliest_timestamp',{'symbol':asset['symbol'],'exchange':asset['exchange'],'interval':'1day'})
        latest=self.get('time_series',{'symbol':asset['symbol'],'exchange':asset['exchange'],'interval':'1day','outputsize':3,'adjust':'splits'})
        days=[pd.Timestamp(row['datetime']) for row in latest.get('values',[]) if pd.Timestamp(row['datetime'])<pd.Timestamp(datetime.now(timezone.utc).date())]
        if not first.get('datetime') or not days: raise UserError('Available dates could not be verified for this asset.')
        return pd.Timestamp(first['datetime']),max(days)


# %% Cleaning financial observations
def clean_history(body, start, end):
    raw = pd.DataFrame(body.get('values', []))
    if not {'datetime', 'close'}.issubset(raw.columns):
        raise UserError('Not enough historical data for this analysis.')
    frame = raw[['datetime', 'close']].rename(columns={'datetime': 'date'}).copy()
    frame['date'] = pd.to_datetime(frame['date'], errors='coerce')
    frame['close'] = pd.to_numeric(frame['close'], errors='coerce')
    valid = frame['date'].notna() & np.isfinite(frame['close']) & (frame['close'] > 0)
    audit = {'received': len(frame), 'invalid': int((~valid).sum())}
    frame = frame.loc[valid].copy()
    frame['date'] = frame['date'].dt.normalize()
    # Identical duplicates can be dropped; conflicting prices must be investigated.
    if (frame.groupby('date')['close'].nunique() > 1).any():
        raise UserError('Conflicting prices were returned for the same trading date.')
    audit['duplicates'] = int(frame.duplicated('date').sum())
    frame = frame.drop_duplicates('date').sort_values('date')
    frame = frame.loc[frame['date'].between(pd.Timestamp(start), pd.Timestamp(end))]
    audit['retained'] = len(frame)
    if frame.empty:
        raise UserError('Not enough historical data for this analysis.')
    return frame.set_index('date')['close'], audit


# %% SQLite schema and transactions
SCHEMA = """
CREATE TABLE IF NOT EXISTS assets (
    asset_id TEXT PRIMARY KEY, symbol TEXT NOT NULL, name TEXT NOT NULL,
    exchange TEXT NOT NULL, mic TEXT NOT NULL, kind TEXT NOT NULL, currency TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS prices (
    asset_id TEXT NOT NULL REFERENCES assets(asset_id), date TEXT NOT NULL,
    close REAL NOT NULL CHECK(close > 0), provider TEXT NOT NULL, basis TEXT NOT NULL,
    PRIMARY KEY(asset_id, date)
);
CREATE TABLE IF NOT EXISTS fetches (
    asset_id TEXT NOT NULL REFERENCES assets(asset_id), start TEXT NOT NULL,
    end TEXT NOT NULL, fetched_at TEXT NOT NULL, response_sha256 TEXT NOT NULL,
    audit_json TEXT NOT NULL, PRIMARY KEY(asset_id, start, end)
);
"""


class PriceStore:
    def __init__(self, path='data/portfolio.sqlite'):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(str(self.path), timeout=30)
        conn.execute('PRAGMA foreign_keys=ON')
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def save_assets(self, assets):
        with self.connect() as conn:
            conn.executemany('''INSERT INTO assets VALUES (:asset_id,:symbol,:name,:exchange,:mic,:kind,:currency)
                ON CONFLICT(asset_id) DO UPDATE SET name=excluded.name,exchange=excluded.exchange,
                mic=excluded.mic,kind=excluded.kind,currency=excluded.currency''', assets)

    def asset(self, ident):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute('SELECT * FROM assets WHERE asset_id=?', (ident,)).fetchone()
        if row is None:
            raise UserError("Sorry, we couldn't find that asset.")
        return dict(row)

    def local_search(self, query):
        with self.connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute('SELECT * FROM assets WHERE instr(lower(symbol),lower(?))>0 OR instr(lower(name),lower(?))>0 LIMIT 40', (query,query)).fetchall()
        return [dict(x) for x in rows]

    def prices(self, ident, start, end):
        with self.connect() as conn:
            rows = pd.read_sql_query('SELECT date,close FROM prices WHERE asset_id=? AND date BETWEEN ? AND ? ORDER BY date', conn, params=(ident,start,end))
        if rows.empty:
            return pd.Series(dtype=float, name=ident)
        rows['date'] = pd.to_datetime(rows['date'])
        return rows.set_index('date')['close'].rename(ident)

    def load(self, asset, start, end, client, refresh=False):
        start,end = validate_dates(start,end)
        with self.connect() as conn:
            cached = conn.execute('SELECT fetched_at,audit_json,response_sha256 FROM fetches WHERE asset_id=? AND start<=? AND end>=? ORDER BY fetched_at DESC LIMIT 1', (asset['asset_id'],start,end)).fetchone()
        if cached and not refresh and (datetime.now(timezone.utc)-datetime.fromisoformat(cached[0])).total_seconds()<86400:
            series = self.prices(asset['asset_id'],start,end)
            if not series.empty:
                return series, {'source': 'SQLite cache', 'fetched_at': cached[0], 'response_sha256':cached[2], **json.loads(cached[1])}
        body = client.history(asset,start,end)
        series,audit = clean_history(body,start,end)
        provider=getattr(client,'provider',PROVIDER)
        basis=getattr(client,'basis',PRICE_BASIS)
        audit.update(provider=provider,basis=basis,lineage=body.get('lineage',{}))
        stamp = utc_now()
        digest = hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()
        with self.connect() as conn:
            # Replacing this full asset history avoids mixing adjustment vintages.
            conn.execute('DELETE FROM fetches WHERE asset_id=?',(asset['asset_id'],))
            conn.execute('DELETE FROM prices WHERE asset_id=?',(asset['asset_id'],))
            conn.executemany('INSERT INTO prices VALUES (?,?,?,?,?)',
                             [(asset['asset_id'],d.strftime('%Y-%m-%d'),float(v),body.get('origins',{}).get(d.strftime('%Y-%m-%d'),provider),basis) for d,v in series.items()])
            conn.execute('INSERT INTO fetches VALUES (?,?,?,?,?,?)',(asset['asset_id'],start,end,stamp,digest,json.dumps(audit)))
        return series.rename(asset['asset_id']), {'source': 'REST API', 'fetched_at':stamp, 'response_sha256':digest, **audit}


# %% Align daily prices and validate allocations
def allocations(identifiers, amounts):
    if not identifiers:
        raise UserError('Please select at least one asset.')
    if len(set(identifiers)) != len(identifiers) or len(identifiers)>12:
        raise UserError('Please select up to 12 distinct assets.')
    try:
        values = np.asarray(amounts, dtype=float)
    except (ValueError,TypeError):
        raise UserError('Please enter a positive investment amount for every asset.') from None
    if values.ndim!=1 or len(values)!=len(identifiers) or not np.isfinite(values).all() or (values<=0).any() or not np.isfinite(values.sum()):
        raise UserError('Please enter a positive investment amount for every asset.')
    return pd.Series(values / values.sum(),index=identifiers),float(values.sum())


def align_prices(series):
    union = pd.concat(series,axis=1).sort_index()
    complete = union.notna().all(axis=1)
    if not complete.any():
        raise UserError('Not enough overlapping historical data for this analysis.')
    first,last = complete[complete].index[[0,-1]]
    window = union.loc[first:last]
    interior_missing = int(window.isna().any(axis=1).sum())
    if interior_missing:
        # Keep the most recent uninterrupted common run; no filled prices or multi-day returns.
        last_bad = window.index[window.isna().any(axis=1)][-1]
        window = window.loc[window.index>last_bad]
    returns = window.pct_change(fill_method=None).iloc[1:]
    if len(returns)<MIN_RETURNS:
        raise UserError('Not enough historical data for this analysis. At least 30 consecutive common daily returns are required.')
    return window, returns, {'union_dates':len(union),'common_prices':len(window),
                             'interior_missing_dates':interior_missing,'excluded_dates':len(union)-len(window)}


# %% Portfolio risk mathematics
def portfolio_risk(prices, returns, weights):
    weights = weights.reindex(returns.columns)
    if weights.isna().any() or not np.isclose(weights.sum(),1) or (weights<0).any():
        raise UserError('Portfolio weights must be nonnegative and sum to one.')
    daily = returns @ weights
    wealth = pd.concat([pd.Series([1.0],index=[prices.index[0]]),(1+daily).cumprod()])
    drawdown = wealth / wealth.cummax() - 1
    covariance = returns.cov()
    annual_vol = float(daily.std(ddof=1)*np.sqrt(TRADING_DAYS))
    return {'daily':daily,'wealth':wealth,'drawdown':drawdown,'cumulative_return':float(wealth.iloc[-1]-1),
            'annual_volatility':annual_vol,'max_drawdown':float(drawdown.min()),
            'correlation':returns.corr(),'covariance':covariance,
            'covariance_volatility':float(np.sqrt(weights @ covariance @ weights * TRADING_DAYS))}


# %% PCA of standardized returns
def pca_analysis(returns, threshold=0.90):
    if not np.isfinite(threshold) or not 0.5<=threshold<=1:
        raise UserError('Please select a PCA variance threshold between 50% and 100%.')
    standard_deviation = returns.std(ddof=0)
    usable = returns.loc[:,standard_deviation>1e-12]
    excluded = returns.columns[standard_deviation<=1e-12].tolist()
    if usable.shape[1]<2:
        return {'available':False,'reason':'PCA requires at least two assets with varying returns.','excluded':excluded}
    standardized = StandardScaler().fit_transform(usable)
    model = PCA(svd_solver='full').fit(standardized)
    ratio = model.explained_variance_ratio_
    cumulative = np.minimum(np.cumsum(ratio),1.0)
    n = min(len(ratio),int(np.searchsorted(cumulative,threshold-1e-12)+1))
    components = [f'PC{i+1}' for i in range(len(ratio))]
    return {'available':True,'table':pd.DataFrame({'Explained variance':ratio,'Cumulative variance':cumulative},index=components),
            'coefficients':pd.DataFrame(model.components_.T,index=usable.columns,columns=components),
            'retained':n,'threshold':threshold,'excluded':excluded}


# %% Historical time-varying risk
def time_risk(daily, window=20, decay=0.94):
    if not isinstance(window,(int,np.integer)) or not 5<=window<=252:
        raise UserError('Please choose a rolling window from 5 to 252 trading days.')
    if not np.isfinite(decay) or not 0.8<=decay<1:
        raise UserError('Please choose an EWMA decay from 0.80 to below 1.00.')
    rolling = daily.rolling(window,min_periods=window).std(ddof=1)*np.sqrt(TRADING_DAYS)
    ewma = pd.Series(np.nan,index=daily.index,name='EWMA')
    if len(daily)>=20:
        variance = float(np.mean(daily.iloc[:20]**2))
        ewma.iloc[19] = np.sqrt(variance*TRADING_DAYS)
        for i in range(20,len(daily)):
            variance = decay*variance+(1-decay)*float(daily.iloc[i]**2)
            ewma.iloc[i] = np.sqrt(variance*TRADING_DAYS)
    recent = float(daily.iloc[-20:].std(ddof=1)*np.sqrt(TRADING_DAYS)) if len(daily)>=20 else None
    previous = float(daily.iloc[-146:-20].std(ddof=1)*np.sqrt(TRADING_DAYS)) if len(daily)>=146 else None
    return {'rolling':rolling,'ewma':ewma,'recent':recent,'previous':previous,'window':window,'decay':decay}


# %% Hypothetical stress scenarios
def stress_tests(weights, total, custom=None):
    rows=[]
    for decline in (0.05,0.10,0.20):
        rows.append((f'Market decline {decline:.0%}',-decline))
    if custom is not None:
        try:
            shocks = pd.Series(custom,dtype=float).reindex(weights.index)
        except (ValueError,TypeError):
            raise UserError('Please enter a numeric shock for each asset.') from None
        if shocks.isna().any() or not np.isfinite(shocks).all() or ((shocks < -1)|(shocks>1)).any():
            raise UserError('Please enter each asset shock between -100% and +100%.')
        rows.append(('Custom asset shocks',float(weights @ shocks)))
    table = pd.DataFrame(rows,columns=['Scenario','Portfolio return']).set_index('Scenario')
    table['Loss (USD)']=-table['Portfolio return']*total
    table['Remaining value (USD)']=total*(1+table['Portfolio return'])
    return table


# %% Deterministic English risk report
def risk_report(result, audience='personal'):
    r,t,w = result['risk'],result['time'],result['weights']
    correlation = r['correlation'].to_numpy()
    upper = correlation[np.triu_indices(len(w),k=1)]
    upper = upper[np.isfinite(upper)]
    basis=result.get('price_basis',PRICE_BASIS)
    if audience=='professional':
        p=result['pca']
        if p['available']:
            achieved=p['table']['Cumulative variance'].iloc[p['retained']-1]
            first=p['table']['Explained variance'].iloc[0]
            pca_text=(f"Retained {p['retained']}/{len(p['table'])} components, capturing {achieved:.1%} of standardized asset-return variance against a {p['threshold']:.0%} target. "
                      f"PC1 explains {first:.1%}. Explained variance measures shared return structure, not portfolio risk contribution.")
            if p['excluded']: pca_text+=' Constant series excluded: '+', '.join(p['excluded'])+'.'
        else:
            pca_text=p['reason']
        concentration=f"Largest weight: {w.idxmax().split('|')[0]} ({w.max():.1%}); HHI: {float((w*w).sum()):.3f}."
        if len(upper): concentration+=f" Mean pairwise correlation: {upper.mean():.2f}."
        if t['previous'] is None:
            time_text='Insufficient observations for the nonoverlapping 20-session / prior 126-session comparison.'
        else:
            direction='increased' if t['recent']>t['previous'] else 'decreased' if t['recent']<t['previous'] else 'was unchanged'
            time_text=f"Annualised volatility {direction}: latest 20 sessions {t['recent']:.2%} versus prior 126 sessions {t['previous']:.2%}. This comparison is descriptive, without a regime-change significance test."
        latest_ewma=t['ewma'].dropna()
        if not latest_ewma.empty: time_text+=f" Latest EWMA volatility: {latest_ewma.iloc[-1]:.2%}."
        metrics=[('Cumulative return',r['cumulative_return']),('Annualised volatility',r['annual_volatility']),('Maximum drawdown',r['max_drawdown'])]
        table='\n'.join(f'| {name} | {value:.2%} |' for name,value in metrics)
        stress='\n'.join(f"| {name} | {row['Portfolio return']:.1%} | {row['Loss (USD)']:,.2f} | {row['Remaining value (USD)']:,.2f} |" for name,row in result['stress'].iterrows())
        return (f"# Professional analysis report\n\n{result['prices'].index[0].date()}–{result['prices'].index[-1].date()} · {len(w)} assets · {len(result['returns'])} observations · USD {result['total']:,.2f}\n\n"
                f"## Portfolio risk\n\nThe daily-rebalanced portfolio returned {r['cumulative_return']:+.2%} over the sample, with annualised volatility of {r['annual_volatility']:.2%} and maximum drawdown of {r['max_drawdown']:.2%}.\n\n"
                f"| Metric | Value |\n|---|---:|\n{table}\n\n## Concentration and common factors\n\n{concentration}\n\nPCA: {pca_text}\n\n"
                f"## Volatility dynamics\n\n{time_text}\n\nRolling window: {t['window']} sessions; EWMA decay: {t['decay']:.2f}.\n\n"
                f"## Stress exposure\n\nA parallel 20% decline implies a loss of USD {result['total']*.2:,.2f} on input capital. Scenario outcomes use current input weights; they are not probability estimates.\n\n"
                f"| Scenario | Return | Loss (USD) | Remaining (USD) |\n|---|---:|---:|---:|\n{stress}\n\n"
                f"## Data and assumptions\n\nSource: {result.get('provider',PROVIDER)}. Basis: {basis}. Constant target weights; daily rebalancing; fees/taxes excluded. Historical statistics do not forecast future outcomes; stress scenarios are hypothetical.")
    corr_text = (f"Their average co-movement score was {upper.mean():.2f}, on a scale from -1 (opposite movement) to +1 (movement together). "
                 'Several holdings can still fall at the same time; different names alone do not guarantee protection.' if len(upper)
                 else 'With one investment, all of your money depends on that holding. Add other investments to compare how their prices move together.')
    if t['previous'] is None:
        change = 'There is not enough history to compare the past month with the previous six months.'
    else:
        direction = 'higher than' if t['recent']>t['previous'] else 'lower than' if t['recent']<t['previous'] else 'equal to'
        change = f"Daily price swings over the last 20 trading days (about a month) measured {t['recent']/np.sqrt(TRADING_DAYS):.2%}, {direction} {t['previous']/np.sqrt(TRADING_DAYS):.2%} over the previous 126 trading days (about six months). This describes what happened in those periods; it does not establish what will happen next."
    losses = '; '.join(f"a {abs(row['Portfolio return']):.0%} market decline: USD {row['Loss (USD)']:,.2f} loss, USD {row['Remaining value (USD)']:,.2f} remaining" for _,row in result['stress'].iloc[:3].iterrows())
    top = w.idxmax().split('|')[0]
    asset_word = 'asset' if len(w)==1 else 'assets'
    return '\n\n'.join([
        f"# Your portfolio risk report\n\nAnalysis: {result['prices'].index[0].date()} to {result['prices'].index[-1].date()}, {len(result['returns'])} daily returns. Input capital: USD {result['total']:,.2f}.",
        f"## 1. How much has my portfolio moved?\n\nDaily price swings measured {r['annual_volatility']/np.sqrt(TRADING_DAYS):.2%}. This measures how spread out the daily changes were; individual days could move much more. The same measure scaled to a year was {r['annual_volatility']:.1%}, not a promised return or a limit on losses. The largest fall from an earlier high was {abs(r['max_drawdown']):.1%}. Over the full period, the portfolio changed by {r['cumulative_return']:.1%}.",
        f"## 2. Am I relying on just a few investments?\n\nYou selected {len(w)} {asset_word}. Your biggest holding is {top}: {w.max():.1%} of your money, or USD {w.max()*result['total']:,.2f} of the amount you entered. {corr_text} This check cannot tell whether different funds own the same companies.",
        '## 3. Has my portfolio risk increased recently?\n\n'+change,
        '## 4. How much could I lose under hypothetical declines?\n\n'+losses+'. These assume every asset falls by the stated percentage at the same time; they are scenarios, not forecasts.',
        f"## What this example assumes\n\nWe replayed your chosen mix over the dates above, returning it to the same percentages each day. Prices use {basis}. Fees and taxes are not included. The money you entered is used to illustrate losses, not to reconstruct your actual account. These are educational explanations, not investment recommendations or forecasts."
    ])


# %% Shared application service
def run_analysis(store, client, identifiers, amounts, start, end, window=20, threshold=0.9, decay=0.94, custom=None, refresh=False):
    weights,total=allocations(identifiers,amounts)
    tag=getattr(client,'source_tag',None)
    if tag and any((not ident.endswith('|'+tag) if tag in ('PUBLIC','YFINANCE','MIX') else ident.endswith(('|PUBLIC','|YFINANCE','|MIX'))) for ident in identifiers):
        raise UserError('Please reselect your assets after changing the data source.')
    start,end=validate_dates(start,end)
    # Validate parameters before making any external requests.
    time_risk(pd.Series(dtype=float),window,decay)
    pca_analysis(pd.DataFrame(),threshold)
    stress=stress_tests(weights,total,custom)
    series=[]; audits=[]
    for ident in identifiers:
        asset=store.asset(ident)
        prices,audit=store.load(asset,start,end,client,refresh)
        series.append(prices.rename(ident)); audits.append({'asset':ident,**audit})
    prices,returns,alignment=align_prices(series)
    risk=portfolio_risk(prices,returns,weights)
    result={'weights':weights,'total':total,'prices':prices,'returns':returns,'risk':risk,
            'provider':getattr(client,'provider',PROVIDER),'price_basis':getattr(client,'basis',PRICE_BASIS),
            'pca':pca_analysis(returns,threshold),'time':time_risk(risk['daily'],window,decay),
            'stress':stress,'audit':pd.DataFrame(audits),'alignment':alignment,'requested_period':(start,end)}
    result['report']=risk_report(result)
    return result
