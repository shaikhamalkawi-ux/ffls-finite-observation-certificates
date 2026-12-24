"""R04 frozen paired-row support audit, exact decimal rational arithmetic."""
import csv, hashlib, io, json, math, zipfile
from collections import defaultdict, Counter
from fractions import Fraction as F
from pathlib import Path
from itertools import combinations, product
import numpy as np
from scipy.optimize import linprog
from ffls2 import dot, matvec, rref, solve
from pv_ffls import load as load_mex, select, dump, csvfile
ROOT=Path(__file__).resolve().parents[1]
SWISS_SHA="40cafe384c991d8f81bc9f05e2bccbb4922a58635a09d1834c9e71aaa81e2f6b"
SWISS_FILE="Switzerland_Task13_2018_07_to_2019_06_VERIFIED.zip"
def load_swiss(path):
    pinned=json.loads((ROOT/"source_evidence"/"R04_SWISS_SOURCE_MANIFEST.json").read_text())
    manifest={r["file"]:r["sha256"] for r in pinned["files"]}
    assert len(manifest)==12
    groups=defaultdict(lambda:[[],[]]); qa=Counter(); months=defaultdict(Counter); seen=set()
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        assert {n for n in z.namelist() if n.startswith('IEA_') and n.endswith('.csv')}==set(manifest)
        for fn,sha in sorted(manifest.items()):
            raw=z.read(fn); assert hashlib.sha256(raw).hexdigest()==sha
            mon=fn.removeprefix('IEA_Task13_').removesuffix('.csv').replace('_','-')
            for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),delimiter=';',skipinitialspace=True):
                r={k.strip():v.strip() for k,v in r.items()}
                dt,t=r['Date'],r['Time']; assert (dt,t) not in seen; seen.add((dt,t))
                assert dt[6:10]+'-'+dt[3:5]==mon
                qa['raw']+=1; months[mon]['raw']+=1
                hour=int(t.split(':')[0])
                if not 8<=hour<16: qa['out_of_window']+=1;months[mon]['out_of_window']+=1;continue
                try: p,T,G=map(F,(r['Pm'],r['Tbom'],r['Gpoa']))
                except (ValueError,ZeroDivisionError): qa['missing_or_unparseable']+=1;months[mon]['missing_or_unparseable']+=1;continue
                if G<100 or p<0:qa['below_gate']+=1;months[mon]['below_gate']+=1;continue
                u=G/1000; v=u*(T-25)/10; j=int(hour>=12)
                groups[mon][j].append((u,v,p));qa['selected']+=1;months[mon]['selected']+=1
                months[mon][f'block_{j}']+=1
    assert sum(v for k,v in qa.items() if k!='raw')==qa['raw']
    return dict(groups),dict(qa),dict(months),manifest
def load_mexico(path):
    D=load_mex(path);groups={}
    for d in range(15,28):
        groups[str(d)]=[[(r[9],r[10],r[8]) for r in select(D,[d],w)] for w in [(8,12),(12,16)]]
    return groups
def mean(a):return sum(a,F(0))/len(a)
def triple(a):
    return min(a),mean(a),max(a)
def build(groups):
    ts=[tuple(triple(c) for c in zip(*g)) for g in groups]
    A=tuple(t[:2] for t in ts); b=tuple(t[2] for t in ts)
    a,c=A[0][0][1],A[0][1][1];d,e=A[1][0][1],A[1][1][1];det=a*e-c*d
    if not det:return A,b,None,det
    m=((b[0][1]*e-c*b[1][1])/det,(a*b[1][1]-d*b[0][1])/det)
    assert all(dot([x[1] for x in ac],m)==bc[1] for ac,bc in zip(A,b))
    return A,b,m,det
def ols(rows):
    uu=sum((u*u for u,v,y in rows),F(0)); uv=sum((u*v for u,v,y in rows),F(0)); vv=sum((v*v for u,v,y in rows),F(0))
    uy=sum((u*y for u,v,y in rows),F(0));vy=sum((v*y for u,v,y in rows),F(0));det=uu*vv-uv*uv
    assert det>0
    return ((uy*vv-uv*vy)/det,(uu*vy-uv*uy)/det)
def floor(groups,train):
    coeffs={k:ols(sum(groups[k],[])) for k in train}; h=[]
    for c in zip(*coeffs.values()):
        d=sorted(c); gap=d[math.ceil(F(3,4)*len(d))-1]-d[math.ceil(F(1,4)*len(d))-1]
        h.append(F(math.ceil(gap*100),200))
    return tuple(h),coeffs
def box(m,h):return tuple((c-d,c,c+d) for c,d in zip(m,h))
def joint(group,m,h):
    row_predictions=[(u*m[0]+v*m[1],abs(u)*h[0]+abs(v)*h[1],y) for u,v,y in group]
    lows=[p-w for p,w,y in row_predictions]; highs=[p+w for p,w,y in row_predictions]
    return (min(lows),mean([p for p,w,y in row_predictions]),max(highs)),row_predictions
def bounds(pred,obs):
    lo=max(F(0),*(b[0]-a[0] for a,b in zip(pred,obs)),*(a[2]-b[2] for a,b in zip(pred,obs)))
    hi=max(abs(a[q]-b[q]) for a,b in zip(pred,obs) for q in (0,2))
    assert lo<=hi
    return lo,hi
def metrics(preds):
    es=[abs(p-y) for p,w,y in preds];gaps=[max(F(0),e-w) for e,(p,w,y) in zip(es,preds)]
    return dict(n=len(es),mae=float(mean(es)),max_abs=float(max(es)),max_gap=float(max(gaps)),exact_max_gap=str(max(gaps)),cover0=sum(q==0 for q in gaps),cover1=sum(q<=1 for q in gaps),cover5=sum(q<=5 for q in gaps),cover10=sum(q<=10 for q in gaps))
def solve_unique(eq):
    z=rref(eq,3)
    if z is not None and z[2]==0:return z[0]
def minimax(rows):
    # Min d: sign*(a'*m-y)<=d, with d>=0. HiGHS locates active basis; only rational certificate counts.
    A=np.array([[float(u),float(v)] for u,v,y in rows]); b=np.array([float(y) for u,v,y in rows]);n=len(rows)
    M=np.vstack((np.column_stack((A,-np.ones(n))),np.column_stack((-A,-np.ones(n))),[[0.,0.,-1.]]))
    rhs=np.r_[b,-b,0.]
    ans=linprog([0,0,1],A_ub=M,b_ub=rhs,bounds=[(None,None)]*3,method='highs')
    if not ans.success:raise RuntimeError(ans.message)
    def con(i):
        if i==2*n:return (F(0),F(0),F(-1)),F(0)
        s=1 if i<n else -1; u,v,y=rows[i%n];return (s*u,s*v,F(-1)),s*y
    dual=np.asarray(ans.ineqlin.marginals); act=np.asarray(ans.ineqlin.residual)
    nonzero=np.flatnonzero(abs(dual)>1e-9).tolist(); closest=np.argsort(act)[:15].tolist()
    idx=list(dict.fromkeys(nonzero+closest))
    for ii in combinations(idx,3):
        data=[con(i) for i in ii]; z=solve_unique(data)
        if z is None:continue
        if max(abs(float(z[i])-ans.x[i]) for i in range(3))>1e-4:continue
        # primal exact, then verify dual exact (multipliers nonpositive).
        if z[-1]<0 or any(abs(u*z[0]+v*z[1]-y)>z[-1] for u,v,y in rows):continue
        lam=solve_unique([(tuple(a[j] for a,b in data),F(j==2)) for j in range(3)])
        if lam is not None and all(l<=0 for l in lam) and sum((l*b for l,(a,b) in zip(lam,data)),F(0))==z[-1]:
            return {'status':'exact','x':z[:2],'radius':z[2],'basis':ii,'dual':lam,'solver_radius':float(ans.fun),'active_rows':tuple(data)}
    return {'status':'numeric_only','x':tuple(F(str(t)) for t in ans.x[:2]),'radius':F(str(ans.fun)),'basis':(),'dual':(),'solver_radius':float(ans.fun),'active_rows':()}
def run(sites):
    results=[];transfer=[]; mmrows=[];floors={}; checks=Counter()
    for name,groups in sites.items():
        keys=sorted(groups,key=(lambda a:int(a)) if name=='Mexico' else None); train=keys[:7 if name=='Mexico' else 6]; test=keys[len(train):]
        pool=[sum((groups[k][j] for k in train),[]) for j in range(2)]
        h,coefs=floor(groups,train); floors[name]={'h':h,'training':train,'heldout':test,'ols_units':coefs}
        mm_pool=None; m_pool=None; ols_pool=None
        for key,gg in [(k,groups[k]) for k in keys]+[('train_pool',pool)]:
            A,b,m,det=build(gg)
            assert m is not None
            r=solve(A,b)
            mm=minimax(sum(gg,[]))
            mmrows.append({'site':name,'scope':key,'n':sum(map(len,gg)), 'status':mm['status'],'radius':str(mm['radius']),'radius_W':float(mm['radius']),'x':dump(mm['x']),'basis':dump(mm['basis']),'dual':dump(mm['dual']),'active_rows':dump(mm['active_rows'])})
            if key=='train_pool':mm_pool=mm['x'];m_pool=m;ols_pool=ols(sum(gg,[]))
            for variant,hh in [('crisp',(F(0),F(0))),('spread',h)]:
                X=box(m,hh); c=matvec(A,X)
                vals=[joint(g,m,hh) for g in gg];j=tuple(p for p,q in vals)
                assert all(jj[0]>=cc[0] and jj[2]<=cc[2] and jj[1]==cc[1]==bb[1] for jj,cc,bb in zip(j,c,b));checks['joint_inclusion']+=1
                bc=bounds(c,b);bj=bounds(j,b);assert bj[0]<=bc[0];checks['bound_order']+=1
                met=metrics(sum((q for p,q in vals),[]))
                row={'site':name,'scope':key,'variant':variant,'n1':len(gg[0]),'n2':len(gg[1]),'original_cart_status':r['status'],'original_cart_finite_count':len(r['solutions']) if r['status']=='finite' else 0 if r['status']=='infeasible' else '', 'm':dump(m),'h':dump(hh),'det':str(det),'A':dump(A),'b':dump(b),'cart':dump(c),'joint':dump(j),'cart_lo':float(bc[0]),'cart_hi':float(bc[1]),'joint_lo':float(bj[0]),'joint_hi':float(bj[1]), 'cart_lo_exact':str(bc[0]),'cart_hi_exact':str(bc[1]),'joint_lo_exact':str(bj[0]),'joint_hi_exact':str(bj[1]),'cart_tight':int(bc[0]==bc[1]),'joint_tight':int(bj[0]==bj[1]),'cart_gate':int(all(t[0]>=0 for t in c)),'joint_gate':int(all(t[0]>=0 for t in j)),'joint_exact_at_floor':int(j==b),'cart_span':float(sum(q[2]-q[0] for q in c)), 'joint_span':float(sum(q[2]-q[0] for q in j)), **met}
                results.append(row)
            print(name,key,'cart',r['status'],'joint bracket W',round(float(bj[0]),4),round(float(bj[1]),4),'joint gate',row['joint_gate'],'minimax',mm['status'],round(float(mm['radius']),4),flush=True)
        for key in test:
            gg=groups[key]
            for typ,m,hh in [('modal_crisp',m_pool,(F(0),F(0))),('modal_spread',m_pool,h),('ols',ols_pool,(F(0),F(0))),('minimax',mm_pool,(F(0),F(0)))]:
                pred=sum((joint(g,m,hh)[1] for g in gg),[])
                transfer.append({'site':name,'scope':key,'model':typ,'m':dump(m),'h':dump(hh),**metrics(pred)})
    return results,transfer,mmrows,floors,checks
def main():
    swiss,qa,months,hashes=load_swiss(ROOT/'data'/SWISS_FILE); mex=load_mexico(ROOT/'data'/'med.csv')
    (ROOT/'results'/'r04_source_qa.json').write_text(json.dumps({'swiss_zip_sha':hashlib.sha256((ROOT/'data'/SWISS_FILE).read_bytes()).hexdigest(),'swiss_total':qa,'swiss_months':months,'members':hashes,'mexico_selected':sum(sum(map(len,g)) for g in mex.values()),'mexico_units':{k:list(map(len,g)) for k,g in mex.items()}},indent=2))
    r,t,m,f,c=run({'Mexico':mex,'Switzerland':swiss})
    for name,rows in [('r04_joint_cases.csv',r),('r04_transfer.csv',t),('r04_minimax.csv',m)]: csvfile(ROOT/'results'/name,rows)
    (ROOT/'results'/'r04_floors.json').write_text(json.dumps(json.loads(dump(f)),indent=2))
    print('CHECKS',dict(c),'MINIMAX',Counter(row['status'] for row in m),'CASES',len(r),'TRANSFER',len(t))
if __name__=='__main__':main()
