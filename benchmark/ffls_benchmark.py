"""Exact fixed-mode endpoint repair. Original code CC0. Python >=3.10, scipy/numpy.
Run benchmark_run.py for reproducible tests. Width order: all lower, then all upper.
Certificates use rational strings; numerical solvers propose candidates only."""
from fractions import Fraction as F
from itertools import product, combinations
import time, math
import numpy as np
from scipy.optimize import linprog, milp, Bounds, LinearConstraint
Z=F(0); I=F(1)
def dot(a,x): return sum((v*w for v,w in zip(a,x)),Z)
def encode(x):
    if isinstance(x,F):return str(x)
    if isinstance(x,(tuple,list)):return [encode(y) for y in x]
    if isinstance(x,dict):return {k:encode(v) for k,v in x.items()}
    return x
def load_families(fs):
    fs=tuple(tuple((tuple(map(F,a)),F(c)) for a,c in g) for g in fs)
    if not fs or any(not g for g in fs):raise ValueError('nonempty families needed')
    n=len(fs[0][0][0])
    if not n or any(len(a)!=n or any(x<0 for x in a) for g in fs for a,c in g):raise ValueError('invalid family dimensions or negative q')
    return fs
def contract(case):
    m=tuple(map(F,case['mode']));h=tuple(map(F,case['halfwidth']));k=len(m)
    if not k or len(h)!=k or any(x<0 for x in h):raise ValueError('invalid modal or half-width')
    out=[]
    for g in case['groups']:
        lo,hi=map(F,g['target'])
        if lo>hi or not g['support']:raise ValueError('invalid target or empty support')
        a=[tuple(map(F,x)) for x in g['support']]
        if any(len(x)!=k for x in a):raise ValueError('support dimension')
        for side in [0,1]:
            rr=[]
            for r in a:
                pos=tuple(max(Z,x) for x in r);neg=tuple(max(Z,-x) for x in r)
                b=dot(r,m);z=dot(tuple(abs(x) for x in r),h)
                rr.append((pos+neg if side==0 else neg+pos, b-z-lo if side==0 else hi-b-z))
            out.append(tuple(dict.fromkeys(rr)))
    return load_families(out)
def discrepancy(fs,d):
    return max(abs(min(c-dot(a,d) for a,c in g)) for g in fs)
def direct(case,d):
    m=tuple(map(F,case['mode']));h=tuple(map(F,case['halfwidth']));k=len(m)
    box=[(m[j]-h[j]-d[j],m[j]+h[j]+d[j+k]) for j in range(k)]
    errors=[]
    for g in case['groups']:
        vals=[dot(tuple(map(F,a)),x) for a in g['support'] for x in product(*box)]
        lo,hi=map(F,g['target']);errors += [abs(min(vals)-lo),abs(max(vals)-hi)]
    return max(errors)
def rows(fs,path):
    n=len(fs[0][0][0])+1
    return [(a+(-I,),b) for g in fs for a,b in g]+[(tuple(-I if i==j else Z for i in range(n)),Z) for j in range(n)]+[(tuple(-x for x in fs[g][i][0])+(-I,),-fs[g][i][1]) for g,i in path]
def linear(eqs,n):
    M=[list(a)+[b] for a,b in eqs]; piv=[];r=0
    for j in range(n):
        k=next((i for i in range(r,len(M)) if M[i][j]),None)
        if k is None:continue
        M[r],M[k]=M[k],M[r];v=M[r][j];M[r]=[x/v for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][j]:
                v=M[i][j];M[i]=[a-v*b for a,b in zip(M[i],M[r])]
        r+=1;piv.append(j)
    if any(not any(x[:-1]) and x[-1] for x in M):return None
    x=[Z]*n
    for i,j in enumerate(piv):x[j]=M[i][-1]
    return tuple(x),r
def certified_lp(rr):
    n=len(rr[0][0]);obj=(Z,)*(n-1)+(I,)
    A=np.array([a for a,b in rr],dtype=float);B=np.array([b for a,b in rr],dtype=float)
    s=linprog([0]*(n-1)+[1],A_ub=A,b_ub=B,bounds=[(None,None)]*n,method='highs')
    if not s.success:return None
    supp=np.flatnonzero(abs(s.ineqlin.marginals)>1e-9).tolist()
    active=np.argsort(abs(s.ineqlin.residual)).tolist()
    ix=list(dict.fromkeys(supp+active[:max(2*n+5,20)]))
    def candidate(bs):
        z=linear([rr[i] for i in bs],n)
        if z is None or z[1]!=n:return None
        x=z[0]
        if any(dot(a,x)>b for a,b in rr):return None
        # Obtain the sparse dual independently of the chosen primal basis.
        for js in [supp,bs]:
            zz=linear([(tuple(rr[i][0][j] for i in js),obj[j]) for j in range(n)],len(js))
            if zz is None:continue
            lam=zz[0]
            if all(v<=0 for v in lam) and dot(lam,[rr[i][1] for i in js])==x[-1]:return x,js,lam
        return None
    bs=[]
    for i in ix:
        z=linear([rr[k] for k in bs+[i]],n)
        if z is not None and z[1]>len(bs):bs.append(i)
        if len(bs)==n:break
    if len(bs)==n:
        a=candidate(bs)
        if a is not None:return a
    # bounded fallback, retaining unresolved rather than claiming equality.
    for j,bs in enumerate(combinations(ix,n)):
        if j>=1500:break
        a=candidate(list(bs))
        if a is not None:return a
    return None
def solve(fs,max_nodes=2000,max_seconds=30):
    fs=load_families(fs);n=len(fs[0][0][0]);d=(Z,)*n;best=discrepancy(fs,d)
    stack=[()];tree=[];root=Z;start=time.perf_counter()
    while stack:
        if len(tree)>=max_nodes or time.perf_counter()-start>max_seconds:break
        path=stack.pop();a=certified_lp(rows(fs,path))
        if a is None:stack.append(path);break
        x,inds,lam=a
        if not path:root=x[-1]
        v=discrepancy(fs,x[:-1])
        if v<best:best,d=v,x[:-1]
        node={'path':path,'x':x,'indices':inds,'lambda':lam}
        if x[-1]>=best:node['type']='bound'
        else:
            bad=[j for j,g in enumerate(fs) if min(c-dot(q,x[:-1]) for q,c in g)>x[-1]]
            assert bad and all(j not in dict(path) for j in bad)
            j=min(bad,key=lambda j:(len(fs[j]),j));node.update(type='branch',family=j)
            stack.extend(path+((j,k),) for k in reversed(range(len(fs[j]))))
        tree.append(node)
    return {'status':'exact' if not stack else 'unresolved','lower':best if not stack else root,'upper':best,'width':d,'nodes':len(tree),'proof':tree,'seconds':time.perf_counter()-start}
def numeric_arrays(fs):
    Q=np.array([q for g in fs for q,c in g],dtype=float)
    C=np.array([c for g in fs for q,c in g],dtype=float)
    offsets=np.r_[0,np.cumsum([len(g) for g in fs])]
    return Q,C,offsets
def milp_baseline(fs):
    fs=load_families(fs);Q,C,off=numeric_arrays(fs);p,n=Q.shape
    start=time.perf_counter()
    # M=max(c,0) because -q*d-t <= 0 for nonnegative widths and radius.
    # select one active lower-side inequality per family.
    A=np.zeros((2*p+len(fs),n+1+p));rhs=np.r_[C,np.maximum(C,0)-C,np.ones(len(fs))]
    A[:p,:n]=Q;A[:p,n]=-1;A[p:2*p,:n]=-Q;A[p:2*p,n]=-1
    A[p:2*p,n+1:]=np.diag(np.maximum(C,0))
    for j in range(len(fs)):A[2*p+j,n+1+off[j]:n+1+off[j+1]]=-1;rhs[2*p+j]=-1
    U=float(discrepancy(fs,(Z,)*n))
    u=np.full(n,np.inf)
    for j in range(n):
        mask=Q[:,j]>0
        u[j]=max(0,np.min((C[mask]+U)/Q[mask,j])) if mask.any() else 0
    # avoid floating exclusion of rational boundary.
    u+=1e-8*(1+abs(u))
    ans=milp(np.r_[np.zeros(n),1,np.zeros(p)],integrality=np.r_[np.zeros(n+1),np.ones(p)],
        bounds=Bounds(np.zeros(n+1+p),np.r_[u,U+1e-8*(1+U),np.ones(p)]),
        constraints=LinearConstraint(A,-np.inf,rhs),options={'time_limit':10,'mip_rel_gap':1e-10})
    if ans.x is None:return {'status':str(ans.status),'seconds':time.perf_counter()-start,'error':None,'claimed_t':None}
    d=tuple(F(str(max(0,x))) for x in ans.x[:n])
    return {'status':str(ans.status),'seconds':time.perf_counter()-start,'error':float(discrepancy(fs,d)),'claimed_t':float(ans.x[n])}
def coordinate_baseline(fs,seed=20261227,starts=4,sweeps=15):
    # Same maximum absolute endpoint objective; inspired by bisection, not a reproduction of Akdemir's L1 algorithm.
    fs=load_families(fs);Q,C,off=numeric_arrays(fs);p,n=Q.shape;start=time.perf_counter()
    U=float(discrepancy(fs,(Z,)*n));u=np.zeros(n)
    for j in range(n):
        mask=Q[:,j]>0
        if mask.any():u[j]=max(0,np.min((C[mask]+U)/Q[mask,j]))
    rng=np.random.default_rng(seed);best=U;bestd=np.zeros(n)
    def scores(sl):
        s=np.minimum.reduceat(sl,off[:-1])
        return max(0.,float(-min(s))),max(0.,float(max(s)))
    for i in range(starts):
        d=np.zeros(n) if i==0 else rng.random(n)*u
        for sweep in range(sweeps):
            prev=d.copy()
            for j in range(n):
                base=C-Q@d+Q[:,j]*d[j]
                lo,hi=0.,u[j]; col=Q[:,j]
                affected=np.maximum.reduceat(col,off[:-1])>0
                if not affected.any():continue
                def local_scores(sl):
                    z=np.minimum.reduceat(sl,off[:-1])[affected]
                    return max(0.,float(-min(z))),max(0.,float(max(z)))
                for _ in range(35):
                    mid=(lo+hi)/2;ov,un=local_scores(base-col*mid)
                    if ov<un:lo=mid
                    else:hi=mid
                cand=[(lo+hi)/2,d[j],0.,u[j]]
                d[j]=min(cand,key=lambda x:max(local_scores(base-col*x)))
            val=max(scores(C-Q@d))
            if np.max(np.abs(prev-d))<1e-10*(1+np.max(u)):break
        err=float(discrepancy(fs,tuple(F(str(x)) for x in d)))
        if err<best:best,bestd=err,d.copy()
    return {'seconds':time.perf_counter()-start,'error':best}
