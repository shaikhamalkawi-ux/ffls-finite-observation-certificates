"""Small API regression tests; these are demonstrations, not additional scientific experiments."""
from pathlib import Path
from fractions import Fraction as F
import json
from contract_cli import validate
from ffls_benchmark import contract,solve,encode
from verify import check
P=Path(__file__).resolve().parent
for c in json.loads((P/'domain_examples.json').read_text()):
    f=contract(validate(c));r=solve(f)
    assert r['status']=='exact' and r['upper']==F(c['expected'])
    assert check(encode(dict(contract=c,families=f,result=r)))==F(c['expected'])
    print(c['id'],r['upper'],'PASS')
for c in [{'mode':['0'],'halfwidth':['-1'],'groups':[{'support':[['1']],'target':['0','1']}]},{'mode':['0'],'halfwidth':['0'],'groups':[{'support':[['1','2']],'target':['0','1']}]},{'mode':[0],'halfwidth':['0'],'groups':[{'support':[['1']],'target':['0','1']}]}]:
    try:validate(c)
    except ValueError:pass
    else:raise AssertionError('malformed input accepted')
print('PASS validation errors')
