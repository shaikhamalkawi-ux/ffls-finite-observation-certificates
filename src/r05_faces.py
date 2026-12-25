"""Exact zero endpoint classification over asymmetric widths; F rational arithmetic."""
from fractions import Fraction as F
from itertools import combinations,product
from collections import defaultdict
import math,time
Z=F(0)
def dot(a,b):return sum((x*y for x,y in zip(a,b)),Z)
def hull(points):
    p=sorted(set(points))
    if len(p)<3:return p
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def chain(ps):
        q=[]
        for x in ps:
            while len(q)>1 and cross(q[-2],q[-1],x)<=0:q.pop()
            q.append(x)
        return q
    return sorted(set(chain(p)[:-1]+chain(reversed(p))[:-1]))
def constraints(groups,m,h,delta=Z,use_hull=True):
    # d=(additional low u, high u, low v, high v) nonnegative
    fam=[]; full=[]
    for g in groups:
        obs=(min(r[2] for r in g),max(r[2] for r in g))
        p=[(r[0],r[1]) for r in g]
        pts=hull(p) if use_hull else sorted(set(p))
        low=[];high=[]
        for a in pts:
            u,v=a;assert u>0
            mid=dot(a,m); base=abs(u)*h[0]+abs(v)*h[1]
            l=[Z]*4;l[0]=u;l[2 if v>=0 else 3]=abs(v)
            r=[Z]*4;r[1]=u;r[3 if v>=0 else 2]=abs(v)
            low.append((tuple(l),mid-base-obs[0]+delta))
            high.append((tuple(r),obs[1]-mid-base+delta))
        fam.extend([low,high]);full.extend(low+high)
    return fam,full
def envelope(lines):
    """For min y=(c/a)-(b/a)x, all essential lines for x>=0. Exact; ties dedup."""
    slopes={}
    for slope,inter,con in lines:
        if slope not in slopes or inter<slopes[slope][0]:slopes[slope]=(inter,con)
    stack=[]
    for slope,(inter,con) in sorted(slopes.items(),reverse=True):
        while stack:
            old_s,old_i,_,start=stack[-1]; cross=(inter-old_i)/(old_s-slope)
            if start is not None and cross<=start:stack.pop()
            else:break
        start=None if not stack else (inter-stack[-1][1])/(stack[-1][0]-slope)
        stack.append((slope,inter,con,start))
    return [x[2] for i,x in enumerate(stack) if i==len(stack)-1 or stack[i+1][3]>0]
def reduced(cons):
    families=defaultdict(list)
    for a,c in cons:
        i=0 if a[0]>0 else 1
        j=2 if a[2]>0 else 3
        # if v=0, j arbitrary, horizontal line; okay
        families[(i,j)].append((-a[j]/a[i],c/a[i],(a,c)))
    keep=[]
    for v in families.values():keep.extend(envelope(v))
    # axis constraints all d>=0
    for i in range(4):
        a=[Z]*4;a[i]=F(-1);keep.append((tuple(a),Z))
    return sorted(set(keep))
def introw(a,c):
    den=math.lcm(*(x.denominator for x in (*a,c)))
    row=[int(x*den) for x in (*a,c)]
    gcd=math.gcd(*row)
    return tuple(x//gcd for x in row) if gcd else tuple(row)
def det4(a):
    # exact integer determinant expansion using 2x2 minors
    x,y,z,w=a
    return (x[0]*y[1]-x[1]*y[0])*(z[2]*w[3]-z[3]*w[2])-(x[0]*y[2]-x[2]*y[0])*(z[1]*w[3]-z[3]*w[1])+(x[0]*y[3]-x[3]*y[0])*(z[1]*w[2]-z[2]*w[1])+(x[1]*y[2]-x[2]*y[1])*(z[0]*w[3]-z[3]*w[0])-(x[1]*y[3]-x[3]*y[1])*(z[0]*w[2]-z[2]*w[0])+(x[2]*y[3]-x[3]*y[2])*(z[0]*w[1]-z[1]*w[0])
def vertices(cons):
    """Enumerate all independent 4-active constraints by integer Cramer's rule."""
    rows=[introw(a,c) for a,c in cons];result=set();count=0
    for rs in combinations(rows,4):
        den=det4(rs)
        if not den:continue
        count+=1
        ns=[det4(tuple(tuple(r[4] if j==k else r[j] for j in range(4)) for r in rs)) for k in range(4)]
        if den<0:den=-den;ns=[-n for n in ns]
        if any(n<0 for n in ns):continue
        if any(sum(r[i]*ns[i] for i in range(4))>r[4]*den for r in rows):continue
        result.add(tuple(F(n,den) for n in ns))
    return sorted(result),count
def masks(fam,d):
    return [frozenset(i for i,(a,c) in enumerate(group) if dot(a,d)==c) for group in fam]
def deficit(fam,d,delta=Z):
    # slack for outer containment. delta=0: max inward residual;
    # when delta>0, endpoint error=abs(min slack-delta).
    return max(abs(min(c-dot(a,d) for a,c in group)-delta) for group in fam)
def classify(groups,m,h,delta_grid=(F(1,100),F(1,10),F(1))):
    start=time.perf_counter()
    fam,raw=constraints(groups,m,h)
    base_error=deficit(fam,(Z,)*4)
    directed=max(Z,*(-c for a,c in raw))
    ans={'directed':directed,'floor_error':base_error,'lower':directed,'upper':base_error,'status':'obstructed_directed' if directed>0 else 'unresolved',
         'num_hull':len(raw)//2,'num_halfspaces':len(raw),'reduced':0,'vertices':0,'bases':0,'zero_vertices':0,'continuum':False,'witness':(), 'best_width':(Z,)*4,'tested_thresholds':[],'positive_threshold':Z}
    assert all(any(a[i]>0 for a,c in raw) for i in range(4)), 'unbounded width variable'
    if directed>0:
        ans['runtime_s']=time.perf_counter()-start;return ans
    red=reduced(raw);vv,bases=vertices(red)
    assert vv, 'origin must be feasible'
    assert all(all(dot(a,v)<=c for a,c in raw) for v in vv)
    ans.update(reduced=len(red),vertices=len(vv),bases=bases)
    good=[(v,masks(fam,v)) for v in vv if deficit(fam,v)==0]
    ans['zero_vertices']=len(good)
    best=min(vv,key=lambda v:deficit(fam,v))
    ans['upper']=deficit(fam,best);ans['best_width']=best
    if good:
        ans['witness']=good[0][0]
        ans['continuum']=any(all(g&h for g,h in zip(g1,g2)) for (_,g1),(_,g2) in combinations(good,2))
        ans['status']='continuum' if ans['continuum'] else 'finite'
        ans['upper']=Z
    else:
        ans['status']='obstructed_faces'
        # Compact P(t): if one endpoint's largest achievable extent is still too small, no box meets tolerance t.
        for t in delta_grid:
            ff=[[(a,c+t) for a,c in g] for g in fam];cc=sum(ff,[]);rr=reduced(cc)
            vv_t,_=vertices(rr)
            assert vv_t and all(all(dot(a,v)<=c for a,c in cc) for v in vv_t)
            missing=[k for k,grp in enumerate(ff) if min(c-dot(a,v) for v in vv_t for a,c in grp)>2*t]
            ans['tested_thresholds'].append((t,missing))
            if missing:ans['positive_threshold']=t
        ans['lower']=max(ans['lower'],ans['positive_threshold'])
    ans['runtime_s']=time.perf_counter()-start
    return ans
