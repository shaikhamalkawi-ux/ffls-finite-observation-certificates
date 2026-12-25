"""Generate and independently verify rational certificates of new Sandia physical-minimax fits."""
from check_r07 import read,R,Q,inner
from r05_external import constrained_minimax
from r06_global import enc
import json
d=read('r07_sandia_private_eligible.csv');preds=read('r07_sandia_private_predictions.csv')
status=read('r07_fit_status.csv');out=[]
for rec in status:
    v=rec['variant'];s=rec['split'];k=rec['fold']
    train=[x for x in d if (str(x['fold']) if s=='group5' else x['family'])!=k]
    test=[x for x in d if (str(x['fold']) if s=='group5' else x['family'])==k]
    rr=[(Q(1),Q(int(x['elapsed_days']),365),Q(x[v+'_exact'])) for x in train]
    c=constrained_minimax(rr)['physical'];assert c['status']=='exact'
    a,b=c['x'];r=c['radius'];dual=c['dual'];rows=c['active_rows']
    assert r>=0 and all(0<=u*a+w*b and abs(u*a+w*b-y)<=r for u,w,y in rr)
    assert all(q<=0 for q in dual)
    assert [sum(q*row[0][j] for q,row in zip(dual,rows)) for j in range(3)]==[0,0,1]
    assert sum(q*row[1] for q,row in zip(dual,rows))==r
    # Verify each certificate row is an original training inequality.
    pool={((u,w,-Q(1)),y) for u,w,y in rr}|{((-u,-w,-Q(1)),-y) for u,w,y in rr}|{((-u,-w,Q(0)),Q(0)) for u,w,y in rr}|{((Q(0),Q(0),-Q(1)),Q(0))}
    assert all(row in pool for row in rows)
    assert not set(x['module'] for x in train)&set(x['module'] for x in test)
    p={x['iv_path']:x for x in preds if x['variant']==v and x['split']==s and x['fold']==k and x['model']=='physical_minimax'}
    for x in test:assert abs(float(a+b*Q(int(x['elapsed_days']),365))-float(p[x['iv_path']]['pred']))<1e-10
    out.append(dict(variant=v,split=s,fold=k,certificate=c,test_curves=len(test),train_curves=len(train)))
(R/'r07_physical_fit_certificates.json').write_text(json.dumps(enc(out),separators=(',',':')))
print('PASS',len(out),'rational physical minimax fit certificates and direct heldout predictions')
