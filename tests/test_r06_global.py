import unittest,sys,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fractions import Fraction as F
from r06_global import exact_global,certified_lp,rows,verify_tree
from r05_faces import constraints,deficit
class TestGlobal(unittest.TestCase):
 def test_cases(self):
    for groups,m,expected in [
      ([[(F(1),F(0),F(1)),(F(1),F(0),F(3))],[(F(1),F(1),F(3)),(F(1),F(1),F(7))]],(F(2),F(3)),F(0)),
      ([[(F(1),F(1),F(2)),(F(1),F(1),F(6))],[(F(1),F(1),F(3)),(F(1),F(1),F(5))]],(F(2),F(2)),F(1,2)),
      ([[(F(1),F(1),F(2)),(F(1),F(1),F(6))],[(F(1),F(1),F(2)),(F(1),F(1),F(6))]],(F(2),F(2)),F(0))]:
        fam,_=constraints(groups,m,(F(0),F(0)));r=exact_global(fam)
        self.assertEqual(r['status'],'exact');self.assertEqual(r['upper'],expected)
        enum=min(certified_lp(rows(fam,tuple(enumerate(ks))))[0][4] for ks in itertools.product(*[range(len(g)) for g in fam]))
        self.assertEqual(enum,r['upper'])
        verify_tree(fam,r['upper'],r['width'],r['proof'])
 def test_multi_choice(self):
    # multiple lower-side choices, exhaustive leaf enumeration independent of search.
    groups=[[(F(1),F(1),F(2)),(F(2),F(1),F(6))],[(F(1),F(2),F(5)),(F(2),F(2),F(5))]]
    fam,_=constraints(groups,(F(2),F(1)),(F(0),F(0)));r=exact_global(fam)
    self.assertEqual(r['status'],'exact')
    self.assertEqual(r['upper'],min(certified_lp(rows(fam,tuple(enumerate(ks))))[0][4] for ks in itertools.product(*[range(len(g)) for g in fam])))
if __name__=='__main__':unittest.main()
