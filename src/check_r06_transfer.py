"""Replay every fitted minimax proof and held-out prediction without optimizer calls."""
import json
from fractions import Fraction as F
from r06_global import ROOT,read
from r05_faces import dot
def main():
    data={x['module']:x for x in read('r06_mendeley_module_audit.csv')}
    checks=json.loads((ROOT/'results'/'r06_mendeley_transfer_certificates.json').read_text())
    preds=read('r06_mendeley_transfer.csv')
    for rec in checks:
        response=rec['response'];split=rec['split'];target=rec['test'];train=rec['train']
        assert target not in train and len(train)==len(set(train))
        def row(key):
            d=data[key];u=F(d['G_W_m2'])/1000;v=u*(F(d['T_C'])-25)/10
            y=F(d['source_Pmax_W']) if response=='reported' else F(str(round(float(d['raw_binned_median_W']),4)))
            return u,v,y
        rr=[row(k) for k in train];m=rec['physical'];z=tuple(map(F,m['x']));radius=F(m['radius'])
        assert radius>=0 and all(dot((u,v),z)>=0 and abs(dot((u,v),z)-y)<=radius for u,v,y in rr)
        active=[(tuple(map(F,a)),F(b)) for a,b in m['active_rows']];lam=list(map(F,m['dual']))
        permitted=set([((u,v,F(-1)),y) for u,v,y in rr]+[((-u,-v,F(-1)),-y) for u,v,y in rr]+[((-u,-v,F(0)),F(0)) for u,v,y in rr]+[((F(0),F(0),F(-1)),F(0))])
        assert all(a in permitted for a in active) and all(x<=0 for x in lam)
        assert tuple(dot(lam,[a[j] for a,b in active]) for j in range(3))==(F(0),F(0),F(1))
        assert dot(lam,[b for a,b in active])==radius
        matches=[p for p in preds if (p['response'],p['split'],p['test'])==(response,split,target)]
        assert len(matches)==4
        u,v,y=row(target)
        for p in matches:
            coeff=F(p['coefficient_u']),F(p['coefficient_v']);pred=dot((u,v),coeff)
            assert F(p['actual_W'])==y and F(p['prediction_W'])==pred and F(p['absolute_error_W'])==abs(pred-y)
            assert p['train'].split(';')==train
            if p['model']=='physical_minimax':assert coeff==z
    print('Verified',len(checks),'exact training certificates and',len(preds),'heldout predictions')
if __name__=='__main__':main()
