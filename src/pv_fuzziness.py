"""R03C training-derived spread-floor stress, exact GFLS repair and readback."""
from pv_ffls import *
from pv_repair import fracX
from ffls_repair import repair
from concurrent.futures import ProcessPoolExecutor,as_completed
import os
def exact_ols(rows):
    uu=sum(r[9]**2 for r in rows);uv=sum(r[9]*r[10] for r in rows);vv=sum(r[10]**2 for r in rows)
    up=sum(r[9]*r[8] for r in rows);vp=sum(r[10]*r[8] for r in rows);det=uu*vv-uv*uv
    assert det
    return (up*vv-uv*vp)/det,(uu*vp-uv*up)/det
def floor_values(D):
    fit=[exact_ols(select(D,[d],(8,16))) for d in range(15,22)]
    iqr=[]
    for j in range(2):
        L,U=summary([x[j] for x in fit],(F(1,4),F(3,4)));iqr.append(F(math.ceil((U-L)*100),100))
    assert all(x>0 for x in iqr)
    return fit,iqr
def job(r,h):
    A=json.loads(r['A']);b=json.loads(r['b']);x=repair(A,b,halfwidth=h)
    X=x['solutions'];eligible=tuple(a for a in X if all(t[1]-t[0]>=k and t[2]-t[1]>=k for t,k in zip(a,h))) if x['status']=='finite' else ()
    assert all(t[1]-t[0]>=k and t[2]-t[1]>=k for t,k in zip(x['canonical'],h));assert x['delta']>=F(r['delta_W'])
    if x['status']=='finite':assert x['canonical'] in eligible
    return {**{k:r[k] for k in ['policy','scope','A','b']},
        'halfwidth_floors':dump(h),'unconstrained_delta_W':r['delta_W'],'floor_delta_W':str(x['delta']),'floor_delta_decimal_W':float(x['delta']),
        'extra_delta_W':float(x['delta']-F(r['delta_W'])),'total_endpoint_width':str(x['width']),
        'repair_status':x['status'],'unfiltered_finite_count':len(X) if x['status']=='finite' else '', 'eligible_finite_count':len(eligible) if x['status']=='finite' else '',
        'branches':x['branches'],'lp_checks':x['lp_checks'],'cert_methods':dump(x['cert_methods']),'b_repaired':dump(x['b_repaired']),
        'canonical_model':dump(x['canonical']),'all_solutions_or_witnesses':dump(X),'eligible_solutions':dump(eligible)}
def main():
    D=load(ROOT/'data'/'med.csv');fit,iqr=floor_values(D);h=tuple(k/2 for k in iqr)
    (ROOT/'results'/'pv_width_floors.json').write_text(json.dumps(sjson({'train_day_labels':list(range(15,22)),'daily_exact_ols':fit,'rounded_iqr':iqr,'halfwidth_floor':h}),indent=2))
    print('FLOORS',h,flush=True)
    rs=list(csv.DictReader((ROOT/'results'/'pv_repaired_systems.csv').open()))
    out=[]
    with ProcessPoolExecutor(max_workers=int(os.environ.get('PV_WORKERS','4'))) as pool:
        futures=[pool.submit(job,r,h) for r in rs]
        for f in as_completed(futures):
            a=f.result();out.append(a);print(a['policy'],a['scope'],a['repair_status'],a['eligible_finite_count'],round(a['floor_delta_decimal_W'],5),flush=True)
    lk={(r['policy'],r['scope']):r for r in out};out=[lk[r['policy'],r['scope']] for r in rs];csvfile(ROOT/'results'/'pv_fuzziness_systems.csv',out)
    transfer=[];group_results=[];block_predictions=[]
    for policy,ps in POLICIES.items():
        for mode in ('previous_day','train_pool'):
            for day in range(22,28):
                scope=str(day-1) if mode=='previous_day' else 'train_pool';r=lk[policy,scope]
                X=fracX(r['eligible_solutions']) if r['repair_status']=='finite' else ()
                canonical=tuple(tuple(F(z) for z in t) for t in json.loads(r['canonical_model']))
                m=X if X else (canonical,)
                blocks=[(w,rows_to_tri(g,ps)) for w in AUDIT_WINDOWS if len(g:=select(D,[day],w))>=5]
                obs=[z[2] for w,z in blocks];preds=[[predict(z[:2],x) for w,z in blocks] for x in m]
                errs=[max(abs(i-j) for a,b in zip(pp,obs) for i,j in zip(a,b)) for pp in preds] if blocks else []
                transfer.append({'policy':policy,'mode':mode,'fit_scope':scope,'test_day':day,'repair_status':r['repair_status'],'eligible_count':len(X) if X else '', 'test_blocks':len(blocks),'delta_W':r['floor_delta_decimal_W'],'best_max_triplet_error_W':float(min(errs)) if errs else '', 'worst_max_triplet_error_W':float(max(errs)) if errs else ''})
                for xno,pp in enumerate(preds,1):
                    for (w,z),p,ob in zip(blocks,pp,obs):
                        block_predictions.append({'policy':policy,'mode':mode,'fit_scope':scope,'test_day':day,'evidence_kind':'complete_eligible_finite' if X else 'canonical_only','candidate':xno,'block':f'{w[0]}-{w[1]}','predicted':dump(p),'observed':dump(ob),'max_error_W':str(max(abs(i-j) for i,j in zip(p,ob)))})
                if not X or not obs:continue
                for be in BETAS:
                    cc=separation(preds,be,False);gg=separation(preds,be,True)
                    compatible=sum(all(abs(i-j)<=be for a,b in zip(pp,obs) for i,j in zip(a,b)) for pp in preds)
                    erased=[sum(all(abs(i-j)<=be for k,(a,b) in enumerate(zip(pp,obs)) if k!=omit for i,j in zip(a,b)) for pp in preds) for omit in range(len(obs))]
                    group_results.append({'policy':policy,'mode':mode,'fit_scope':scope,'test_day':day,'eligible_count':len(X),'blocks':len(obs),'half_width_W':str(be),'min_disjoint_coordinates':'' if cc is None else cc,'min_disjoint_groups':'' if gg is None else gg,'clean_compatible':compatible,'erased_min_compatible':min(erased),'erased_max_compatible':max(erased)})
    csvfile(ROOT/'results'/'pv_fuzziness_transfer.csv',transfer);csvfile(ROOT/'results'/'pv_fuzziness_block_predictions.csv',block_predictions)
    if group_results:csvfile(ROOT/'results'/'pv_fuzziness_group_audit.csv',group_results)
    print('FLOOR STATUS',Counter((r['policy'],r['repair_status'],r['eligible_finite_count']) for r in out),flush=True)
if __name__=='__main__':main()
