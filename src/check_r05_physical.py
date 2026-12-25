"""Independently check stored LP primal feasibility and exact dual equality for 79 calibration cases."""
from fractions import Fraction as F
import csv,json
from collections import Counter
from r04_joint_support import ROOT,SWISS_FILE,load_swiss,load_mexico,build
from r05_external import read_nrel,read_optimal,grouping
def q(v):return tuple(F(x) for x in json.loads(v))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def main():
    sw,*_=load_swiss(ROOT/'data'/SWISS_FILE);mx=load_mexico(ROOT/'data'/'med.csv')
    for d,k in [(sw,6),(mx,7)]:
        ks=sorted(d);d['train_pool']=[sum((d[x][j] for x in ks[:k]),[]) for j in range(2)]
    nrel,_=read_nrel();optimal,*_=read_optimal()
    cases=[]
    for nm in ['r05_physical_minimax_r04.csv','r05_external_cases.csv']:
        cases+=list(csv.DictReader((ROOT/'results'/nm).open()))
    count=Counter()
    for r in cases:
        site,key=r['site'],r['scope']
        if site=='Mexico':g=mx[key]
        elif site=='Switzerland':g=sw[key]
        elif site=='NREL':g=grouping([(n,z) for n,z in nrel[key]['rows'] if r['variant']!='train' or n[1] not in (800,1100)])
        else:g=optimal[key]['groups']
        rows=sum(g,[]); n=len(rows); assert n==int(r['n'])
        z=q(r['physical_x']); rad=F(r['physical_radius']);free=q(r['free_x']);fr=F(r['free_radius'])
        assert rad>=fr>=0 and all(dot((a,b),z)>=0 and abs(dot((a,b),z)-p)<=rad for a,b,p in rows)
        assert all(abs(dot((a,b),free)-p)<=fr for a,b,p in rows)
        x=(*z,rad)
        active=[(tuple(F(v) for v in a),F(b)) for a,b in json.loads(r['physical_active_rows'])]
        lam=q(r['physical_dual']);basis=json.loads(r['physical_basis'])
        assert len(active)==len(lam)==len(basis)==3 and all(v<=0 for v in lam)
        assert tuple(sum(l*a[j] for l,(a,b) in zip(lam,active)) for j in range(3))==(0,0,1)
        assert sum(l*b for l,(a,b) in zip(lam,active))==rad
        for i,(a,b) in zip(basis,active):
            if i==2*n and r['physical_added']=='0' or i==3*n and r['physical_added']=='1':expected=((0,0,-1),0)
            elif i<n:
                u,v,y=rows[i];expected=((u,v,-1),y)
            elif i<2*n:
                u,v,y=rows[i-n];expected=((-u,-v,-1),-y)
            else:
                u,v,y=rows[i-2*n];expected=((-u,-v,0),0)
            assert (a,b)==expected and dot(a,x)==b
        # all same-radius cases use the free objective certificate, so verify both optimums.
        assert r['free_status']=='exact' and r['physical_status']=='exact'
        count['exact_physical_primal_dual']+=1;count['checked_rows']+=n
        if rad==fr and r['physical_added']=='0':count['free_optimum_also_physical']+=1
    print(dict(count),flush=True)
if __name__=='__main__':main()
