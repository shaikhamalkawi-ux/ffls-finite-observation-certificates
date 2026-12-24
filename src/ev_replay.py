"""Chronological, externally measured weekly finite-record replay, not plant FFLS."""
import argparse, csv, hashlib, json
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
import numpy as np
import pandas as pd
from robust_audit import exact,greedy,milp,coverage,threshold
ROOT=Path(__file__).resolve().parents[1]
BLOB='fbbb7f41a8a693f2be4e21cdbd5bd46f4c6f078f'
SHA='b886943bf86520f24f5a53870886c4c43709d265cbebdd65e1345321e22cc192'
URL='https://raw.githubusercontent.com/DESL-EPFL/Level-3-EV-charging-dataset/680bc3bb751f86a47db32a5641f09dcfa079caae/Session_data.xlsx'
SCALES=np.array([1,500,2000,1000,1000],dtype=np.int64)
NAMES=['stay_min','energy_Wh','peak_power_W','arrival_SOC_mpp','departure_SOC_mpp']
SUBS=[s for n in range(6) for s in combinations(range(5),n)]
CUT=pd.Timestamp('2023-01-02')
LAMBDAS=[F(0),F(1,2),F(1),F(2),F(4)]
DEMANDS=[1,2,3]
LABEL='Controlled session (0=False, 1=True)'
def source(path):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SHA
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==BLOB
    d=pd.read_excel(path);assert len(d)==1878 and d.Session.is_unique
    d=d.sort_values(['Arrival','Session']).reset_index(drop=True)
    assert d[['Arrival','Departure']].notna().all().all() and (d.Departure>=d.Arrival).all()
    assert d[LABEL].isin([0,1]).all()
    C=d[['Stay (min)','Energy (Wh)','Pmax (W)','SOC arrival','SOC departure']].to_numpy(dtype=float)
    assert np.isfinite(C).all() and (C>=0).all() and (C[:,3:]<=100).all()
    C[:,3:]*=1000
    X=np.rint(C).astype(np.int64)
    d['week']=(d.Arrival.dt.normalize()-pd.to_timedelta(d.Arrival.dt.weekday,unit='D'))
    return d,X
def get_groups(d,X,target):
    groups=[]
    for date,g in d.groupby('week',sort=True):
        a=g.index.to_numpy();i,j=np.triu_indices(len(a),1)
        if target=='decision':
            mask=g[LABEL].to_numpy()[i]!=g[LABEL].to_numpy()[j];i,j=i[mask],j[mask]
        gaps=np.abs(X[a[i]]-X[a[j]])
        groups.append({'date':date,'split':'train' if date<CUT else 'holdout','n':len(a),'pairs':len(i),'gaps':gaps,'idx':a})
    return groups
def mat(g,lam):
    # i64 exact integer comparison; input stress fractions bounded.
    return g['gaps']*lam.denominator>2*lam.numerator*SCALES
def stats(A,s,r):
    if not len(A):return 0,0
    k=int(np.sum(A[:,s].sum(axis=1)>=r)) if len(s) else 0
    return int(k==len(A)),k
def results(path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    d,X=source(path)
    q={'raw_rows':len(d),'retained_rows':len(d),'unique_ids':int(d.Session.nunique()),'missing_primary':0,'date_min':str(d.Arrival.min()),'date_max':str(d.Arrival.max()),
       'controlled':int(d[LABEL].sum()),'uncontrolled':int((1-d[LABEL]).sum()),'weeks':int(d.week.nunique()),'train_sessions':int((d.week<CUT).sum()),'holdout_sessions':int((d.week>=CUT).sum()),
       'cut':str(CUT.date()),'source_sha256':SHA,'source_blob_sha1':BLOB,'wh_round_max':float(np.abs(d['Energy (Wh)']-X[:,1]).max()),
       'soc_mpp_round_max':float(np.abs(d[['SOC arrival','SOC departure']].to_numpy()*1000-X[:,3:]).max()),
       'calendar_weeks_inclusive':int((d.week.max()-d.week.min()).days//7+1),'train_observed_weeks':int(d[d.week<CUT].week.nunique()),'holdout_observed_weeks':int(d[d.week>=CUT].week.nunique()),'singleton_weeks':int((d.groupby('week').size()==1).sum()),'max_weekly_sessions':int(d.groupby('week').size().max()),
       'peak_times_stay_flag_rows':int((d['Energy (Wh)']>d['Pmax (W)']*d['Stay (min)']/60).sum())}
    print(json.dumps(q,indent=2,default=str));(out/'ev_source_qa.json').write_text(json.dumps(q,indent=2,default=str))
    rows=[];weekrows=[];weightrows=[];check_count=0
    for target in ['identity','decision']:
      groups=get_groups(d,X,target)
      for lam in LAMBDAS:
       for r in DEMANDS:
        gs=[(g,mat(g,lam)) for g in groups if g['pairs']]
        train=[(g,A) for g,A in gs if g['split']=='train'];test=[(g,A) for g,A in gs if g['split']=='holdout']
        for budget in range(1,6):
          pool=[s for s in SUBS if len(s)<=budget]
          def total(s,z):
              x=[stats(A,s,r) for g,A in z]
              return (sum(a for a,b in x),sum(b for a,b in x),sum(g['pairs'] for g,A in z))
          best=min(pool,key=lambda s:(-total(s,train)[0],-total(s,train)[1],len(s),s))
          tr=total(best,train);te=total(best,test)
          oracle=[max((stats(A,s,r) for s in pool),key=lambda x:(x[0],x[1])) for g,A in test]
          full=total(tuple(range(5)),test)
          rows.append([target,str(lam),r,budget,';'.join(NAMES[k] for k in best),len(train),tr[0],tr[1],tr[2],len(test),te[0],te[1],te[2],sum(a for a,b in oracle),sum(b for a,b in oracle),full[0],full[1]])
        for g,A in gs:
          s=next((s for s in SUBS if stats(A,s,r)[0]),None)
          full=stats(A,tuple(range(5)),r)
          weekrows.append([target,str(lam),r,str(g['date'].date()),g['split'],g['n'],g['pairs'],full[0],full[1],None if s is None else len(s),None if s is None else ';'.join(NAMES[k] for k in s)])
          if lam==1:
            a=A.astype(int).tolist();costs=[1,1,2,2,2]
            ex=exact(a,5,r,costs);gr=greedy(a,5,r,costs);ms,mc=milp(a,5,r,costs)
            ex_c=None if ex is None else sum(costs[k] for k in ex)
            gr_c=None if gr is None else sum(costs[k] for k in gr)
            assert ex_c==mc;check_count+=1
            weightrows.append([target,r,str(g['date'].date()),g['split'],ex_c,gr_c,mc,None if ex is None else ';'.join(NAMES[k] for k in ex)])
      # Nontrivial group counts explicit.
      print(target,[(split,sum(g['split']==split for g in groups),sum(g['split']==split and g['pairs']>0 for g in groups),sum(g['pairs'] for g in groups if g['split']==split)) for split in ['train','holdout']])
    pd.DataFrame(rows,columns=['target','lambda','r','budget','fixed_channels','train_weeks','train_certified_weeks','train_pairs_certified','train_pairs','holdout_weeks','holdout_certified_weeks','holdout_pairs_certified','holdout_pairs','oracle_certified_weeks','oracle_pairs_certified','holdout_full_certified_weeks','holdout_full_pairs_certified']).to_csv(out/'ev_fixed_budget.csv',index=False)
    pd.DataFrame(weekrows,columns=['target','lambda','r','week','split','candidates','pairs','full_week_certified','full_pairs_certified','adaptive_min_channels','adaptive_channels']).to_csv(out/'ev_weeks.csv',index=False)
    pd.DataFrame(weightrows,columns=['target','r','week','split','exact_cost','greedy_cost','milp_cost','exact_channels']).to_csv(out/'ev_weighted.csv',index=False)
    # Direct future-class transfer: compare min/max and descriptive 5/95 envelopes.
    y=d[LABEL].to_numpy();train=(d.week<CUT).to_numpy();test=~train
    transfer=[]
    for method in ['minmax','q05q95']:
      B=[]
      for label in [0,1]:
        Z=X[train&(y==label)]
        B.append((Z.min(0),Z.max(0)) if method=='minmax' else (np.quantile(Z,.05,axis=0),np.quantile(Z,.95,axis=0)))
      for e in [0,1]:
       membership=np.stack([np.all((X[test]>=lo-e*SCALES)&(X[test]<=hi+e*SCALES),axis=1) for lo,hi in B],axis=1)
       n=membership.sum(1);truth=membership[np.arange(len(n)),y[test]]
       transfer.append([method,e,len(n),int(truth.sum()),int(((n==1)&truth).sum()),int(((n==1)&~truth).sum()),int((n==2).sum()),int((n==0).sum()),int(np.any((B[0][1]+e*SCALES<B[1][0]-e*SCALES)|(B[1][1]+e*SCALES<B[0][0]-e*SCALES)))])
    pd.DataFrame(transfer,columns=['envelope','lambda','test_n','true_admitted','unique_correct','unique_wrong','ambiguous','outside','class_boxes_disjoint']).to_csv(out/'ev_class_transfer.csv',index=False)
    print('Independent weighted MILP objective matches:',check_count)
    summary=pd.read_csv(out/'ev_fixed_budget.csv');print(summary[(summary["lambda"]=="1")&summary.budget.isin([2,3,5])].to_string(index=False))
    print(pd.read_csv(out/'ev_class_transfer.csv').to_string(index=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',default=ROOT/'data'/'Session_data.xlsx');p.add_argument('--out',default=ROOT/'results');a=p.parse_args();results(a.source,a.out)
