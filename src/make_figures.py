from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from fractions import Fraction as F
R=Path(__file__).resolve().parents[1];out=R/'paper'/'figures';out.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160,'pdf.fonttype':42,'ps.fonttype':42,'axes.labelsize':9,'legend.fontsize':8})
p=pd.read_csv(R/'results'/'parent_robust.csv').drop_duplicates(['case','r']);p=p[p.r<=3]
fig,ax=plt.subplots(figsize=(3.45,2.25),layout='constrained')
for i,(name,color) in enumerate([('Reserve','#21618C'),('PV-BESS-EV','#C56B25')]):
 q=p[p.case==name];x=np.arange(3)+(i-.5)*.35
 vals=[float(F(v)) for v in q.all_threshold];bars=ax.bar(x,vals,.33,label=name,color=color)
 for b,v,l in zip(bars,vals,q.all_threshold):ax.text(b.get_x()+b.get_width()/2,v+.009,l,ha='center',va='bottom',fontsize=7)
ax.set_xticks(np.arange(3),['1\nnone','2\n1 erasure','3\n1 error']);ax.set_ylabel('Strict half-error limit');ax.set_xlabel('Disjoint-coordinate demand / fault contract');ax.set_ylim(0,.43);ax.legend(loc='upper right',frameon=False)
fig.savefig(out/'parent_thresholds.pdf');fig.savefig(out/'parent_thresholds.png',dpi=200);plt.close(fig)
q=pd.read_csv(R/'results'/'ev_fixed_budget.csv');q=q[q.budget==5].copy();q['stress']=q['lambda'].map(lambda v:float(F(v)))
fig,axs=plt.subplots(1,2,figsize=(7.15,2.65),layout='constrained',sharey=True)
for ax,target in zip(axs,['identity','decision']):
 u=q[q.target==target]
 for r,col,mark in [(1,'#21618C','o'),(2,'#C56B25','s'),(3,'#9B3A67','^')]:
  v=u[u.r==r].sort_values('stress');ax.plot(v.stress,v.holdout_full_certified_weeks/v.holdout_weeks*100,marker=mark,color=col,label=f'r={r}: weeks');ax.plot(v.stress,v.holdout_full_pairs_certified/v.holdout_pairs*100,linestyle='--',linewidth=1.2,color=col,label=f'r={r}: pairs')
 ax.axvline(1,color='#aaa',lw=.8,ls=':');ax.set_title('Session identity' if target=='identity' else 'Controlled-state label',weight='bold');ax.set_xlabel('Declared stress multiplier');ax.set_xticks([0,.5,1,2,4]);ax.set_ylim(-4,105);ax.grid(axis='y',alpha=.18)
axs[0].set_ylabel('Certified fraction (%)');handles,labels=axs[1].get_legend_handles_labels();fig.legend(handles,labels,loc='outside lower center',ncols=3,frameon=False)
fig.savefig(out/'ev_sensitivity.pdf');fig.savefig(out/'ev_sensitivity.png',dpi=200);plt.close(fig)
