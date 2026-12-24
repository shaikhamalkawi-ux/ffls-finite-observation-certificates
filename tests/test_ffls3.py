import unittest,sys,random,itertools
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from ffls2 import *
from ffls_repair import repair,project_one,certified_lp
from finite_audit import SYSTEMS,CASES
from group_faults import *
from robust_audit import intervals
class FFLS3(unittest.TestCase):
    def test_corner_grid(self):
        n=0
        for al,au in itertools.combinations_with_replacement(range(-3,4),2):
            a=(F(al),F(al+au,2),F(au))
            for xl,xu in itertools.combinations_with_replacement(range(-3,4),2):
                x=(F(xl),F(xl+xu,2),F(xu))
                r='pos' if xl>=0 else 'neg' if xu<=0 else 'mix'
                raw=[a[i]*x[j] for i in (0,2) for j in (0,2)]
                self.assertTrue(any(raw[i]==min(raw) and raw[j]==max(raw) for i,j in options(a,r)));n+=1
        self.assertEqual(n,784)
    def test_reserve(self):
        r=solve(*SYSTEMS['Reserve'])
        self.assertEqual(r['status'],'finite')
        self.assertEqual({tuple(z for a in x for z in a) for x in r['solutions']},{tuple(map(F,x)) for x in CASES['Reserve']})
    def test_continuum(self):
        A=[[[-4,-4,-3],[0,2,3]],[[2,2,3],[-1,0,3]]];b=[[-27,-14,12],[-12,6,19]]
        r=solve(A,b);self.assertEqual(r['status'],'continuum')
        x,y=r['solutions'];self.assertNotEqual(x,y)
        midpoint=tuple(tuple((a+b)/2 for a,b in zip(s,t)) for s,t in zip(x,y))
        self.assertEqual(matvec(tuple(tuple(tri(a) for a in row) for row in A),midpoint),tuple(tri(t) for t in b))
    def test_unique_zero_singular(self):
        A=[[(1,1,1),(0,0,0)],[(0,0,0),(1,1,1)]]
        b=[(-2,0,1),(1,2,4)]
        self.assertEqual(solve(A,b)['solutions'],(tuple(map(tri,b)),))
        A=[[(1,1,1),(1,1,1)],[(1,1,1),(1,1,1)]]
        self.assertEqual(solve(A,b)['status'],'unresolved_modal')
    def test_poly_degenerate_singleton(self):
        # one free parameter, forced by opposing closed inequalities
        self.assertEqual(poly([((F(1),F(0)),F(3))],[((F(0),F(1)),F(2)),((F(0),F(-1)),F(-2))],2),((F(3),F(2)),))
        self.assertEqual(poly([], [((F(1),),F(0)),((F(-1),),F(-1))],1),())
        self.assertEqual(len(poly([], [((F(1),),F(0))],1)),2)
    def test_repair_rational(self):
        # Inconsistent measured lower/upper widths for identical crisp x via one fuzzy coefficient.
        A=[[(1,2,3),(0,0,0)],[(0,0,0),(1,1,1)]];b=[(2,2,2),(0,0,0)]
        self.assertEqual(solve(A,b)['status'],'infeasible')
        r=repair(A,b);self.assertEqual(r['delta'],F(1));self.assertEqual(r['status'],'finite')
        # FM exact objective independently verifies certificate on simple LP
        Q=[((F(-1),F(0)),F(0)),((F(0),F(-1)),F(0)),((F(-1),F(-1)),F(-3)),((F(0),F(1)),F(1))]
        self.assertEqual(project_one(Q,2,0)[0],F(2))
        self.assertEqual(certified_lp(Q,2,0)[0],F(2))
    def test_group_exhaustive(self):
        # binary received group words with two coordinates per group; group corruption replaces tuple.
        alphabet=list(itertools.product((F(0),F(1)),repeat=2))
        G=((0,1),(2,3),(4,5));words=list(itertools.product(alphabet,repeat=3));checks=0
        for a in words[::7]:
            for b in words[::9]:
                A=tuple(z for g in a for z in g);B=tuple(z for g in b for z in g)
                boxes=intervals((A,B),(0,)*6)
                _,m,_=group_matrix(boxes,G)
                distance=sum(x!=y for x,y in zip(a,b));self.assertEqual(sum(m[0]),distance)
                for s,t in [(0,0),(1,0),(0,1),(1,1),(2,0)]:
                    overlap=False
                    for e in itertools.combinations(range(3),s):
                        for y in words:
                            if sum(y[k]!=a[k] for k in range(3) if k not in e)<=t and sum(y[k]!=b[k] for k in range(3) if k not in e)<=t:
                                obs=tuple(None if k in e else y[k] for k in range(3))
                                self.assertEqual(group_decode(boxes,G,obs,t,s),(0,1));overlap=True;break
                        if overlap:break
                    self.assertEqual(overlap,distance<=2*t+s);checks+=1
        self.assertEqual(checks,400)
    def test_generated_membership(self):
        rng=random.Random(131);counts=0
        def tr():return tuple(map(F,sorted(rng.choices(range(-4,5),k=3))))
        for _ in range(60):
            A=tuple(tuple(tr() for i in range(2)) for j in range(2));x=(tr(),tr());b=matvec(A,x)
            if A[0][0][1]*A[1][1][1]==A[0][1][1]*A[1][0][1]:continue
            r=solve(A,b);self.assertIn(r['status'],('finite','continuum'))
            if r['status']=='finite':self.assertIn(x,r['solutions'])
            else:
                a,c=r['solutions'];self.assertNotEqual(a,c);self.assertEqual(matvec(A,tuple(tuple((p+q)/2 for p,q in zip(u,v)) for u,v in zip(a,c))),b)
            counts+=1
        self.assertGreater(counts,40)
if __name__=='__main__':unittest.main()
