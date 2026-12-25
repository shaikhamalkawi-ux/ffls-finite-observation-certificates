"""Continue capped inherited proof branches without discarding prior certificates."""
import csv,json,gzip
from fractions import Fraction as F
from r06_global import ROOT,read,exact_global,enc
from r05_faces import deficit
def main():
    out=read('r06_global_inherited.csv')
    p=ROOT/'results'/'r06_global_inherited_certificates.json.gz'
    with gzip.open(p,'rt') as f:ps=json.load(f)
    for row,r in zip(out,ps):
        if row['status']=='exact':continue
        fam=[[(tuple(map(F,a)),F(c)) for a,c in g] for g in r['families']]
        q=exact_global(fam,tuple(map(F,r['width'])),max_nodes=14000,max_seconds=180,resume=r['proof'])
        row.update(status=q['status'],lower=str(max(F(row['old_lower']),q['lower'])),upper=str(q['upper']),width=json.dumps(enc(q['width'])),nodes=q['nodes'],runtime_s=float(row['runtime_s'])+q['seconds'],unresolved=q['unresolved'])
        r.update(status=q['status'],upper=str(q['upper']),width=enc(q['width']),proof=enc(q['proof']))
        with (ROOT/'results'/'r06_global_inherited.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
        with gzip.open(p,'wt') as f:json.dump(ps,f,separators=(',',':'))
        print(row['scope'],row['variant'],row['status'],row['nodes'],float(F(row['lower'])),float(F(row['upper'])),row['runtime_s'],flush=True)
if __name__=='__main__':main()
