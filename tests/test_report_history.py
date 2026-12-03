"""Saved reports are durable snapshots, independent of future requests."""
import json
import pytest
from test_project import ASSET, FakeClient
from test_dashboard_workspaces import dispatch, walk
from risk_core import PriceStore, UserError, run_analysis, risk_report
from report_history import ReportHistory
from dashboard import create_app, render_results


def saved_example(tmp_path):
    store=PriceStore(tmp_path/'history.sqlite');store.save_assets([ASSET])
    result=run_analysis(store,FakeClient(),[ASSET['asset_id']],[1000],'2024-01-01','2024-12-31')
    views={mode:render_results(result,mode) for mode in ('personal','professional')}
    history=ReportHistory(store)
    ident=history.save(result,'First portfolio',{'window':20,'threshold':.9,'decay':.94},views)
    return store,result,ident


def test_saved_report_survives_new_store_and_original_result_changes(tmp_path):
    store,result,ident=saved_example(tmp_path)
    original=risk_report(result,'professional')
    result['risk']['annual_volatility']=.99
    history=ReportHistory(PriceStore(store.path))
    record=history.get(ident);snapshot=record['snapshot']
    assert record['name']=='First portfolio' and history.list()[0]['id']==ident
    assert snapshot['professional_report']==original
    assert snapshot['metrics']['annual_volatility']!=.99
    assert snapshot['holdings']==[{'asset':'AAPL','amount':1000.0,'weight':1.0}]
    assert snapshot['wealth']['values'][0]==1.0
    with pytest.raises(UserError,match='could not be found'): history.get(99999)


def test_history_opens_professional_text_and_charts_without_new_market_calls(tmp_path):
    store,result,ident=saved_example(tmp_path)
    class NoNetwork:
        def history(self,*args): raise AssertionError('Saved views must not fetch history')
        def search(self,*args): raise AssertionError('Saved views must not search')
    app=create_app(store,NoNetwork())
    opened=dispatch(app,'history-snapshot.children',[('history-open','value',ident),('history-audience','value','professional')])
    nodes=list(walk(opened));markdown=[node['props']['children'] for node in nodes if node.get('type')=='Markdown']
    assert any('Professional analysis report' in text and 'Volatility dynamics' in text for text in markdown)
    assert len([node for node in nodes if node.get('type')=='Graph'])==6  # One-asset PCA unavailable.
    downloaded=dispatch(app,'history-download.data',[('history-download-button','n_clicks',1)],
                        [('history-open','value',ident),('history-audience','value','professional')])
    exported=downloaded['history-download']['data']
    assert exported['filename'].endswith('.html')
    assert 'Professional analysis report' in exported['content']
    assert exported['content'].count('<section class="chart">')==6
    assert exported['content'].index('Volatility dynamics')<exported['content'].index('Charts (6)')


def test_comparison_discloses_different_periods_and_preserves_original_curves(tmp_path):
    store,result,first=saved_example(tmp_path)
    history=ReportHistory(store)
    result['provider']='Different source'
    second=history.save(result,'Second portfolio')
    app=create_app(store,FakeClient())
    compared=dispatch(app,'history-comparison.children',[('history-compare','value',[first,second])])
    assert 'Periods or sources differ' in json.dumps(compared)
    graphs=[node for node in walk(compared) if node.get('type')=='Graph']
    assert len(graphs)==1 and len(graphs[0]['props']['figure']['data'])==2
    table=next(node for node in walk(compared) if node.get('type')=='DataTable')
    assert [row['Capital (USD)'] for row in table['props']['data']]==[1000,1000]
    same=history.save({**result,'provider':history.get(first)['source']},'Same source')
    compared=dispatch(app,'history-comparison.children',[('history-compare','value',[first,same])])
    assert 'same source and historical period' in json.dumps(compared)


def test_prepare_does_not_save_and_manual_click_saves_exactly_once(tmp_path):
    store=PriceStore(tmp_path/'manual.sqlite');store.save_assets([ASSET])
    result=run_analysis(store,FakeClient(),[ASSET['asset_id']],[1000],'2024-01-01','2024-12-31')
    history=ReportHistory(store);pending=history.prepare(result)
    assert history.list()==[]
    app=create_app(store,FakeClient())
    inputs=[('personal-save-button','n_clicks',1),('personal-pending-analysis','data',pending)]
    saved=dispatch(app,'..personal-save-message.children',inputs,
        [('personal-portfolio-name','value','Manually named'),('personal-saved-run','data',None)],changed='personal-save-button.n_clicks')
    record=saved['personal-saved-run']['data']
    assert history.get(record['id'])['name']=='Manually named'
    disabled=dispatch(app,'personal-save-button.disabled',[('personal-pending-analysis','data',pending),('personal-saved-run','data',record)])
    assert disabled['personal-save-button']['disabled'] is True
    dispatch(app,'..personal-save-message.children',inputs,
        [('personal-portfolio-name','value','Duplicate'),('personal-saved-run','data',record)],changed='personal-save-button.n_clicks')
    assert len(history.list())==1
