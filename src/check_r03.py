"""Independent direct substitution and analytical monotonicity/physical support gate."""
import csv, json, math
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.optimize import linprog
from ffls2 import branches,plus,tri
from ffls_repair import project_one,coeffs,modal
from pv_ffls import ROOT,csvfile,dump
def rational(v):return tuple(tuple(F(z) for z in t) for t in v)
def direct(A,X):
    # Independent endpoint product construction, no call to solver matvec.
    ret=[]
    for row in A:
        l=m=u=F(0)
        for a,x in zip(row,X):
            p=[a[0]*x[0],a[0]*x[2],a[2]*x[0],a[2]*x[2]]
            l+=min(p);m+=a[1]*x[1];u+=max(p)
        ret.append((l,m,u))
    return tuple(ret)
def read(s):return list(csv.DictReader((ROOT/'results'/s).open()))
def branch_lp_original(A,b):
    m=modal(A,b);assert m is not None
    count=0
    for E0,I0 in branches(A,0,m[0]):
        for E1,I1 in branches(A,1,m[1]):
            E=np.asarray([[float(v) for v in plus(a,c)] for a,c in zip(E0,E1)])
            rhs=[float(b[0][0]),float(b[0][2]),float(b[1][0]),float(b[1][2])]
            Q=I0+I1
            r=linprog([0]*4,A_ub=np.asarray([[float(v) for v in a] for a,z in Q]),b_ub=np.asarray([float(z) for a,z in Q]),A_eq=E,b_eq=rhs,bounds=[(None,None)]*4,method='highs')
            assert r.status==2,(r.status,r.message)
            count+=1
    return count
def check():
    orig=read('pv_ffls_systems.csv');n=0
    for r in orig:
        A=tuple(rational(row) for row in json.loads(r['A']));b=rational(json.loads(r['b']));assert r['status']=='infeasible'
        n+=branch_lp_original(A,b)
    print('Independent LP original branches infeasible:',n)
    out=[];direct_checks=0;midpoint_checks=0
    for source,mode in [('pv_repaired_systems.csv','unconstrained'),('pv_fuzziness_systems.csv','spread_floor')]:
        for r in read(source):
            A=tuple(rational(row) for row in json.loads(r['A']));b=rational(json.loads(r['b']));bb=rational(json.loads(r['b_repaired']))
            h=(F(0),F(0)) if mode=='unconstrained' else tuple(map(F,json.loads(r['halfwidth_floors'])))
            delta=F(r['delta_W'] if mode=='unconstrained' else r['floor_delta_W'])
            canonical=rational(json.loads(r['canonical_model']));m=modal(A,b);assert tuple(t[1] for t in canonical)==m
            X=[rational(x) for x in json.loads(r['solutions_or_witnesses'] if mode=='unconstrained' else r['all_solutions_or_witnesses'])]
            for x in X+[canonical]:
                assert all(t[0]<=t[1]<=t[2] for t in x) and direct(A,x)==bb
                direct_checks+=1
            if r['repair_status']=='continuum':
                assert len(X)==2 and X[0]!=X[1]
                midpoint=tuple(tuple((u+v)/2 for u,v in zip(x,y)) for x,y in zip(*X))
                assert direct(A,midpoint)==bb;midpoint_checks+=1
            assert max(abs(a[k]-c[k]) for a,c in zip(b,bb) for k in (0,2))==delta
            assert all(t[1]-t[0]>=k and t[2]-t[1]>=k for t,k in zip(canonical,h))
            minX=tuple((v-k,v,v+k) for v,k in zip(m,h));minb=direct(A,minX)
            outward=max([F(0)]+[b[i][0]-minb[i][0] for i in range(2)]+[minb[i][2]-b[i][2] for i in range(2)])
            upper=max(abs(minb[i][k]-b[i][k]) for i in range(2) for k in (0,2))
            assert outward<=delta<=upper
            # Gate: narrowest allowable X gives largest possible lower endpoint for each output.
            physical=all(z[0]>=0 for z in minb)
            assert not physical or minX
            if not physical:assert any(z[0]<0 for z in bb)
            out.append({'policy':r['policy'],'scope':r['scope'],'mode':mode,'delta_W':str(delta),'outward_bound_W':str(outward),'minimal_width_upper_bound_W':str(upper),'bounds_close':int(outward==upper==delta),'narrowest_power_triplets':dump(minb),'nonnegative_support_possible':int(physical),'canonical_nonnegative_support':int(all(z[0]>=0 for z in bb))})
    csvfile(ROOT/'results'/'pv_physical_gate.csv',out)
    print('Exact independently recomputed repaired witnesses including canonical:',direct_checks,'continuum midpoints:',midpoint_checks)
    print('Analytical tightness',Counter((r['mode'],r['bounds_close']) for r in out))
    print('Physical gate',Counter((r['mode'],r['nonnegative_support_possible']) for r in out))
    # Independent exact FM over all branches for first predeclared case, range day15.
    r=orig[0];A=tuple(rational(row) for row in json.loads(r['A']));b=rational(json.loads(r['b']))
    values=[v[0] for Q in coeffs(A,b) if (v:=project_one(Q,5,4)) is not None]
    rr=read('pv_repaired_systems.csv')[0];assert min(values)==F(rr['delta_W'])
    print('Independent exact FM primary first day optimum:',str(min(values)))
if __name__=='__main__':check()
