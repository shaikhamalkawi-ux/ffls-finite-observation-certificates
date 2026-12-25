"""Eight-panel source audit. Original archive private; only aggregate module/sweep outputs."""
import csv,io,hashlib,zipfile,json,math
from pathlib import Path
import pandas as pd,numpy as np
from scipy.io import loadmat
from fractions import Fraction as F
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'data'/'Mendeley_eight_panels_original.zip'
DIGEST='01394b5ef221ac4c9fabe16a2f65898bd6c7c09987c45b0e007bd92d634150b1'
def write_csv(name,rows):
    with (ROOT/'results'/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def q(x):return F(str(x))
def finite(x):return np.isfinite(x)
def sample_max(v,i):
    ok=np.isfinite(v)&np.isfinite(i)&(v>=0)&(i>=0)
    if not ok.any():raise ValueError('no nonnegative pairs')
    k=np.flatnonzero(ok)[np.argmax(v[ok]*i[ok])]
    # independent fixed-vector loop for processed arrays (small)
    return float(v[k]*i[k]),float(v[k]),float(i[k])
def voltage_parts(s):
    sign=np.where(s.str.startswith('-'),-1,1)
    digits=s.str.replace(r'[^0-9]','',regex=True).str.lstrip('0')
    num=pd.to_numeric(digits.replace('','0'),errors='coerce').to_numpy(float)
    lengths=digits.str.len().to_numpy(int)
    mant=np.divide(num,np.power(10.,np.maximum(0,lengths-1)),out=np.zeros(len(s)),where=np.isfinite(num))
    literal=s.str.match(r'^[+-]?0(?:\.\d+)?$').to_numpy()
    lit=pd.to_numeric(s.where(literal),errors='coerce').to_numpy(float)
    return mant*sign,literal,lit
def decode(mant,literal,lit,ref):
    # nearest additive reference among possible decimal exponents; bounds by exact candidates and tolerance.
    scales=10.**np.arange(-5,2)
    best=np.full(len(ref),np.nan);error=np.full(len(ref),np.inf)
    for x in scales:
        v=mant*x; e=np.abs(v-ref)
        choose=(e<error)&np.isfinite(v)&(v>=0)&(v<=30)
        best[choose]=v[choose];error[choose]=e[choose]
    best[literal]=lit[literal];error[literal]=np.abs(best[literal]-ref[literal])
    return best,error
def binned(v,i):
    ok=np.isfinite(v)&np.isfinite(i)&(v>=0)&(i>=0)
    v=v[ok];i=i[ok]
    # floor bin, medians keep observed pairing at bin resolution; product not mean of power.
    df=pd.DataFrame({'bin':np.floor(v*10+1e-9).astype(int),'v':v,'i':i})
    b=df.groupby('bin').agg(V=('v','median'),I=('i','median'),n=('v','size'))
    b=b[b.n>=20]
    assert len(b)>=30
    p=b.V*b.I;k=p.idxmax()
    return float(p.loc[k]),float(b.V.loc[k]),float(b.I.loc[k]),len(b),float(b.V.min()),float(b.V.max())
def raw_aged(s,i,offset=0):
    mant,literal,lit=voltage_parts(s);plateau=float(np.median(mant[:1000]))*10
    assert 15<plateau<25,plateau
    sweeps=[]
    for k in range(4):
        a=k*250000+5000;b=k*250000+190000
        phase=np.arange(a,b)-k*250000
        ref=np.minimum(plateau,np.maximum(.05,.44+.0001*phase+offset))
        vv,err=decode(mant[a:b],literal[a:b],lit[a:b],ref)
        ok=(err<=.75)&finite(vv)&finite(i[a:b])
        p,vm,im,nb,vmin,vmax=binned(vv[ok],i[a:b][ok])
        raw=sample_max(vv[ok],i[a:b][ok])[0]
        assert vmin<vm<vmax
        sweeps.append(dict(sweep=k+1,start=a,end=b,retained=int(ok.sum()),excluded=int((~ok).sum()),bins=nb,vmin=vmin,vmax=vmax,raw_sample_max_W=raw,binned_Pmax_W=p,binned_Vmpp_V=vm,binned_Impp_A=im))
    return sweeps,plateau
def raw_new(s,i):
    v=pd.to_numeric(s,errors='coerce').to_numpy(float);assert finite(v).all()
    blocks=v[:len(v)//1000*1000].reshape(-1,1000);med=np.median(blocks,axis=1)
    edges=(np.where(np.diff(med)<-10)[0]+1)*1000
    sweeps=[]
    for k,(a,b) in enumerate(zip(edges[:-1],edges[1:])):
        # exclude first and last block to avoid reset transitions (same fixed rule).
        a=int(a+1000);b=int(b-1000)
        p,vm,im,nb,vmin,vmax=binned(v[a:b],i[a:b]);raw=sample_max(v[a:b],i[a:b])[0]
        assert vmin<vm<vmax
        sweeps.append(dict(sweep=k+1,start=a,end=b,retained=b-a,excluded=0,bins=nb,vmin=vmin,vmax=vmax,raw_sample_max_W=raw,binned_Pmax_W=p,binned_Vmpp_V=vm,binned_Impp_A=im))
    assert len(sweeps)>=2,edges
    return sweeps,edges.tolist()
def main():
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest()==DIGEST
    rows=[];sweeps=[];sens=[];names=[]
    with zipfile.ZipFile(SOURCE) as z:
        assert z.testzip() is None
        mats={Path(n).stem:n for n in z.namelist() if n.endswith('.mat')}
        raw={('ERDM_'+Path(n).parent.name if Path(n).parent.name.startswith('P') else 'Restarsolar_RT010P'):n for n in z.namelist() if n.endswith('.csv')}
        assert set(mats)==set(raw) and len(raw)==8
        for key in sorted(mats):
            aged=key.startswith('ERDM');d=loadmat(io.BytesIO(z.read(mats[key])),simplify_cells=True)
            df=pd.read_csv(z.open(raw[key]),sep=';',encoding='latin1',dtype=str,keep_default_na=False)
            i=pd.to_numeric(df.iloc[:,0],errors='coerce').to_numpy(float);s=df.iloc[:,1]
            assert len(i)==1000000
            bad_i=int((~finite(i)).sum())
            # Locale scientific tokens in current are not safely interpretable in amperes; exclude.
            Ts=set(df.iloc[:,2])-{''};Gs=set(df.iloc[:,3])-{''}
            assert len(Ts)==len(Gs)==1
            G,T=q(d['G']),q(d['T']);assert G==q(next(iter(Gs))) and T==q(next(iter(Ts)))
            pv=np.array(d['V'],float);pi=np.array(d['I'],float);assert len(pv)==len(pi) and finite(pv).all() and finite(pi).all()
            p,vm,im=sample_max(pv,pi)
            assert abs(p-max(float(a)*float(b) for a,b in zip(pv,pi) if a>=0 and b>=0))<1e-10
            reported=q(d['Pmax']);Pprod=q(d['Vmpp'])*q(d['Impp']);bound=q(d['Voc'])*q(d['Isc'])
            ss,anchor=(raw_aged(s,i) if aged else raw_new(s,i))
            mids=[x['binned_Pmax_W'] for x in ss]
            med=float(np.median(mids))
            for x in ss:sweeps.append(dict(module=key,**x))
            if aged:
                for off in [-.5,.5]:
                    ss2,_=raw_aged(s,i,off)
                    for x in ss2:sens.append(dict(module=key,offset_V=off,sweep=x['sweep'],binned_Pmax_W=x['binned_Pmax_W'],excluded=x['excluded']))
            rows.append(dict(module=key,cohort='aged_ERDM' if aged else 'new_Restarsolar',raw_name=Path(raw[key]).name,raw_rows=len(i),raw_unparsed_current_tokens=bad_i,multi_dot_voltage_tokens=int(s.str.count(r'\.').gt(1).sum()),processed_points=len(pv),G_W_m2=str(G),T_C=str(T),source_Pmax_W=str(reported),processed_sample_Pmax_W=p,processed_sample_Vmpp_V=vm,processed_sample_Impp_A=im,source_Vmpp=str(q(d['Vmpp'])),source_Impp=str(q(d['Impp'])),source_Voc=str(q(d['Voc'])),source_Isc=str(q(d['Isc'])),reported_mpp_product_W=str(Pprod),reported_product_gap_W=str(reported-Pprod),endpoint_product_W=str(bound),reported_endpoint_slack_W=str(bound-reported),processed_sample_endpoint_slack_W=float(bound)-p,processed_sample_minus_reported_W=p-float(reported),raw_binned_median_W=med,raw_binned_min_W=min(mids),raw_binned_max_W=max(mids),raw_point_max_W=max(x['raw_sample_max_W'] for x in ss),raw_binned_minus_reported_W=med-float(reported),complete_sweeps=len(ss),raw_retained=sum(x['retained'] for x in ss),raw_decoder_excluded=sum(x['excluded'] for x in ss),anchor_info=json.dumps(anchor)))
            print(key,'raw',med,'processed',p,'reported',float(reported),'sweeps',len(ss),'exclusions',rows[-1]['raw_decoder_excluded'],flush=True)
    write_csv('r06_mendeley_module_audit.csv',rows);write_csv('r06_mendeley_sweeps.csv',sweeps);write_csv('r06_mendeley_decode_sensitivity.csv',sens)
if __name__=='__main__':main()
