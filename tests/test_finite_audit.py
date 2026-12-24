import itertools, random, sys, unittest
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from finite_audit import *

class ExactAudit(unittest.TestCase):
    def test_parent(self):
        self.assertEqual([check_parent(n) for n in CASES],[5,2])
    def test_closed_boundary(self):
        x=read_candidates([[0],[2]])
        self.assertEqual(choose(x,[F("999/1000")]),(0,))
        self.assertIsNone(choose(x,[1]))
        self.assertEqual(compatible(x,[0],[1],[1]),(0,1))
        self.assertEqual(compatible(x,[0],[3],[1]),(1,))
        self.assertEqual(compatible(x,[0],[4],[1]),())
    def test_label_target(self):
        x=read_candidates([[0,0],[1,0],[2,3]])
        self.assertEqual(choose(x,[1,1],labels=["a","a","b"]),(1,))
        self.assertIsNone(choose(x,[1,1]))
    def test_cost(self):
        x=read_candidates([[0,0,0],[3,0,3],[0,3,6]])
        self.assertEqual(choose(x,[0,0,0],[1,1,3]),(0,1))
        self.assertEqual(choose(x,[0,0,0],[1,1,1]),(2,))
    def test_box_overlap_equivalence(self):
        # Independently test direct interval intersection, not distance masks.
        rng=random.Random(131)
        checks=0
        for _ in range(300):
            x=tuple(tuple(F(rng.randint(-4,4)) for _ in range(4)) for _ in range(4))
            e=tuple(F(rng.randint(0,4),2) for _ in range(4))
            p,m=masks(x,e)
            for r in range(5):
                for subset in itertools.combinations(range(4),r):
                    independent={(i,j) for i,j in p if not all(
                        max(x[i][k]-e[k],x[j][k]-e[k])<=min(x[i][k]+e[k],x[j][k]+e[k])
                        for k in subset)}
                    self.assertEqual(independent,set(cover(m,subset))); checks+=1
        self.assertEqual(checks,4800)
    def test_optimum_by_direct_boxes(self):
        rng=random.Random(132)
        for _ in range(100):
            X=tuple(tuple(F(rng.randint(-5,5)) for _ in range(5)) for _ in range(3))
            eps=tuple(F(rng.randrange(4),2) for _ in range(5)); c=tuple(F(rng.randrange(1,7)) for _ in range(5))
            scores=[]
            for s in itertools.product([False,True],repeat=5):
                idx=tuple(i for i,v in enumerate(s) if v)
                if all(any(max(X[i][k]-eps[k],X[j][k]-eps[k])>min(X[i][k]+eps[k],X[j][k]+eps[k]) for k in idx) for i,j in itertools.combinations(range(3),2)):
                    scores.append((sum(c[k] for k in idx),len(idx),idx))
            self.assertEqual(choose(X,eps,c),min(scores)[2] if scores else None)
    def test_frontier(self):
        for A in CASES.values():
            x=read_candidates(A); fs=frontier(x)
            self.assertEqual([t for _,t,_ in fs],sorted(t for _,t,_ in fs))
            for b,t,s in fs:
                if t>0:
                    self.assertIsNotNone(choose(x,[t-F(1,1000000)]*len(x[0])))
                    self.assertEqual(threshold(x,s),t)

if __name__=="__main__": unittest.main()
