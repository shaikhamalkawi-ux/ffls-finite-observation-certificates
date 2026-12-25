from r05_external import *
from r04_metrology_sensitivity import screened
from r04_joint_support import floor
def main():
    sw,*_=load_swiss(ROOT/'data'/SWISS_FILE);mx=load_mexico(ROOT/'data'/'med.csv')
    for g,k in [(sw,6),(mx,7)]:
        keys=sorted(g);g['train_pool']=[sum((g[x][i] for x in keys[:k]),[]) for i in range(2)]
    datas={'Switzerland':sw,'Mexico':mx};out=[];mm=[]
    # Test all scopes, two variants. No refit after shuffled pairings.
    for r in csv.DictReader((ROOT/'results'/'r04_joint_cases.csv').open()):
        g=datas[r['site']][r['scope']];m=tuple(F(s) for s in json.loads(r['m']));h=tuple(F(s) for s in json.loads(r['h']))
        out.extend(shuffle_stats(r['site'],r['scope'],g,m,h,r['variant']))
        if r['variant']=='crisp':
            mm.append({'site':r['site'],'scope':r['scope'],'n':sum(map(len,g)),**min_summary(constrained_minimax(sum(g,[])))})
            print(r['site'],r['scope'], 'nonnegative',mm[-1]['physical_radius'],flush=True)
    csvfile(ROOT/'results'/'r05_shuffle_r04.csv',out);csvfile(ROOT/'results'/'r05_physical_minimax_r04.csv',mm)
    # exact R04 sensitivity rerun; preserve older results, compare separately
    sc,q,reject=screened(ROOT/'data'/SWISS_FILE);keys=sorted(sc);hh,_=floor(sc,keys[:6]);gg=[sum((sc[k][j] for k in keys[:6]),[]) for j in range(2)]
    assert q['product_violation']==6 and q['retained']==26097
    aa,b,m,det=build(gg)
    r={'qc':dict(q),'training_n':sum(map(len,gg)),'h':hh,'m':m,'free_and_nonnegative':min_summary(constrained_minimax(sum(gg,[]))),'crisp':classify(gg,m,(F(0),F(0))),'spread':classify(gg,m,hh)}
    (ROOT/'results'/'r05_metrology_sensitivity.json').write_text(json.dumps(json.loads(dump(r)),indent=2))
    print('R04 comparison complete',len(out),len(mm),flush=True)
if __name__=='__main__':main()
