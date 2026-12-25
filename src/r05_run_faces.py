import csv,json
from fractions import Fraction as F
from pathlib import Path
from r04_joint_support import ROOT,load_swiss,load_mexico,SWISS_FILE,build
from pv_ffls import dump,csvfile
from r05_faces import classify
from collections import Counter
def parse(v):return tuple(F(s) for s in json.loads(v))
def main():
    sw,*_=load_swiss(ROOT/'data'/SWISS_FILE);me=load_mexico(ROOT/'data'/'med.csv')
    for g,k in [(sw,6),(me,7)]:
        keys=sorted(g);g['train_pool']=[sum((g[x][i] for x in keys[:k]),[]) for i in range(2)]
    sites={'Switzerland':sw,'Mexico':me};out=[]
    for r in csv.DictReader((ROOT/'results'/'r04_joint_cases.csv').open()):
        gg=sites[r['site']][r['scope']];m=parse(r['m']);h=parse(r['h'])
        A,b,mm,det=build(gg);assert m==mm
        result=classify(gg,m,h)
        assert result['directed']==F(r['joint_lo_exact']) and result['floor_error']==F(r['joint_hi_exact'])
        assert result['lower']<=result['upper']
        out.append({'site':r['site'],'scope':r['scope'],'variant':r['variant'],'n':sum(map(len,gg)),'m':r['m'],'h':r['h'],**{k:dump(v) if isinstance(v,(tuple,list,dict)) else str(v) if isinstance(v,F) else v for k,v in result.items()}})
        if result['directed']==0:print(r['site'],r['scope'],r['variant'],result['status'],'hull',result['num_hull'],'reduced',result['reduced'],'vertices',result['vertices'],'bracket',float(result['lower']),float(result['upper']),'s',round(result['runtime_s'],2),flush=True)
    csvfile(ROOT/'results'/'r05_r04_faces.csv',out)
    print(Counter((r['variant'],r['status']) for r in out),flush=True)
if __name__=='__main__':main()
