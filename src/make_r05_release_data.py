"""Regenerate paper tables, figures and browser case summary from audited aggregate CSVs."""
import csv,json
from pathlib import Path
from fractions import Fraction as F
from statistics import median
from collections import Counter,defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'results'; T=ROOT/'paper'/'tables'; G=ROOT/'paper'/'figures'; T.mkdir(parents=True,exist_ok=True); G.mkdir(parents=True,exist_ok=True)
def read(n):return list(csv.DictReader((R/n).open()))
def f(s):return float(F(str(s)))
def tex(s):return str(s).replace('_',r'\_')
def med(vals):return median(list(vals))
def write(n,s): (T/n).write_text(s)
def table(n,caption,cols,header,body):
    write(n, '\\begin{table}[t]\n\\centering\\caption{'+caption+'}\\label{tab:'+n.split('.')[0]+'}\\small\n\\begin{tabular}{'+cols+'}\\toprule\n'+header+'\\\\\\midrule\n'+'\n'.join(' & '.join(map(str,r))+'\\\\' for r in body)+'\n\\bottomrule\\end{tabular}\n\\end{table}\n')
def by(rows,key):
    d=defaultdict(list)
    for r in rows:d[key(r)].append(r)
    return d
base=read('r05_r04_faces.csv');old=read('r04_joint_cases.csv');ext=read('r05_external_cases.csv')
oldmap={(r['site'],r['scope'],r['variant']):r for r in old}
amb=[r for r in base if f(r['directed'])==0]
assert len(amb)==12 and len(base)==54 and len(ext)==52
allr=base+ext
classgroup=by(allr,lambda r: (r['site'] if r['site'] not in ('Mexico','Switzerland') else 'R04',r['variant']))
classbody=[]
for (site,var),rr in classgroup.items():
    classbody.append((site.replace('OptimalPV-',''),var.replace('full_diagnostic','full'),len(rr),sum(r['status']=='obstructed_directed' for r in rr),sum(r['status']=='obstructed_faces' for r in rr),sum(f(r['upper'])==f(r['lower']) for r in rr)))
table('r05_classes.tex','Exact endpoint classifications (repeated scopes, not independent trials). Last column counts coincident reported bounds.','llrrrr','Cohort & Floor/split & $n$ & Directed & Face & Equal',classbody)
# Shuffle medians first per scope, then across scopes. Gate counts shown at scope-seed level.
sh=read('r05_shuffle_external.csv')+read('r05_shuffle_r04.csv')
scope=by(sh,lambda r:(r['site'],r['scope'],r['variant']))
sr=[]
for (site,s,v),rr in scope.items():
    sr.append(dict(site=site,scope=s,variant=v,paired_span=float(rr[0]['paired_span']),cart_span=float(rr[0]['cart_span']),shuffle_median_span=med(float(r['shuffle_span']) for r in rr),shuffle_min_span=min(float(r['shuffle_span']) for r in rr),shuffle_max_span=max(float(r['shuffle_span']) for r in rr),paired_gate=int(rr[0]['paired_gate']),cart_gate=int(rr[0]['cart_gate']),shuffle_gate=sum(int(r['shuffle_gate']) for r in rr)))
co=by(sr,lambda r:(r['site'],r['variant']))
b=[]
for (site,v),rr in co.items():
    b.append((site.replace('OptimalPV-',''),v.replace('full_diagnostic','full'),len(rr),f"{med(r['cart_span']/r['paired_span'] for r in rr):.2f}",f"{med(r['shuffle_median_span']/r['paired_span'] for r in rr):.2f}",f"{sum(r['paired_gate'] for r in rr)}/{sum(r['cart_gate'] for r in rr)}",f"{sum(r['shuffle_gate'] for r in rr)}/{10*len(rr)}"))
table('r05_permutation.tex','Median support span ratios and gate passes. Paired/Cartesian counts are scopes; shuffled counts are scope-seeds.','llrrrrr','Cohort & Variant & $n$ & C/P & S/P & P/C & S',b)
transfer=read('r05_nrel_transfer.csv'); tg=by(transfer,lambda r:(r['split'],r['model']))
tt=[]
for (split,model),rr in tg.items():
    if model=='minimax_nonnegative':continue
    tt.append((('Irrad.' if split.startswith('held_') else 'LOMO'),model.replace('minimax_free','minimax'),f"{med(float(r['mae']) for r in rr):.2f}",f"{min(float(r['mae']) for r in rr):.2f}--{max(float(r['mae']) for r in rr):.2f}",f"{sum(int(r['cover1']) for r in rr)}/{sum(int(r['n']) for r in rr)}",f"{sum(int(r['cover5']) for r in rr)}/{sum(int(r['n']) for r in rr)}"))
table('r05_transfer.tex','Test MAE (W), module median and range, and pooled count within tolerance. Restricted and free minimax agree in these splits.','llrrrr','Split & Model & Median & Range & 1 W & 5 W',tt)
pm=read('r05_physical_minimax_r04.csv')+ext
exact=sum(r['free_status']=='exact' and r['physical_status']=='exact' for r in pm)
same=sum(F(r['free_radius'])==F(r['physical_radius']) for r in pm)
assert exact==len(pm)
sens=json.loads((R/'r05_metrology_sensitivity.json').read_text())
# thresholds 0, .1, 1 already in source QA
pr=read('r05_optimal_precision.csv')
opt4={(r['scope']):r for r in ext if r['site'].startswith('OptimalPV')}
flips=sum((float(r['directed'])>0)!=(f(opt4[r['scope']]['directed'])>0) for r in pr)
maxdelta=max(abs(float(r['directed'])-f(opt4[r['scope']]['directed'])) for r in pr)
lowerpos=sum(f(r['lower'])>0 for r in amb);improved=sum(f(r['upper'])<f(r['floor_error']) for r in amb)
st=f"All 12 previously unresolved R04 cases are exactly obstructed; {lowerpos} have positive numerical lower certificates and {improved} have tighter attainable upper bounds."
sv=sens['free_and_nonnegative']
macros={
'RZeroText':st,
'RResultsText':f"All 54 inherited variants are obstructed: 42 by directed gaps and 12 by active faces. In the 12 new face decisions, {lowerpos} have strictly positive reported numeric bounds and {improved} improve the attainable upper bound (Fig.~\\ref{{fig:bounds}}). In 52 external scopes, 13 are obstructed directly and 39 by active faces.",
'RShuffleText':"The row pairing control inflates median support spans in each external cohort; the per-module grid changes are smaller than the outdoor-file changes.",
'RPhysicalText':f"{same}/{len(pm)} exact paired free/physical calibration comparisons",
'RAnomalyText':f"The screened Swiss pooled row radius is {f(sv['physical_radius']):.3f} W after removing six documented violations, versus {f(next(r['physical_radius'] for r in pm if r['site']=='Switzerland' and r['scope']=='train_pool')):.3f} W in primary analysis; the screened crisp and spread endpoint classifications are {sens['crisp']['status'].replace('_',' ')} and {sens['spread']['status'].replace('_',' ')}.",
'RPrecisionText':f"Across 24 two-/three-decimal comparisons against four decimals, {flips} directed-zero classifications change; the maximum change in directed gap is {maxdelta:.3f} W",
}
write('r05_macros.tex','\n'.join('\\newcommand{\\'+k+'}{'+v+'}' for k,v in macros.items())+'\n')
# figures
plt.rcParams.update({'font.size':8,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(3.45,3.4)); ys=list(range(len(amb))); lab=[r['scope'].replace('train_pool','pool')+' '+r['variant'][0] for r in amb]
for i,r in enumerate(amb):
    lo,hi,oldhi=map(f,[r['lower'],r['upper'],r['floor_error']]);ax.plot([lo,hi],[i,i],lw=2,color='#176b87');ax.scatter([lo,hi],[i,i],s=13,color='#176b87');ax.scatter(oldhi,i,marker='x',color='#b45521',s=24)
ax.set_yticks(ys,lab);ax.invert_yaxis();ax.set_xlabel('Endpoint discrepancy (W; log scale)');ax.set_xscale('log');ax.scatter([],[],marker='x',color='#b45521',label='R04 upper');ax.plot([],[],color='#176b87',label='R05 bracket');ax.legend(loc='lower right',fontsize=7);fig.tight_layout();fig.savefig(G/'r05_face_bounds.pdf');plt.close(fig)
fig,ax=plt.subplots(figsize=(3.45,2.35)); models=['modal','ols','minimax_free'];cc=['#2d638b','#0a8069','#b45521']
for i,model in enumerate(models):
    rr=tg[('leave_one_module_out_STC_normalized',model)]; vals=sorted(float(r['mae']) for r in rr);ax.scatter(vals,[i+(j%3-1)*.08 for j in range(len(vals))],s=16,color=cc[i],alpha=.75);ax.scatter(med(vals),i,s=55,facecolor='white',edgecolor=cc[i],linewidth=1.6,marker='D')
ax.set_yticks(range(3),['Modal','OLS','Minimax']);ax.set_xlabel('Module MAE (W); hollow diamond = median');ax.invert_yaxis();fig.tight_layout();fig.savefig(G/'r05_lomo.pdf');plt.close(fig)
# Public derived case library + compact app projection (no raw row/curve data).
lib=[]; compact=[]
for r in allr:
    k=(r['site'],r['scope'],r['variant']);s=next(z for z in sr if (z['site'],z['scope'],z['variant'])==k)
    old0=oldmap.get(k,{})
    raw={x:r.get(x,old0.get(x,'')) for x in ['site','scope','variant','n','m','h','A','b','directed','floor_error','lower','upper','status','num_hull','num_halfspaces','reduced','vertices','bases','zero_vertices','continuum','witness','best_width','tested_thresholds','positive_threshold']}
    lib.append(raw)
    compact.append(dict(site=k[0],scope=k[1],variant=k[2],n=int(r['n']),status=r['status'],lower=f(r['lower']),upper=f(r['upper']),priorUpper=f(r['floor_error']),directed=f(r['directed']),boundExact=r['lower']==r['upper'] or F(r['lower'])==F(r['upper']),vertices=int(r['vertices']),hull=int(r['num_hull']),paired=s['paired_span'],cartesian=s['cart_span'],shuffled=s['shuffle_median_span'],shuffleMin=s['shuffle_min_span'],shuffleMax=s['shuffle_max_span'],pairedGate=s['paired_gate'],cartGate=s['cart_gate'],shufflePass=s['shuffle_gate'],width=json.loads(r['best_width']),lowerExact=r['lower'],upperExact=r['upper']))
(R/'r05_case_library.json').write_text(json.dumps(lib,separators=(',',':'))+'\n')
(R/'r05_summary.json').write_text(json.dumps(dict(classifications=classbody,permutation=b,transfer=tt,prior_ambiguous=len(amb),positive_lower=lowerpos,improved_upper=improved,all_minimax_same=same,all_minimax_exact=exact,precision_flips=flips,precision_max_delta=maxdelta,anomaly_primary=f(next(r['physical_radius'] for r in pm if r['site']=='Switzerland' and r['scope']=='train_pool')),anomaly_screened=f(sv['physical_radius'])),indent=2))
(ROOT/'app'/'r05_data.js').write_text('window.R05_DATA='+json.dumps(dict(cases=compact,transfer=[dict(module=r['module'],split=r['split'],model=r['model'],mae=float(r['mae']),n=int(r['n']),c5=int(r['cover5'])) for r in transfer],summary=json.loads((R/'r05_summary.json').read_text()),sourceQA={'completeCurves':1360,'endpointObserved':148,'endpointMissing':1212,'excludedSingleton':100,'modules':20,'gridNodes':360}),separators=(',',':'))+';\n')
print(json.loads((R/'r05_summary.json').read_text()))
