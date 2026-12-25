from check_r07 import read,replay_obj,R
from decimal import Decimal,ROUND_HALF_EVEN
import gzip,json
d=read('r07_sandia_private_eligible.csv')
n=0
for x in d:
    if float(x['ref_p_full'])-float(x['ref_p_raw'])>1e-8:
        x['reference_exact_W']=str(Decimal(x['ref_p_full']).quantize(Decimal('.001'),rounding=ROUND_HALF_EVEN));n+=1
assert n==1
with gzip.open(R/'r07_reference_sensitivity_proofs.json.gz','rt') as f:pro=json.load(f)
assert len(pro)==8
nodes=sum(replay_obj(x,d) for x in pro)
print('PASS',len(pro),'independent sensitivity proof trees;',nodes,'rational node certificates; affected eligible reference rows',n)
