"""Independent pure-Python exact replay; no SciPy, SymPy or optimization."""
from fractions import Fraction as F
from pathlib import Path
from itertools import product
import csv,json,copy
P=Path(__file__).parent
def check(certificates):
    r=list(csv.DictReader((P/'pontius.csv').open()))
    assert len(r)==40 and [int(a['load']) for a in r[:20]]==[int(a['load']) for a in r[20:]]
    for name,c in certificates.items():
        k=c['k'];m=list(map(F,c['mode']));d=list(map(F,c['width']));t=F(c['radius'])
        assert len(m)==k and len(d)==2*k and all(v>=0 for v in d) and t>=0
        xx=[F(int(z['load']),1000000) for z in r[:20]]
        yy=[F(z['deflection']) for z in r[:20]]
        res=[sum(m[j]*a**j for j in range(k))-b for a,b in zip(xx,yy)]
        assert all(sum(a**j*b for a,b in zip(xx,res))==0 for j in range(k))
        rows={};err=[]
        for idx in c['indices']:
            i=idx-1;a=[xx[i]**j for j in range(k)]
            lo,hi=sorted([yy[i],F(r[i+20]['deflection'])])
            vals=[sum(v*w for v,w in zip(a,corner)) for corner in product(*[(m[j]-d[j],m[j]+d[j+k]) for j in range(k)])]
            assert min(vals)>=0
            err.extend([abs(min(vals)-lo),abs(max(vals)-hi)])
            cm=sum(v*w for v,w in zip(a,m))
            for side,coef,b in [('lower',a+[F(0)]*k,cm-lo),('upper',[F(0)]*k+a,hi-cm)]:
                rows[f'{idx}:{side}:contain']=(coef+[-F(1)],b)
                rows[f'{idx}:{side}:reach']=([-v for v in coef]+[-F(1)],-b)
        assert max(err)==t
        for j in range(2*k+1):rows[f'nonnegative:{j}']=([F(-1 if l==j else 0) for l in range(2*k+1)],F(0))
        # Weak duality: each negative multiplier reverses the primal inequality.
        a=[F(0)]*(2*k+1);b=F(0);used=set()
        for ent in c['dual']:
            assert ent['row'] not in used;used.add(ent['row'])
            v=F(ent['value']);assert v<=0
            row,rhs=rows[ent['row']]
            a=[u+v*w for u,w in zip(a,row)];b+=v*rhs
        assert a==[F(0)]*(2*k)+[F(1)] and b==t
    return True
if __name__=='__main__':
    data=json.loads((P/'certificates.json').read_text());assert check(data)
    print('3/3 exact global certificates: normal equations, direct corners, nonnegativity, dual feasibility and gap=0')
    for field in ['radius','width','dual']:
        z=copy.deepcopy(data)
        if field=='radius': z['linear_all']['radius']='0'
        elif field=='width': z['linear_all']['width'][2]='1'
        else:z['linear_all']['dual'][0]['value']='-2'
        try: check(z)
        except AssertionError: print('rejected mutated '+field)
        else:raise AssertionError('mutation accepted')
