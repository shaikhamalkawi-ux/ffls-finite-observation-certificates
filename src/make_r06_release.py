import csv,json,statistics as st
from collections import defaultdict,Counter
from pathlib import Path
from fractions import Fraction as F
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from r06_global import ROOT,read
def num(x):return float(F(str(x)))
def f(x):return f'{num(x):.3f}'
def table(headers,rows,alignment):
    return '\\begin{tabular}{'+alignment+'}\\toprule\n'+' & '.join(headers)+r' \\'+'\n\\midrule\n'+'\n'.join(' & '.join(map(str,row))+r' \\' for row in rows)+'\n\\bottomrule\\end{tabular}\n'
def safe(s):return s.replace('_',r'\_').replace('&',r'\&')
def main():
    a=read('r06_global_inherited.csv'); b=read('r06_global_new.csv'); mods=read('r06_mendeley_module_audit.csv')
    tr=read('r06_mendeley_transfer.csv');sweeps=read('r06_mendeley_sweeps.csv');sens=read('r06_mendeley_decode_sensitivity.csv')
    results=ROOT/'results'; tbl=ROOT/'paper'/'tables';fig=ROOT/'paper'/'figures'
    counts=Counter(x['status'] for x in a);reduced=sum(F(x['upper'])<F(x['old_upper']) for x in a);tightened=sum(F(x['lower'])>F(x['old_lower']) for x in a)
    nodes=sum(int(x['nodes']) for x in a+b)
    maxold=max(abs(num(x['raw_binned_minus_reported_W'])) for x in mods if x['cohort']=='aged_ERDM')
    maxproc=max(abs(num(x['processed_sample_minus_reported_W'])) for x in mods)
    base={x['module']:num(x['raw_binned_median_W']) for x in mods}
    offsets=defaultdict(list)
    for x in sens:offsets[(x['module'],x['offset_V'])].append(num(x['binned_Pmax_W']))
    shift=max(abs(st.median(v)-base[k[0]]) for k,v in offsets.items())
    grouped=defaultdict(list)
    for x in tr:grouped[(x['response'],x['split'],x['model'])].append(num(x['absolute_error_W']))
    summary={'inherited_n':len(a),'inherited_exact':counts['exact'],'inherited_unresolved':counts['unresolved'],'new_exact':sum(x['status']=='exact' for x in b),'nodes':nodes,'strict_upper_improved':reduced,'strict_lower_improved':tightened,'source_records':sum(int(x['raw_rows']) for x in mods),'processed_points':sum(int(x['processed_points']) for x in mods),'sweeps':len(sweeps),'ambiguous_voltage_tokens':sum(int(x['multi_dot_voltage_tokens']) for x in mods),'unparsed_current':sum(int(x['raw_unparsed_current_tokens']) for x in mods),'selected_exclusions':sum(int(x['raw_decoder_excluded']) for x in mods),'aged_max_raw_report_difference_W':maxold,'processed_max_difference_W':maxproc,'max_phase_offset_median_shift_W':shift,'transfer_predictions':len(tr),'negative_predictions':sum(int(x['negative']) for x in tr),'transfer_metrics':{'|'.join(k):{'n':len(v),'median':st.median(v),'max':max(v)} for k,v in grouped.items()}}
    (results/'r06_summary.json').write_text(json.dumps(summary,indent=2))
    (ROOT/'app'/'r06_data.js').write_text('window.R06_DATA='+json.dumps({'cases':b+a,'modules':mods,'summary':summary},separators=(',',':'))+';\n')
    macro={'RInExact':counts['exact'],'RInUnresolved':counts['unresolved'],'RNodes':f'{nodes:,}','RUpperImproved':reduced,'RLowerImproved':tightened,'RTotalExact':counts['exact']+4,'RPoints':f'{summary["processed_points"]:,}','RRawDots':f'{summary["ambiguous_voltage_tokens"]:,}','RRawMax':f'{maxold:.3f}','RProcMax':f'{maxproc:.3f}','RShift':f'{shift:.4f}'}
    (tbl/'r06_macros.tex').write_text('\n'.join('\\newcommand{\\'+k+'}{'+str(v)+'}' for k,v in macro.items())+'\n')
    rr=[]
    for x in mods:
        rr.append([x['module'].replace('ERDM_','').replace('Restarsolar_RT010P','New'),f(x['source_Pmax_W']),f(x['processed_sample_Pmax_W']),f(x['raw_binned_median_W']),f(x['raw_binned_min_W'])+'--'+f(x['raw_binned_max_W'])])
    (tbl/'r06_modules.tex').write_text(table(['Module','Record','Sample','Raw med.','Raw range'],rr,'lrrrr'))
    rr=[]
    for x in b:rr.append(['Aged' if x['scope']=='aged_ERDM' else 'All',x['variant'].replace('raw_binned','raw'),x['n1']+' / '+x['n2'],f(x['old_upper']),f(x['upper']),x['nodes']])
    (tbl/'r06_new_global.tex').write_text(table(['Cohort','Power','Blocks','Floor','Opt.','Nodes'],rr,'llrrrr'))
    model=[('irradiance_OLS','G only'),('OLS','OLS'),('modal','Modal'),('physical_minimax','Minimax')]
    rr=[]
    for key,label in model:
        rr.append([label]+[f'{st.median(grouped[(resp,split,key)]):.3f}' for resp in ('reported','raw_binned') for split in ('aged_LOMO','mixed_LOMO','aged_to_new')])
    (tbl/'r06_transfer.tex').write_text(table(['Model','Aged','Mixed','New','Aged','Mixed','New'],rr,'lrrrrrr'))
    rr=[]
    for site in sorted(set(x['site'] for x in a)):
        sub=[x for x in a if x['site']==site];rr.append([safe(site),len(sub),sum(x['status']=='exact' for x in sub),sum(F(x['upper'])<F(x['old_upper']) for x in sub),sum(int(x['nodes']) for x in sub)])
    (tbl/'r06_inherited.tex').write_text(table(['Source','Scopes','Exact','Lower upper','Nodes'],rr,'lrrrr'))
    # plots: source measured power + differences, and inherited bracket widths (only changed).
    plt.rcParams.update({'font.size':9,'font.family':'DejaVu Sans'})
    xs=np.arange(len(mods)); yy=[num(x['source_Pmax_W']) for x in mods];y=[num(x['raw_binned_median_W']) for x in mods];lo=[v-num(x['raw_binned_min_W']) for v,x in zip(y,mods)];hi=[num(x['raw_binned_max_W'])-v for v,x in zip(y,mods)]
    fig1,ax=plt.subplots(figsize=(5.8,3))
    ax.scatter(xs,yy,label='Reported MPP',marker='D',color='#334155',s=24,zorder=3)
    ax.errorbar(xs+.09,y,yerr=[lo,hi],ls='none',marker='o',color='#007f8b',capsize=3,label='Raw bin median / sweep range')
    ax.set_xticks(xs,[f'P{k+1}' for k in range(7)]+['New']);ax.set_ylabel('Power (W)');ax.legend(loc='upper left',fontsize=8,frameon=False);ax.grid(axis='y',alpha=.25);fig1.tight_layout();fig1.savefig(fig/'r06_raw_comparison.pdf');plt.close(fig1)
    changed=[x for x in a if F(x['old_upper'])>F(x['old_lower'])]
    fig2,ax=plt.subplots(figsize=(5.8,3))
    z=sorted(changed,key=lambda x:num(x['old_upper'])-num(x['old_lower']),reverse=True)
    x=np.arange(len(z)); ax.plot(x,[num(q['old_upper'])-num(q['old_lower']) for q in z],'.',color='#64748b',label='R05 bracket width')
    ax.plot(x,[num(q['upper'])-num(q['lower']) for q in z],'.',color='#007f8b',label='R06 bracket width')
    ax.set_yscale('symlog',linthresh=.01);ax.set_ylabel('Upper − lower (W)');ax.set_xlabel('Inherited nondegenerate brackets, sorted');ax.legend(frameon=False,fontsize=8);ax.grid(alpha=.25);fig2.tight_layout();fig2.savefig(fig/'r06_brackets.pdf');plt.close(fig2)
    print(json.dumps({k:v for k,v in summary.items() if k!='transfer_metrics'}))
if __name__=='__main__':main()
