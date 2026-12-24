import sys, unittest, random
from pathlib import Path
from itertools import product,combinations
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from robust_audit import *
class RobustTests(unittest.TestCase):
    def test_parent_matches_R01(self):
        from finite_audit import choose,threshold as old
        for name,Y in CASES.items():
            X=read_candidates(Y);n=len(X[0])
            p,A,d=disjoint_matrix(intervals(X,[F(1,5)]*n))
            self.assertEqual(exact(A,d),choose(X,[F(1,5)]*n))
            self.assertEqual(threshold(X,range(d)),old(X,range(d)))
    def test_asymmetry_closed(self):
        _,A,d=disjoint_matrix([[(0,1),(0,2)],[(1,3),(3,4)]])
        self.assertEqual(A,((0,1),));self.assertEqual(exact(A,d,1),(1,))
        self.assertIsNone(exact(A,d,2))
    def test_errors_erasures_exhaustive(self):
        # Independent enumeration of discrete words, two candidates with integer
        # closed endpoints. All intersection witnesses can be integral here.
        rng=random.Random(20261225);checks=0
        for _ in range(90):
            B=[tuple(tuple(sorted([rng.randrange(-1,3),rng.randrange(-1,3)])) for k in range(3)) for i in range(2)]
            alphabet=[None,-2,-1,0,1,2,3]
            _,A,d=disjoint_matrix(B)
            for S0 in combinations(range(3),2):
              for t,s in [(0,0),(0,1),(1,0),(1,1)]:
                words=product(alphabet,repeat=len(S0));shared=False
                for w in words:
                    if w.count(None)>s: continue
                    ok=[]
                    for i in range(2):
                        miss=sum(v is not None and not(B[i][k][0]<=v<=B[i][k][1]) for k,v in zip(S0,w))
                        ok.append(miss<=t)
                    if all(ok):shared=True;break
                self.assertEqual(not shared,coverage(A,S0,2*t+s+1)==1);checks+=1
        self.assertEqual(checks,1080)
    def test_optimization_milp(self):
        rng=random.Random(20261226);count=0
        for _ in range(100):
            X=[[rng.randrange(-8,9) for k in range(6)] for i in range(5)]
            e=[F(rng.randrange(4),2) for k in range(6)];c=[rng.randrange(1,7) for k in range(6)]
            labels=[i%3 for i in range(5)]
            _,A,d=disjoint_matrix(intervals(X,e),labels)
            for r in (1,2,3):
                x=exact(A,d,r,c);_,mc=milp(A,d,r,c)
                self.assertEqual(None if x is None else sum(c[k] for k in x),mc)
                g=greedy(A,d,r,c)
                self.assertEqual(g is None,x is None)
                if g is not None:self.assertGreaterEqual(sum(c[k] for k in g),mc)
                count+=1
        self.assertEqual(count,300)
    def test_strict_threshold_and_decoder(self):
        X=[[0,0,0],[4,2,8]]; S=range(3)
        for r,lim in [(1,F(4)),(2,F(2)),(3,F(1))]:
            self.assertEqual(threshold(X,S,r),lim)
            _,A,d=disjoint_matrix(intervals(X,[lim]*3));self.assertIsNone(exact(A,d,r))
            _,A,d=disjoint_matrix(intervals(X,[lim-F(1,100)]*3));self.assertIsNotNone(exact(A,d,r))
        B=intervals(X,[F(1,2)]*3)
        self.assertEqual(decode(B,[0,1,2],[9,0,0],t=1),(0,))
        self.assertEqual(decode(B,[0,1,2],[None,0,0],s=1),(0,))
        self.assertEqual(decode(B,[0,1,2],[9,9,9],t=0),())
        with self.assertRaises(ValueError):decode(B,[0,1,2],[None,None,0],s=1)
    def test_duplicate_observables(self):
        _,A,d=disjoint_matrix(intervals([[1,2],[1,2]],[0,0]))
        self.assertIsNone(exact(A,d))
        _,A,d=disjoint_matrix(intervals([[1,2],[1,2]],[0,0]),labels=[0,0])
        self.assertEqual(exact(A,d),( ))
if __name__=='__main__':unittest.main()
