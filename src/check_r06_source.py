"""Separate source checks: CSV standard parser, exact scalar products and new-panel independent bins."""
import csv,zipfile,io,statistics,collections,math
from fractions import Fraction as F
from pathlib import Path
from scipy.io import loadmat
from r06_mendeley import SOURCE
from r06_global import read
def main():
    mod={d['module']:d for d in read('r06_mendeley_module_audit.csv')}
    sweep=collections.defaultdict(list)
    for d in read('r06_mendeley_sweeps.csv'):sweep[d['module']].append(d)
    samples=0
    with zipfile.ZipFile(SOURCE) as z:
        for n in z.namelist():
            if n.endswith('.mat'):
                k=Path(n).stem;d=loadmat(io.BytesIO(z.read(n)),simplify_cells=True);r=mod[k]
                vals=[F(str(float(v)))*F(str(float(i))) for v,i in zip(d['V'],d['I']) if v>=0 and i>=0]
                assert len(d['V'])==int(r['processed_points'])
                assert abs(float(max(vals))-float(r['processed_sample_Pmax_W']))<1e-9
                assert F(str(d['Pmax']))==F(r['source_Pmax_W'])
                assert F(str(d['G']))==F(r['G_W_m2']) and F(str(d['T']))==F(r['T_C'])
            elif n.endswith('.csv'):
                k='ERDM_'+Path(n).parent.name if Path(n).parent.name.startswith('P') else 'Restarsolar_RT010P'
                r=mod[k];multi=bad=0;bins=[collections.defaultdict(lambda:[[],[]]) for _ in sweep[k]]
                with io.TextIOWrapper(z.open(n),encoding='latin1') as fp:
                    reader=csv.reader(fp,delimiter=';');next(reader)
                    for idx,row in enumerate(reader):
                        multi+=row[1].count('.')>1
                        try:i=float(row[0])
                        except ValueError:bad+=1;continue
                        if k.startswith('Restarsolar'):
                            v=float(row[1])
                            for j,s in enumerate(sweep[k]):
                                if int(s['start'])<=idx<int(s['end']) and i>=0 and v>=0:
                                    b=bins[j][math.floor(v*10+1e-9)];b[0].append(v);b[1].append(i)
                        samples+=1
                    assert idx+1==1000000 and multi==int(r['multi_dot_voltage_tokens']) and bad==int(r['raw_unparsed_current_tokens'])
                if k.startswith('Restarsolar'):
                    for j,b in enumerate(bins):
                        p=max(statistics.median(v)*statistics.median(i) for v,i in b.values() if len(v)>=20)
                        assert abs(p-float(sweep[k][j]['binned_Pmax_W']))<1e-9
                print(k,'rows verified',idx+1,'multi-dot',multi,'bad current',bad,flush=True)
    print('Independent source replay: 8 processed arrays, 8 million CSV records, 3 new-panel bins; parsed currents',samples)
if __name__=='__main__':main()
