from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'paper'/'figures';out.mkdir(parents=True,exist_ok=True)
B=pd.read_csv(ROOT/'results/pv_repaired_systems.csv');C=pd.read_csv(ROOT/'results/pv_fuzziness_systems.csv');G=pd.read_csv(ROOT/'results/pv_physical_gate.csv')
pol=['range','p10p90','p25p75'];labs=['Min–max','10–90%','25–75%']
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,ax=plt.subplots(1,2,figsize=(8.1,3),gridspec_kw={'width_ratios':[1.65,1]})
for i,p in enumerate(pol):
 b=B[B.policy==p].delta_decimal_W.to_numpy();c=C[C.policy==p].floor_delta_decimal_W.to_numpy()
 jitter=np.linspace(-.07,.07,len(b))
 ax[0].scatter(np.full(len(b),i)-.17+jitter,b,s=17,color='#18778b',alpha=.8,label='Minimum radius' if i==0 else None)
 ax[0].scatter(np.full(len(c),i)+.17+jitter,c,s=17,color='#c86426',alpha=.8,label='Spread floor' if i==0 else None)
 ax[0].plot([i-.27,i-.07],[np.median(b)]*2,color='#124858',lw=2.4)
 ax[0].plot([i+.07,i+.27],[np.median(c)]*2,color='#843b10',lw=2.4)
ax[0].set_xticks(range(3),labs);ax[0].set_ylabel('Minimum modeled discrepancy (W)');ax[0].set_title('14 calibration scopes per policy');ax[0].grid(axis='y',alpha=.2);ax[0].legend(frameon=False,fontsize=8,loc='upper right')
passn=[int(G[(G.policy==p)&(G["mode"]=='spread_floor')].nonnegative_support_possible.sum()) for p in pol]
ax[1].bar(range(3),passn,color='#18778b',label='Gate possible');ax[1].bar(range(3),[14-k for k in passn],bottom=passn,color='#e6b09b',label='Gate impossible')
for i,n in enumerate(passn):
 if n:ax[1].text(i,n/2,str(n),ha='center',va='center',color='white',fontweight='bold')
 if 14-n:ax[1].text(i,n+(14-n)/2,str(14-n),ha='center',va='center',color='#66371c',fontweight='bold')
ax[1].set_xticks(range(3),labs,rotation=12);ax[1].set_ylim(0,15);ax[1].set_ylabel('Calibration scopes');ax[1].set_title('Nonnegative-support gate');ax[1].legend(frameon=False,fontsize=8,loc='lower center',bbox_to_anchor=(.5,-.34),ncol=1)
fig.tight_layout();fig.savefig(out/'r03_pv_repair_gate.pdf',bbox_inches='tight');fig.savefig(out/'r03_pv_repair_gate.png',dpi=180,bbox_inches='tight');plt.close(fig)
# Holdout error chart: identical modal under all three policies; primary range transfer block error.
T=pd.read_csv(ROOT/'results/pv_repaired_transfer.csv');S=pd.read_csv(ROOT/'results/pv_fuzziness_transfer.csv')
fig,ax=plt.subplots(1,2,figsize=(7.6,2.7))
for mode,mark,color in [('previous_day','o','#18778b'),('train_pool','s','#c86426')]:
 t=T[(T.policy=='range')&(T['mode']==mode)].sort_values('test_day');s=S[(S.policy=='range')&(S['mode']==mode)].sort_values('test_day')
 ax[0].plot(t.test_day,t.ffls_modal_row_mae_W,marker=mark,color=color,label=mode.replace('_',' ')+' FFLS modal')
 ax[0].plot(t.test_day,t.ols_row_mae_W,marker=mark,color=color,ls='--',label=mode.replace('_',' ')+' OLS')
 ax[1].plot(t.test_day,t.best_max_block_triplet_error_W,marker=mark,color=color,label=mode.replace('_',' ')+' minimum')
 ax[1].plot(s.test_day,s.best_max_triplet_error_W,marker=mark,color=color,ls='--',label=mode.replace('_',' ')+' spread')
ax[0].set_ylabel('Row MAE (W)');ax[1].set_ylabel('Maximum triplet error (W)');ax[1].axhline(1,color='black',lw=1,ls=':',label='Largest tested width')
for a in ax:a.set_xlabel('Held-out day label');a.set_xticks(range(22,28));a.grid(alpha=.2);a.legend(frameon=False,fontsize=6.7)
fig.tight_layout();fig.savefig(out/'r03_transfer.pdf',bbox_inches='tight');fig.savefig(out/'r03_transfer.png',dpi=180,bbox_inches='tight');plt.close(fig)
