from pathlib import Path
import pandas as pd,numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
D=pd.read_csv(ROOT/'results/r04_joint_cases.csv'); t=pd.read_csv(ROOT/'results/r04_transfer.csv')
P=ROOT/'paper/figures';P.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':8.3,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42})
fig,ax=plt.subplots(1,2,figsize=(7.15,2.5),layout='constrained')
sites=['Mexico','Switzerland'];q=D[D.variant=='spread']
for k,site in enumerate(sites):
 a=ax[k];b=q[q.site==site];x=np.arange(len(b))
 a.scatter(x,b.cart_lo,label='Cartesian lower bound',s=19,c='#b85b30',marker='s',zorder=3)
 a.vlines(x,b.joint_lo,b.joint_hi,color='#126b71',linewidth=1.8)
 a.scatter(x,b.joint_lo,s=14,c='#126b71',zorder=3,label='Joint bracket')
 a.scatter(x,b.joint_hi,s=14,c='#126b71',zorder=3)
 a.set_xticks(x,[v.replace('2018-','').replace('2019-','') if v!='train_pool' else 'Pool' for v in b.scope],rotation=45,ha='right')
 a.set_title(site+' · '+str(len(b))+' scopes',fontweight='bold');a.set_ylabel('Endpoint discrepancy (W)' if k==0 else 'Endpoint discrepancy (W)');a.grid(axis='y',alpha=.25);a.set_ylim(bottom=0)
 if k==0:a.legend(loc='upper left',frameon=False,fontsize=7)
fig.savefig(P/'r04_bounds.pdf',bbox_inches='tight',pad_inches=.035);fig.savefig(P/'r04_bounds.png',dpi=220,bbox_inches='tight',pad_inches=.035);plt.close(fig)
fig,ax=plt.subplots(1,2,figsize=(7.15,2.35),layout='constrained')
for k,site in enumerate(sites):
 a=ax[k]; b=t[t.site==site]; xs=np.array([0,1,5,10])
 for model,label,col,marker in [('modal_crisp','Modal crisp','#b85b30','s'),('modal_spread','Modal spread','#126b71','o'),('ols','OLS','#586575','^'),('minimax','Minimax','#8e62a5','D')]:
  g=b[b.model==model];rates=[100*g[f'cover{e}'].sum()/g.n.sum() for e in [0,1,5,10]]
  a.plot(xs,rates,label=label,color=col,marker=marker,ms=4)
 a.set_xticks(xs,[0,1,5,10]);a.set_xlabel('Additional row tolerance (W)');a.set_title(site,fontweight='bold');a.set_ylim(-2,103);a.grid(axis='y',alpha=.25)
 if k==0:a.set_ylabel('Held-out rows matched (%)')
 else:a.legend(frameon=False,loc='upper left',fontsize=7)
fig.savefig(P/'r04_transfer.pdf',bbox_inches='tight',pad_inches=.035);fig.savefig(P/'r04_transfer.png',dpi=220,bbox_inches='tight',pad_inches=.035);plt.close(fig)
