"""Source selection, credential handling and audience-specific presentation checks."""
import json
import numpy as np
import pandas as pd
import pytest
from test_project import ASSET, FakeClient, toy_prices
from test_dashboard_workspaces import dispatch, walk, WorkspaceClient
from risk_core import PriceStore, UserError, run_analysis, risk_report, portfolio_risk, pca_analysis, time_risk, stress_tests
from data_sources import PublicDatasetClient, ADJUSTED_BASIS, align_adjustment_vintages, MixDataClient
from dashboard import create_app, render_results


def test_public_dataset_reads_pinned_csvs_and_retains_adjusted_basis(tmp_path):
    cache=tmp_path/'public';cache.mkdir()
    (cache/'market_metadata.json').write_text(json.dumps({'currentVersionNumber':2}))
    pd.DataFrame([{'Symbol':'AAPL','Security Name':'Apple Inc. - Common Stock','ETF':'N','Listing Exchange':'Q','Test Issue':'N'},
                  {'Symbol':'SPY','Security Name':'SPDR S&P 500','ETF':'Y','Listing Exchange':'P','Test Issue':'N'},
                  {'Symbol':'BAD','Security Name':'Example Warrant','ETF':'N','Test Issue':'N'}]).to_csv(cache/'market_2_symbols_valid_meta.csv',index=False)
    prices,_=toy_prices()
    pd.DataFrame({'Date':prices.index,'Close':prices.A*2,'Adj Close':prices.A}).to_csv(cache/'market_2_stocks_AAPL.csv',index=False)
    client=PublicDatasetClient(cache)
    assets=client.search('Apple'); assert len(assets)==1 and assets[0]['asset_id']=='AAPL|PUBLIC'
    assert client.search('SPY')[0]['kind']=='ETF'
    assert client.search('BAD')==[]
    store=PriceStore(tmp_path/'x.sqlite');store.save_assets(assets)
    result=run_analysis(store,client,['AAPL|PUBLIC'],[1000],'2024-01-01','2024-12-31')
    np.testing.assert_allclose(result['prices'].iloc[:,0],prices.A)
    assert result['price_basis']==ADJUSTED_BASIS
    assert result['audit'].iloc[0]['lineage']['version']==2
    with store.connect() as connection:
        row=connection.execute('SELECT provider,basis FROM prices LIMIT 1').fetchone()
        assert row==('Kaggle: jacksoncrow/stock-market-dataset',ADJUSTED_BASIS)
    assert client.calls==0  # Explicit local fixture; no network access in this test.


def test_source_switch_clears_old_selection_and_results(tmp_path):
    app=create_app(PriceStore(tmp_path/'x.sqlite'),WorkspaceClient())
    pattern=json.dumps({'asset':['ALL'],'type':'professional-suggestion'},sort_keys=True,separators=(',',':'))
    result=dispatch(app,'..professional-assets.value',[(pattern,'n_clicks',[]),('professional-source','value','public')],
        [('professional-assets','value',['AAPL|XNGS'])],changed='professional-source.value')
    assert result['professional-assets']['value']==[]
    result=dispatch(app,'..professional-results.children',[('professional-run','n_clicks',1),('professional-source','value','public')],[
        ('professional-holdings','data',[]),('professional-dates','start_date','2015-01-01'),('professional-dates','end_date','2019-12-31'),
        ('professional-window','value',20),('professional-threshold','value',.9),('professional-decay','value',.94),('professional-refresh','value',[])],changed='professional-source.value')
    assert result['professional-download-button']['disabled'] is True
    assert result['professional-report-store']['data'] is None


def test_key_update_never_returns_the_secret_or_persists_it(tmp_path):
    client=WorkspaceClient();app=create_app(PriceStore(tmp_path/'x.sqlite'),client)
    secret='unit-test-only-placeholder'
    result=dispatch(app,'..api-key-message.children',[('api-key-apply','n_clicks',1)],[('api-key-input','value',secret)])
    assert client.key==secret
    assert result['api-key-input']['value']=='' and secret not in json.dumps(result)
    layout=app.server.test_client().get('/_dash-layout').json
    field=next(node for node in walk(layout) if node.get('props',{}).get('id')=='api-key-input')
    assert field['props']['type']=='password' and field['props']['persistence'] is False
    assert secret not in json.dumps(layout)


def test_public_is_default_and_exposes_historical_cutoff(tmp_path):
    app=create_app(PriceStore(tmp_path/'x.sqlite'),WorkspaceClient())
    result=dispatch(app,'..personal-source-note.children',[('personal-source','value','public'),('personal-assets','value',[])],
                    [('personal-dates','start_date',None),('personal-dates','end_date',None)])
    assert result['personal-dates']['max_date_allowed']=='2020-04-01'
    assert '2020' in json.dumps(result['personal-source-note']['children'])
    layout=app.server.test_client().get('/_dash-layout').json
    source=next(node for node in walk(layout) if node.get('props',{}).get('id')=='personal-source')
    assert source['props']['value']=='public'
    assert {option['value'] for option in source['props']['options']}=={'public','yfinance','twelve','mix'}


def test_key_field_only_appears_for_twelve_in_active_workspace(tmp_path):
    app=create_app(PriceStore(tmp_path/'x.sqlite'),WorkspaceClient())
    for personal,professional,path,expected in [('public','public','/personal','none'),
            ('twelve','public','/personal','block'),('twelve','public','/professional','none'),
            ('mix','twelve','/professional','block'),('public','twelve','/history','none'),
            ('yfinance','public','/personal','none')]:
        result=dispatch(app,'api-key-settings.style',[('personal-source','value',personal),('professional-source','value',professional),('page-url','pathname',path)])
        assert result['api-key-settings']['style']['display']==expected


def test_mix_reconciles_adjustment_scale_and_only_fills_missing_dates():
    index=pd.bdate_range('2019-01-01',periods=70)
    secondary=pd.Series(np.arange(70)+100.,index=index)
    primary=secondary.iloc[:45]*3
    combined,audit=align_adjustment_vintages(primary,secondary)
    pd.testing.assert_series_equal(combined,secondary*3)
    assert audit['filled']==25 and audit['scale']==3 and audit['overlap']==45
    changed=secondary.copy();changed.iloc[20]*=1.1
    with pytest.raises(UserError,match='disagree'): align_adjustment_vintages(primary,changed)
    with pytest.raises(UserError,match='overlap'): align_adjustment_vintages(primary.iloc[:10],secondary)


def test_selected_assets_expose_their_own_years_and_shared_bounds(tmp_path):
    store=PriceStore(tmp_path/'x.sqlite');store.save_assets([ASSET])
    client=WorkspaceClient()
    client.coverage=lambda asset:(pd.Timestamp('2010-06-01'),pd.Timestamp('2024-12-31'))
    app=create_app(store,client)
    result=dispatch(app,'..professional-source-note.children',[('professional-source','value','twelve'),('professional-assets','value',[ASSET['asset_id']])],
        [('professional-dates','start_date','2000-01-01'),('professional-dates','end_date','2025-12-31')],changed='professional-assets.value')
    assert result['professional-dates']['min_date_allowed']=='2010-06-01'
    assert result['professional-dates']['max_date_allowed']=='2024-12-31'
    assert result['professional-dates']['start_date']=='2010-06-01'
    assert 'AAPL: 2010' in json.dumps(result['professional-source-note']['children'])


def test_cross_source_cache_cannot_be_reused_as_another_price_definition(tmp_path):
    client=FakeClient();client.source_tag='PUBLIC'
    with pytest.raises(UserError,match='reselect'):
        run_analysis(PriceStore(tmp_path/'x.sqlite'),client,[ASSET['asset_id']],[1000],'2024-01-01','2024-12-31')


def test_personal_and_professional_outputs_use_different_language_same_numbers(tmp_path):
    store=PriceStore(tmp_path/'x.sqlite');store.save_assets([ASSET])
    result=run_analysis(store,FakeClient(),[ASSET['asset_id']],[1000],'2024-01-01','2024-12-31')
    personal=risk_report(result);professional=risk_report(result,'professional')
    assert 'How much has my portfolio moved?' in personal
    assert 'sum of squared weights' not in personal and 'statistically tested regime' not in personal
    assert 'Annualised volatility' in professional and 'PCA:' in professional
    assert 'How much has my portfolio moved?' not in professional
    assert f"{result['risk']['annual_volatility']:.1%}" in personal
    assert f"{result['risk']['annual_volatility']:.2%}" in professional
    plain=json.dumps([item.to_plotly_json() for item in render_results(result,'personal')],default=str)
    concise=json.dumps([item.to_plotly_json() for item in render_results(result,'professional')],default=str)
    assert 'Size of daily price swings' in plain and 'Annualised volatility' in concise
