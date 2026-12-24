"""R02 exact closed-interval multicover audit. No completeness claim."""
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
from finite_audit import CASES, read_candidates, check_parent, endpoint_names

def intervals(centers, errors):
    X=tuple(tuple(F(x) for x in row) for row in centers)
    e=tuple(map(F,errors))
    if not X or len(X)<2 or not e or any(len(row)!=len(e) for row in X) or any(v<0 for v in e):
        raise ValueError("Invalid centers/half-widths")
    return tuple(tuple((x-v,x+v) for x,v in zip(row,e)) for row in X)

def disjoint_matrix(boxes, labels=None):
    B=tuple(tuple((F(lo),F(hi)) for lo,hi in row) for row in boxes)
    if len(B)<2 or not B[0] or any(len(r)!=len(B[0]) or any(lo>hi for lo,hi in r) for r in B):
        raise ValueError("Invalid closed intervals")
    labels=list(range(len(B))) if labels is None else list(labels)
    if len(labels)!=len(B): raise ValueError("Invalid labels")
    pairs=tuple((i,j) for i,j in combinations(range(len(B)),2) if labels[i]!=labels[j])
    A=tuple(tuple(int(B[i][k][1]<B[j][k][0] or B[j][k][1]<B[i][k][0]) for k in range(len(B[0]))) for i,j in pairs)
    return pairs,A,len(B[0])

def coverage(A,s,r):
    return sum(sum(row[k] for k in s)>=r for row in A)

def exact(A,d,r=1,cost=None,allowed=None):
    if not isinstance(r,int) or r<1: raise ValueError("Positive integer demand required")
    c=[F(1)]*d if cost is None else list(map(F,cost))
    S=tuple(range(d)) if allowed is None else tuple(sorted(set(allowed)))
    if len(c)!=d or any(v<=0 for v in c) or any(k<0 or k>=d for k in S): raise ValueError("Invalid costs/channels")
    if coverage(A,S,r)!=len(A): return None
    best=None
    for k in range(len(S)+1):
        for s in combinations(S,k):
            if coverage(A,s,r)==len(A):
                z=(sum(c[j] for j in s),len(s),s)
                if best is None or z<best: best=z
    return best[2]

def greedy(A,d,r=1,cost=None):
    c=[F(1)]*d if cost is None else list(map(F,cost))
    rem=[r]*len(A); S=[]
    while any(rem):
        avail=[j for j in range(d) if j not in S]
        if not avail:return None
        def gain(j):return sum(a[j] for a,r0 in zip(A,rem) if r0>0)
        k=max(avail,key=lambda j:(F(gain(j))/c[j],-j))
        if not gain(k):return None
        S.append(k); rem=[max(0,q-a[k]) for a,q in zip(A,rem)]
    return tuple(sorted(S))

def milp(A,d,r=1,cost=None):
    """Independent binary optimization; validate returned witness with exact integers."""
    import numpy as np
    from scipy.optimize import milp as solve, LinearConstraint, Bounds
    if not A:return (),F(0)
    c=[F(1)]*d if cost is None else list(map(F,cost))
    res=solve(c=np.asarray([float(v) for v in c]),integrality=np.ones(d),bounds=Bounds(0,1),
              constraints=LinearConstraint(np.asarray(A,dtype=float),r,np.inf),options={"mip_rel_gap":0})
    if res.status==2: return None,None
    if not res.success:raise RuntimeError(res.message)
    s=tuple(j for j,x in enumerate(res.x) if x>.5)
    assert coverage(A,s,r)==len(A)
    return s,sum(c[j] for j in s)

def threshold(X,S,r=1,scales=None,labels=None):
    """Strict common half-width multiplier; None = no cross-label pair.
    Positive scales define e_j=lambda*scale_j; r-th largest normalized gap."""
    X=tuple(tuple(map(F,row)) for row in X)
    p=list(range(len(X))) if labels is None else labels
    a=tuple(F(1) for _ in X[0]) if scales is None else tuple(map(F,scales))
    if len(a)!=len(X[0]) or any(v<=0 for v in a):raise ValueError("Scales must be positive")
    if r<1:raise ValueError("Invalid r")
    vals=[]
    for i,j in combinations(range(len(X)),2):
        if p[i]==p[j]:continue
        gaps=sorted((abs(X[i][k]-X[j][k])/(2*a[k]) for k in S),reverse=True)
        vals.append(gaps[r-1] if len(gaps)>=r else F(0))
    return min(vals) if vals else None

def decode(boxes,S,observations,t=0,s=0,labels=None):
    """None values = reported erasures. Return compatible candidate labels.
    More than s erasures => reject model contract, not an ordinary no-match."""
    if t<0 or s<0 or len(S)!=len(observations) or sum(v is None for v in observations)>s:
        raise ValueError("Invalid observation or erasure budget exceeded")
    p=list(range(len(boxes))) if labels is None else labels
    ids=[]
    for i,row in enumerate(boxes):
        misses=sum(v is not None and not (row[k][0]<=F(v)<=row[k][1]) for k,v in zip(S,observations))
        if misses<=t:ids.append(p[i])
    return tuple(dict.fromkeys(ids))

def parent_results():
    import csv
    from pathlib import Path
    dst=Path(__file__).resolve().parents[1]/"results"/"parent_robust.csv"
    with dst.open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["case","r","half_error","pair_count","full_pairs_certified","min_cost","optimal_channels","greedy_cost","milp_cost","all_threshold"])
        for name,rows in CASES.items():
            check_parent(name);X=read_candidates(rows);d=len(X[0]);names=endpoint_names(d)
            for r in (1,2,3,4):
                lim=threshold(X,range(d),r)
                for e in sorted({F(0),F(1,20),F(1,10),F(1,5),lim}):
                    p,A,d=disjoint_matrix(intervals(X,[e]*d))
                    opt=exact(A,d,r);gr=greedy(A,d,r);ms,mc=milp(A,d,r)
                    assert (None if opt is None else F(len(opt)))==mc
                    w.writerow([name,r,e,len(p),coverage(A,range(d),r),None if opt is None else len(opt),None if opt is None else ";".join(names[j] for j in opt),None if gr is None else len(gr),mc,lim])
    return dst
if __name__=="__main__":print(parent_results())
