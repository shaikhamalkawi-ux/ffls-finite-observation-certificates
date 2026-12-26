"""Independent rational checker: stdlib only, no solver or solver import."""
import json,sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path
def dot(a,x):return sum((v*w for v,w in zip(a,x)),F(0))
def parse(fs):return [[(tuple(map(F,q)),F(c)) for q,c in g] for g in fs]
def err(fs,d):return max(abs(min(c-dot(q,d) for q,c in g)) for g in fs)
def check(record):
    fs=parse(record['families']);r=record['result'];n=len(fs[0][0][0]);d=tuple(map(F,r['width']));opt=F(r['upper'])
    assert all(len(q)==n and min(q)>=0 for g in fs for q,c in g)
    assert r['status']=='exact' and F(r['lower'])==opt and len(d)==n and min(d)>=0 and err(fs,d)==opt
    # Direct corners independently reconstruct the endpoint error from the raw synthetic contracts.
    if 'contract' in record:
        C=record['contract'];m=list(map(F,C['mode']));h=list(map(F,C['halfwidth']));k=len(m)
        assert k*2==n
        box=[(m[j]-h[j]-d[j],m[j]+h[j]+d[j+k]) for j in range(k)]
        errors=[]
        for g in C['groups']:
            lo,hi=map(F,g['target']);v=[dot(tuple(map(F,a)),x) for a in g['support'] for x in product(*box)]
            errors.extend((abs(min(v)-lo),abs(max(v)-hi)))
        assert max(errors)==opt
        # independently regenerate each endpoint-affine family and compare in order
        regenerated=[]
        for g in C['groups']:
            lo,hi=map(F,g['target'])
            for side in (-1,1):
                rr=[]
                for aa in g['support']:
                    a=tuple(map(F,aa));q=tuple(max(F(0),-side*v) for v in a)+tuple(max(F(0),side*v) for v in a)
                    c=side*((hi if side==1 else lo)-dot(a,m))-sum(abs(v)*w for v,w in zip(a,h))
                    if (q,c) not in rr:rr.append((q,c))
                regenerated.append(rr)
        assert regenerated==fs
    pending={()};base=[(q+(F(-1),),c) for g in fs for q,c in g]
    base += [(tuple(F(-int(i==j)) for i in range(n+1)),F(0)) for j in range(n+1)]
    for node in r['proof']:
        path=tuple(tuple(v) for v in node['path']);assert path in pending;pending.remove(path)
        x=tuple(map(F,node['x']));inds=node['indices'];lam=tuple(map(F,node['lambda']))
        rr=base+[(tuple(-v for v in fs[g][k][0])+(F(-1),),-fs[g][k][1]) for g,k in path]
        assert len(x)==n+1 and len(inds)==len(lam)==len(set(inds)) and all(0<=i<len(rr) for i in inds)
        assert all(dot(q,x)<=c for q,c in rr) and all(v<=0 for v in lam)
        assert [sum(v*rr[i][0][j] for v,i in zip(lam,inds)) for j in range(n+1)]==[F(0)]*n+[F(1)]
        assert sum(v*rr[i][1] for v,i in zip(lam,inds))==x[-1]
        if node['type']=='bound':assert x[-1]>=opt
        else:
            assert node['type']=='branch';j=node['family'];assert j not in dict(path)
            pending.update(path+((j,k),) for k in range(len(fs[j])))
    assert not pending and len(r['proof'])==r['nodes']
    return opt
def check_cardinality(record):
    """Structural check of the analytic label, not inference from E*=0."""
    C=record['contract'];label=C['zero_cardinality'];k=C['dimension'];m=list(map(F,C['mode']));h=list(map(F,C['halfwidth']))
    groups=C['groups'];p=lambda g: [tuple(map(F,q)) for q in g['support']]
    target=lambda g:tuple(map(F,g['target']))
    e=[tuple(F(i==j) for i in range(k)) for j in range(k)]
    if label is None:return
    v=F(record['result']['upper'])
    if label=='0':assert v>0;return
    assert v==0
    if label=='1':
        # All coordinate anchors force both widths uniquely; the certified zero witness establishes consistency.
        assert all(any(p(g)==[a] for g in groups) for a in e)
    else:
        assert k>=2 and all(x==0 for x in m+h)
        lo,hi=target(groups[0]);assert lo==-hi and hi>0
        assert p(groups[0])==e[:2]
        for j in range(2,k):assert p(groups[j-1])==[e[j]] and target(groups[j-1])==(lo,hi)
        if label=='infinite':assert len(groups)==k-1
        else:
            assert label=='4' and len(groups)==k and p(groups[-1])==[tuple(a+b for a,b in zip(e[0],e[1]))] and target(groups[-1])==(lo,hi)
        # Each side: max(x1,x2)=hi; in finite case also x1+x2=hi.
        # The two sides are independent, giving 2*2=4 or a positive-length segment.
if __name__=='__main__':
    d=json.loads(Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).with_name('certified_cases.json')).read_text())
    for r in d:check(r);check_cardinality(r)
    print(f'PASS: {len(d)} exact rational certificates and original-support corner comparisons')
