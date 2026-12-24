from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parents[1]
def rows(fn):return list(csv.DictReader((ROOT/'results'/fn).open()))
cases=rows('r04_joint_cases.csv')
for r in cases:
 for k in ('m','h','A','b','cart','joint'):r[k]=json.loads(r[k])
 for k in ('n1','n2','cart_tight','joint_tight','cart_gate','joint_gate','n','cover0','cover1','cover5','cover10','joint_exact_at_floor'):r[k]=int(r[k])
 for k in ('cart_lo','cart_hi','joint_lo','joint_hi','cart_span','joint_span','mae','max_abs','max_gap'):r[k]=float(r[k])
t=rows('r04_transfer.csv')
for r in t:
 for k in ('n','cover0','cover1','cover5','cover10'):r[k]=int(r[k])
 for k in ('mae','max_abs','max_gap'):r[k]=float(r[k])
mm=rows('r04_minimax.csv')
data={'cases':cases,'transfer':t,'minimax':[{'site':r['site'],'scope':r['scope'],'status':r['status'],'radius':r['radius'],'radius_W':float(r['radius_W'])} for r in mm],
 'sensitivity':{'primaryRows':26103,'screenedRows':26097,'excluded':6,'oldRadius':float(next(r['radius_W'] for r in mm if r['site']=='Switzerland' and r['scope']=='train_pool')),'newRadius':float(__import__('fractions').Fraction(json.load((ROOT/'results/r04_metrology_sensitivity.json').open())['minimax_radius']))}}
(ROOT/'app/r04_data.js').write_text('const R04_DATA='+json.dumps(data,separators=(',',':'))+';\nif(typeof module!=="undefined")module.exports=R04_DATA;\n')
