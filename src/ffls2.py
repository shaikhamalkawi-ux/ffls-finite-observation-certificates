"""R03 exact 2x2 endpoint/min-max FFLS enumeration (nonsingular modal).
Fractions throughout, rational polyhedron feasibility incl. degenerate branches.
Output zero/finite/continuum/unresolved_modal; continuum has two witnesses in one branch.
"""
from fractions import Fraction as F
from itertools import product
from functools import reduce

def dot(a,x):return sum((u*v for u,v in zip(a,x)),F(0))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def plus(a,b):return tuple(x+y for x,y in zip(a,b))
def scale(a,c):return tuple(x*c for x in a)
def unit(n,j):return tuple(F(i==j) for i in range(n))
def mul(a,x):
    p=[a[i]*x[j] for i in (0,2) for j in (0,2)]
    return min(p),a[1]*x[1],max(p)
def matvec(A,X):
    return tuple(tuple(sum((mul(a,x)[q] for a,x in zip(row,X)),F(0)) for q in range(3)) for row in A)
def tri(v):
    a=tuple(map(F,v))
    if len(a)!=3 or not a[0]<=a[1]<=a[2]:raise ValueError("unordered triplet")
    return a

def simplify(ineq):
    out={}
    for a,b in ineq:
        a=tuple(a);b=F(b); v=next((abs(x) for x in a if x),None)
        if v is None:
            if b<0:return None
            continue
        a=scale(a,1/v); b/=v
        if a not in out or b<out[a]:out[a]=b
    return list(out.items())
def eliminate(ineq,j):
    pos=[];neg=[];zero=[]
    for a,b in ineq:
        k=a[j];a=a[:j]+a[j+1:]
        if k>0:pos.append((scale(a,1/k),b/k))
        elif k<0:neg.append((scale(a,-1/k),-b/k))
        else:zero.append((a,b))
    return simplify(zero+[(plus(a,c),b+d) for a,b in pos for c,d in neg])
def bound(ineq):
    lo=hi=None
    for a,b in ineq:
        k=a[0]
        if k>0:hi=b/k if hi is None else min(hi,b/k)
        elif k<0:lo=b/k if lo is None else max(lo,b/k)
        elif b<0:return None
    if lo is not None and hi is not None and lo>hi:return None
    return lo,hi
def pick(ineq,n):
    if ineq is None:return None
    if n==0:return ()
    shorter=eliminate(ineq,n-1)
    xx=pick(shorter,n-1)
    if xx is None:return None
    h=bound([((a[-1],),b-dot(a[:-1],xx)) for a,b in ineq])
    if h is None:return None
    lo,hi=h;v=F(0)
    if lo is not None:v=max(v,lo)
    if hi is not None:v=min(v,hi)
    x=xx+(v,)
    assert all(dot(a,x)<=b for a,b in ineq)
    return x
def rref(eqs,n):
    M=[list(a)+[b] for a,b in eqs];p=[];row=0
    for j in range(n):
        ix=next((i for i in range(row,len(M)) if M[i][j]),None)
        if ix is None:continue
        M[row],M[ix]=M[ix],M[row];v=M[row][j];M[row]=[x/v for x in M[row]]
        for k in range(len(M)):
            if k!=row:
                c=M[k][j]
                if c:M[k]=[x-c*y for x,y in zip(M[k],M[row])]
        p.append(j);row+=1
    if any(not any(z[:-1]) and z[-1] for z in M):return None
    free=[i for i in range(n) if i not in p]
    c=[F(0)]*n;N=[tuple(F(j==k) for k in free) for j in range(n)]
    for k,j in enumerate(p):
        c[j]=M[k][-1];N[j]=tuple(-M[k][u] for u in free)
    return tuple(c),tuple(N),len(free)
def poly(eqs,ineq,n=4):
    r=rref(eqs,n)
    if r is None:return ()
    c,N,d=r
    if d==0:return (c,) if all(dot(a,c)<=b for a,b in ineq) else ()
    Q=simplify([(tuple(sum((a[i]*N[i][j] for i in range(n)),F(0)) for j in range(d)),b-dot(a,c)) for a,b in ineq])
    z=pick(Q,d)
    if z is None:return ()
    x=lambda zz:tuple(c[i]+dot(N[i],zz) for i in range(n))
    # Project each free coordinate exactly; non-singleton projection => 2 witnesses.
    for j in range(d):
        q=Q;idx=j
        for k in reversed(range(d)):
            if k!=j:
                q=eliminate(q,k)
                if k<j:idx-=1
        assert q is not None and idx==0
        h=bound(q);assert h is not None
        lo,hi=h
        if lo is not None and lo<z[j]:v=lo
        elif hi is not None and hi>z[j]:v=hi
        elif lo is None:v=z[j]-1
        elif hi is None:v=z[j]+1
        else:continue
        u=unit(d,j);qq=simplify(Q+[(u,v),(scale(u,-1),-v)])
        z2=pick(qq,d);assert z2 is not None and z2!=z
        return x(z),x(z2)
    return (x(z),)

# Corners a_l*x_l, a_l*x_u, a_u*x_l, a_u*x_u.
def options(a,reg):
    al,_,au=a
    typ='pos' if al>=0 else 'neg' if au<=0 else 'mix'
    opts={
        ('pos','pos'):[(0,3)],('neg','pos'):[(1,2)],('mix','pos'):[(1,3)],
        ('pos','neg'):[(2,1)],('neg','neg'):[(3,0)],('mix','neg'):[(2,0)],
        ('pos','mix'):[(2,3)],('neg','mix'):[(1,0)],('mix','mix'):list(product((1,2),(0,3)))
    }
    return opts[(typ,reg)]
def corners(a,j):
    l,u=unit(4,2*j),unit(4,2*j+1);al,_,au=a
    return scale(l,al),scale(u,al),scale(l,au),scale(u,au)
def branches(A,j,m,exhaustive=False):
    l,u=unit(4,2*j),unit(4,2*j+1)
    order=[(l,m),(scale(u,-1),-m)]
    regs=[('pos',[(scale(l,-1),F(0))]),('neg',[(u,F(0))]),('mix',[(l,F(0)),(scale(u,-1),F(0))])]
    if exhaustive:regs=[('all',[])]
    for reg,sign in regs:
        if (reg=='pos' and m<0) or (reg=='neg' and m>0):continue
        sets=[list(product(range(4),repeat=2)) if exhaustive else options(A[i][j],reg) for i in range(2)]
        for choices in product(*sets):
            eq=[];ineq=order+sign
            for i,(lo,hi) in enumerate(choices):
                c=corners(A[i][j],j);eq.extend((c[lo],c[hi]))
                ineq=ineq+[(sub(c[lo],z),F(0)) for z in c]+[(sub(z,c[hi]),F(0)) for z in c]
            yield tuple(eq),ineq
def solve(A,b,exhaustive=False):
    A=tuple(tuple(tri(a) for a in row) for row in A);b=tuple(tri(z) for z in b)
    if len(A)!=2 or any(len(row)!=2 for row in A) or len(b)!=2:raise ValueError("expected 2x2")
    a,c=A[0][0][1],A[0][1][1];d,e=A[1][0][1],A[1][1][1]
    det=a*e-c*d
    if not det:return {'status':'unresolved_modal','solutions':(), 'branches':0,'feasible_branches':0,'det':det}
    m=((b[0][1]*e-c*b[1][1])/det,(a*b[1][1]-d*b[0][1])/det)
    rhs=(b[0][0],b[0][2],b[1][0],b[1][2])
    out=set();n=f=0
    def make(z):return ((z[0],m[0],z[1]),(z[2],m[1],z[3]))
    for (E0,I0),(E1,I1) in product(branches(A,0,m[0],exhaustive),branches(A,1,m[1],exhaustive)):
        n+=1;eq=list(zip((plus(x,y) for x,y in zip(E0,E1)),rhs))
        zz=poly(eq,I0+I1)
        if not zz:continue
        f+=1;xs=tuple(make(z) for z in zz)
        for x in xs:assert all(q[0]<=q[1]<=q[2] for q in x) and matvec(A,x)==b
        if len(xs)>1:
            assert xs[0]!=xs[1]
            return {'status':'continuum','solutions':xs,'branches':n,'feasible_branches':f,'det':det}
        out.add(xs[0])
    return {'status':'finite' if out else 'infeasible','solutions':tuple(sorted(out)),'branches':n,'feasible_branches':f,'det':det}
