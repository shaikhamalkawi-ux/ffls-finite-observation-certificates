"""Minimal common modeled RHS endpoint discrepancy for 2x2 FFLS.
Exact projection over sign branches, independent floating-point LP check.
"""
from fractions import Fraction as F
from itertools import product
from ffls2 import (tri,branches,plus,scale,sub,dot,unit,matvec,solve,
                   simplify,eliminate,bound,pick,rref)
def project_one(Q,n,j):
    Q=simplify(Q)
    if Q is None:return None
    ids=list(range(n))
    while len(ids)>1:
        ix=min((k for k,v in enumerate(ids) if v!=j),key=lambda k:sum(a[k]>0 for a,b in Q)*sum(a[k]<0 for a,b in Q))
        Q=eliminate(Q,ix)
        if Q is None:return None
        ids.pop(ix)
    return bound(Q)
def modal(A,b):
    a,c=A[0][0][1],A[0][1][1];d,e=A[1][0][1],A[1][1][1];det=a*e-c*d
    if not det:return None
    return (b[0][1]*e-c*b[1][1])/det,(a*b[1][1]-d*b[0][1])/det
def coeffs(A,b,halfwidth=None):
    m=modal(A,b)
    if m is None:return
    target=(b[0][0],b[0][2],b[1][0],b[1][2])
    h=(F(0),F(0)) if halfwidth is None else tuple(map(F,halfwidth))
    assert len(h)==2 and all(v>=0 for v in h)
    floors=[(unit(4,2*j),m[j]-h[j]) for j in range(2)]+[(scale(unit(4,2*j+1),-1),-m[j]-h[j]) for j in range(2)]
    for (E0,I0),(E1,I1) in product(branches(A,0,m[0]),branches(A,1,m[1])):
        E=tuple(plus(a,c) for a,c in zip(E0,E1));I=I0+I1+floors
        # |E_k z - target_k| <= delta; delta >=0.
        Q=[(a+(F(0),),c) for a,c in I]+[(scale(unit(5,4),-1),F(0))]
        for a,c in zip(E,target):
            Q.extend([(a+(F(-1),),c),(scale(a,-1)+(F(-1),),-c)])
        yield Q
def fix_delta(Q,d):
    return simplify([(a[:-1],b-a[-1]*d) for a,b in Q])
def _rational_linear(eqs,n,approx):
    r=rref(eqs,n)
    if r is None:return None
    c,N,d=r
    # RREF free columns have zero constant and unit nullspace row.
    free=[]
    for j in range(d):
        k=next(k for k in range(n) if c[k]==0 and N[k]==unit(d,j))
        free.append(F(float(approx[k])).limit_denominator(10**7))
    return tuple(c[k]+dot(N[k],free) for k in range(n))
def certified_lp(Q,n,j):
    """Use HiGHS only to discover active support; verify primal/dual in Q exactly.
    Fallback to exact FM projection on numerical ambiguity or infeasibility."""
    import numpy as np
    from scipy.optimize import linprog
    Q=simplify(Q)
    if Q is None:return None,'simplified-infeasible'
    A=np.array([[float(v) for v in a] for a,b in Q]);b=np.array([float(b) for a,b in Q])
    c=np.array([float(k==j) for k in range(n)])
    res=linprog(c,A_ub=A,b_ub=b,bounds=[(None,None)]*n,method='highs')
    if res.success:
        active=[i for i,(a,bb) in enumerate(Q) if abs(float(np.dot(A[i],res.x)-b[i]))<=1e-7*max(1,abs(b[i]))]
        z=_rational_linear([Q[i] for i in active],n,res.x)
        support=[i for i,y in enumerate(res.ineqlin.marginals) if y<-1e-9]
        y=_rational_linear([(tuple(Q[i][0][k] for i in support),F(k==j)) for k in range(n)],len(support),[res.ineqlin.marginals[i] for i in support])
        if z is not None and y is not None and all(dot(a,z)<=bb for a,bb in Q) and all(v<=0 for v in y) and all(sum((Q[i][0][k]*v for i,v in zip(support,y)),F(0))==F(k==j) for k in range(n)) and z[j]==sum((Q[i][1]*v for i,v in zip(support,y)),F(0)):
            assert abs(float(z[j])-res.fun)<=1e-6*max(1,abs(res.fun))
            return z[j],'exact-primal-dual'
    h=project_one(Q,n,j)
    if h is None:
        assert res.status==2 or not res.success
        return None,'exact-FM-infeasible'
    assert h[0] is not None
    if res.success:assert abs(float(h[0])-res.fun)<=1e-6*max(1,abs(res.fun))
    return h[0],'exact-FM-fallback'
def repair(A,b,check_lp=True,halfwidth=None):
    A=tuple(tuple(tri(a) for a in row) for row in A);b=tuple(tri(z) for z in b)
    m=modal(A,b)
    if m is None:return {'status':'unresolved_modal'}
    opts=[];n=0;indep=0;certs={}
    for Q in coeffs(A,b,halfwidth):
        n+=1;v,method=certified_lp(Q,5,4);indep+=1
        certs[method]=certs.get(method,0)+1
        if v is not None:
            assert v>=0
            opts.append((v,Q))
    assert opts # degenerate modal coefficients provide an admissible finite delta
    delta=min(d for d,Q in opts);W=tuple(map(F,[-1,1,-1,1]));cand=[]
    for d,Q in opts:
        if d!=delta:continue
        S=fix_delta(Q,delta)
        WQ=[(a+(F(0),),b0) for a,b0 in S]+[(W+(F(-1),),F(0)),(scale(W,-1)+(F(1),),F(0))]
        w,method=certified_lp(WQ,5,4);assert w is not None and w>=0
        certs[method]=certs.get(method,0)+1
        z=pick(simplify(S+[(W,w),(scale(W,-1),-w)]),4);assert z is not None
        assert all(dot(a,z+(delta,))<=b0 for a,b0 in Q) and dot(W,z)==w
        cand.append((w,z))
    width,z=min(cand);x=((z[0],m[0],z[1]),(z[2],m[1],z[3]));bb=matvec(A,x)
    actual=max(abs(i-j) for a,c in zip(bb,b) for i,j in ((a[0],c[0]),(a[2],c[2])))
    assert actual==delta and all(a[1]==c[1] for a,c in zip(bb,b))
    r=solve(A,bb)
    assert r['status'] in ('finite','continuum')
    if r['status']=='finite':assert x in r['solutions']
    return {'status':r['status'],'delta':delta,'width':width,'canonical':x,'b_repaired':bb,'solutions':r['solutions'],'branches':n,'lp_checks':indep,'optimal_branches':len(cand),'repair_branches':r['branches'],'cert_methods':certs}
