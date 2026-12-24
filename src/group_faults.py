"""R03 partitioned fault-domain certificates.
A group's closed Cartesian projection is disjoint iff any coordinate disjoint.
"""
from fractions import Fraction as F
from itertools import combinations
from robust_audit import disjoint_matrix, exact, threshold

def group_matrix(boxes,groups,labels=None):
    p,A,d=disjoint_matrix(boxes,labels)
    G=tuple(tuple(g) for g in groups)
    if any(not g for g in G) or sorted(j for g in G for j in g)!=list(range(d)):
        raise ValueError("groups must be a partition of coordinates")
    return p,tuple(tuple(int(any(r[j] for j in g)) for g in G) for r in A),len(G)
def group_decode(boxes,groups,observations,t=0,s=0,labels=None):
    G=tuple(tuple(g) for g in groups)
    group_matrix(boxes,G,labels)
    if len(observations)!=len(G) or t<0 or s<0 or sum(z is None for z in observations)>s:
        raise ValueError("invalid received group contract")
    if any(z is not None and len(z)!=len(g) for g,z in zip(G,observations)):
        raise ValueError("incomplete group value")
    ids=[]
    labs=list(range(len(boxes))) if labels is None else labels
    for i,row in enumerate(boxes):
        misses=sum(obs is not None and any(not(row[j][0]<=F(v)<=row[j][1]) for j,v in zip(g,obs)) for g,obs in zip(G,observations))
        if misses<=t:ids.append(labs[i])
    return tuple(dict.fromkeys(ids))
def group_threshold(X,groups,r=1,scales=None,labels=None):
    """Strict multiplier; group score=max of member normalized half-gaps."""
    X=tuple(tuple(map(F,x)) for x in X)
    a=tuple(map(F,scales)) if scales is not None else (F(1),)*len(X[0])
    if any(k<=0 for k in a) or len(a)!=len(X[0]):raise ValueError("invalid scales")
    # Validate partition using a simple disjoint matrix.
    group_matrix(tuple(tuple((z,z) for z in x) for x in X),groups,labels)
    L=list(range(len(X))) if labels is None else labels
    vals=[]
    for i,j in combinations(range(len(X)),2):
        if L[i]==L[j]:continue
        gaps=sorted((max(abs(X[i][k]-X[j][k])/(2*a[k]) for k in g) for g in groups),reverse=True)
        vals.append(gaps[r-1] if len(gaps)>=r else F(0))
    return min(vals) if vals else None
def parent_group_results():
    from finite_audit import CASES,read_candidates
    from robust_audit import intervals
    from pathlib import Path
    import csv
    rows=[]
    for name,raw in CASES.items():
        X=read_candidates(raw);G=[tuple(range(j,j+3)) for j in range(0,len(X[0]),3)]
        for r in (1,2,3):
            lim=group_threshold(X,G,r)
            coord=threshold(X,range(len(X[0])),r)
            for e in sorted({F(0),F(1,20),F(1,10),F(1,5),lim}):
                B=intervals(X,[e]*len(X[0]));p,M,n=group_matrix(B,G)
                opt=exact(M,n,r)
                rows.append({'case':name,'r':r,'half_error':str(e),'groups':n,'pair_count':len(p),'group_pairs_certified':sum(sum(x)>=r for x in M),'group_opt_count':'' if opt is None else len(opt),'strict_group_threshold':str(lim),'strict_coordinate_threshold':str(coord)})
    path=Path(__file__).resolve().parents[1]/'results'/'parent_group_faults.csv'
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return rows
if __name__=='__main__':print('Parent group contracts',len(parent_group_results()))
