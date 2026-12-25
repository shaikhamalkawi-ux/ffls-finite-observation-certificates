"""Create verified aggregate R07 app data and publication figure; no row-level source exports."""
from pathlib import Path
import json,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results';A=ROOT/'app';P=ROOT/'paper'
q=json.loads((R/'r07_sandia_qa.json').read_text());c=pd.read_csv(R/'r07_exact_cases.csv');s=pd.read_csv(R/'r07_reference_sensitivity.csv');m=pd.read_csv(R/'r07_holdout_metrics.csv');st=pd.read_csv(R/'r07_stability.csv');sh=pd.read_csv(R/'r07_shuffle.csv')
# Keep compact numeric aggregates: no module IDs, raw curves or individual metadata.
cases=c[['scope','model','response','support','curves','modules','lower_float','upper_float','status','nodes','physical_nonnegative','unit']].to_dict('records')
d=dict(version='R07',metadata=q['metadata_rows'],current=q['iv_members'],reference=q['ref_members'],modules=q['modules'],eligible=q['eligible_curves'],eligible_modules=q['eligible_modules'],raw_peak_median=q['raw_vs_report_abs_median_W'],raw_peak_max=q['raw_vs_report_abs_max_W'],cases=cases,metrics=m.to_dict('records'),sensitivity=s.to_dict('records'),stability=st[['scope','model','support','bound','actual','units','status']].to_dict('records'))
(A/'r07_data.js').write_text('window.R07_DATA='+json.dumps(d,separators=(',',':'),allow_nan=False)+';\n')
(R/'r07_public_summary.json').write_text(json.dumps(d,indent=2,allow_nan=False))
# Compact, accessible vector figure. Distinguish units and estimates.
fig,axs=plt.subplots(1,2,figsize=(7.2,2.65),layout='constrained')
w=c[(c.scope=='all_retrospective')&(c.model=='reference_W')];x=np.arange(2);width=.34
for j,support in enumerate(['paired','Cartesian']):
    y=[float(w[(w.response==v)&(w.support==support)].upper_float.iloc[0]) for v in ['raw','reported']]
    axs[0].bar(x+(j-.5)*width,y,width,label=support,color=['#197386','#d69f45'][j])
axs[0].set_xticks(x,['Raw','Reported']);axs[0].set_ylabel('Exact repair radius (W)');axs[0].set_title('(a) Paired vs Cartesian');axs[0].legend(frameon=False,fontsize=8);axs[0].grid(axis='y',alpha=.2)
ml=m[(m.variant=='ratio_raw')&(m.split=='group5')];labels=['no_change','OLS','NNLS_coefficients','FFLS_modal','physical_minimax'];labs=['No change','OLS','NNLS','FFLS modal','Minimax']
y=[100*float(ml[ml.model==v].module_mean_MAE.iloc[0]) for v in labels]
axs[1].barh(range(len(y)),y,color=['#888888','#197386','#197386','#d69f45','#197386']);axs[1].set_yticks(range(len(y)),labs,fontsize=8);axs[1].invert_yaxis();axs[1].set_xlabel('Module-mean MAE (percentage points)');axs[1].set_title('(b) Held-module raw ratios');axs[1].grid(axis='x',alpha=.2)
for ax in axs:
    ax.spines[['top','right']].set_visible(False);ax.tick_params(labelsize=8)
(P/'figures').mkdir(parents=True, exist_ok=True)
fig.savefig(P/'figures'/'r07_results.pdf');plt.close(fig)
