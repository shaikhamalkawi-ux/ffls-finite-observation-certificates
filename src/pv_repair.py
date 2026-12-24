"""R03B measured RHS model-discrepancy repair (after exact infeasibility)."""
from pv_ffls import *
from ffls_repair import repair
from concurrent.futures import ProcessPoolExecutor, as_completed
import os
def row_job(r):
    A=json.loads(r['A']);b=json.loads(r['b']);x=repair(A,b)
    return {**{k:r[k] for k in ['policy','scope','n_morning','n_afternoon','modal_det','A','b']},
            'original_status':r['status'],'repair_status':x['status'],'delta_W':str(x['delta']),'delta_decimal_W':float(x['delta']),
            'total_endpoint_width':str(x['width']),'finite_count':len(x['solutions']) if x['status']=='finite' else '',
            'branches':x['branches'],'lp_checks':x['lp_checks'],'optimal_branches':x['optimal_branches'],'repaired_solve_branches':x['repair_branches'],
            'cert_methods':dump(x['cert_methods']),'b_repaired':dump(x['b_repaired']),'canonical_model':dump(x['canonical']),
            'solutions_or_witnesses':dump(x['solutions'])}
def fracX(s):return tuple(tuple(tuple(F(z) for z in t) for t in x) for x in json.loads(s))
def main():
    D=load(ROOT/'data'/'med.csv')
    orig=list(csv.DictReader((ROOT/'results'/'pv_ffls_systems.csv').open()))
    repaired=[]
    workers=int(os.environ.get('PV_WORKERS','4'))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures={pool.submit(row_job,r):r for r in orig}
        for f in as_completed(futures):
            a=f.result();repaired.append(a);print(a['policy'],a['scope'],a['repair_status'],a['finite_count'],round(a['delta_decimal_W'],5),flush=True)
    lookup={(r['policy'],r['scope']):r for r in repaired}
    repaired=[lookup[(r['policy'],r['scope'])] for r in orig]
    csvfile(ROOT/'results'/'pv_repaired_systems.csv',repaired)
    transfer=[];group_audit=[];block_predictions=[]
    test=range(22,28);train=range(15,22)
    for policy,ps in POLICIES.items():
        for mode in ('previous_day','train_pool'):
            for day in test:
                label=str(day-1) if mode=='previous_day' else 'train_pool'
                rr=lookup[policy,label];dates=[day-1] if mode=='previous_day' else train
                fitrows=[r for w in FIT_WINDOWS for r in select(D,dates,w)]
                actual=select(D,[day],(8,16))
                ft=np.array([[float(r[9]),float(r[10])] for r in fitrows]);fy=np.array([float(r[8]) for r in fitrows]);xt=np.array([[float(r[9]),float(r[10])] for r in actual]);yt=np.array([float(r[8]) for r in actual])
                beta=np.linalg.lstsq(ft,fy,rcond=None)[0];olserr=float(np.mean(abs(xt@beta-yt)))
                vals=[select(D,[day],w) for w in AUDIT_WINDOWS]
                blocks=[(w,rows_to_tri(g,ps)) for w,g in zip(AUDIT_WINDOWS,vals) if len(g)>=5]
                obs=[z[2] for w,z in blocks]
                finite=rr['repair_status']=='finite';X=fracX(rr['solutions_or_witnesses']) if finite else ()
                canonical=tuple(tuple(F(z) for z in t) for t in json.loads(rr['canonical_model']))
                # Canonical point can be transferred even if repaired solution set is a continuum,
                # but no finite completeness/separation claim for that case.
                models=X if finite else (canonical,)
                preds=[[predict(z[:2],x) for w,z in blocks] for x in models]
                mae=float(np.mean(abs(xt@np.array([float(x[1]) for x in canonical])-yt)))
                diffs=[max(abs(i-j) for a,b in zip(pp,obs) for i,j in zip(a,b)) for pp in preds] if obs else []
                transfer.append({'policy':policy,'mode':mode,'fit_scope':label,'test_day':day,'repair_status':rr['repair_status'],'finite_count':len(X) if finite else '','test_rows':len(actual),'test_blocks':len(blocks),'delta_W':rr['delta_decimal_W'],'ols_row_mae_W':olserr,'ffls_modal_row_mae_W':mae,'best_max_block_triplet_error_W':'' if not diffs else float(min(diffs)),'worst_max_block_triplet_error_W':'' if not diffs else float(max(diffs))})
                for xno,pp in enumerate(preds,1):
                    for (w,z),p,ob in zip(blocks,pp,obs):
                        block_predictions.append({'policy':policy,'mode':mode,'fit_scope':label,'test_day':day,'evidence_kind':'complete_finite_list' if finite else 'canonical_only','candidate':xno,'block':f'{w[0]}-{w[1]}','predicted':dump(p),'observed':dump(ob),'max_error_W':str(max(abs(i-j) for i,j in zip(p,ob)))})
                if not finite or not obs:continue
                for be in BETAS:
                    g=separation(preds,be,True);c=separation(preds,be,False)
                    compatible=sum(all(abs(i-j)<=be for a,b in zip(pp,obs) for i,j in zip(a,b)) for pp in preds)
                    erasure_compatible=[sum(all(abs(i-j)<=be for k,(a,b) in enumerate(zip(pp,obs)) if k!=omit for i,j in zip(a,b)) for pp in preds) for omit in range(len(obs))]
                    group_audit.append({'policy':policy,'mode':mode,'fit_scope':label,'test_day':day,'candidate_count':len(X),'block_count':len(obs),'half_width_W':str(be),'min_disjoint_coordinates':'' if c is None else c,'min_disjoint_groups':'' if g is None else g,'coordinate_r1':'' if c is None else int(c>=1),'coordinate_r2':'' if c is None else int(c>=2),'coordinate_r3':'' if c is None else int(c>=3),'group_r1':'' if g is None else int(g>=1),'group_r2':'' if g is None else int(g>=2),'group_r3':'' if g is None else int(g>=3),'clean_compatible_candidates':compatible,'one_erasure_min_compatible':min(erasure_compatible),'one_erasure_max_compatible':max(erasure_compatible)})
    csvfile(ROOT/'results'/'pv_repaired_transfer.csv',transfer)
    csvfile(ROOT/'results'/'pv_repaired_block_predictions.csv',block_predictions)
    if group_audit:csvfile(ROOT/'results'/'pv_repaired_group_audit.csv',group_audit)
    print('REPAIRED',Counter((r['policy'],r['repair_status'],r['finite_count']) for r in repaired),flush=True)
    print('GROUP AUDIT',len(group_audit),'BLOCK PREDICTIONS',len(block_predictions),flush=True)
if __name__=='__main__':main()
