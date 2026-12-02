"""One Dash interface, shared data and analytical functions."""
# %% Dashboard imports
from datetime import date, timedelta
from dash import Dash, html, dcc, dash_table, Input, Output, State, no_update
import logging
from risk_core import *
from risk_charts import analysis_figures


# %% Dashboard presentation helpers
CSS = """
*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:#223249;font-family:Arial,sans-serif;font-size:15px}
.shell{max-width:1440px;margin:auto;padding:28px}.top{display:flex;justify-content:space-between;align-items:center;gap:24px;margin-bottom:24px}
h1{font-size:28px;letter-spacing:-.6px;margin:0 0 8px}h2{font-size:21px;margin:0 0 18px}h3{font-size:17px;margin:18px 0 12px}
p{line-height:1.65}.muted{color:#5c6d82;font-size:13px;line-height:1.6}.workspace{display:grid;grid-template-columns:365px minmax(0,1fr);gap:24px;align-items:start}
.panel,.card{background:white;border:1px solid #dce4ee;border-radius:12px;padding:22px}.panel{position:sticky;top:18px}
label{display:block;font-size:13px;font-weight:bold;margin:20px 0 8px}button{cursor:pointer;background:#1756a9;color:white;border:0;border-radius:7px;padding:12px 18px;font-size:14px;font-weight:bold}
button:hover{background:#103f7e}button:disabled{opacity:.55;cursor:wait}.primary{width:100%;margin-top:22px}.search{display:flex;gap:8px}.search input{width:100%;min-width:0}
input{border:1px solid #b9c7d9;border-radius:5px;padding:10px;font-size:14px}.charts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}
.chart{min-width:0;background:white;border:1px solid #dce4ee;border-radius:10px;overflow:hidden}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:18px 0}
.metric{padding:18px;background:white;border:1px solid #dce4ee;border-radius:10px}.metric strong{display:block;font-size:26px;margin-top:12px}.note{padding:14px 16px;background:#eef4fd;border-radius:8px;line-height:1.6;font-size:13px;margin:14px 0}
.error{color:#923b19;line-height:1.6;margin-top:12px}.report{background:white;border:1px solid #dce4ee;border-radius:12px;padding:28px;margin:18px 0}.report h1{font-size:24px}.report h2{font-size:18px;margin-top:25px}.report p{line-height:1.75}
.params{border-top:1px solid #e1e8f0;margin-top:22px;padding-top:8px}.download{background:#eaf1fb;color:#1756a9}.status{margin:12px 0;font-size:13px}.empty{min-height:430px;display:flex;align-items:center;justify-content:center;text-align:center;padding:35px}
.DateInput_input{font-size:13px!important}.DateInput{width:123px!important}.DateRangePickerInput{border-radius:5px}.dash-table-container{margin-top:16px}footer{margin-top:24px}
@media(max-width:1050px){.workspace{grid-template-columns:310px minmax(0,1fr)}.charts{grid-template-columns:1fr}.shell{padding:18px}.panel{padding:16px}.metrics{grid-template-columns:1fr}}
@media(max-width:740px){.workspace{grid-template-columns:1fr}.panel{position:static}.top{display:block}.charts{grid-template-columns:1fr}.metrics{grid-template-columns:1fr}.shell{padding:12px}h1{font-size:24px}}
"""


def metric(label,value):
    return html.Div([html.Span(label,className='muted'),html.Strong(value)],className='metric')


def graph_card(fig):
    return html.Div(dcc.Graph(figure=fig,config={'displaylogo':False,'responsive':True}),className='chart')


def render_results(result, mode):
    figs=analysis_figures(result)
    r=result['risk']; start,end=result['prices'].index[[0,-1]]
    common=[html.Div(f"Last completed analysis: {start.date()} to {end.date()} · {len(result['returns']):,} daily returns · Twelve Data · {PRICE_BASIS}",className='note'),
            html.Div([metric('Annualised volatility',f"{r['annual_volatility']:.1%}"),metric('Maximum drawdown',f"{r['max_drawdown']:.1%}"),metric('Cumulative price return',f"{r['cumulative_return']:.1%}")],className='metrics')]
    if result['alignment']['excluded_dates']:
        common.append(html.Div(f"{result['alignment']['excluded_dates']} dates were excluded to retain the latest uninterrupted common history. No missing prices were filled.",className='note'))
    if mode=='personal':
        return common+[html.Div(dcc.Markdown(result['report']),className='report'),
                       html.Div([graph_card(figs[k]) for k in ('cumulative','weights','volatility','stress')],className='charts')]
    p=result['pca']
    pca_content=[html.Div(p['reason'],className='note')] if not p['available'] else [
        html.Div(f"{p['retained']} component(s) reach the {p['threshold']:.0%} threshold. Components describe shared standardized-return movement; explained variance is not portfolio risk contribution. Signs are arbitrary.",className='note'),
        html.Div([graph_card(figs['pca_variance']),graph_card(figs['pca_coefficients'])],className='charts')]
    rolling_note=f"Rolling window: {result['time']['window']} trading days. EWMA is a zero-mean, next-session volatility estimate with a 20-return initialization and decay {result['time']['decay']:.2f}."
    if result['time']['previous'] is not None:
        rolling_note+=f" Latest 20-day volatility: {result['time']['recent']:.1%}; preceding 126-day volatility: {result['time']['previous']:.1%}. The periods do not overlap; this is a descriptive comparison."
    else:
        rolling_note+=' At least 146 returns are needed for the latest-20 versus preceding-126 comparison.'
    if result['time']['rolling'].dropna().empty:
        rolling_note+=' The selected rolling window exceeds available history; EWMA and other valid modules remain available.'
    return common+[
        html.H3('Portfolio risk and diversification'),html.Div([graph_card(figs[k]) for k in ('cumulative','drawdown','weights','correlation')],className='charts'),
        html.H3('Principal component analysis'),*pca_content,
        html.H3('Time series risk'),html.Div(rolling_note,className='note'),graph_card(figs['volatility']),
        html.H3('Stress testing'),html.Div('Market scenarios apply the same decline to every asset. Custom shocks use the asset-level percentages entered in the portfolio table. Losses are hypothetical; negative loss means a gain.',className='note'),graph_card(figs['stress']),
        dash_table.DataTable(data=result['stress'].reset_index().to_dict('records'),columns=[{'name':x,'id':x,**({'type':'numeric','format':{'specifier':'.1%' if x=='Portfolio return' else '$,.2f'}} if x!='Scenario' else {})} for x in result['stress'].reset_index().columns],style_table={'overflowX':'auto'},style_cell={'textAlign':'left','padding':'10px','fontFamily':'Arial','fontSize':13}),
        html.Details([html.Summary('Data provenance and assumptions'),html.P('Daily rebalancing; no cash dividends, fees or taxes. Cache freshness: 24 hours. Re-fetching replaces each asset history to avoid mixing split-adjustment vintages.'),
                      html.Pre(result['audit'].to_string(index=False),style={'whiteSpace':'pre-wrap','overflowWrap':'anywhere'})])]


# %% Shared input interface and layout
def create_app(store=None, client=None):
    store=store or PriceStore()
    client=client or TwelveDataClient()
    app=Dash(__name__,title='Portfolio Risk Analysis',suppress_callback_exceptions=True)
    app.index_string='<!DOCTYPE html><html><head>{%metas%}<title>{%title%}</title>{%favicon%}{%css%}<style>'+CSS+'</style></head><body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body></html>'
    today=date.today()
    app.layout=html.Div([
        html.Header([html.Div([html.H1('Portfolio Risk Analysis'),html.Div('Historical evidence. Clear portfolio insights.',className='muted')]),
                     html.Div('US stocks & ETFs · Daily data · USD',className='muted')],className='top'),
        html.Div([
            html.Aside([
                html.H2('Build your portfolio'),
                html.Label('Find a US stock or ETF'),
                html.Div([dcc.Input(id='search-query',placeholder='Apple or AAPL',debounce=True),html.Button('Search',id='search-button',n_clicks=0)],className='search'),
                html.Div(id='search-message',className='status',role='status'),
                dcc.Dropdown(id='assets',multi=True,options=[],placeholder='Search, then select assets',searchable=True),
                html.Div('Remove an asset using its × in the selector. Edit amounts and custom shocks below.',className='muted'),
                dash_table.DataTable(id='holdings',data=[],columns=[{'name':'Asset','id':'symbol','editable':False},{'name':'Amount ($)','id':'amount','type':'numeric'},{'name':'Shock (%)','id':'shock','type':'numeric'}],hidden_columns=['shock'],editable=True,
                                     style_table={'overflowX':'auto'},style_cell={'textAlign':'left','padding':'9px','fontSize':13,'fontFamily':'Arial','minWidth':'75px'},style_header={'fontWeight':'bold','backgroundColor':'#f2f5fa'}),
                html.Div(id='allocation-summary',className='note'),
                html.Label('Historical analysis period'),
                dcc.DatePickerRange(id='dates',start_date='2023-01-01',end_date='2025-12-31',max_date_allowed=today-timedelta(days=1),display_format='YYYY-MM-DD',minimum_nights=0),
                html.Label('User mode'),dcc.RadioItems(id='mode',options=[{'label':' Professional Analysis','value':'professional'},{'label':' Personal Risk Report','value':'personal'}],value='personal',labelStyle={'display':'block','marginBottom':'12px'}),
                html.Div([
                    html.H3('Professional parameters'),html.Label('Rolling window (trading days)'),dcc.Input(id='window',type='number',min=5,max=252,step=1,value=20),
                    html.Label('PCA cumulative variance threshold'),dcc.Slider(id='threshold',min=.5,max=1,step=.05,value=.9,marks={.5:'50%',.75:'75%',1:'100%'}),
                    html.Label('EWMA decay'),dcc.Input(id='decay',type='number',min=.8,max=.99,step=.01,value=.94)
                ],id='professional-parameters',className='params',style={'display':'none'}),
                html.Label('Data refresh'),dcc.Checklist(id='refresh',options=[{'label':' Refresh cached prices from API','value':'yes'}],value=[]),
                html.Button('Run Analysis',id='run',n_clicks=0,className='primary'),
                html.Div('Click Run Analysis to apply changes to inputs or user mode.',className='muted',style={'marginTop':'10px'}),
                html.Div(id='analysis-message',className='error',role='status'),
                html.Button('Download risk report',id='download-button',className='download primary',disabled=True),dcc.Download(id='download'),
                html.Div('An API key is read securely on the server. With the public demo key, asset access is restricted.',className='muted',style={'marginTop':'18px'})
            ],className='panel'),
            html.Main([dcc.Loading(html.Div(id='results',children=html.Div([html.Div([html.H2('Understand your portfolio'),html.P('Search for assets, enter investment amounts, and run your analysis.'),html.P('Explore historical risk or read a plain-English report.',className='muted')])],className='card empty')),type='circle')])
        ],className='workspace'),dcc.Store(id='report-store'),
        html.Footer('Educational analysis only. Historical observations and hypothetical scenarios do not predict future performance.',className='muted')
    ],className='shell')

    # %% Dashboard callbacks: search and allocations
    @app.callback(Output('assets','options'),Output('search-message','children'),Input('search-button','n_clicks'),State('search-query','value'),State('assets','value'),prevent_initial_call=True,
                  running=[(Output('search-button','disabled'),True,False)])
    def search_assets(clicks,query,selected):
        if not query or len(query.strip())<2:
            return no_update,'Please enter at least two characters.'
        try:
            found=store.local_search(query)
            if not found:
                found=client.search(query); store.save_assets(found)
            kept=[store.asset(x) for x in (selected or [])]
            matches={x['asset_id']:x for x in kept+found}
            options=[{'label':f"{x['symbol']} — {x['name']} ({x['exchange']})",'value':x['asset_id']} for x in matches.values()]
            return options,(f'{len(found)} matching asset(s).' if found else "Sorry, we couldn't find that asset.")
        except UserError as exc:
            return no_update,str(exc)
        except Exception:
            logging.exception('Asset search failed')
            return no_update,'Data is temporarily unavailable. Please try again later.'

    @app.callback(Output('holdings','data'),Input('assets','value'),State('holdings','data'))
    def update_holdings(selected,old):
        previous={x['asset_id']:x for x in (old or [])}
        return [previous.get(x,{'asset_id':x,'symbol':store.asset(x)['symbol'],'amount':1000,'shock':-10}) for x in (selected or [])]

    @app.callback(Output('allocation-summary','children'),Input('holdings','data'))
    def show_allocation(rows):
        try:
            w,total=allocations([x['asset_id'] for x in rows],[x.get('amount') for x in rows])
            return [html.Strong(f'Total investment: ${total:,.2f}'),html.Div(' · '.join(f"{x.split('|')[0]} {v:.1%}" for x,v in w.items()))]
        except UserError as exc:
            return str(exc)

    @app.callback(Output('professional-parameters','style'),Output('holdings','hidden_columns'),Input('mode','value'))
    def show_parameters(mode):
        return {'display':'block' if mode=='professional' else 'none'},([] if mode=='professional' else ['shock'])

    # %% Dashboard callbacks: analysis and report export
    @app.callback(Output('results','children'),Output('analysis-message','children'),Output('report-store','data'),Output('download-button','disabled'),
                  Input('run','n_clicks'),State('holdings','data'),State('dates','start_date'),State('dates','end_date'),State('mode','value'),State('window','value'),State('threshold','value'),State('decay','value'),State('refresh','value'),prevent_initial_call=True,
                  running=[(Output('run','disabled'),True,False)])
    def analyze(clicks,rows,start,end,mode,window,threshold,decay,refresh):
        try:
            ids=[x['asset_id'] for x in rows]; amounts=[x.get('amount') for x in rows]
            if mode=='personal':
                window,threshold,decay,custom=20,.9,.94,None
            else:
                if window is None or int(window)!=window:
                    raise UserError('Please choose a whole-number rolling window.')
                window=int(window)
                custom={x['asset_id']:float(x['shock'])/100 for x in rows}
            result=run_analysis(store,client,ids,amounts,start,end,window,threshold,decay,custom,refresh='yes' in (refresh or []))
            return render_results(result,mode),'',result['report'],False
        except (UserError,TypeError,ValueError) as exc:
            msg=str(exc) if isinstance(exc,UserError) else 'Please check all investment amounts and model parameters.'
            return html.Div('Analysis could not be completed for these inputs.',className='note'),msg,None,True
        except Exception:
            logging.exception('Portfolio analysis failed')
            return html.Div('Please try again.',className='note'),'Data is temporarily unavailable. Please try again later.',None,True

    @app.callback(Output('download','data'),Input('download-button','n_clicks'),State('report-store','data'),prevent_initial_call=True)
    def download_report(clicks,report):
        return {'content':report,'filename':'portfolio_risk_report.md'} if report else no_update

    return app
