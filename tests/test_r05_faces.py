import sys,unittest,random
from fractions import Fraction as F
from pathlib import Path
from itertools import combinations
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from r05_faces import classify,vertices,reduced,det4,dot
from ffls2 import rref
def make(u,v,ys):return [(F(u),F(v),F(y)) for y in ys]
class FaceTests(unittest.TestCase):
 def test_singleton(self):
  g=[make(1,0,[1,3]),make(1,1,[3,7])]
  r=classify(g,(F(2),F(3)),(F(0),F(0)),())
  self.assertEqual(r['status'],'finite');self.assertEqual(r['zero_vertices'],1);self.assertEqual(r['witness'],(1,1,1,1))
 def test_continuum(self):
  g=[make(1,1,[2,6]),make(1,1,[2,6])]
  r=classify(g,(F(2),F(2)),(F(0),F(0)),())
  self.assertTrue(r['continuum']);self.assertEqual(r['status'],'continuum')
 def test_faces_obstructed(self):
  g=[make(1,1,[2,6]),make(1,1,[3,5])]
  r=classify(g,(F(2),F(2)),(F(0),F(0)),(F(1,10),))
  self.assertEqual(r['status'],'obstructed_faces');self.assertGreaterEqual(r['lower'],F(1,10))
 def test_directed(self):
  g=[make(1,0,[1,3]),make(1,1,[3,7])]
  r=classify(g,(F(2),F(3)),(F(2),F(0)),())
  self.assertEqual(r['status'],'obstructed_directed')
 def test_determinant_and_pruning(self):
  rng=random.Random(1972)
  for _ in range(12):
   cons=[]
   for i,j in [(0,2),(0,3),(1,2),(1,3)]:
    for k in range(3):
     a=[F(0)]*4;a[i]=F(rng.randrange(1,5));a[j]=F(rng.randrange(1,5));cons.append((tuple(a),F(rng.randrange(1,8))))
   raw=cons+[(tuple(F(-int(i==j)) for i in range(4)),F(0)) for j in range(4)]
   v,_=vertices(reduced(cons));ind=set()
   for cc in combinations(raw,4):
    r=rref(cc,4)
    if r is not None and r[2]==0 and all(dot(a,r[0])<=b for a,b in raw):ind.add(tuple(r[0]))
   self.assertEqual(set(v),ind)
if __name__=='__main__':unittest.main()
