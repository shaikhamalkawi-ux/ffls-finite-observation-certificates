"""Independent R05 checks: dual obstruction verifies original halfspaces, not the vertex enumerator."""
import csv,json,math
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
import numpy as np
from scipy.optimize import linprog
from r05_external import read_nrel,read_optimal,grouping
from r04_joint_support import ROOT,load_swiss,SWISS_FILE,load_mexico,build
from r05_faces import constraints,hull,det4,reduced
from ffls2 import rref
def read(name):return list(csv.DictReader((ROOT/'results'/name).open()))
def q(x):return tuple(F(v) for v in json.loads(x))
def dot(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def dual_upper(cons,target,limit):
    # independent solve, constraints full hull + nonnegativity; rational certificate only
    rr=cons+[(tuple(F(-int(i==j)) for i in range(4)),F(0)) for j in range(4)]
    A=np.array([list(map(float,a)) for a,b in rr]);b=np.array([float(c) for a,c in rr])
    rs=linprog(-np.array(list(map(float,target))),A_ub=A,b_ub=b,bounds=[(None,None)]*4,method='highs')
    if not rs.success:return None
    # do not count numerical result alone
    if -rs.fun>=float(limit)-1e-9:return None
    active=np.argsort(rs.ineqlin.residual).tolist()
    nz=np.flatnonzero(abs(rs.ineqlin.marginals)>1e-9).tolist()
    ix=list(dict.fromkeys(nz+active[:15]))
    for bs in combinations(ix,4):
        eq=[(tuple(rr[i][0][j] for i in bs),target[j]) for j in range(4)]
        z=rref(eq,4)
        if z is None or z[2]:continue
        lam=z[0]
        if all(v>=0 for v in lam) and all(dot(lam,[rr[i][0][j] for i in bs])==target[j] for j in range(4)):
            value=dot(lam,[rr[i][1] for i in bs])
            if value<limit:return {'basis':bs,'lambda':list(map(str,lam)),'upper':str(value),'limit':str(limit)}
    return None
def endpoint_extrema(groups,m,h,d):
    # direct all measured rows and all four corners (not hull or support-function formula)
    from itertools import product
    co=[(m[0]-h[0]-d[0],m[0]+h[0]+d[1]),(m[1]-h[1]-d[2],m[1]+h[1]+d[3])]
    out=[]
    for g in groups:
        arr=[dot((u,v),c) for u,v,y in g for c in product(*co)]
        out.append((min(arr),max(arr),min(y for u,v,y in g),max(y for u,v,y in g)))
    return out
def independent_vertices(red):
    vv=set()
    for rs in combinations(red,4):
        r=rref(rs,4)
        if r is None or r[2]:continue
        v=tuple(r[0])
        if all(dot(a,v)<=b for a,b in red):vv.add(v)
    return vv
def main():
    sw,*_=load_swiss(ROOT/'data'/SWISS_FILE);mx=load_mexico(ROOT/'data'/'med.csv')
    for g,k in [(sw,6),(mx,7)]:
        ks=sorted(g);g['train_pool']=[sum((g[x][j] for x in ks[:k]),[]) for j in range(2)]
    nrel,_=read_nrel();opt,_,curves,_=read_optimal();counts=Counter();certs=[]
    for row in read('r05_r04_faces.csv')+read('r05_external_cases.csv'):
        site,key,var=row['site'],row['scope'],row['variant']
        if site=='Mexico':gg=mx[key]
        elif site=='Switzerland':gg=sw[key]
        elif site=='NREL':gg=grouping([(n,r) for n,r in nrel[key]['rows'] if var!='train' or n[1] not in (800,1100)])
        else:gg=opt[key]['groups']
        if row['status']=='singular_modal':continue
        m,h=q(row['m']),q(row['h']);d=q(row['best_width']);assert build(gg)[2]==m
        ext=endpoint_extrema(gg,m,h,d)
        err=max(max(abs(l-b),abs(u-c)) for l,u,b,c in ext)
        assert err==F(row['upper']), (site,key,var,err,row['upper'])
        counts['direct_all_row_upper_witness']+=1
        if row['status']=='obstructed_directed':
            base=endpoint_extrema(gg,m,h,(F(0),)*4)
            assert max(F(0),*[b-l for l,u,b,c in base],*[u-c for l,u,b,c in base])==F(row['directed'])>0
            counts['directed_confirmed']+=1
        elif row['status']=='obstructed_faces':
            t=F(row['positive_threshold']);fam,raw=constraints(gg,m,h,t)
            ts=json.loads(row['tested_thresholds']);candidate=[]
            for test,missing in ts:
                if F(test)==t: candidate=missing
            for idx in candidate:
                witness=[]
                for a,c in fam[idx]:
                    z=dual_upper(raw,a,c-2*t)
                    if z is None:break
                    witness.append(z)
                if len(witness)==len(fam[idx]):
                    certs.append({'site':site,'scope':key,'variant':var,'delta':str(t),'missing_endpoint':idx,'dual_witnesses':witness})
                    counts['independent_dual_scope']+=1;counts['dual_row_witnesses']+=len(witness);break
            else:
                # independent exact Gaussian elimination (same polytope, different vertex method).
                ff,cc=constraints(gg,m,h);vv=independent_vertices(reduced(cc))
                assert len(vv)==int(row['vertices'])
                assert not any(all(any(dot(a,v)==c for a,c in g) for g in ff) for v in vv)
                counts['independent_gaussian_scope']+=1
        else:
            assert err==0;counts['zero_witness']+=1
        print(site,key,var,row['status'],dict(counts),flush=True)
    (ROOT/'results'/'r05_dual_obstruction_certificates.json').write_text(json.dumps(certs,indent=2))
    print('INDEPENDENT_FINAL',dict(counts),flush=True)
if __name__=='__main__':main()
