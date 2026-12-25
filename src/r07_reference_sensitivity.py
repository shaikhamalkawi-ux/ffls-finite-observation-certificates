"""Post-audit sensitivity: use full-trace sample peak for reference, not primary."""
import pandas as pd,json,gzip
from decimal import Decimal,ROUND_HALF_EVEN
from fractions import Fraction as F
from r07_ffls import construct,carte,bounds_direct,maxerror,ROOT
from r04_joint_support import build
from r05_faces import constraints
from r06_global import exact_global,enc
R=ROOT/'results'
def main():
    d=pd.read_csv(R/'r07_sandia_private_eligible.csv',dtype={'raw_exact_W':str,'reference_exact_W':str,'reported_exact_W':str})
    change=(d.ref_p_full-d.ref_p_raw)>1e-8
    out=[];proofs=[]
    print('affected eligible',int(change.sum()),'modules',d[change].module.nunique(),flush=True)
    # full trace sensitivity in eligible reference only. No target outcome selection.
    d.loc[change,'reference_exact_W']=d.loc[change,'ref_p_full'].map(lambda x:str(Decimal(str(x)).quantize(Decimal('.001'),rounding=ROUND_HALF_EVEN)))
    base=pd.read_csv(R/'r07_exact_cases.csv')
    for model in ('ratio','reference_W'):
        unit=1 if model=='ratio' else 100
        for response in ('raw','reported'):
            gg=construct(d,model,response); m=build(gg)[2]
            for support in ('paired','Cartesian'):
                g=gg if support=='paired' else carte(gg)
                fam,_=constraints(g,m,(F(0),F(0)))
                r=exact_global(fam,max_nodes=400,max_seconds=12)
                assert maxerror(bounds_direct(g,m,r['width']))==r['upper']
                prior=base[(base.scope=='all_retrospective')&(base.model==model)&(base.response==response)&(base.support==support)].iloc[0]
                rec=dict(model=model,response=response,support=support,primary=float(prior.upper_float),alternate=float(r['upper']*unit),signed_change=float(r['upper']*unit)-float(prior.upper_float),status=r['status'],nodes=r['nodes'],unit=prior.unit,affected_curves=int(change.sum()))
                out.append(rec);proofs.append(dict(scope='all_retrospective',model=model,response=response,support=support,families=enc(fam),upper=str(r['upper']),lower=str(r['lower']),width=enc(r['width']),status=r['status'],proof=enc(r['proof']),mode=enc(m),unit_multiplier=unit))
                print(rec,flush=True)
    pd.DataFrame(out).to_csv(R/'r07_reference_sensitivity.csv',index=False)
    with gzip.open(R/'r07_reference_sensitivity_proofs.json.gz','wt') as f:json.dump(proofs,f,separators=(',',':'))
if __name__=='__main__':main()
