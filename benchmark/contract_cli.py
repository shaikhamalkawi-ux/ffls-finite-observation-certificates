"""Portable, domain-neutral CLI. Use rational JSON strings; no raw-data upload."""
import argparse,json,re,sys
from pathlib import Path
from fractions import Fraction as F

PAT=re.compile(r'^[+-]?[0-9]+(?:[.][0-9]+|/[1-9][0-9]*)?$')
def rat(v):
    if not isinstance(v,str) or not PAT.fullmatch(v) or len(v)>1000:
        raise ValueError("Use rational strings (integer, decimal, or positive-denominator p/q); maximum 1000 characters.")
    return F(v)
def validate(C):
    if not isinstance(C,dict):raise ValueError("Contract must be an object.")
    m=C.get('mode');h=C.get('halfwidth');g=C.get('groups')
    if not isinstance(m,list) or not m or not isinstance(h,list) or len(h)!=len(m) or not isinstance(g,list) or not g:
        raise ValueError("Nonempty mode and groups; halfwidth length must match mode.")
    list(map(rat,m))
    if any(rat(v)<0 for v in h):raise ValueError("Negative base halfwidth.")
    for a in g:
        if not isinstance(a,dict):raise ValueError("Group must be an object.")
        s=a.get('support');t=a.get('target')
        if not isinstance(s,list) or not s or not isinstance(t,list) or len(t)!=2:raise ValueError("Each group needs supports and two target endpoints.")
        if rat(t[0])>rat(t[1]):raise ValueError("Target endpoints out of order.")
        for v in s:
            if not isinstance(v,list) or len(v)!=len(m):raise ValueError("Support dimension mismatch.")
            list(map(rat,v))
    return C

def main():
    if not __debug__:raise RuntimeError("Do not use python -O: verifier assertions must be enabled.")
    p=argparse.ArgumentParser(description=__doc__)
    sp=p.add_subparsers(dest='command',required=True)
    s=sp.add_parser('solve');s.add_argument('contract',type=Path);s.add_argument('--tau',default='0');s.add_argument('--output',type=Path);s.add_argument('--max-nodes',type=int,default=2000);s.add_argument('--max-seconds',type=float,default=30)
    v=sp.add_parser('verify');v.add_argument('certificate',type=Path)
    a=p.parse_args()
    try:
        if a.command=='verify':
            from verify import check
            r=json.loads(a.certificate.read_text());validate(r['contract']);value=check(r);print('PASS exact certificate:',value);return 0
        from ffls_benchmark import contract,solve,encode,direct
        from verify import check
        C=validate(json.loads(a.contract.read_text()));tau=rat(a.tau)
        if tau<0 or a.max_nodes<1 or not 0<a.max_seconds<86400:raise ValueError("Nonnegative tolerance and positive finite limits required.")
        fs=contract(C);r=solve(fs,a.max_nodes,a.max_seconds)
        out=encode(dict(contract=C,families=fs,result=r,tolerance=tau,decision='compatible' if r['upper']<=tau else 'incompatible' if r['lower']>tau else 'unresolved'))
        if r['status']=='exact':check(out)
        else:assert direct(C,r['width'])==r['upper']
        if a.output:a.output.write_text(json.dumps(out,indent=2)+'\n')
        print(json.dumps({k:out[k] for k in ['tolerance','decision']}|{k:out['result'][k] for k in ['status','lower','upper','width','nodes']},indent=2))
        return 0 if r['status']=='exact' else 2
    except (ValueError,KeyError,TypeError,ZeroDivisionError,AssertionError) as e:
        print('REJECTED:',str(e) or 'certificate checking failed',file=sys.stderr);return 1

if __name__=='__main__':sys.exit(main())
