"""Acquire pinned monthly source bytes, refusing altered downloads; no data fabrication.
Use --local /path/to/official-monthly-files for already downloaded original CSVs."""
import argparse,hashlib,json,urllib.request,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--local',type=Path)
args=parser.parse_args()
m=json.loads((ROOT/'source_evidence'/'R04_SWISS_SOURCE_MANIFEST.json').read_text())
out=ROOT/'data'/'Switzerland_Task13_2018_07_to_2019_06_VERIFIED.zip'
out.parent.mkdir(exist_ok=True);tmp=out.with_suffix('.tmp')
if out.exists():
    with zipfile.ZipFile(out) as z:
        assert all(hashlib.sha256(z.read(q['file'])).hexdigest()==q['sha256'] for q in m['files'])
    print('Existing verified data archive; left unchanged.')
else:
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for row in m['files']:
                if args.local:body=(args.local/row['file']).read_bytes()
                else:
                    req=urllib.request.Request(row['official_url'],headers={'User-Agent':'Academic reproducibility R04'})
                    with urllib.request.urlopen(req,timeout=60) as r:body=r.read()
                if hashlib.sha256(body).hexdigest()!=row['sha256']:raise ValueError('Source hash mismatch: '+row['file']+'; retrieve the pinned archival version or report discrepancy.')
                z.writestr(row['file'],body)
        tmp.replace(out);print('12/12 source member hashes verified; repackaged ZIP metadata may differ from historical archive.')
    finally:
        if tmp.exists():tmp.unlink()
