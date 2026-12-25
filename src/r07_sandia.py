"""Sandia independent source audit and grouped prediction, R07. No data redistribution."""
from pathlib import Path
import csv, io, zipfile, hashlib, json, re, math, sys
from collections import Counter
from decimal import Decimal, ROUND_HALF_EVEN
from fractions import Fraction as F
from datetime import datetime
import numpy as np
import pandas as pd
from scipy.optimize import linprog, nnls
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'; R=ROOT/'results';R.mkdir(exist_ok=True)
HASH={'AnonDB.csv':'8fe450440d989f9aa469f0fc206c76b13021a93dbb6071ddc3a1967fd083440e','AnonDB_descriptions.xlsx':'5e6597a3b34417a409fa2108d4b4391685937959111612db0eefb8963619573a','IV.zip':'8635883ce49c51d015bdbf315c1408fda39d12d55a671d1ddc8b21284334edd7','RefIV.zip':'ab4376f7d04b5accde42e194253592a1abe6831d153f96377808c08b92b27ce4'}
def md5(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def iso(x):return datetime.strptime(str(x),'%m/%d/%Y').date()
def name(x):return str(x).replace('\\','/').removeprefix('./')
def crossing(a,b):
    xs=[]
    for j in range(len(a)-1):
        x,y=a[j],a[j+1];u,v=b[j],b[j+1]
        if not np.isfinite([x,y,u,v]).all():continue
        if x==0 and u>=0:xs.append(u)
        if x*y<0:
            r=u+(v-u)*(-x)/(y-x)
            if r>=0:xs.append(r)
    if len(a) and a[-1]==0 and b[-1]>=0:xs.append(b[-1])
    return max(xs) if xs else np.nan
def read_trace(blob):
    # Vectorized path; independent scalar decimal replay from original file.
    df=pd.read_csv(io.BytesIO(blob))
    assert list(df.columns[-2:])==['V','I']
    V,I=df.V.to_numpy(float),df.I.to_numpy(float)
    ok=np.isfinite(V)&np.isfinite(I); assert ok.all() and len(V)>1
    start=int(np.argmin(V)); end=start+int(np.argmax(V[start:])); assert end>start
    v,i=V[start:end+1],I[start:end+1]; good=(v>=0)&(i>=0)
    assert good.any()
    peak=float(np.max(v[good]*i[good]))
    full=float(np.max(V[(V>=0)&(I>=0)]*I[(V>=0)&(I>=0)]))
    raw=list(csv.DictReader(io.StringIO(blob.decode('utf-8-sig'))))
    # independently parse exact decimals and locate forward segment via scalar min/max index.
    vals=[(Decimal(x['V']),Decimal(x['I'])) for x in raw]
    lo=min(range(len(vals)),key=lambda k:vals[k][0]);hi=max(range(lo,len(vals)),key=lambda k:vals[k][0])
    assert (lo,hi)==(start,end)
    dp=max(a*b for a,b in vals[lo:hi+1] if a>=0 and b>=0)
    assert abs(float(dp)-peak)<=1e-8*max(1,peak)
    isc=crossing(v,i);voc=crossing(i,v);observe=bool(np.isfinite(isc) and np.isfinite(voc))
    return dict(n=len(V),start=start,end=end,forward_points=len(v),p_raw=peak,p_raw_exact=str(dp),p_full=full,Isc_cross=isc,Voc_cross=voc,both_endpoints=observe,bound_excess=peak-isc*voc if observe else np.nan,first_quadrant=int(good.sum()),nonmonotone_V_steps=int(np.sum(np.diff(v)<0)),nonmonotone_I_steps=int(np.sum(np.diff(i)>0)))
def read_zip(p,prefix):
    z=zipfile.ZipFile(p); assert z.testzip() is None
    names=[x for x in z.namelist() if x.startswith(prefix+'/') and x.endswith('.csv') and not Path(x).name.startswith('._')]
    assert len(names)==len(set(names))
    rec={}
    for j,n in enumerate(names):
        rec[n]=read_trace(z.read(n))
        if (j+1)%100==0:print(prefix,j+1,'/',len(names),flush=True)
    return rec,len(z.namelist())
def fnum(x):return float(x) if pd.notna(x) else np.nan
def groupfold(x):return int(hashlib.sha256(('R07-Sandia-v1|'+str(x)).encode()).hexdigest(),16)%5
def module_metrics(df):
    g=df.groupby('module').ae.agg(['mean','max']);return dict(curves=len(df),modules=len(g),module_mean_MAE=float(g['mean'].mean()),module_median_MAE=float(g['mean'].median()),worst_curve=float(df.ae.max()),negative=int((df.pred<0).sum()),within_0p01=int((df.ae<=.01).sum()))
def predictors(rows):
    return np.column_stack([np.ones(len(rows)),rows.elapsed_years.to_numpy(float)])
def train_models(tr,response):
    A=predictors(tr);y=tr[response].to_numpy(float)
    assert np.linalg.matrix_rank(A)==2
    bands=tr.elapsed_days.to_numpy()>730
    assert bands.any() and (~bands).any()
    B=np.array([A[~bands].mean(axis=0),A[bands].mean(axis=0)])
    b=np.array([y[~bands].mean(),y[bands].mean()])
    opt=linprog([0,0,1],A_ub=np.vstack([np.c_[A,-np.ones(len(A))],np.c_[-A,-np.ones(len(A))],np.c_[-A,np.zeros(len(A))]]),b_ub=np.r_[y,-y,np.zeros(len(A))],bounds=[(None,None),(None,None),(0,None)],method='highs')
    assert opt.success
    assert np.min(A@opt.x[:2])>=-1e-8 and np.max(np.abs(A@opt.x[:2]-y))<=opt.x[2]+1e-8
    # Physical minimax: independent exact rational primal-dual certificate from R05 solver.
    from r05_external import constrained_minimax
    rr=[(F(1),F(int(r.elapsed_days),365),F(str(r[response+'_exact']))) for _,r in tr.iterrows()]
    exact=constrained_minimax(rr)['physical']
    status=exact['status']
    if status=='exact':
        bmm=np.array(list(map(float,exact['x'])))
        assert abs(float(exact['radius'])-opt.fun)<1e-7
    else:bmm=opt.x[:2]
    return {'no_change':np.array([1.,0.]),'OLS':np.linalg.lstsq(A,y,rcond=None)[0],'NNLS_coefficients':nnls(A,y)[0],'physical_minimax':bmm,'FFLS_modal':np.linalg.solve(B,b)},status
def main():
    for file,digest in HASH.items():assert md5(D/file)==digest,(file,md5(D/file))
    iv,iv_entries=read_zip(D/'IV.zip','IV');ref,ref_entries=read_zip(D/'RefIV.zip','RefIV')
    m=pd.read_csv(D/'AnonDB.csv',dtype={'Mod_ID':str})
    attrs=['Mod_ID','Make','Model','IV_Date','IV_Time','Ref_IV_Date','Ref_IV_Time','RefIVPath','Pmp_(W)','Vmp_(V)','Imp_(A)','Isc_(A)','Voc_(V)','Measured_Temperature_(C)','Total_Exposure','Nameplate_Pmp_(W)']
    conflicts=[]
    for p,g in m.groupby('IVPath'):
        if len(g)>1 and len(g[attrs].drop_duplicates())>1:conflicts.append(p)
    unique=m.drop_duplicates('IVPath').copy()
    rows=[]
    for _,x in unique.iterrows():
        ip,rp=name(x.IVPath),name(x.RefIVPath)
        a,b=iv.get(ip),ref.get(rp)
        if a is None or b is None:continue
        dates=(iso(x.IV_Date)-iso(x.Ref_IV_Date)).days
        # path and anonymized module identifier crosscheck.
        assert Path(ip).name.split('_')[0]==x.Mod_ID==Path(rp).name.split('_')[0]
        assert Path(ip).stem.rsplit('_',1)[1]==iso(x.IV_Date).strftime('%m%d%Y')
        assert Path(rp).stem.rsplit('_',1)[1]==iso(x.Ref_IV_Date).strftime('%m%d%Y')
        # Decimal source arithmetic and explicitly rounded power W for exact model.
        p=Decimal(a['p_raw_exact']).quantize(Decimal('.001'),rounding=ROUND_HALF_EVEN)
        pr=Decimal(b['p_raw_exact']).quantize(Decimal('.001'),rounding=ROUND_HALF_EVEN)
        rep=Decimal(str(x['Pmp_(W)'])).quantize(Decimal('.001'),rounding=ROUND_HALF_EVEN)
        eligible=dates>0 and p>0 and pr>0 and ip not in {name(v) for v in conflicts}
        raw=F(p)/F(pr) if pr>0 else None;reported=F(rep)/F(pr) if pr>0 else None
        rows.append(dict(module=x.Mod_ID,make=x.Make,model=x.Model,family=f'{x.Make}_{x.Model}',iv_path=ip,ref_path=rp,iv_date=str(iso(x.IV_Date)),ref_date=str(iso(x.Ref_IV_Date)),elapsed_days=dates,elapsed_years=dates/365,exposure_meta=x.Total_Exposure,measured_T=fnum(x['Measured_Temperature_(C)']),nameplate_W=fnum(x['Nameplate_Pmp_(W)']),reported_W=float(rep),raw_W=float(p),reference_W=float(pr),raw_exact_W=str(p),reference_exact_W=str(pr),reported_exact_W=str(rep),ratio_raw=float(raw) if raw is not None else np.nan,ratio_reported=float(reported) if reported is not None else np.nan,ratio_raw_exact=str(raw),ratio_reported_exact=str(reported),eligible=int(eligible),duplicate_conflict=int(ip in {name(v) for v in conflicts}),fold=groupfold(x.Mod_ID),meta_product_W=fnum(x['Vmp_(V)'])*fnum(x['Imp_(A)']),meta_bound_excess_W=float(rep)-fnum(x['Isc_(A)'])*fnum(x['Voc_(V)']),**{'iv_'+k:v for k,v in a.items()},**{'ref_'+k:v for k,v in b.items()}))
    d=pd.DataFrame(rows);d.to_csv(R/'r07_sandia_private_trace_audit.csv',index=False)
    e=d[d.eligible==1].copy(); e.to_csv(R/'r07_sandia_private_eligible.csv',index=False)
    mismatch=sorted(set(name(x) for x in m.IVPath)-set(iv));refmiss=sorted(set(name(x) for x in m.RefIVPath)-set(ref))
    summary=dict(metadata_rows=len(m),unique_iv_paths=m.IVPath.nunique(),unique_ref_paths=m.RefIVPath.nunique(),modules=m.Mod_ID.nunique(),iv_members=len(iv),ref_members=len(ref),iv_zip_entries=iv_entries,ref_zip_entries=ref_entries,iv_points=sum(v['n'] for v in iv.values()),ref_points=sum(v['n'] for v in ref.values()),missing_iv_paths=len(mismatch),missing_ref_paths=len(refmiss),unreferenced_current_files=len(set(iv)-set(name(x) for x in m.IVPath)),unreferenced_ref_files=len(set(ref)-set(name(x) for x in m.RefIVPath)),duplicate_path_excess=len(m)-m.IVPath.nunique(),conflicting_duplicate_paths=len(conflicts),joined=len(d),eligible_curves=len(e),eligible_modules=e.module.nunique(),eligible_families=e.family.nunique(),nonlater=int((d.elapsed_days<=0).sum()),negative_elapsed=int((d.elapsed_days<0).sum()),all_decimal_replays=len(iv)+len(ref),iv_endpoint_observable=sum(v['both_endpoints'] for v in iv.values()),ref_endpoint_observable=sum(v['both_endpoints'] for v in ref.values()),iv_raw_bound_violations_0p1W=sum(v['both_endpoints'] and v['bound_excess']>.1 for v in iv.values()),ref_raw_bound_violations_0p1W=sum(v['both_endpoints'] and v['bound_excess']>.1 for v in ref.values()),meta_bound_violations_0p1W=int((d.meta_bound_excess_W>.1).sum()),raw_vs_report_abs_median_W=float(abs(d.raw_W-d.reported_W).median()),raw_vs_report_abs_max_W=float(abs(d.raw_W-d.reported_W).max()),raw_vs_report_within_1W=int((abs(d.raw_W-d.reported_W)<=1).sum()),max_full_forward_peak_difference_W=max(abs(v['p_raw']-v['p_full']) for v in list(iv.values())+list(ref.values())),meta_product_abs_median_W=float(abs(d.reported_W-d.meta_product_W).median()),meta_product_abs_max_W=float(abs(d.reported_W-d.meta_product_W).max()),fold_counts={str(k):{'curves':len(g),'modules':g.module.nunique()} for k,g in e.groupby('fold')},source_hashes=HASH)
    bydate=d.assign(ae=abs(d.raw_W-d.reported_W)).groupby('iv_date').ae.agg(['count','median','max']).reset_index();bydate.to_csv(R/'r07_date_audit.csv',index=False)
    out=[];fitstatus=[]
    splits=[('group5',str(k),e[e.fold!=k],e[e.fold==k]) for k in range(5)]
    for fam,g in e.groupby('family'):
        if g.module.nunique()>=5:splits.append(('family',str(fam),e[e.family!=fam],g))
    for variant in ['ratio_raw','ratio_reported']:
        for kind,k,tr,te in splits:
            assert not set(tr.module)&set(te.module)
            models,st=train_models(tr,variant);fitstatus.append(dict(variant=variant,split=kind,fold=k,status=st,train_modules=tr.module.nunique(),test_modules=te.module.nunique()))
            for label,b in models.items():
                for (_,x),pred in zip(te.iterrows(),predictors(te)@b):
                    out.append(dict(variant=variant,split=kind,fold=k,module=x.module,iv_path=x.iv_path,model=label,actual=x[variant],pred=float(pred),ae=abs(float(pred)-x[variant]),train_modules=tr.module.nunique()))
    p=pd.DataFrame(out);p.to_csv(R/'r07_sandia_private_predictions.csv',index=False)
    mt=[]
    for (v,s,l),g in p.groupby(['variant','split','model']):
        mt.append(dict(variant=v,split=s,model=l,**module_metrics(g)))
    pd.DataFrame(mt).to_csv(R/'r07_holdout_metrics.csv',index=False)
    summary['fit_status_counts']=dict(Counter(x['status'] for x in fitstatus));summary['predictions']=len(p);summary['metrics']=mt
    (R/'r07_sandia_qa.json').write_text(json.dumps(summary,indent=2,default=lambda x:x.item()))
    pd.DataFrame(fitstatus).to_csv(R/'r07_fit_status.csv',index=False)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('metrics','source_hashes')},indent=2,default=lambda x:x.item()),flush=True)
    print(pd.DataFrame(mt).to_string(index=False),flush=True)
if __name__=='__main__':main()
