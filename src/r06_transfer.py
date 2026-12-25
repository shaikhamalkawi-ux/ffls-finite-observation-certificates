"""Device-level leave-out; no heldout outcome in coefficients or fold groups."""
import csv,json
from collections import defaultdict
from fractions import Fraction as F
from r04_joint_support import ROOT,build,ols
from r05_external import constrained_minimax
from r06_global import read,enc
from r05_faces import dot
def main():
    base=read('r06_mendeley_module_audit.csv');out=[];certs=[]
    for response in ('reported','raw_binned'):
        rows={}
        for d in base:
            u=F(d['G_W_m2'])/1000;T=F(d['T_C']);v=u*(T-25)/10
            y=F(d['source_Pmax_W']) if response=='reported' else F(str(round(float(d['raw_binned_median_W']),4)))
            rows[d['module']]=(u,v,y,T)
        aged=[k for k in rows if k.startswith('ERDM')]
        splits=[('aged_LOMO',k,[j for j in aged if j!=k]) for k in aged]+[('mixed_LOMO',k,[j for j in rows if j!=k]) for k in rows]+[('aged_to_new',k,aged) for k in rows if k not in aged]
        for split,test,train in splits:
            rr=[rows[k][:3] for k in train];g=[[rows[k][:3] for k in train if rows[k][3]<=55],[rows[k][:3] for k in train if rows[k][3]>55]]
            a=ols(rr);m=build(g)[2]
            mm=constrained_minimax(rr)['physical'];assert mm['status']=='exact'
            uonly=(sum((u*y for u,v,y in rr),F(0))/sum((u*u for u,v,y in rr),F(0)),F(0))
            certs.append(dict(response=response,split=split,test=test,train=train,physical=enc(mm)))
            u,v,y,_=rows[test]
            for name,z in [('irradiance_OLS',uonly),('OLS',a),('modal',m),('physical_minimax',mm['x'])]:
                if z is None:continue
                p=dot((u,v),z)
                out.append(dict(response=response,split=split,test=test,train=';'.join(train),model=name,coefficient_u=str(z[0]),coefficient_v=str(z[1]),actual_W=str(y),prediction_W=str(p),absolute_error_W=str(abs(p-y)),signed_error_W=str(p-y),negative=int(p<0)))
    with (ROOT/'results'/'r06_mendeley_transfer.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
    (ROOT/'results'/'r06_mendeley_transfer_certificates.json').write_text(json.dumps(certs,indent=2))
    print('folds',len(certs),'predictions',len(out))
if __name__=='__main__':main()
