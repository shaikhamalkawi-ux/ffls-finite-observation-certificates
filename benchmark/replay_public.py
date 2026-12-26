"""Verify the complete public R09 mathematical evidence without SciPy or private files."""
import argparse,base64,gzip,hashlib,json,sys
from pathlib import Path
from fractions import Fraction as F
from verify import check,check_cardinality
P=Path(__file__).resolve().parent
def run(extract=None):
    if not __debug__:raise RuntimeError("Verification requires assertions; do not use -O.")
    src=P/'public_sandia';manifest=json.loads((src/'manifest.json').read_text())
    seen=[];nodes=0
    if extract:extract.mkdir(parents=True,exist_ok=True)
    for v in manifest['files']:
        chunks=[]
        for ch in v['chunks']:
            if Path(ch['path']).name!=ch['path']:raise ValueError("Invalid chunk path")
            b=base64.b64decode((src/ch['path']).read_bytes().strip(),validate=True)
            assert len(b)==ch['bytes'] and hashlib.sha256(b).hexdigest()==ch['sha256']
            chunks.append(b)
        raw=b''.join(chunks)
        assert len(raw)==v['bytes'] and hashlib.sha256(raw).hexdigest()==v['sha256']
        d=json.loads(gzip.decompress(raw));assert len(d)==v['records']
        for x in d:
            r=dict(status=x['status'],upper=x['upper'],lower=x.get('lower',x['upper']),width=x['width'],nodes=len(x['proof']),proof=[dict(n,**{'lambda':n['lambda_']}) for n in x['proof']])
            assert check(dict(families=x['families'],result=r))==F(x['upper'])
            nodes+=r['nodes'];seen.append((v['name'],x['scope'],x['model'],x['response'],x['support']))
        if extract:
            if Path(v['name']).name!=v['name']:raise ValueError("Invalid archive name")
            (extract/v['name']).write_bytes(raw)
    assert len(seen)==len(set(seen))==56 and nodes==348
    synt=json.loads((P/'certified_cases.json').read_text())
    for x in synt:check(x);check_cardinality(x)
    assert len(synt)==70
    print(f'PASS: {len(synt)} synthetic + {len(seen)} frozen Sandia = {len(synt)+len(seen)} exact certificates; {nodes} Sandia proof nodes.')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--extract',type=Path);a=p.parse_args();run(a.extract)
