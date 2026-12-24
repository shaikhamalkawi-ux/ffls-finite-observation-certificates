"""Pinned measured PV source -> exact empirical 2x2 FFLS (R03)."""
import csv, json, hashlib, math
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
from collections import Counter
import numpy as np
from ffls2 import solve,mul,matvec
ROOT=Path(__file__).resolve().parents[1]
SHA='45170b9338a1afdb90112851776a704938a92de5b2803b9d2f0c8522905f8205'
BLOB='2d8db4ff56f4ca842a290ff04cce834eebbde856'
COMMIT='4724f237bf3b750a7a046a667ef5508c2c95f666'
POLICIES={'range':(F(0),F(1,2),F(1)),'p10p90':(F(1,10),F(1,2),F(9,10)),'p25p75':(F(1,4),F(1,2),F(3,4))}
FIT_WINDOWS=[(8,12),(12,16)]
AUDIT_WINDOWS=[(8,10),(10,12),(12,14),(14,16)]
BETAS=[F(0),F(1,10),F(1,4),F(1,2),F(1)]
def load(path):
    b=Path(path).read_bytes()
    assert hashlib.sha256(b).hexdigest()==SHA and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==BLOB
    rec=[]
    for r in csv.DictReader(b.decode().splitlines(),skipinitialspace=True):
        r={k.strip():v.strip() for k,v in r.items()}
        L,T,H,I,V,P=map(F,(r['luxes'],r['temp'],r['hum'],r['curr'],r['volt'],r['power']))
        day,h,m=map(int,(r['dd'],r['hh'],r['mm']))
        assert 1<=day<=31 and 0<=h<24 and 0<=m<60 and L>=0 and 0<=H<=100 and I>=0 and V>=0 and P>=0
        u=L/10000;v=u*(T-20)/10
        rec.append((day,h,m,L,T,H,I,V,P,u,v))
    rec.sort()
    assert len(rec)==4065 and len({x[:3] for x in rec})==len(rec)
    return rec
def select(D,days,w):
    return [r for r in D if r[0] in days and w[0]<=r[1]<w[1] and r[3]>=1000]
def summary(a,ps):
    a=sorted(a);n=len(a)
    return tuple(a[max(0,math.ceil(p*n)-1)] for p in ps)
def rows_to_tri(rows,ps):
    return tuple(summary([r[k] for r in rows],ps) for k in (9,10,8))
def get_system(D,days,ps):
    groups=[select(D,days,w) for w in FIT_WINDOWS]
    if min(map(len,groups))<10:return None
    a=[rows_to_tri(g,ps) for g in groups]
    A=tuple(tuple(row[:2]) for row in a);b=tuple(row[2] for row in a)
    return A,b,groups
def sjson(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,(tuple,list)):return [sjson(y) for y in x]
    if isinstance(x,dict):return {k:sjson(v) for k,v in x.items()}
    return x
def dump(o):return json.dumps(sjson(o),separators=(',',':'))
def csvfile(path,rows):
    if not rows:raise ValueError(path)
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def predict(A,x):
    return tuple(sum((mul(a,y)[q] for a,y in zip(A,x)),F(0)) for q in range(3))
def separation(pred,beta,group=True):
    if len(pred)<2:return None
    p=[]
    for a,b in combinations(pred,2):
        z=[[abs(i-j)>2*beta for i,j in zip(q,r)] for q,r in zip(a,b)]
        p.append(sum(any(i) for i in z) if group else sum(sum(i) for i in z))
    return min(p)
def main():
    D=load(ROOT/'data'/'med.csv')
    days=Counter(r[0] for r in D)
    complete=[d for d,n in days.items() if n==288 and {r[1]*60+r[2] for r in D if r[0]==d}==set(range(2,1440,5))]
    assert complete==list(range(15,28)),complete
    train=list(range(15,22));test=list(range(22,28))
    qa={'rows':len(D),'unique_slots':len({r[:3] for r in D}),'complete_days':complete,'counts_by_day':days,'partial_days':{d:n for d,n in days.items() if d not in complete},'selected_complete_day_rows':sum(len(select(D,[d],(8,16))) for d in complete),'source_sha256':SHA,'source_blob_sha1':BLOB,'source_commit':COMMIT,'raw_bytes':129201,'power_rounded_product_max_abs_W':str(max(abs(r[8]-r[6]*r[7]) for r in D))}
    (ROOT/'results'/'pv_source_qa.json').write_text(json.dumps(qa,indent=2))
    systems={};out=[]
    for policy,ps in POLICIES.items():
        for label,dates in [(str(d),[d]) for d in complete]+[('train_pool',train)]:
            q=get_system(D,dates,ps)
            if q is None:continue
            A,b,groups=q; r=solve(A,b);systems[policy,label]=(r,A,b,groups)
            out.append({'policy':policy,'scope':label,'n_morning':len(groups[0]),'n_afternoon':len(groups[1]),'status':r['status'],'finite_count':len(r['solutions']) if r['status']=='finite' else (0 if r['status']=='infeasible' else ''),'branches_visited':r['branches'],'feasible_branches_visited':r['feasible_branches'],'modal_det':str(r['det']),'A':dump(A),'b':dump(b),'solutions_or_witnesses':dump(r['solutions'])})
    csvfile(ROOT/'results'/'pv_ffls_systems.csv',out)
    print('SYSTEMS',Counter((r['policy'],r['status'],r['finite_count']) for r in out),flush=True)
    transfer=[];group_audit=[];block_predictions=[]
    for policy,ps in POLICIES.items():
        for mode in ('previous_day','train_pool'):
            for day in test:
                label=str(day-1) if mode=='previous_day' else 'train_pool'
                rr,A,b,fitgroups=systems[policy,label]
                fitrows=[r for g in fitgroups for r in g]
                actual=[r for r in select(D,[day],(8,16))]
                ft=np.array([[float(r[9]),float(r[10])] for r in fitrows])
                fy=np.array([float(r[8]) for r in fitrows])
                xt=np.array([[float(r[9]),float(r[10])] for r in actual])
                yt=np.array([float(r[8]) for r in actual])
                beta=np.linalg.lstsq(ft,fy,rcond=None)[0];olserr=float(np.mean(abs(xt@beta-yt)))
                vals=[select(D,[day],w) for w in AUDIT_WINDOWS]
                blocks=[rows_to_tri(g,ps) for g in vals if len(g)>=5]
                obs=[z[2] for z in blocks]
                finite=rr['status']=='finite';X=rr['solutions'] if finite else ()
                preds=[[predict(z[:2],x) for z in blocks] for x in X]
                mae=None if not X else float(np.mean(abs(xt@np.array([float(x[1]) for x in X[0]])-yt)))
                # All candidates share modal coordinates (nonsingular modal).
                diffs=[max(abs(i-j) for a,b in zip(pp,obs) for i,j in zip(a,b)) for pp in preds] if obs else []
                transfer.append({'policy':policy,'mode':mode,'fit_scope':label,'test_day':day,'fit_status':rr['status'],'finite_count':len(X) if finite else '','test_rows':len(actual),'test_blocks':len(blocks),'ols_row_mae_W':olserr,'ffls_modal_row_mae_W':'' if mae is None else mae,'best_max_block_triplet_error_W':'' if not diffs else float(min(diffs)),'worst_max_block_triplet_error_W':'' if not diffs else float(max(diffs))})
                for xno,pp in enumerate(preds,1):
                    for block,(p,ob) in enumerate(zip(pp,obs),1):
                        block_predictions.append({'policy':policy,'mode':mode,'fit_scope':label,'test_day':day,'candidate':xno,'block':block,'predicted':dump(p),'observed':dump(ob),'max_error_W':str(max(abs(i-j) for i,j in zip(p,ob)))})
                if not X or not obs:continue
                for be in BETAS:
                    g=separation(preds,be,True);c=separation(preds,be,False)
                    compatible=sum(all(abs(i-j)<=be for a,b in zip(pp,obs) for i,j in zip(a,b)) for pp in preds)
                    erasure_compatible=[sum(all(abs(i-j)<=be for k,(a,b) in enumerate(zip(pp,obs)) if k!=omit for i,j in zip(a,b)) for pp in preds) for omit in range(len(obs))]
                    group_audit.append({'policy':policy,'mode':mode,'fit_scope':label,'test_day':day,'candidate_count':len(X),'block_count':len(obs),'half_width_W':str(be),'min_disjoint_coordinates':'' if c is None else c,'min_disjoint_groups':'' if g is None else g,'coordinate_r1':'' if c is None else int(c>=1),'coordinate_r2':'' if c is None else int(c>=2),'coordinate_r3':'' if c is None else int(c>=3),'group_r1':'' if g is None else int(g>=1),'group_r2':'' if g is None else int(g>=2),'group_r3':'' if g is None else int(g>=3),'clean_compatible_candidates':compatible,'one_erasure_min_compatible':min(erasure_compatible),'one_erasure_max_compatible':max(erasure_compatible)})
    csvfile(ROOT/'results'/'pv_transfer.csv',transfer)
    if block_predictions:csvfile(ROOT/'results'/'pv_block_predictions.csv',block_predictions)
    if group_audit:csvfile(ROOT/'results'/'pv_group_audit.csv',group_audit)
    print('TRANSFER',Counter((r['policy'],r['mode'],r['fit_status']) for r in transfer))
    print('GROUP AUDITS',len(group_audit),'BLOCK predictions',len(block_predictions))
if __name__=='__main__':main()
