"""NIST Pontius fixed-mode endpoint certificate. Run python certify.py then verify.py.
Original analysis code CC0. Source: NIST/SEMATECH e-Handbook, §4.6.1.1."""
from fractions import Fraction as F
from pathlib import Path
import csv,json,itertools
from scipy.optimize import linprog
import numpy as np
import sympy as S
P=Path(__file__).parent
source=list(csv.DictReader((P/'pontius.csv').open()))
assert len(source)==40
x=[F(z['load'])/10**6 for z in source[:20]]
y=[F(z['deflection']) for z in source[:20]]
y2=[F(z['deflection']) for z in source[20:]]
assert [F(z['load'])/10**6 for z in source[20:]]==x
def dot(a,b): return sum(u*v for u,v in zip(a,b))
def q(v): return F(int(v.p),int(v.q))
def solve_exact(A,b):
    return [q(z) for z in S.Matrix(A).inv()*S.Matrix(b)]
def fit(k):
    X=[[t**j for j in range(k)] for t in x]
    m=solve_exact([[sum(a[i]*a[j] for a in X) for j in range(k)] for i in range(k)],[sum(a[i]*b for a,b in zip(X,y)) for i in range(k)])
    return X,m
def solve(k,indices):
    X,m=fit(k);p=2*k+1
    A=[];b=[];labels=[]
    def add(a,c,label): A.append(a);b.append(c);labels.append(label)
    for i in indices:
        a=X[i];c=dot(a,m);l,u=sorted((y[i],y2[i]))
        for side,coef,r in [('lower',a+[F(0)]*k,c-l),('upper',[F(0)]*k+a,u-c)]:
            add(coef+[-F(1)],r,f'{i+1}:{side}:contain')
            add([-v for v in coef]+[-F(1)],-r,f'{i+1}:{side}:reach')
    for j in range(p):add([F(-1 if i==j else 0) for i in range(p)],F(0),f'nonnegative:{j}')
    obj=[F(0)]*(p-1)+[F(1)]
    result=linprog(np.array(obj,dtype=float),A_ub=np.array(A,dtype=float),b_ub=np.array(b,dtype=float),bounds=[(None,None)]*p,method='highs')
    assert result.success,result.message
    active=[i for i,s in enumerate(result.ineqlin.residual) if abs(s)<1e-8]
    dual=[i for i,z in enumerate(result.ineqlin.marginals) if abs(z)>1e-9]
    # Pick an independent active basis including all nonzero dual rows.
    base=[]
    for i in dual+active:
        if i in base:continue
        if S.Matrix([A[j] for j in base+[i]]).rank()>len(base): base.append(i)
        if len(base)==p:break
    assert len(base)==p
    z=solve_exact([A[i] for i in base],[b[i] for i in base])
    lam=solve_exact(list(map(list,zip(*[A[i] for i in base]))),obj)
    assert all(dot(a,z)<=v for a,v in zip(A,b))
    assert all(v<=0 for v in lam) and sum(b[i]*v for i,v in zip(base,lam))==z[-1]
    assert all(sum(A[i][j]*v for i,v in zip(base,lam))==obj[j] for j in range(p))
    errs=[];pred=[]
    for i in indices:
        a=X[i];mval=dot(a,m);lo=mval-dot(a,z[:k]);hi=mval+dot(a,z[k:2*k]);l,u=sorted((y[i],y2[i]))
        errs.extend([abs(lo-l),abs(hi-u)]);pred.append((str(lo),str(hi)))
    assert max(errs)==z[-1] and min(F(t[0]) for t in pred)>=0
    return dict(k=k,indices=[i+1 for i in indices],mode=list(map(str,m)),width=list(map(str,z[:-1])),radius=str(z[-1]),radius_decimal=float(z[-1]),numerical_radius=result.fun,dual=[{'row':labels[i],'value':str(v)} for i,v in zip(base,lam) if v],nonnegative_witness=True,fit='OLS on sweep 1, exact normal equations; envelopes use both sweeps')
out={name:solve(k,ix) for name,k,ix in [('linear_all',2,list(range(20))),('quadratic_all',3,list(range(20))),('linear_three',2,[0,9,19])]}
(P/'certificates.json').write_text(json.dumps(out,indent=2)+'\n')
for name,c in out.items(): print(name,c['mode'],c['radius'],c['radius_decimal'],c['width'],c['dual'])
