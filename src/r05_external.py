"""R05 public reproduction. Input archives kept private; outputs aggregate by device/file."""
import csv,datetime,hashlib,io,json,math,random,time,zipfile
from fractions import Fraction as F
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import numpy as np, scipy.io
from scipy.optimize import linprog
import openpyxl
from r04_joint_support import ROOT,SWISS_FILE,load_swiss,load_mexico,build,box,joint,bounds,ols,minimax,metrics,solve_unique
from ffls2 import matvec,solve,dot
from pv_ffls import dump,csvfile
from r05_faces import classify
def q(x):return F(str(x))
def fmt(v):return dump(v) if isinstance(v,(tuple,list,dict)) else str(v) if isinstance(v,F) else v
def saved(result):return {k:fmt(v) for k,v in result.items()}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read_nrel():
    p=ROOT/'data'/'NREL_CharacterDataForPVModels_2014.xlsx'; assert sha(p)=='7bda8da9b8fe5cf0aa25c487b9f2df79ecc95a47f7bf98feeb54960a514d4e33'
    wb=openpyxl.load_workbook(p,read_only=True,data_only=True);result={};qa=[]
    expect={(15,100),(25,100),(15,200),(25,200),(25,400),(50,400)}|{(t,g) for g in [600,800,1000,1100] for t in [25,50,65]}
    assert len(expect)==18
    for s in wb:
        rows=[];stc=None;tech=''
        for r in s.values:
            if isinstance(r[0],str) and r[0].startswith('Technology:'):tech=r[0].split(':',1)[1].strip()
            if len(r)>8 and isinstance(r[0],datetime.datetime) and r[1]==1000 and isinstance(r[8],(float,int)):stc=q(r[8])
            if len(r)>=17 and (isinstance(r[0],datetime.datetime) or isinstance(r[0],str) and '/' in r[0] and r[0][0].isdigit()) and isinstance(r[1],datetime.time) and all(isinstance(r[k],(float,int)) and math.isfinite(r[k]) for k in [2,3,10,11,16]):
                t,g=map(q,[r[2],r[3]]);T,G,P=map(q,[r[10],r[11],r[16]])
                if G>0 and P>=0:rows.append(((t,g),(G/1000,G/1000*(T-25)/10,P)))
        valid=len(rows)==18 and {x for x,_ in rows}==expect and stc is not None and stc>0
        qa.append({'module':s.title,'technology':tech,'eligible_nodes':len(rows),'distinct_nominal_nodes':len({x for x,_ in rows}),'reference_stc_W':str(stc) if stc else '', 'admitted':int(valid),'reason':'complete common 18-node raw CFV + separate measured STC' if valid else 'incomplete grid or reference'})
        if valid:result[s.title]={'rows':rows,'stc':stc,'technology':tech}
    return result,qa
def crossings(x,y):
    # Exact recorded zeros or linear interpolation for sign crossings of measured x; no extrapolation.
    vals=list(y[x==0]);ix=np.where((x[:-1]<0)&(x[1:]>0)|(x[:-1]>0)&(x[1:]<0))[0]
    vals.extend(float(y[i]-x[i]*(y[i+1]-y[i])/(x[i+1]-x[i])) for i in ix)
    v=[v for v in vals if np.isfinite(v) and v>=0]
    return max(v) if v else None
def read_optimal(prec=4):
    p=ROOT/'data'/'OptimalPV_2026.zip'; assert sha(p)=='4efc849fcdc3fc7073497cce39b3c8ce9941bd26547563d32fc50c0c7b03114a'
    groups={};qa=[];curve_rows=[];seen=Counter()
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None
        for n in sorted(z.namelist()):
            if not n.endswith('.mat'):continue
            d=scipy.io.loadmat(io.BytesIO(z.read(n)),simplify_cells=True)['data']
            country='Finland' if n.startswith('NAPS') else 'Spain';module=n.split('_20')[0]
            data=[];cnt=Counter();raw_n=len(d['Irradiance'])
            for k in range(raw_n):
                cnt['raw']+=1;ts=str(d['Time'][k]);seen[(country,module,ts)]+=1
                v=np.array(d['Voltage'][k],dtype=float).reshape(-1);i=np.array(d['Current'][k],dtype=float).reshape(-1)
                G,T=map(float,[d['Irradiance'][k],d['Temperature'][k]])
                if len(v)<2 or len(i)<2:cnt['singleton']+=1;continue
                if len(v)!=len(i) or not np.isfinite(v).all() or not np.isfinite(i).all():cnt['invalid_arrays']+=1;continue
                ok=(v>=0)&(i>=0)
                if not ok.any():cnt['no_first_quadrant']+=1;continue
                pp=v[ok]*i[ok];id0=np.flatnonzero(ok)[int(np.argmax(pp))];P=float(v[id0]*i[id0]);assert abs(P-max(float(a)*float(b) for a,b in zip(v[ok],i[ok])))<1e-10*max(1,P)
                voc=crossings(i,v);isc=crossings(v,i);cnt['full']+=1
                diff=None
                if voc is not None and isc is not None:
                    cnt['both_endpoints']+=1; diff=P-voc*isc
                    for t in [0,.1,1]:cnt['violate_'+str(t)]+=int(diff>t+1e-10)
                else:cnt['missing_endpoint']+=1
                curve_rows.append({'file':n,'source_row':k,'country':country,'module_label':module,'n_points':len(v),'Pmpp_sample_W':P, 'Vmpp_sample_V':float(v[id0]),'Impp_sample_A':float(i[id0]),'Voc_interpolated_V':voc if voc is not None else '', 'Isc_interpolated_A':isc if isc is not None else '', 'bound_excess_W':diff if diff is not None else ''})
                if not(np.isfinite(G) and np.isfinite(T)) or G<100 or P<0:cnt['gt_gate']+=1;continue
                u=q(round(G,prec))/1000;temp=q(round(T,prec));pwr=q(round(P,prec))
                data.append((k,(u,u*(temp-25)/10,pwr)));cnt['admitted']+=1
            # fixed original source-index halves, not selected-count halves
            gg=[[r for k,r in data if k<raw_n//2],[r for k,r in data if k>=raw_n//2]]
            if all(gg):groups[n]={'groups':gg,'country':country,'module':module}
            qa.append({'file':n,'country':country,'module_label':module,**{k:cnt[k] for k in ['raw','singleton','invalid_arrays','no_first_quadrant','full','both_endpoints','missing_endpoint','violate_0','violate_0.1','violate_1','gt_gate','admitted']}})
    return groups,qa,curve_rows,{'duplicate_timestamp_excess':sum(v-1 for v in seen.values() if v>1),'distinct_repeated_timestamp_keys':sum(v>1 for v in seen.values())}
def constrained_minimax(rows):
    mm=minimax(rows)
    if mm['status']=='exact' and all(dot((u,v),mm['x'])>=0 for u,v,p in rows):
        return dict(free=mm,physical=mm,changed=False,semantics='nonnegative predicted response; signed coefficients')
    # Exact physical LP certificate with three-variable active basis.
    n=len(rows);A=np.array([[float(u),float(v)] for u,v,y in rows]);y=np.array([float(p) for u,v,p in rows]);one=np.ones(n);zero=np.zeros(n)
    M=np.vstack((np.column_stack((A,-one)),np.column_stack((-A,-one)),np.column_stack((-A,zero)),[[0,0,-1]]));rhs=np.r_[y,-y,zero,0.]
    opt=linprog([0,0,1],A_ub=M,b_ub=rhs,bounds=[(None,None)]*3,method='highs');assert opt.success
    def c(i):
        if i==3*n:return (F(0),F(0),F(-1)),F(0)
        u,v,p=rows[i%n]
        if i<n:return (u,v,F(-1)),p
        if i<2*n:return (-u,-v,F(-1)),-p
        return (-u,-v,F(0)),F(0)
    ix=list(dict.fromkeys(np.flatnonzero(abs(opt.ineqlin.marginals)>1e-9).tolist()+np.argsort(opt.ineqlin.residual)[:16].tolist()))
    for bs in combinations(ix,3):
        data=[c(i) for i in bs];x=solve_unique(data)
        if x is None or max(abs(float(a)-b) for a,b in zip(x,opt.x))>1e-4:continue
        if x[2]<0 or any(dot((u,v),x[:2])<0 or abs(dot((u,v),x[:2])-p)>x[2] for u,v,p in rows):continue
        lam=solve_unique([(tuple(a[i] for a,b in data),F(i==2)) for i in range(3)])
        if lam is not None and all(v<=0 for v in lam) and dot(lam,[b for a,b in data])==x[2]:
            return dict(free=mm,physical={'status':'exact','x':x[:2],'radius':x[2],'basis':bs,'dual':lam,'active_rows':data},changed=True,semantics='nonnegative predicted response; signed coefficients')
    return dict(free=mm,physical={'status':'numeric_only','x':tuple(q(v) for v in opt.x[:2]),'radius':q(opt.fun)},changed=True,semantics='nonnegative predicted response; signed coefficients')
def min_summary(m):
    return {'free_status':m['free']['status'],'physical_status':m['physical']['status'],'free_radius':str(m['free']['radius']),'physical_radius':str(m['physical']['radius']),'free_x':dump(m['free']['x']),'physical_x':dump(m['physical']['x']),'physical_basis':dump(m['physical'].get('basis',[])),'physical_dual':dump(m['physical'].get('dual',[])),'physical_active_rows':dump(m['physical'].get('active_rows',[])), 'physical_added':int(m['changed'])}
def grouping(values):
    return [[r for node,r in values if node[0]<=25],[r for node,r in values if node[0]>=50]]
def audit_scope(site,scope,groups,h=(F(0),F(0)),variant='crisp',faces=True):
    A,b,m,det=build(groups)
    if m is None:return {'site':site,'scope':scope,'variant':variant,'n':sum(map(len,groups)),'status':'singular_modal'}
    C=matvec(A,box(m,h));J=tuple(joint(g,m,h)[0] for g in groups);cs=bounds(C,b);js=bounds(J,b)
    assert cs[0]>=js[0]
    cr=solve(A,b)
    f=classify(groups,m,h) if faces else {'status':'not_classified'}
    rr=sum(groups,[]);mm=constrained_minimax(rr)
    return {'site':site,'scope':scope,'variant':variant,'n':len(rr),'n1':len(groups[0]),'n2':len(groups[1]),'m':dump(m),'h':dump(h),'A':dump(A),'b':dump(b),'cart':dump(C),'joint':dump(J),'cart_classical_status':cr['status'],'cart_directed':str(cs[0]),'cart_upper':str(cs[1]),'joint_directed':str(js[0]),'joint_floor_upper':str(js[1]),'cart_gate':int(all(r[0]>=0 for r in C)),'joint_gate':int(all(r[0]>=0 for r in J)),'cart_span':float(sum(r[2]-r[0] for r in C)),'joint_span':float(sum(r[2]-r[0] for r in J)), **min_summary(mm),**saved(f)}
def transfer(gg,targets,ref=F(1)):
    _,_,m,_=build(gg)
    mm=constrained_minimax(sum(gg,[]));params={'modal':m,'ols':ols(sum(gg,[])),'minimax_free':mm['free']['x'],'minimax_nonnegative':mm['physical']['x']}
    out=[]
    for name,x in params.items():
        if x is None:continue
        pred=[(dot((u,v),x)*ref,F(0),p*ref) for u,v,p in targets]
        out.append({'model':name,'x':dump(x),'negative_predictions':sum(p<0 for p,w,y in pred),**metrics(pred)})
    return out
def shuffle_stats(site,scope,gg,m,h,variant):
    A,b,_,_=build(gg);c=matvec(A,box(m,h));j=tuple(joint(g,m,h)[0] for g in gg)
    out=[];seed0=20261225
    # use normalized exact Fraction values with component marginals unchanged
    for s in range(10):
        gen=random.Random(seed0+s);new=[]
        for g in gg:
            v=[r[1] for r in g];gen.shuffle(v)
            new.append([(r[0],vv,r[2]) for r,vv in zip(g,v)])
        p=tuple(joint(g,m,h)[0] for g in new);d=bounds(p,b)
        assert all(cc[0]<=pp[0]<=pp[2]<=cc[2] for pp,cc in zip(p,c))
        out.append({'site':site,'scope':scope,'variant':variant,'seed':seed0+s,'paired_span':float(sum(r[2]-r[0] for r in j)),'cart_span':float(sum(r[2]-r[0] for r in c)),'shuffle_span':float(sum(r[2]-r[0] for r in p)),'paired_gate':int(all(r[0]>=0 for r in j)),'cart_gate':int(all(r[0]>=0 for r in c)),'shuffle_gate':int(all(r[0]>=0 for r in p)),'shuffle_directed':float(d[0])})
    return out
def main():
    nrel,nqa=read_nrel();opt,oqa,curves,dup=read_optimal()
    csvfile(ROOT/'results'/'r05_nrel_source_qa.csv',nqa);csvfile(ROOT/'results'/'r05_optimal_source_qa.csv',oqa)
    # Per-curve output internal; public aggregated file only.
    csvfile(ROOT/'results'/'r05_optimal_curve_private.csv',curves)
    (ROOT/'results'/'r05_optimal_duplicate_qa.json').write_text(json.dumps(dup,indent=2))
    print('NREL modules',len(nrel),'Optimal file scopes',len(opt),'curve count',len(curves),'duplicates',dup,flush=True)
    cases=[];trans=[];shuffle=[];precision=[]
    for k,v in nrel.items():
        rows=v['rows'];train=[(n,r) for n,r in rows if n[1] not in (800,1100)];held=[r for n,r in rows if n[1] in (800,1100)]
        gg=grouping(train)
        for g,variant in [(gg,'train'),(grouping(rows),'full_diagnostic')]:
            cs=audit_scope('NREL',k,g,variant=variant);cases.append(cs)
            if cs['status']!='singular_modal':
                shuffle.extend(shuffle_stats('NREL',k,g,tuple(F(x) for x in json.loads(cs['m'])),(F(0),F(0)),variant))
        trans.extend({'site':'NREL','module':k,'split':'held_irradiance_800_1100',**r} for r in transfer(gg,held))
        # Complete module held out; normalized by independently measured simulator STC.
        tr=[(node,(u,w,p/s['stc'])) for kk,s in nrel.items() if kk!=k for node,(u,w,p) in s['rows']]
        te=[(u,w,p/v['stc']) for node,(u,w,p) in rows]
        trans.extend({'site':'NREL','module':k,'split':'leave_one_module_out_STC_normalized',**r} for r in transfer(grouping(tr),te,v['stc']))
        print('NREL',k,cs['status'],flush=True)
    for k,v in opt.items():
        gg=v['groups']
        cs=audit_scope('OptimalPV-'+v['country'],k,gg);cases.append(cs)
        if cs['status']!='singular_modal':shuffle.extend(shuffle_stats('OptimalPV-'+v['country'],k,gg,tuple(F(x) for x in json.loads(cs['m'])),(F(0),F(0)),'crisp'))
        print('OptimalPV',k,cs['status'],flush=True)
    # Precision-only sensitivity, no new fitting decisions, no timing comparison.
    for prec in [2,3]:
        oo,_,_,_=read_optimal(prec)
        for k,v in oo.items():
            A,b,m,det=build(v['groups'])
            if m is None:continue
            j=tuple(joint(g,m,(F(0),F(0)))[0] for g in v['groups']);bb=bounds(j,b)
            precision.append({'scope':k,'country':v['country'],'decimal_places':prec,'directed':float(bb[0]),'floor_upper':float(bb[1]),'physical_gate':int(all(r[0]>=0 for r in j))})
    csvfile(ROOT/'results'/'r05_external_cases.csv',cases);csvfile(ROOT/'results'/'r05_nrel_transfer.csv',trans);csvfile(ROOT/'results'/'r05_shuffle_external.csv',shuffle);csvfile(ROOT/'results'/'r05_optimal_precision.csv',precision)
    print('RESULTS',len(cases),len(trans),len(shuffle),len(precision),flush=True)
if __name__=='__main__':main()
