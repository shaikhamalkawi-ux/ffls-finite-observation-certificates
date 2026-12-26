"""Generate analytic and seeded stress contracts; compare exactly the same objective.
Run: python benchmark_run.py [--r07-results PATH]. No old fit or exact solver rerun."""
import argparse,csv,gzip,json,random,statistics,sys,time
from pathlib import Path
from itertools import product
from fractions import Fraction as F
from ffls_benchmark import contract,solve,encode,direct,discrepancy,milp_baseline,coordinate_baseline,load_families
from verify import check
P=Path(__file__).resolve().parent
def generate():
    rng=random.Random(20261227)
    for k in (1,2,3,4,6,8):
        es=[tuple(F(int(i==j)) for i in range(k)) for j in range(k)]
        def mk(cid,kind,supports,targets,m=None,h=None,expected=None,card=None):
            return encode(dict(id=f'k{k}-{cid}',kind=kind,dimension=k,mode=m or [F(0)]*k,halfwidth=h or [F(0)]*k,groups=[dict(support=s,target=t) for s,t in zip(supports,targets)],expected=expected,zero_cardinality=card))
        m=[F(j+1,3) for j in range(k)];h=[F(1,5)]*k
        for i in (1,2):
            t=[(m[j]-h[j]-F(i+j,4),m[j]+h[j]+F(2*i+j,5)) for j in range(k)]
            yield mk(f'unique{i}','analytic_unique',[[v] for v in es],t,m,h,F(0),'1')
        for a in (F(1,1000),F(1,10),F(1)):
            t=[(-F(1),F(1)) for j in range(k)]
            yield mk(f'conflict-{a}','analytic_positive',[[v] for v in es]+[[es[0]]],t+[(-1-2*a,1+2*a)],expected=a,card='0')
        if k>=2:
            for mult in (F(1),F(3,2)):
                t=[(-mult,mult)]*(k-2)
                sup=[[es[0],es[1]]]+[[v] for v in es[2:]]
                yield mk(f'continuum-{mult}','analytic_continuum',sup,[(-mult,mult)]+t,expected=F(0),card='infinite')
                yield mk(f'four-{mult}','analytic_four',sup+[[tuple(x+y for x,y in zip(es[0],es[1]))]],[(-mult,mult)]+t+[(-mult,mult)],expected=F(0),card='4')
            # signed, dependent two-coordinate support, plus single-coordinate anchors.
            for idx in range(2):
                m=[F(rng.randint(-3,3),5) for j in range(k)]; h=[F(1,10)]*k
                dm=[F(rng.randint(1,5),5) for j in range(k)];dp=[F(rng.randint(1,5),5) for j in range(k)]
                s=[tuple(F(rng.randint(-3,3)) if j<2 else F(0) for j in range(k)) for i in range(3)]
                s=list(dict.fromkeys(s+[es[0],es[1]]));box=[(m[j]-h[j]-dm[j],m[j]+h[j]+dp[j]) for j in range(k)]
                t=[box[j] for j in range(k)]
                vals=[sum(v*w for v,w in zip(a,x)) for a in s for x in product(*box)];target=(min(vals),max(vals)+F(idx,10))
                for dep in ('paired','cartesian'):
                    supp=s if dep=='paired' else list(product(*[(min(a[j] for a in s),max(a[j] for a in s)) for j in range(2)]));supp=s if dep=='paired' else [v+(F(0),)*(k-2) for v in supp]
                    yield mk(f'stress{idx}-{dep}',f'stress_{dep}',[[v] for v in es]+[supp],t+[target],m,h,expected=F(0) if idx==0 and dep=='paired' else None,card='1' if idx==0 and dep=='paired' else None)
def row(cid,kind,k,fs,opt,mul,seconds,nodes,synthetic):
    mi=milp_baseline(fs);ch=coordinate_baseline(fs)
    true=float(opt)*mul;me=mi['error']*mul if mi['error'] is not None else None
    ce=ch['error']*mul
    tol=1e-6*(1+abs(true));tol2=1e-10*(1+abs(true))
    return dict(id=cid,kind=kind,dimension=k,labels=len(fs),rows=sum(map(len,fs)),unit=('W' if mul==100 else ('ratio' if not synthetic else 'synthetic')),optimum=float(opt)*mul,optimum_exact=str(opt*mul),exact_nodes=nodes,exact_seconds=seconds,milp_status=mi['status'],milp_error=me,milp_gap=None if me is None else me-true,milp_match=int(me is not None and mi['status']=='0' and abs(me-true)<=tol),milp_seconds=mi['seconds'],coordinate_error=ce,coordinate_gap=ce-true,coordinate_match=int(abs(ce-true)<=tol),coordinate_seconds=ch['seconds'],tolerance=tol)
def write_csv(path,rows):
    if rows:
        with open(path,'w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--r07-results',type=Path);a=ap.parse_args()
    certs=[];metrics=[];bad=[]
    for C in generate():
        fs=contract(C);r=solve(fs)
        if r['status']!='exact':
            bad.append(encode(dict(contract=C,families=fs,result=r)));print('UNRESOLVED',C['id'],r['nodes'],flush=True);continue
        R=encode(dict(id=C['id'],contract=C,families=fs,result=r));v=check(R);assert direct(C,r['width'])==v
        if C['expected'] is not None:assert v==F(C['expected']),(C['id'],v,C['expected'])
        rec=row(C['id'],C['kind'],C['dimension'],fs,v,1,r['seconds'],r['nodes'],True)
        certs.append(R);metrics.append(rec)
        print(C['id'],str(v),r['nodes'],rec['milp_match'],rec['coordinate_match'],flush=True)
    (P/'certified_cases.json').write_text(json.dumps(certs,separators=(',',':'))+'\n')
    (P/'unresolved.json').write_text(json.dumps(bad,separators=(',',':'))+'\n')
    write_csv(P/'synthetic_metrics.csv',metrics)
    real=[]
    if a.r07_results:
        for file,group in [('r07_proof_trees.json.gz','primary'),('r07_reference_sensitivity_proofs.json.gz','alternate')]:
            data=json.load(gzip.open(a.r07_results/file,'rt'))
            for d in data:
                fs=load_families(d['families']);v=F(d['upper']);assert d['status']=='exact' and discrepancy(fs,tuple(map(F,d['width'])))==v
                # independent rational proof replay, adapting prior proof field name only
                prior=dict(status='exact',upper=d['upper'],lower=d.get('lower',d['upper']),width=d['width'],nodes=len(d['proof']),proof=[dict(n,**{'lambda':n['lambda_']}) for n in d['proof']])
                assert check(dict(families=d['families'],result=prior))==v
                cid=':'.join([group,d['scope'],d['model'],d['response'],d['support']])
                rr=row(cid,group,2,fs,v,d['unit_multiplier'],None,len(d['proof']),False);real.append(rr);print('REAL',cid,rr['milp_match'],rr['coordinate_match'],flush=True)
        write_csv(P/'real_metrics.csv',real)
    def summarize(rr):
        return dict(total=len(rr),milp_matches=sum(x['milp_match'] for x in rr),coordinate_matches=sum(x['coordinate_match'] for x in rr),max_milp_gap=max((abs(x['milp_gap']) for x in rr if x['milp_gap'] is not None),default=None),max_coordinate_gap=max((x['coordinate_gap'] for x in rr),default=None),median_milp_s=statistics.median([x['milp_seconds'] for x in rr]) if rr else None,median_coordinate_s=statistics.median([x['coordinate_seconds'] for x in rr]) if rr else None,exact_nodes=sum(x['exact_nodes'] for x in rr))
    summary=dict(synthetic=summarize(metrics),unresolved=len(bad),real=summarize(real),dimensions={str(k):summarize([x for x in metrics if x['dimension']==k]) for k in (1,2,3,4,6,8)},real_by_unit={u:summarize([x for x in real if x['unit']==u]) for u in ['W','ratio']},zero=sum(F(r['result']['upper'])==0 for r in certs),positive=sum(F(r['result']['upper'])>0 for r in certs))
    (P/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('SUMMARY',json.dumps(summary),flush=True)
if __name__=='__main__':main()
