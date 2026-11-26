"""Small read-only public data availability probes; no held-out outcome analysis."""
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/raw/feasibility"
OUT.mkdir(parents=True, exist_ok=True)
URLS = {
    "usgs": "https://waterservices.usgs.gov/nwis/iv/?format=json&sites=05464500&startDT=2023-06-01&endDT=2023-06-03&parameterCd=00060",
    "noaa": "https://www.ncei.noaa.gov/data/global-hourly/access/2023/72546014933.csv",
    "afd": "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=AFDDMX&fmt=text&sdate=2023-06-01&edate=2023-06-03&limit=9999",
    "asos": "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=DSM&data=tmpf&data=dwpf&data=mslp&data=p01i&year1=2023&month1=6&day1=1&year2=2023&month2=6&day2=3&tz=Etc%2FUTC&format=onlycomma&latlon=no&elev=no&missing=M&trace=T&direct=no&report_type=3",
}
records = []
for name, url in URLS.items():
    try:
        with urlopen(Request(url, headers={"User-Agent": "ICAISC2027-research/0.1"}), timeout=90) as response:
            data = response.read()
            record = {"name": name, "url": url, "status": response.status,
                      "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                      "preview": data[:140].decode(errors="replace")}
        (OUT / (name + ".txt")).write_bytes(data)
    except Exception as exc:
        record = {"name": name, "url": url, "error": str(exc)}
    records.append(record)
    print(json.dumps(record), flush=True)
(ROOT / "runtime/data_feasibility.json").write_text(json.dumps(records, indent=2) + "\n")
