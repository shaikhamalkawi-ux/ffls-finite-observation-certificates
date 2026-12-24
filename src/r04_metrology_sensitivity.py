"""Post-primary diagnostic: only physical consistency screen Pm<=Voc*Isc."""
from r04_joint_support import *
def screened(path):
    raw=zipfile.ZipFile(path);out=defaultdict(lambda:[[],[]]);qc=Counter();rejected=[]
    for fn in sorted(n for n in raw.namelist() if n.startswith('IEA_')):
        mon=fn.removeprefix('IEA_Task13_').removesuffix('.csv').replace('_','-')
        for r in csv.DictReader(io.StringIO(raw.read(fn).decode('utf-8-sig')),delimiter=';',skipinitialspace=True):
            r={k.strip():v.strip() for k,v in r.items()}
            hour=int(r['Time'].split(':')[0])
            if not 8<=hour<16:continue
            try:p,T,G=map(F,(r['Pm'],r['Tbom'],r['Gpoa']))
            except (ValueError,ZeroDivisionError):continue
            if G<100 or p<0:continue
            qc['primary']+=1
            try:V,I=map(F,(r['Voc'],r['Isc']))
            except (ValueError,ZeroDivisionError):qc['missing_electrical']+=1;continue
            if V<0 or I<0:qc['negative_electrical']+=1;continue
            if p>V*I:
                qc['product_violation']+=1;rejected.append((mon,p-V*I));continue
            u=G/1000; v=u*(T-25)/10;out[mon][int(hour>=12)].append((u,v,p));qc['retained']+=1
    return dict(out),qc,rejected
def main():
    data,q,reject=screened(ROOT/'data'/SWISS_FILE);keys=sorted(data); train=keys[:6]; test=keys[6:]
    assert q['primary']==26103 and q['product_violation']==6 and q['retained']==26097
    h,_=floor(data,train);pool=[sum((data[k][j] for k in train),[]) for j in range(2)]
    A,b,m,det=build(pool);c=matvec(A,box(m,h));j=tuple(joint(g,m,h)[0] for g in pool)
    mm=minimax(sum(pool,[]));assert mm['status']=='exact'
    O=ols(sum(pool,[]));pred_pool=metrics(sum((joint(g,m,h)[1] for g in pool),[]))
    jc,jb=bounds(c,b),bounds(j,b)
    info={'status':'outcome_triggered_sensitivity_not_primary','qc':dict(q),
          'affected_month_counts':dict(Counter(k for k,v in reject)),
          'training_n':sum(map(len,pool)),'heldout_n':sum(sum(map(len,data[k])) for k in test),
          'h':h,'m':m,'cart_bounds':jc,'joint_bounds':jb,'cart_gate':all(x[0]>=0 for x in c),'joint_gate':all(x[0]>=0 for x in j),
          'minimax_radius':mm['radius'],'minimax_certificate':mm,'training_spread_metrics':pred_pool}
    results=[]
    for key in test:
        for typ,coef,flo in [('modal_crisp',m,(F(0),F(0))),('modal_spread',m,h),('ols',O,(F(0),F(0))),('minimax',mm['x'],(F(0),F(0)))]:
            row=metrics(sum((joint(g,coef,flo)[1] for g in data[key]),[]))
            results.append({'scope':key,'model':typ,**row})
    (ROOT/'results'/'r04_metrology_sensitivity.json').write_text(json.dumps(json.loads(dump(info)),indent=2))
    csvfile(ROOT/'results'/'r04_metrology_transfer.csv',results)
    print('SENSITIVITY',q,'radius',float(mm['radius']),'joint bounds',*[float(x) for x in jb],'cart bounds',*[float(x) for x in jc])
if __name__=='__main__':main()
