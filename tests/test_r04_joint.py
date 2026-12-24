import sys,unittest
from pathlib import Path
from fractions import Fraction as F
from itertools import product
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from r04_joint_support import joint,box,bounds,metrics,minimax
from ffls2 import matvec
class JointTests(unittest.TestCase):
 def test_dependence_strict(self):
  # paired a values (1,1),(2,2); m=(1,-1): all paired outputs zero but cart spans -1,+1.
  g=[(F(1),F(1),F(0)),(F(2),F(2),F(0))]
  m=(F(1),F(-1));h=(F(0),F(0))
  j,_=joint(g,m,h);c=matvec((((F(1),F(3,2),F(2)),(F(1),F(3,2),F(2))),),box(m,h))[0]
  self.assertEqual(j,(0,0,0));self.assertEqual(c,(-1,0,1))
 def test_envelope_not_pair_match(self):
  g=[(F(1),F(0),F(2)),(F(2),F(0),F(1))]
  j,p=joint(g,(F(1),F(0)),(F(0),F(0)));self.assertEqual(j,(1,F(3,2),2));self.assertEqual(metrics(p)['cover0'],0);self.assertEqual(metrics(p)['max_gap'],1)
 def test_inclusion_and_outward_monotonicity(self):
  for a,b,m1,m2,h1,h2 in product([-2,0,3],repeat=6):
   if h1<0 or h2<0:continue
   g=[(F(a),F(b),F(0)),(F(b),F(a),F(0))]
   m=(F(m1),F(m2));h=(F(h1),F(h2))
   j,_=joint(g,m,h);wide,_=joint(g,m,(h[0]+1,h[1]+1))
   self.assertLessEqual(wide[0],j[0]);self.assertGreaterEqual(wide[2],j[2])
 def test_exact_minimax(self):
  rr=[(F(1),F(0),F(1)),(F(1),F(0),F(3)),(F(0),F(1),F(2)),(F(0),F(1),F(4))]
  r=minimax(rr);self.assertEqual(r['status'],'exact');self.assertEqual(r['radius'],1)
if __name__=='__main__':unittest.main()
