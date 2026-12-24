"""Fetch the pinned public source, then validate byte and Git blob SHA."""
from pathlib import Path
from urllib.request import urlopen
from hashlib import sha256,sha1
R=Path(__file__).resolve().parents[1]
url="https://raw.githubusercontent.com/DESL-EPFL/Level-3-EV-charging-dataset/680bc3bb751f86a47db32a5641f09dcfa079caae/Session_data.xlsx"
expected="b886943bf86520f24f5a53870886c4c43709d265cbebdd65e1345321e22cc192"
dest=R/"data"/"Session_data.xlsx";dest.parent.mkdir(exist_ok=True)
if dest.exists():raw=dest.read_bytes()
else:
    with urlopen(url,timeout=60) as response:raw=response.read()
if sha256(raw).hexdigest()!=expected or sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()!="fbbb7f41a8a693f2be4e21cdbd5bd46f4c6f078f":
    raise ValueError("Source checksum mismatch; do not run audit")
if not dest.exists():dest.write_bytes(raw)
print(dest.name, len(raw), expected)
