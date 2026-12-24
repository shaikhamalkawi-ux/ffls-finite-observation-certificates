"""Download original independent PV measurements (not included in public repository)."""
import hashlib, urllib.request
from pathlib import Path
from pv_ffls import SHA,BLOB,COMMIT
url=f"https://raw.githubusercontent.com/gmarxcc/On-Site-Environmental-Electrical-Measurements-PV/{COMMIT}/med.csv"
p=Path(__file__).resolve().parents[1]/'data'/'med.csv'
b=p.read_bytes() if p.exists() else urllib.request.urlopen(url,timeout=90).read()
assert hashlib.sha256(b).hexdigest()==SHA
assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==BLOB
p.parent.mkdir(exist_ok=True);p.write_bytes(b)
print('Original PV measurements verified',len(b),SHA)
