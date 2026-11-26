"""Acquire public observations and native reports; parsing only, no test scoring."""
import concurrent.futures
import datetime as dt
import hashlib
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
RAW.mkdir(parents=True, exist_ok=True)
GAUGES = ["05464500", "05464000", "05465500", "05454500", "05474000", "05471500"]
STATIONS = ["CID", "ALO", "IOW", "BRL"]
YEARS = list(range(2021, 2026))

def jobs():
    for year in YEARS:
        for gauge in GAUGES:
            query = urlencode({"format":"json", "sites":gauge,
                               "startDT":f"{year}-01-01", "endDT":f"{year}-12-31",
                               "parameterCd":"00060", "siteStatus":"all"})
            yield f"usgs/{gauge}_{year}.json", "https://waterservices.usgs.gov/nwis/iv/?" + query, "usgs"
        for station in STATIONS:
            params = {"station":station, "data":["tmpf","dwpf","mslp","p01i"],
                      "year1":year,"month1":1,"day1":1,
                      "year2":year+1,"month2":1,"day2":1,
                      "tz":"Etc/UTC","format":"onlycomma","latlon":"no","elev":"no",
                      "missing":"M","trace":"T","direct":"no","report_type":3}
            yield f"asos/{station}_{year}.csv", "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?" + urlencode(params,doseq=True), "asos"
        for pil in ("AFDDMX", "AFDDVN", "FLSDVN"):
            for month in range(1,13):
                end = dt.date(year+int(month==12), month%12+1, 1)
                params = {"pil":pil,"fmt":"zip","sdate":f"{year}-{month:02d}-01",
                          "edate":str(end),"limit":9999}
                yield f"reports/{pil}_{year}_{month:02d}.zip", "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?" + urlencode(params), "afd"

def fetch(job):
    name,url,kind = job
    path = RAW/name
    path.parent.mkdir(parents=True,exist_ok=True)
    record = {"path":name,"url":url,"kind":kind}
    for attempt in range(3):
        try:
            if path.exists():
                data=path.read_bytes()
            else:
                with urlopen(Request(url, headers={"User-Agent":"ICAISC2027-research/0.1"}), timeout=180) as response:
                    data=response.read()
            valid = ((kind=="usgs" and data.lstrip().startswith(b"{"))
                     or (kind=="asos" and data.startswith(b"station,valid"))
                     or (kind=="afd" and data.startswith(b"PK")))
            if not valid:
                raise ValueError("Response is not the requested dataset format")
            if not path.exists():
                temp=path.with_suffix(path.suffix+".partial")
                temp.write_bytes(data); temp.replace(path)
            record.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                          retrieved_utc=dt.datetime.fromtimestamp(path.stat().st_mtime,dt.timezone.utc).isoformat(),
                          verified_utc=dt.datetime.now(dt.timezone.utc).isoformat(),status="ok")
            return record
        except Exception as exc:
            record["error"]=str(exc)
            if attempt<2:
                time.sleep(2+attempt*4)
    record["status"]="failed"
    return record

if __name__=="__main__":
    records=[]
    frozen=(ROOT/"protocol.json").exists()
    manifest_path=ROOT/"runtime/data_manifest.json"
    expected={r["path"]:r["sha256"] for r in json.loads(manifest_path.read_text())} if frozen else {}
    supplement=ROOT/"runtime/source_inventory_supplement.json"
    if frozen and supplement.exists():
        supplemental=json.loads(supplement.read_text())
        if supplemental["frozen_manifest_sha256"]!=hashlib.sha256(manifest_path.read_bytes()).hexdigest():
            raise ValueError("Supplemental source inventory names a different frozen manifest")
        for record in supplemental["records"]:
            if record["path"] in expected and expected[record["path"]]!=record["sha256"]:
                raise ValueError("Supplemental source inventory conflicts with the frozen manifest")
            expected[record["path"]]=record["sha256"]
    output_path=ROOT/".runtime/retrieval_manifest.json" if frozen else manifest_path
    output_path.parent.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for record in pool.map(fetch,jobs()):
            records.append(record)
            print(json.dumps({k:v for k,v in record.items() if k!="url"}),flush=True)
            output_path.write_text(json.dumps(records,indent=2)+"\n")
    print("FINISHED",len(records),sum(r["status"]=="ok" for r in records),flush=True)
    if frozen and any(r.get("sha256")!=expected.get(r["path"]) for r in records):
        raise SystemExit("Downloaded bytes differ from the frozen inventory; use the retained original data archive for exact reproduction. The frozen manifest was preserved.")
