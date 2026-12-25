"""Verify two additional source archives and report acquisition constraints."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def main():
    sources=json.loads((ROOT/'source_evidence/R05_SOURCE_PUBLIC.json').read_text())['sources']
    for s in sources:
        if s.get('prior_R04') or 'sha256' not in s:continue
        p=ROOT/s['local']
        if not p.is_file():
            raise FileNotFoundError(f"Retrieve source {s['name']} from {s.get('download') or s.get('manual_url')} or authorized archive; save as {p}.")
        actual=hashlib.sha256(p.read_bytes()).hexdigest()
        assert actual==s['sha256'],(s['name'],actual)
        print(s['name'],p.stat().st_size,actual,'verified')
if __name__=='__main__':main()
