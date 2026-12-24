"""Independent readback: rational replay of all stored bounds, hull inclusion and minimax dual witness."""
import csv,json,zipfile, hashlib
from fractions import Fraction as F
from pathlib import Path
from collections import defaultdict,Counter
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
def read(f):return list(csv.DictReader((ROOT/'results'/f).open()))
def rec(x):return tuple(rec(y) for y in x) if isinstance(x,list) else F(x)
def q(x):return rec(json.loads(x))
def dot2(a,b):return sum((x*y for x,y in zip(a,b)),F(0))
def s(x):return sum(x,F(0))
def main():
    z=zipfile.ZipFile(ROOT/'data'/'Switzerland_Task13_2018_07_to_2019_06_VERIFIED.zip'); sw=defaultdict(lambda:[[],[]])
    # Independent parser via pandas dtype strings, rather than the primary CSV routine.
    for n in sorted(z.namelist()):
        if not n.startswith('IEA_'):continue
        df=pd.read_csv(z.open(n),sep=';',skipinitialspace=True,dtype=str);mon=n[11:-4].replace('_','-')
        # derive from date to avoid dependence on filename slicing
        for P,T,G,dt,t in zip(df.Pm,df.Tbom,df.Gpoa,df.Date,df.Time):
            if pd.isna(P) or pd.isna(T) or pd.isna(G):continue
            h=int(t[:2]); p,g,temp=F(P),F(G),F(T)
            if not 8<=h<16 or g<100 or p<0:continue
            key=dt[-4:]+'-'+dt[3:5];u=g/1000;sw[key][int(h>=12)].append((u,u*(temp-25)/10,p))
    df=pd.read_csv(ROOT/'data'/'med.csv',dtype=str,skipinitialspace=True); df=df.sort_values(['dd','hh','mm'], key=lambda c:c.astype(int));mex=defaultdict(lambda:[[],[]])
    for _,r in df.iterrows():
        d,h=int(r.dd),int(r.hh);L,T,p=F(r.luxes),F(r.temp),F(r.power)
        if 15<=d<=27 and 8<=h<16 and L>=1000:
            u=L/10000;mex[str(d)][int(h>=12)].append((u,u*(T-20)/10,p))
    for d,k in [(sw,6),(mex,7)]:
        keys=sorted(d);d['train_pool']=[sum((d[x][i] for x in keys[:k]),[]) for i in range(2)]
    d={'Switzerland':sw,'Mexico':mex};cnt=Counter()
    for row in read('r04_joint_cases.csv'):
        gs=d[row['site']][row['scope']];m=q(row['m']);h=q(row['h']);b=q(row['b']);A=q(row['A']);assert list(map(len,gs))==[int(row['n1']),int(row['n2'])]
        j=[];c=[];gaps=[]
        for g,ob,aco in zip(gs,b,A):
            yy=[r[2] for r in g]; assert (min(yy),s(yy)/len(yy),max(yy))==ob
            # enumerate unknown-box corners and actual paired coefficient rows.
            corners=[(m[0]+i*h[0],m[1]+k*h[1]) for i in [-1,1] for k in [-1,1]]
            L=[];U=[]
            for u,v,p in g:
                pred=[u*x+v*y for x,y in corners];L.append(min(pred));U.append(max(pred))
                gaps.append(max(F(0),min(pred)-p,p-max(pred)))
            mid=s([u*m[0]+v*m[1] for u,v,p in g])/len(g)
            assert mid==ob[1]
            j.append((min(L),mid,max(U)))
            # independently enumerate all four coefficient rectangle corners × four unknown corners.
            v=[u*x+w*y for u in [aco[0][0],aco[0][2]] for w in [aco[1][0],aco[1][2]] for x,y in corners]
            c.append((min(v),mid,max(v)))
        assert tuple(j)==q(row['joint']) and tuple(c)==q(row['cart'])
        assert max(gaps)==F(row['exact_max_gap'])
        for name,y in [('joint',j),('cart',c)]:
            obnd=max([F(0)]+[bb[0]-aa[0] for aa,bb in zip(y,b)]+[aa[2]-bb[2] for aa,bb in zip(y,b)])
            ubnd=max(abs(aa[i]-bb[i]) for aa,bb in zip(y,b) for i in [0,2])
            assert obnd==F(row[name+'_lo_exact']) and ubnd==F(row[name+'_hi_exact'])
            assert int(all(aa[0]>=0 for aa in y))==int(row[name+'_gate'])
        cnt['bound_and_gate_replays']+=1;cnt['row_corner_replays']+=len(gaps)
        if row['variant']=='crisp':
            assert F(row['cart_lo_exact'])>0 and row['original_cart_status']=='infeasible'
            cnt['cart_infeasibility_analytic']+=1
    for row in read('r04_minimax.csv'):
        assert row['status']=='exact';rr=sum(d[row['site']][row['scope']],[]);x=q(row['x']);delta=F(row['radius']);du=q(row['dual']);basis=list(map(int,json.loads(row['basis'])))
        assert delta>=0 and len(rr)==int(row['n']);assert max(abs(u*x[0]+v*x[1]-p) for u,v,p in rr)==delta
        aa=[];bb=[]
        for i in basis:
            if i==2*len(rr):a=(F(0),F(0),F(-1));b=F(0)
            else:
                sign=1 if i<len(rr) else -1;u,v,p=rr[i%len(rr)];a=(sign*u,sign*v,F(-1));b=sign*p
            aa.append(a);bb.append(b);assert dot2(a,(*x,delta))==b,(row['site'],row['scope'],i)
        assert all(y<=0 for y in du) and tuple(s([a[j]*v for a,v in zip(aa,du)]) for j in range(3))==(0,0,1) and dot2(bb,du)==delta
        cnt['minimax_global_certificates']+=1
    for row in read('r04_transfer.csv'):
        rr=sum(d[row['site']][row['scope']],[]);m=q(row['m']);h=q(row['h'])
        gaps=[];errors=[]
        for u,v,p in rr:
            res=abs(u*m[0]+v*m[1]-p);errors.append(res);gaps.append(max(F(0),res-abs(u)*h[0]-abs(v)*h[1]))
        assert max(gaps)==F(row['exact_max_gap']);assert len(rr)==int(row['n'])
        assert math_isclose(float(s(errors)/len(rr)),float(row['mae']))
        for e in [0,1,5,10]:assert sum(g<=e for g in gaps)==int(row['cover'+str(e)])
        cnt['transfer_replays']+=1
    print(dict(cnt))
def math_isclose(a,b):return abs(a-b)<=1e-10*max(1,abs(a),abs(b))
if __name__=='__main__':main()
