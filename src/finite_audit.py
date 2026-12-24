"""Exact finite-candidate observability audit (R01).

Input: a COMPLETE, distinct, finite list of candidates with scalar observable
predictions and independent, closed, symmetric bounded error intervals.
This module does not prove completeness of candidate solutions.
"""
from fractions import Fraction as F
from itertools import combinations
import csv
from pathlib import Path

# Endpoint values independently transcribed from the parent benchmark's
# publicly archived exact_direct_substitution_checks.py (see README).
CASES = {
    "Reserve": [
        ["-4/3","-1","4","-19/3","1","7"],
        ["-4","-1","4/3","-3","1","31/3"],
        ["-4","-1","4","-3","1","7"],
        ["-118/27","-1","40/27","-203/81","1","274/27"],
        ["-5","-1","4","-5/3","1","7"],
    ],
    "PV-BESS-EV": [
        ["1","2","2","-3","1","2","1","2","3"],
        ["3/10","2","11/5","-57/20","1","11/5","19/20","2","38/15"],
    ],
}
SYSTEMS = {
    "Reserve": (
        [[[-3,1,8],[-1,5,6]],[[3,3,5],[-1,3,4]]],
        [[-50,4,74],[-32,0,48]],
    ),
    "PV-BESS-EV": (
        [[[-2,3,4],[-2,2,3],[1,2,3]],[[1,2,2],[4,4,5],[1,2,3]],[[-1,2,3],[-4,2,3],[0,0,0]]],
        [[-12,12,23],[-13,12,23],[-11,6,18]],
    ),
}

def read_candidates(rows):
    X = tuple(tuple(F(v) for v in row) for row in rows)
    if len(X)<2 or not X[0] or any(len(r)!=len(X[0]) for r in X) or len(set(X))!=len(X):
        raise ValueError("Need at least two distinct, equal-length finite candidates")
    return X

def endpoint_names(d):
    if d%3: raise ValueError("Expected lower/modal/upper triplets")
    return [f"x{i+1}.{tag}" for i in range(d//3) for tag in ("L","M","U")]

def check_parent(name):
    A,b = SYSTEMS[name]
    X = read_candidates(CASES[name])
    for x in X:
        assert all(x[k]<=x[k+1]<=x[k+2] for k in range(0,len(x),3))
        for row, rhs in zip(A,b):
            terms=[]
            for a,z in zip(row,[x[k:k+3] for k in range(0,len(x),3)]):
                products=[F(a[i])*z[j] for i in (0,2) for j in (0,2)]
                terms.append((min(products),F(a[1])*z[1],max(products)))
            assert tuple(sum(t[q] for t in terms) for q in range(3)) == tuple(map(F,rhs))
    return len(X)

def pairs(X, labels=None):
    if labels is None: labels=tuple(range(len(X)))
    if len(labels)!=len(X): raise ValueError("Label count mismatch")
    return tuple((i,j) for i,j in combinations(range(len(X)),2) if labels[i]!=labels[j])

def masks(X, eps, labels=None):
    p=pairs(X,labels); eps=tuple(map(F,eps))
    if len(eps)!=len(X[0]) or any(e<0 for e in eps): raise ValueError("Invalid errors")
    return p, tuple(frozenset((i,j) for i,j in p if abs(X[i][k]-X[j][k])>2*eps[k])
                    for k in range(len(eps)))

def cover(mask, subset):
    return frozenset().union(*(mask[k] for k in subset))

def choose(X, eps, costs=None, labels=None, allowed=None):
    """Exact min-cost closed-box separation; None iff impossible.
    Tie-break by fewer channels, then lexicographic index."""
    p,M=masks(X,eps,labels); target=frozenset(p); d=len(M)
    allowed=tuple(range(d)) if allowed is None else tuple(sorted(set(allowed)))
    c=tuple(F(1) for _ in M) if costs is None else tuple(map(F,costs))
    if len(c)!=d or any(v<=0 for v in c) or any(k<0 or k>=d for k in allowed):
        raise ValueError("Invalid costs/channel indices")
    if cover(M,allowed)!=target: return None
    best=None
    for r in range(len(allowed)+1):
        for subset in combinations(allowed,r):
            if cover(M,subset)==target:
                score=(sum(c[k] for k in subset),r,subset)
                if best is None or score<best: best=score
    return best[2]

def greedy(X,eps,allowed=None):
    p,M=masks(X,eps); remain=set(p); chosen=[]
    avail=list(range(len(M)) if allowed is None else allowed)
    while remain:
        k=max(avail,key=lambda k:(len(M[k]&remain),-k),default=None)
        if k is None or not M[k]&remain: return None
        chosen.append(k); remain-=M[k]; avail.remove(k)
    return tuple(sorted(chosen))

def threshold(X,subset,labels=None):
    """Supremal uniform half-error; strict inequality is necessary.
    None means no different-label pairs, freely separable."""
    target=pairs(X,labels)
    if not target: return None
    return min(max((abs(X[i][k]-X[j][k])/2 for k in subset),default=F(0))
               for i,j in target)

def frontier(X,allowed=None):
    """Exact maximum separation threshold by a channel-count budget."""
    d=len(X[0]); allowed=tuple(range(d)) if allowed is None else tuple(allowed)
    return [(b,*max(((threshold(X,s),s) for r in range(b+1) for s in combinations(allowed,r)),
                    key=lambda item:(item[0],-len(item[1]),tuple(-k for k in item[1]))))
            for b in range(len(allowed)+1)]

def compatible(X,subset,y,eps):
    if len(y)!=len(subset): raise ValueError("Measurement length mismatch")
    y=tuple(map(F,y)); eps=tuple(map(F,eps))
    if len(eps)!=len(X[0]) or any(e<0 for e in eps): raise ValueError("Invalid errors")
    return tuple(i for i,x in enumerate(X) if all(abs(x[k]-v)<=eps[k] for k,v in zip(subset,y)))

def label_subset(s,names):
    return "IMPOSSIBLE" if s is None else (";".join(names[k] for k in s) or "NONE")

def run(output):
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    with (output/"frontier.csv").open("w",newline="") as f, (output/"tolerance.csv").open("w",newline="") as g:
        w=csv.writer(f); w.writerow(["benchmark","budget","supremal_uniform_error_strict","channels"])
        z=csv.writer(g); z.writerow(["benchmark","uniform_half_error","required_pairs","modal_pairs_separated","all_pairs_separated","min_channels","optimal_channels","greedy_channels"])
        for name,rows in CASES.items():
            print(f"{name}: exact substitution {check_parent(name)}/{len(rows)}")
            X=read_candidates(rows); names=endpoint_names(len(X[0]))
            modes=tuple(k for k in range(len(names)) if names[k].endswith(".M"))
            for b,t,s in frontier(X): w.writerow([name,b,str(t),label_subset(s,names)])
            p0=frontier(X)[-1][1]
            T=sorted(set([F(0),F("1/100"),F("1/20"),F("1/10"),F("1/5"),F("1/4"),F("1/3"),F("1/2"),F(1),p0,p0/2]))
            for e in T:
                P,M=masks(X,[e]*len(names))
                opt=choose(X,[e]*len(names)); gr=greedy(X,[e]*len(names))
                z.writerow([name,str(e),len(P),len(cover(M,modes)),len(cover(M,range(len(names)))),"" if opt is None else len(opt),label_subset(opt,names),label_subset(gr,names)])
            print("  All-channel strict error threshold:",p0,"; modal-only:",threshold(X,modes))
            print("  Frontier:",[(b,str(t),label_subset(s,names)) for b,t,s in frontier(X)[:4]])

if __name__=="__main__":
    run(Path(__file__).resolve().parents[1]/"results")
