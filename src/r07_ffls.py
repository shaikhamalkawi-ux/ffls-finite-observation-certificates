"""R07 independent Sandia FFLS exact optimum and endpoint stability checks."""
import csv,json,gzip,random,sys,time
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from collections import Counter
import pandas as pd
from r04_joint_support import build
from r05_faces import constraints,deficit,dot
from r06_global import exact_global,verify_tree,enc
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';Z=F(0)
def construct(df,model,variant):
    groups=[[],[]]
    for x in df.itertuples(index=False):
        e=F(int(x.elapsed_days),365)
        p=F(x.raw_exact_W if variant=='raw' else x.reported_exact_W)
        ref=F(x.reference_exact_W);assert ref>0
        if model=='ratio':a=(F(1),e);y=p/ref
        else:a=(ref/100,ref*e/100);y=p/100
        groups[int(x.elapsed_days>730)].append((*a,y))
    assert all(groups)
    return groups
def carte(groups):
    ans=[]
    for g in groups:
        a=list(product(*[(min(x[k] for x in g),max(x[k] for x in g)) for k in (0,1)]))
        lo,hi=min(x[2] for x in g),max(x[2] for x in g)
        ans.append([(*p,y) for p in set(a) for y in (lo,hi)])
    return ans
def bounds_direct(groups,m,d):
    out=[]
    for g in groups:
        vals=[a*(m[0]+z[0]) + b*(m[1]+z[1]) for a,b,_ in g for z in product((-d[0],d[1]),(-d[2],d[3]))]
        out.append((min(vals),max(vals),min(x[2] for x in g),max(x[2] for x in g)))
    return out
def maxerror(b):return max(max(abs(l-y),abs(u-z)) for l,u,y,z in b)
def directed(b):return max(Z,*[max(y-l,u-z) for l,u,y,z in b])
def span(b):return sum((u-l for l,u,y,z in b),Z)
def stability(g1,g2,m1,m2):
    # Uniform sup bound on E(d) change, same coefficient support, different targets/modal.
    z=[]
    for x,y in zip(g1,g2):
        assert {(a,b) for a,b,_ in x}=={(a,b) for a,b,_ in y}
        mode=max(abs(dot((a,b),(m1[0]-m2[0],m1[1]-m2[1]))) for a,b,_ in x)
        target=max(abs(min(r[2] for r in x)-min(r[2] for r in y)),abs(max(r[2] for r in x)-max(r[2] for r in y)))
        z.append(mode+target)
    return max(z)
def main():
    df=pd.read_csv(R/'r07_sandia_private_eligible.csv',dtype={'raw_exact_W':str,'reference_exact_W':str,'reported_exact_W':str,'ratio_raw_exact':str,'ratio_reported_exact':str})
    scopes=[('all_retrospective',df)]+[(f'train_fold_{k}',df[df.fold!=k]) for k in range(5)]
    cases=[];proofs=[];stab=[];shuffle=[]
    for scope,t in scopes:
        for model in ('ratio','reference_W'):
            gg={v:construct(t,model,v) for v in ('raw','reported')}
            modes={v:build(gg[v])[2] for v in gg}
            assert all(modes.values())
            for support in ('paired','Cartesian'):
                meta={}
                for v in gg:
                    g=gg[v] if support=='paired' else carte(gg[v]);m=modes[v]
                    fam,_=constraints(g,m,(Z,Z))
                    r=exact_global(fam,max_nodes=400,max_seconds=12)
                    d=r['width'];bd=bounds_direct(g,m,d);crisp=bounds_direct(g,m,(Z,)*4)
                    assert maxerror(bd)==r['upper']
                    assert r['lower']<=r['upper']
                    if r['status']=='exact':verify_tree(fam,r['upper'],d,r['proof'])
                    unit=100 if model=='reference_W' else 1
                    rec=dict(scope=scope,model=model,response=v,support=support,curves=len(t),modules=t.module.nunique(),block_1=len(gg[v][0]),block_2=len(gg[v][1]),mode=json.dumps(enc(m)),width=json.dumps(enc(d)),lower=str(r['lower']*unit),upper=str(r['upper']*unit),lower_float=float(r['lower']*unit),upper_float=float(r['upper']*unit),crisp_directed=float(directed(crisp)*unit),crisp_span=float(span(crisp)*unit),physical_nonnegative=int(all(x[0]>=0 for x in bd)),status=r['status'],nodes=r['nodes'],seconds=r['seconds'],unit='W' if unit==100 else 'ratio')
                    cases.append(rec);meta[v]=(g,m,r)
                    proofs.append(dict(scope=scope,model=model,response=v,support=support,families=enc(fam),upper=str(r['upper']),lower=str(r['lower']),width=enc(d),status=r['status'],proof=enc(r['proof']),mode=enc(m),direct_bounds=enc(bd),unit_multiplier=unit))
                    print(scope,model,v,support,r['status'],rec['lower_float'],rec['upper_float'],r['nodes'],flush=True)
                g1,m1,r1=meta['raw'];g2,m2,r2=meta['reported'];b=stability(g1,g2,m1,m2)
                assert r1['lower']<=r2['upper']+b and r2['lower']<=r1['upper']+b
                both=r1['status']=='exact' and r2['status']=='exact'
                stab.append(dict(scope=scope,model=model,support=support,bound=float(b*unit),bound_exact=str(b*unit),actual=float(abs(r1['upper']-r2['upper'])*unit) if both else None,actual_exact=str(abs(r1['upper']-r2['upper'])*unit) if both else None,status='exact_comparison' if both else 'bracket_consistent',units='W' if unit==100 else 'ratio'))
            if scope=='all_retrospective' and model=='reference_W':
                for v,g in gg.items():
                    m=modes[v];p=bounds_direct(g,m,(Z,)*4);c=bounds_direct(carte(g),m,(Z,)*4)
                    assert all(cc[0]<=pp[0]<=pp[1]<=cc[1] for pp,cc in zip(p,c))
                    for seed in range(20261226,20261236):
                        rng=random.Random(seed);s=[]
                        for a in g:
                            vs=[x[1] for x in a];rng.shuffle(vs);s.append([(x[0],z,x[2]) for x,z in zip(a,vs)])
                        bs=bounds_direct(s,m,(Z,)*4)
                        assert all(cc[0]<=bb[0]<=bb[1]<=cc[1] for bb,cc in zip(bs,c))
                        shuffle.append(dict(response=v,seed=seed,paired_span_W=float(span(p)*100),Cartesian_span_W=float(span(c)*100),shuffle_span_W=float(span(bs)*100),paired_directed_W=float(directed(p)*100),Cartesian_directed_W=float(directed(c)*100),shuffle_directed_W=float(directed(bs)*100)))
        pd.DataFrame(cases).to_csv(R/'r07_exact_cases.csv',index=False)
        pd.DataFrame(stab).to_csv(R/'r07_stability.csv',index=False)
        with gzip.open(R/'r07_proof_trees.json.gz','wt') as f:json.dump(proofs,f,separators=(',',':'))
        pd.DataFrame(shuffle).to_csv(R/'r07_shuffle.csv',index=False)
    print('TOTAL',len(cases),Counter(x['status'] for x in cases),'nodes',sum(x['nodes'] for x in cases),'stability',len(stab),'shuffle',len(shuffle),flush=True)
if __name__=='__main__':main()
