import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def rd(name):return list(csv.DictReader((ROOT/'results'/name).open()))
B={(a['policy'],a['scope']):a for a in rd('pv_repaired_systems.csv')}
C={(a['policy'],a['scope']):a for a in rd('pv_fuzziness_systems.csv')}
G={(a['policy'],a['scope'],a['mode']):a for a in rd('pv_physical_gate.csv')}
cases=[]
for a in rd('pv_ffls_systems.csv'):
    key=a['policy'],a['scope'];b=B[key];c=C[key]
    cases.append({'policy':key[0],'scope':key[1],'n':[int(a['n_morning']),int(a['n_afternoon'])],
        'rawStatus':a['status'],'A':json.loads(a['A']),'b':json.loads(a['b']),
        'minimal':{'status':b['repair_status'],'count':b['finite_count'],'delta':b['delta_W'],'decimal':float(b['delta_decimal_W']),'model':json.loads(b['canonical_model']),'rhs':json.loads(b['b_repaired']),'physical':bool(int(G[key+('unconstrained',)]['nonnegative_support_possible'])),'tight':bool(int(G[key+('unconstrained',)]['bounds_close']))},
        'spread':{'status':c['repair_status'],'count':c['eligible_finite_count'],'delta':c['floor_delta_W'],'decimal':float(c['floor_delta_decimal_W']),'model':json.loads(c['canonical_model']),'rhs':json.loads(c['b_repaired']),'h':json.loads(c['halfwidth_floors']),'physical':bool(int(G[key+('spread_floor',)]['nonnegative_support_possible'])),'tight':bool(int(G[key+('spread_floor',)]['bounds_close']))}})
T=rd('pv_repaired_transfer.csv');F=rd('pv_fuzziness_transfer.csv')
transfer=[]
for a in T:
    b=next(x for x in F if all(x[k]==a[k] for k in ('policy','mode','test_day')))
    transfer.append({'policy':a['policy'],'mode':a['mode'],'day':int(a['test_day']),'status':a['repair_status'],'ols':float(a['ols_row_mae_W']),'modal':float(a['ffls_modal_row_mae_W']),'minError':float(a['best_max_block_triplet_error_W']),'spreadError':float(b['best_max_triplet_error_W'])})
data={'source':{'rows':4065,'complete':13,'selected':1248,'commit':'4724f237bf3b750a7a046a667ef5508c2c95f666','doi':'10.3390/metrology3040021'},'cases':cases,'transfer':transfer}
(ROOT/'app'/'pv_r03_data.js').write_text('const PV_R03 = '+json.dumps(data,separators=(',',':'))+';\nif(typeof module!=="undefined")module.exports=PV_R03;\n')
print('R03 app data:',len(cases),'systems;',len(transfer),'transfer cases')
