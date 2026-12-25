"""Independent R07 exact certificate replay (without solver calls) and source-level/fold checks."""
import csv,json,gzip,hashlib
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';ZERO=Q(0)
def read(p):return list(csv.DictReader((R/p).open()))
def inner(a,b):return sum((x*y for x,y in zip(a,b)),ZERO)
def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
def hull_predicate(vs):
    if len(vs)==1:return lambda p:p==vs[0]
    if len(vs)==2:return lambda p:cross(vs[0],vs[1],p)==0 and all(min(vs[0][i],vs[1][i])<=p[i]<=max(vs[0][i],vs[1][i]) for i in range(2))
    # Precompute supporting halfspaces of supplied vertices (no ordering assumption).
    from itertools import combinations
    edges=[]
    for a,b in combinations(vs,2):
        t=[cross(a,b,c) for c in vs]
        if min(t)>=0:edges.append((a,b,1))
        if max(t)<=0:edges.append((a,b,-1))
    return lambda p:all(sign*cross(a,b,p)>=0 for a,b,sign in edges)
def make_groups(data,model,response,support):
    groups=[[],[]]
    for x in data:
        e=Q(int(x['elapsed_days']),365);ref=Q(x['reference_exact_W']);y=Q(x['raw_exact_W'] if response=='raw' else x['reported_exact_W'])
        a=(Q(1),e) if model=='ratio' else (ref/100,ref*e/100);y=y/ref if model=='ratio' else y/100
        groups[int(int(x['elapsed_days'])>730)].append((a,y))
    if support=='paired':return groups
    return [[(a,y) for a in product(*[[min(r[0][j] for r in g),max(r[0][j] for r in g)] for j in (0,1)]) for y in (min(r[1] for r in g),max(r[1] for r in g))] for g in groups]
def replay_obj(rec,data):
    fam=[[(tuple(map(Q,a)),Q(b)) for a,b in g] for g in rec['families']]
    d=tuple(map(Q,rec['width']));m=tuple(map(Q,rec['mode']));best=Q(rec['upper']);assert all(x>=0 for x in d)
    gs=make_groups(data,rec['model'],rec['response'],rec['support'])
    observed=make_groups(data,rec['model'],rec['response'],'paired')
    # Direct modal means: modal from actual paired data regardless of artificial support.
    for g in observed:
        assert sum((inner(a,m)-y for a,y in g),ZERO)==0
    u=[]
    for i,g in enumerate(gs):
        aset={a for a,y in g};pmin=min(y for a,y in g);pmax=max(y for a,y in g)
        vs=[(q[0],q[2]) for q,c in fam[2*i]]
        assert set(vs)<=aset and all(map(hull_predicate(vs),aset))
        assert set(fam[2*i])=={((a,0,b,0),inner((a,b),m)-pmin) for a,b in vs}
        assert set(fam[2*i+1])=={((0,a,0,b),pmax-inner((a,b),m)) for a,b in vs}
        corners=[inner(a,(m[0]+x,m[1]+y)) for a,_ in g for x,y in product((-d[0],d[1]),(-d[2],d[3]))]
        assert min(corners)>=0
        u.extend([abs(min(corners)-pmin),abs(max(corners)-pmax)])
    assert max(u)==best
    assert rec['status']=='exact'
    expected={()};nodes=0
    for node in rec['proof']:
        path=tuple(tuple(x) for x in node['path']);assert path in expected;expected.remove(path)
        rr=[(a+(-Q(1),),b) for g in fam for a,b in g]
        rr += [(tuple(-Q(i==j) for i in range(5)),ZERO) for j in range(5)]
        rr += [(tuple(-v for v in fam[g][k][0])+(-Q(1),),-fam[g][k][1]) for g,k in path]
        x=list(map(Q,node['x']));lam=list(map(Q,node['lambda_']));ix=node['indices']
        assert len(set(ix))==len(ix)==len(lam)
        assert all(inner(a,x)<=b for a,b in rr) and all(v<=0 for v in lam)
        assert [sum((v*rr[k][0][j] for k,v in zip(ix,lam)),ZERO) for j in range(5)]==[0,0,0,0,1]
        assert sum((v*rr[k][1] for k,v in zip(ix,lam)),ZERO)==x[-1]
        if node['type']=='bound': assert x[-1]>=best
        else:
            g=node['family'];assert node['type']=='branch' and g not in dict(path)
            expected.update(path+((g,k),) for k in range(len(fam[g])))
        nodes+=1
    assert not expected
    return nodes
def main():
    d=read('r07_sandia_private_eligible.csv');assert len(d)==474 and len({x['module'] for x in d})==322
    for x in d:
        assert int(x['elapsed_days'])>0 and Q(x['reference_exact_W'])>0
        assert int(x['fold'])==int(hashlib.sha256(('R07-Sandia-v1|'+x['module']).encode()).hexdigest(),16)%5
    total=0;cases=0
    with gzip.open(R/'r07_proof_trees.json.gz','rt') as f:proofs=json.load(f)
    for rec in proofs:
        subset=d if rec['scope']=='all_retrospective' else [x for x in d if int(x['fold'])!=int(rec['scope'][-1])]
        total+=replay_obj(rec,subset);cases+=1
    st=read('r07_stability.csv')
    for x in st:assert Q(x['actual_exact'])<=Q(x['bound_exact'])
    preds=read('r07_sandia_private_predictions.csv');g=defaultdict(list);lookup={x['iv_path']:x for x in d}
    for p in preds:
        x=lookup[p['iv_path']];assert p['module']==x['module']
        if p['split']=='group5':assert int(p['fold'])==int(x['fold'])
        else:assert p['fold']==x['family']
        assert abs(abs(float(p['pred'])-float(p['actual']))-float(p['ae']))<1e-10
        assert abs(float(p['actual'])-float(x[p['variant']]))<1e-10
        g[(p['variant'],p['split'],p['model'])].append(p)
    metrics=read('r07_holdout_metrics.csv');checks=0
    for r in metrics:
        rr=g[(r['variant'],r['split'],r['model'])];by=defaultdict(list)
        assert len(rr)==len({x['iv_path'] for x in rr})==int(r['curves'])
        for p in rr:by[p['module']].append(float(p['ae']))
        calc=sum(sum(a)/len(a) for a in by.values())/len(by)
        assert len(by)==int(r['modules']) and abs(calc-float(r['module_mean_MAE']))<1e-12
        checks+=1
    print('PASS',cases,'independent exact source-hull, modal, witness and complete branch replays;',total,'rational node certificates;',len(st),'exact stability comparisons;',len(preds),'heldout prediction ledger rows and',checks,'aggregate metrics')
if __name__=='__main__':main()
