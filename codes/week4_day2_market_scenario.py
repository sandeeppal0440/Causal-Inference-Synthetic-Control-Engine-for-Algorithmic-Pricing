from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
import pandas as pd

ALIASES = {
 'date':['date','transaction_date','pricing_date','business_date','order_date','day','period'],
 'product':['product','product_id','product_name','sku','item','item_id','product_code'],
 'region':['region','market','country','geography','territory','sales_region'],
 'own_price':['own_price','our_price','selling_price','unit_price','price','avg_price','average_price','current_price','retail_price'],
 'competitor_price':['competitor_price','competitor_avg_price','comp_price','market_price','benchmark_price','rival_price','competitor_unit_price'],
 'revenue':['revenue','sales','total_revenue','net_revenue','sales_amount'],
 'units':['units','units_sold','quantity','qty','volume','sales_quantity'],
 'promotion':['promotion','promo','promotion_flag','is_promo','discount_flag'],
 'currency':['currency','currency_code','price_currency'],
}
SUPPORTED={'.csv','.xlsx','.xls','.parquet'}
EXCLUDED={'.git','.venv','venv','env','__pycache__','node_modules'}

def norm(x): return re.sub(r'[^a-z0-9]+','',str(x).strip().lower())
def col_for(columns, logical):
    lookup={norm(c):c for c in columns}
    return next((lookup[norm(a)] for a in ALIASES[logical] if norm(a) in lookup),None)
def read_table(p):
    if p.suffix.lower()=='.csv':
        err=None
        for enc in ('utf-8-sig','utf-8','cp1252','latin1'):
            try: return pd.read_csv(p,encoding=enc,low_memory=False)
            except UnicodeDecodeError as e: err=e
        raise RuntimeError(f'Cannot decode {p}: {err}')
    if p.suffix.lower() in {'.xlsx','.xls'}: return pd.read_excel(p)
    if p.suffix.lower()=='.parquet': return pd.read_parquet(p)
    raise ValueError(f'Unsupported input: {p}')
def numeric(s):
    return pd.to_numeric(s.astype('string').str.replace(',','',regex=False).str.replace(r'[^0-9eE+.\-]','',regex=True),errors='coerce')
def normalize(df, filename):
    m={k:col_for(df.columns,k) for k in ALIASES}
    out=pd.DataFrame(index=df.index)
    for k in ('product','region','currency','promotion'):
        out[k]=df[m[k]].astype('string').str.strip() if m[k] else pd.Series(pd.NA,index=df.index,dtype='string')
    out['date']=pd.to_datetime(df[m['date']],errors='coerce') if m['date'] else pd.NaT
    for k in ('own_price','competitor_price','revenue','units'):
        out[k]=numeric(df[m[k]]) if m[k] else float('nan')
    out['_source_file']=filename
    return out.reset_index(drop=True),m
def find_files(root,outdir):
    out=[]
    for p in root.rglob('*'):
        if not p.is_file() or p.suffix.lower() not in SUPPORTED: continue
        if any(x.lower() in EXCLUDED for x in p.parts): continue
        try: p.resolve().relative_to(outdir.resolve()); continue
        except ValueError: pass
        out.append(p)
    return out
def choose(files,explicit,root,terms,label):
    if explicit:
        p=Path(explicit); p=p if p.is_absolute() else root/p
        if not p.exists(): raise FileNotFoundError(f'{label} file not found: {p}')
        return p
    ranked=[]
    for p in files:
        n=norm(p.stem); score=sum(10 for t in terms if norm(t) in n)
        if score: ranked.append((score,len(str(p)),p))
    return sorted(ranked,key=lambda x:(-x[0],x[1]))[0][2] if ranked else None
def aggregate_panel(df):
    keys=[k for k in ('date','product','region') if df[k].notna().any()]
    if not keys: raise ValueError('Historical panel has no usable date/product/region key. Check columns or pass --panel.')
    w=df.copy()
    for k in keys: w[k]=w[k].astype('string').fillna('UNKNOWN')
    agg={}
    for k in ('own_price','revenue','units'):
        if w[k].notna().any(): agg[k]='mean' if k=='own_price' else 'sum'
    for k in ('promotion','currency'):
        if w[k].notna().any(): agg[k]=lambda s: s.dropna().mode().iloc[0] if not s.dropna().mode().empty else pd.NA
    return w.groupby(keys,dropna=False).agg(agg).reset_index() if agg else w[keys].drop_duplicates()
def aggregate_comp(df, keys=None):
    keys=keys or [k for k in ('date','product','region') if df[k].notna().any()]
    if not keys: raise ValueError('Competitor file has no usable date/product/region key. Check columns or pass --competitor.')
    w=df.copy()
    for k in keys: w[k]=w[k].astype('string').fillna('UNKNOWN')
    return w.groupby(keys,dropna=False).agg(
        competitor_price_benchmark=('competitor_price','median'),
        competitor_price_low=('competitor_price','min'),
        competitor_price_high=('competitor_price','max'),
        competitor_observation_count=('competitor_price','count')).reset_index()
def build_context(panel_path,comp_path):
    p_raw=read_table(panel_path) if panel_path else None
    c_raw=read_table(comp_path) if comp_path else None
    if p_raw is None and c_raw is None: raise FileNotFoundError('No panel or competitor file found. Supply --panel and/or --competitor.')
    p,pmap=normalize(p_raw,panel_path.name) if p_raw is not None else (None,{})
    c,cmap=normalize(c_raw,comp_path.name) if c_raw is not None else (None,{})
    # If one source already contains both own and competitor prices, avoid a needless self-merge.
    if p is not None and p['competitor_price'].notna().any(): base=aggregate_panel(p); comp_source=p
    elif c is not None and c['own_price'].notna().any(): base=aggregate_panel(c); comp_source=c
    elif p is not None: base=aggregate_panel(p); comp_source=c
    else: base=aggregate_panel(c); comp_source=c
    if comp_source is not None and comp_source['competitor_price'].notna().any():
        keys=[k for k in ('date','product','region') if k in base.columns and comp_source[k].notna().any()]
        if not keys: raise ValueError('No common keys to match own-price and competitor-price data.')
        # Aggregate competitor observations to the historical panel grain. This also
        # handles a competitor feed that has finer date detail than the panel.
        ca=aggregate_comp(comp_source, keys)
        for k in keys:
            base[k]=base[k].astype('string').fillna('UNKNOWN'); ca[k]=ca[k].astype('string').fillna('UNKNOWN')
        ctx=base.merge(ca,on=keys,how='left',validate='many_to_one')
    else:
        ctx=base.copy()
        for k in ('competitor_price_benchmark','competitor_price_low','competitor_price_high'): ctx[k]=float('nan')
        ctx['competitor_observation_count']=0
    for k in ('own_price','competitor_price_benchmark'):
        if k not in ctx: ctx[k]=float('nan')
    ctx['price_gap']=ctx.own_price-ctx.competitor_price_benchmark
    valid=ctx.competitor_price_benchmark.gt(0)
    ctx['price_ratio']=(ctx.own_price/ctx.competitor_price_benchmark).where(valid)
    ctx['price_gap_pct']=(ctx.price_ratio-1).where(valid)
    ctx['price_index']=ctx.price_ratio*100
    ctx['price_position']='UNAVAILABLE'
    ctx.loc[ctx.price_ratio.lt(1),'price_position']='BELOW_COMPETITOR'
    ctx.loc[ctx.price_ratio.eq(1),'price_position']='AT_COMPETITOR'
    ctx.loc[ctx.price_ratio.gt(1),'price_position']='ABOVE_COMPETITOR'
    return ctx,pmap,cmap

def scenario_template(ctx,max_change):
    x=ctx.copy(); x['scenario_price']=pd.NA; x['scenario_price_change_pct']=pd.NA
    x['allowed_change_min']=-max_change; x['allowed_change_max']=max_change
    x['scenario_price_min']=x.own_price*(1-max_change); x['scenario_price_max']=x.own_price*(1+max_change)
    x['scenario_status']='WAITING_FOR_USER_INPUT'
    x['scenario_validation_message']=f'Enter a positive scenario_price; default technical guardrail +/-{max_change:.0%}. Confirm policy with Product Manager.'
    preferred=[k for k in ('date','product','region','own_price','competitor_price_benchmark','competitor_price_low','competitor_price_high','price_gap','price_gap_pct','price_ratio','price_index','price_position','currency','revenue','units','promotion','scenario_price','scenario_price_change_pct','allowed_change_min','allowed_change_max','scenario_price_min','scenario_price_max','scenario_status','scenario_validation_message') if k in x.columns]
    return x[preferred]
def validate_scenario(path,max_change):
    d=read_table(path); lookup={norm(c):c for c in d.columns}
    sc=lookup.get('scenarioprice'); base=next((lookup[k] for k in ('ownprice','baselineprice','currentprice') if k in lookup),None)
    bench=next((lookup[k] for k in ('competitorpricebenchmark','competitorprice','benchmarkprice') if k in lookup),None)
    if sc is None: d['validation_status']='ERROR'; d['validation_message']='Missing scenario_price column.'; return d
    if base is None: d['validation_status']='REVIEW'; d['validation_message']='Baseline own price column not found; range check skipped.'; return d
    sv=pd.to_numeric(d[sc],errors='coerce'); bv=pd.to_numeric(d[base],errors='coerce'); cv=pd.to_numeric(d[bench],errors='coerce') if bench else pd.Series(float('nan'),index=d.index)
    statuses=[]; messages=[]
    for i in d.index:
        issues=[]; price=sv.loc[i]; b=bv.loc[i]
        if pd.isna(price): issues.append('scenario_price missing or non-numeric')
        elif price<=0: issues.append('scenario_price must be positive')
        if pd.isna(b) or b<=0: issues.append('baseline own price missing or non-positive')
        elif pd.notna(price) and price>0 and abs(price/b-1)>max_change: issues.append(f'change exceeds +/-{max_change:.0%} guardrail')
        if pd.notna(cv.loc[i]) and cv.loc[i]<=0: issues.append('competitor benchmark non-positive')
        statuses.append('ERROR' if issues else 'PASS'); messages.append('; '.join(issues) if issues else 'Scenario input passed configured checks.')
    d['validation_status']=statuses; d['validation_message']=messages
    return d

def main():
    ap=argparse.ArgumentParser(description='Week 4 Day 2 Member 2 competitor pricing scenario input preparation')
    ap.add_argument('--root',default='.',help='Project root folder')
    ap.add_argument('--panel',default=None,help='Historical panel path relative to root or absolute')
    ap.add_argument('--competitor',default=None,help='Competitor pricing path relative to root or absolute')
    ap.add_argument('--output',default='outputs/',help='Output directory relative to root')
    ap.add_argument('--scenario-file',default=None,help='Optional completed scenario file to validate')
    ap.add_argument('--max-change',type=float,default=.30,help='Technical guardrail as decimal; default .30 (30 percent)')
    a=ap.parse_args(); root=Path(a.root).expanduser().resolve()
    if not root.is_dir(): raise FileNotFoundError(f'Project root does not exist: {root}')
    if not 0<a.max_change<=1: raise ValueError('--max-change must be >0 and <=1, e.g. 0.30')
    out=(root/a.output).resolve(); files=find_files(root,out)
    panel=choose(files,a.panel,root,['regional_product_daily_aggregated_new','regional_product_daily_aggregated','regional_transactions','transaction_panel','historical_panel'],'historical panel')
    comp=choose(files,a.competitor,root,['competitor_pricing','competitor_price','market_pricing'],'competitor pricing')
    ctx,pmap,cmap=build_context(panel,comp); out.mkdir(parents=True,exist_ok=True)
    ctx.to_csv(out/'week4_day2_market_pricing_context.csv',index=False,encoding='utf-8-sig')
    scenario_template(ctx,a.max_change).to_csv(out/'week4_day2_scenario_inputs_template.csv',index=False,encoding='utf-8-sig')
    panel_label=panel.relative_to(root).as_posix() if panel and panel.is_relative_to(root) else (panel.name if panel else None)
    comp_label=comp.relative_to(root).as_posix() if comp and comp.is_relative_to(root) else (comp.name if comp else None)
    (out/'week4_day2_column_mapping.json').write_text(json.dumps({'historical_panel':panel_label,'competitor_file':comp_label,'panel_mapping':pmap,'competitor_mapping':cmap,'review_required':True},indent=2,default=str),encoding='utf-8')
    contract={'project':'Causal Inference & Synthetic Control Engine for Algorithmic Pricing','week':4,'day':2,'owner':'Sandeep Pal - Member 2','purpose':'Competitor-price context and validated inputs for interactive what-if pricing scenarios.','grain':[k for k in ('date','product','region') if k in ctx.columns],'definitions':{'price_gap':'own_price - competitor_price_benchmark','price_gap_pct':'own_price / competitor_price_benchmark - 1 (decimal fraction)','price_ratio':'own_price / competitor_price_benchmark','price_index':'price_ratio * 100; 100 means parity'},'scenario_price':'Positive hypothetical own selling price entered by the app user.','default_guardrail':{'absolute_change':a.max_change,'note':'Technical default only; Product Manager must approve commercial policy.'},'missing_data_policy':'Do not impute missing own or competitor prices.','causal_boundary':'No ATE/CATE, counterfactual revenue, or revenue-uplift estimation.'}
    (out/'week4_day2_scenario_input_contract.json').write_text(json.dumps(contract,indent=2),encoding='utf-8')
    keys=[k for k in ('date','product','region') if k in ctx.columns]; dup=int(ctx.duplicated(keys,keep=False).sum()) if keys else 0
    checks=[('rows in market context',len(ctx),'INFO','Output row count'),('missing own price',int(ctx.own_price.isna().sum()),'REVIEW','Do not impute automatically'),('non-positive own price',int((ctx.own_price.notna()&ctx.own_price.le(0)).sum()),'REVIEW','Investigate'),('missing competitor benchmark',int(ctx.competitor_price_benchmark.isna().sum()),'REVIEW','Check matching coverage'),('non-positive competitor benchmark',int((ctx.competitor_price_benchmark.notna()&ctx.competitor_price_benchmark.le(0)).sum()),'REVIEW','Investigate'),('duplicate output keys',dup,'REVIEW','Check aggregation grain')]
    pd.DataFrame(checks,columns=['check','affected_rows','status','note']).to_csv(out/'week4_day2_validation_summary.csv',index=False,encoding='utf-8-sig')
    seg=[k for k in ('product','region') if k in ctx.columns]
    if seg:
        sm=ctx.groupby(seg,dropna=False).agg(row_count=('own_price','size'),own_price_median=('own_price','median'),competitor_benchmark_median=('competitor_price_benchmark','median'),price_index_median=('price_index','median'),price_gap_pct_median=('price_gap_pct','median')).reset_index()
    else: sm=pd.DataFrame([{'row_count':len(ctx),'own_price_median':ctx.own_price.median(),'competitor_benchmark_median':ctx.competitor_price_benchmark.median(),'price_index_median':ctx.price_index.median()}])
    sm.to_csv(out/'week4_day2_market_pricing_segment_summary.csv',index=False,encoding='utf-8-sig')
    if a.scenario_file:
        sp=Path(a.scenario_file); sp=sp if sp.is_absolute() else root/sp
        if not sp.exists(): raise FileNotFoundError(f'Scenario file not found: {sp}')
        validate_scenario(sp,a.max_change).to_csv(out/'week4_day2_scenario_validation_results.csv',index=False,encoding='utf-8-sig')
    readme=f'''# Week 4 Day 2 - Member 2: Sandeep Pal\n\nHistorical panel: {panel_label}\nCompetitor file: {comp_label}\n\nOutputs:\n- market_pricing_context.csv\n- scenario_inputs_template.csv\n- week4_day2_column_mapping.json\n- week4_day2_scenario_input_contract.json\n- week4_day2_validation_summary.csv\n- week4_day2_market_pricing_segment_summary.csv\n\nMetrics: price_gap = own - competitor benchmark; price_gap_pct = own / benchmark - 1; price_ratio = own / benchmark; price_index = ratio * 100 (100 = parity).\n\nDefault technical scenario guardrail: +/-{a.max_change:.0%} of baseline own price. This is not an approved commercial policy. Confirm it with the Product Manager.\n\nReview detected column mappings, currency, price units, date grain, match coverage and all REVIEW checks. Missing prices are not imputed. This script does not estimate ATE/CATE or revenue uplift and does not modify source data.\n'''
    (out/'week4_day2_README.md').write_text(readme,encoding='utf-8')
    print('\nWEEK 4 DAY 2 - MEMBER 2 COMPLETED')
    print(f'Historical panel: {panel}\nCompetitor file: {comp}\nRows: {len(ctx):,}\nOutput folder: {out}')
    for f in sorted(out.iterdir()): print(' -',f.name)
    print('Review mappings, currency, units, date grain and validation results before committing.')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'ERROR: {exc}',file=sys.stderr)
        print('Check input paths/column names. Use --panel and --competitor to specify files explicitly.',file=sys.stderr)
        sys.exit(1)