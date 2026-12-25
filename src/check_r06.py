"""Re-read persisted exact certificate trees (no numerical solver calls)."""
import gzip,json
from fractions import Fraction as F
from r06_global import ROOT,read,new_rows,inherited_rows,verify_tree
from check_r05 import endpoint_extrema
from r05_faces import constraints
from collections import Counter
def main():
    counts=Counter()
    for mode,source in [('new',new_rows),('inherited',inherited_rows)]:
        a={ (x['site'],x['scope'],x['variant']):x for x in read(f'r06_global_{mode}.csv')}
        with gzip.open(ROOT/'results'/f'r06_global_{mode}_certificates.json.gz','rt') as f:
            records={(x['site'],x['scope'],x['variant']):x for x in json.load(f)}
        for site,key,var,gg,m,h,old_lo,old_hi,start in source():
            x=a[(site,key,var)];p=records[(site,key,var)]
            fam,_=constraints(gg,m,h)
            assert fam==[[(tuple(map(F,q)),F(c)) for q,c in g] for g in p['families']]
            width=tuple(map(F,p['width']));radius=F(p['upper'])
            assert max(max(abs(l-b),abs(u-c)) for l,u,b,c in endpoint_extrema(gg,m,h,width))==radius
            assert radius==F(x['upper'])<=old_hi and radius>=old_lo
            counts['all_row_upper']+=1
            if x['status']=='exact':
                assert F(x['lower'])==radius
                verify_tree(fam,radius,width,p['proof'])
                counts['exact_trees']+=1;counts['certified_nodes']+=len(p['proof'])
            else:counts['unresolved']+=1
            del records[(site,key,var)]
        assert not records
    print('R06 INDEPENDENT REPLAY',dict(counts))
if __name__=='__main__':main()
