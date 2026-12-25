"""Globally optimal asymmetric fixed-modal endpoint repair; exact proof trees.
HiGHS only locates bases; accepted bounds are rational; verifier needs no optimizer.
"""
import csv,json,time,gzip,sys
from fractions import Fraction as F
from itertools import combinations,product
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import linprog
from ffls2 import rref
from r05_faces import constraints,deficit,dot
from r04_joint_support import ROOT,load_swiss,SWISS_FILE,load_mexico,build
from r05_external import read_nrel,read_optimal,grouping
from check_r05 import endpoint_extrema
Z=F(0); O=(Z,Z,Z,Z,F(1))
def read(name):return list(csv.DictReader((ROOT/'results'/name).open()))
def parse(s):return tuple(F(x) for x in json.loads(s))
def enc(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,(tuple,list)):return [enc(i) for i in x]
    if isinstance(x,dict):return {k:enc(v) for k,v in x.items()}
    return x
def rows(fam,path):
    return [(a+(F(-1),),b) for g in fam for a,b in g]+[(tuple(F(-int(i==j)) for i in range(5)),Z) for j in range(5)]+[(tuple(-x for x in fam[g][k][0])+(F(-1),),-fam[g][k][1]) for g,k in path]
def verify_lp(rr,x,inds,lam):
    assert len(x)==5 and len(inds)==len(lam) and len(set(inds))==len(inds)
    assert all(dot(a,x)<=b for a,b in rr)
    assert all(l<=0 for l in lam)
    assert tuple(dot(lam,[rr[i][0][j] for i in inds]) for j in range(5))==O
    assert dot(lam,[rr[i][1] for i in inds])==x[4]
def certified_lp(rr):
    A=np.array([list(map(float,a)) for a,b in rr]); B=np.array([float(b) for a,b in rr])
    ans=linprog([0,0,0,0,1],A_ub=A,b_ub=B,bounds=[(None,None)]*5,method='highs')
    if not ans.success:return None
    active=np.argsort(np.abs(ans.ineqlin.residual)).tolist()
    support=np.flatnonzero(abs(ans.ineqlin.marginals)>1e-10).tolist()
    ix=list(dict.fromkeys(support+active[:18]))
    def candidate(bs):
        z=rref([rr[i] for i in bs],5)
        if z is None or z[2]:return
        x=z[0]
        if any(dot(a,x)>b for a,b in rr):return
        z=rref([(tuple(rr[i][0][j] for i in bs),O[j]) for j in range(5)],len(bs))
        if z is None:return
        lam=z[0]
        if any(v>0 for v in lam) or dot(lam,[rr[i][1] for i in bs])!=x[4]:return
        verify_lp(rr,x,bs,lam);return x,bs,lam
    # Exact active row greedy extension of numerical dual support, then alternatives.
    bs=[]
    for i in ix:
        z=rref([rr[k] for k in bs+[i]],5)
        if z is not None and 5-z[2]>len(bs):bs.append(i)
        if len(bs)==5:break
    z=candidate(bs)
    if z is not None:return z
    # Try only 5-row bases with nonzero numerical dual support first.
    rest=[i for i in ix if i not in support]
    if len(support)<=5:
        for t in combinations(rest,5-len(support)):
            z=candidate(support+list(t))
            if z is not None:return z
    for k,bs in enumerate(combinations(ix[:12],5)):
        z=candidate(bs)
        if z is not None:return z
    return None
def exact_global(fam,start=None,max_nodes=800,max_seconds=60,resume=None):
    start=tuple(start or (Z,)*4);best=deficit(fam,start);bestd=start
    stack=[()];proof=[];clock=time.monotonic();unresolved=[]
    root_lb=Z
    if resume:
        proof=resume
        expected={()}
        for n in proof:
            pp=tuple(tuple(x) for x in n['path']);expected.remove(pp)
            if n['type']=='branch':
                j=n['family'];expected.update(pp+((j,k),) for k in range(len(fam[j])))
        stack=sorted(expected,reverse=True)
        root_lb=F(proof[0]['x'][4])
    while stack:
        path=stack.pop()
        if len(proof)>=max_nodes or time.monotonic()-clock>max_seconds:
            unresolved=[path]+stack;break
        rr=rows(fam,path); cert=certified_lp(rr)
        if cert is None:
            unresolved=[path]+stack;break
        x,inds,lam=cert;t=x[4]
        if not path:root_lb=t
        E=deficit(fam,x[:4])
        if E<best:best,bestd=E,x[:4]
        node=dict(path=path,x=x,indices=inds,lambda_=lam)
        if t>=best:node['type']='bound'
        else:
            bad=[j for j,g in enumerate(fam) if min(b-dot(a,x[:4]) for a,b in g)>t]
            assert bad and all(j not in dict(path) for j in bad)
            j=min(bad,key=lambda k:(len(fam[k]),k))
            node['type']='branch';node['family']=j
            stack.extend(path+((j,k),) for k in reversed(range(len(fam[j]))))
        proof.append(node)
    status='exact' if not unresolved else 'unresolved'
    if status=='exact':verify_tree(fam,best,bestd,proof)
    return dict(status=status,lower=best if status=='exact' else root_lb,upper=best,width=bestd,nodes=len(proof),proof=proof,seconds=round(time.monotonic()-clock,3),unresolved=len(unresolved))
def verify_tree(fam,best,bestd,proof):
    assert deficit(fam,bestd)==best
    expected={()}
    for n in proof:
        path=tuple(tuple(x) for x in n['path']); assert path in expected;expected.remove(path)
        x=tuple(map(F,n['x']));inds=n['indices'];lam=list(map(F,n['lambda_']))
        verify_lp(rows(fam,path),x,inds,lam)
        if n['type']=='bound':assert x[4]>=best
        else:
            assert n['type']=='branch';j=n['family'];assert j not in dict(path)
            expected.update(path+((j,k),) for k in range(len(fam[j])))
    assert not expected
def new_rows():
    data=read('r06_mendeley_module_audit.csv')
    for cohort in ('aged_ERDM','all_eight'):
        for variant in ('reported','raw_binned'):
            rr=[x for x in data if cohort=='all_eight' or x['cohort']==cohort]
            g=[[],[]]
            for x in rr:
                u=F(x['G_W_m2'])/1000;T=F(x['T_C']);v=u*(T-25)/10
                y=F(x['source_Pmax_W']) if variant=='reported' else F(str(round(float(x['raw_binned_median_W']),4)))
                g[int(T>55)].append((u,v,y))
            m=build(g)[2];assert m is not None
            yield 'Mendeley',cohort,variant,g,m,(Z,Z),Z,deficit(constraints(g,m,(Z,Z))[0],(Z,)*4),(Z,)*4
def inherited_rows():
    sw,*_=load_swiss(ROOT/'data'/SWISS_FILE);mx=load_mexico(ROOT/'data'/'med.csv')
    for g,k in [(sw,6),(mx,7)]:
        ks=sorted(g);g['train_pool']=[sum((g[x][j] for x in ks[:k]),[]) for j in range(2)]
    nrel,_=read_nrel();opt,_,curves,_=read_optimal()
    for row in read('r05_r04_faces.csv')+read('r05_external_cases.csv'):
        site,key,var=row['site'],row['scope'],row['variant']
        if site=='Mexico':gg=mx[key]
        elif site=='Switzerland':gg=sw[key]
        elif site=='NREL':gg=grouping([(n,r) for n,r in nrel[key]['rows'] if var!='train' or n[1] not in (800,1100)])
        else:gg=opt[key]['groups']
        if row['status']=='singular_modal':continue
        m,h=parse(row['m']),parse(row['h']);assert build(gg)[2]==m
        yield site,key,var,gg,m,h,F(row['lower']),F(row['upper']),parse(row['best_width'])
def main():
    mode=sys.argv[1] if len(sys.argv)>1 else 'new'
    sc=new_rows() if mode=='new' else inherited_rows()
    out=[];allproof=[];counts=Counter()
    for site,key,var,gg,m,h,old_lo,old_hi,start in sc:
        fam,_=constraints(gg,m,h); r=exact_global(fam,start,max_nodes=1500,max_seconds=45)
        direct=max(max(abs(l-b),abs(u-c)) for l,u,b,c in endpoint_extrema(gg,m,h,r['width']))
        assert direct==r['upper']
        assert r['upper']<=old_hi and r['upper']>=old_lo
        if r['status']=='exact':assert r['lower']>=old_lo
        rec=dict(site=site,scope=key,variant=var,n=sum(map(len,gg)),n1=len(gg[0]),n2=len(gg[1]),m=json.dumps(enc(m)),h=json.dumps(enc(h)),old_lower=str(old_lo),old_upper=str(old_hi),lower=str(max(old_lo,r['lower'])),upper=str(r['upper']),width=json.dumps(enc(r['width'])),status=r['status'],nodes=r['nodes'],runtime_s=r['seconds'],unresolved=r['unresolved'],hull_rows=sum(map(len,fam)))
        out.append(rec);allproof.append(dict(site=site,scope=key,variant=var,families=enc(fam),upper=str(r['upper']),width=enc(r['width']),status=r['status'],proof=enc(r['proof'])))
        counts[r['status']]+=1
        print(site,key,var,'n=',rec['n'],'old=',float(old_lo),float(old_hi),'new=',float(F(rec['lower'])),float(r['upper']),r['status'],r['nodes'],r['seconds'],flush=True)
        # checkpoint each scope, including unresolved.
        with (ROOT/'results'/f'r06_global_{mode}.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
        with gzip.open(ROOT/'results'/f'r06_global_{mode}_certificates.json.gz','wt',encoding='utf-8') as f:json.dump(allproof,f,separators=(',',':'))
    print('FINAL',dict(counts),flush=True)
if __name__=='__main__':main()
