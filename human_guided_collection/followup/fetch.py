"""Acquire untouched 2026 bytes without parsing or inspecting outcomes."""
import concurrent.futures
import datetime as dt
import json
from urllib.parse import urlencode
from runtime import fetch_data
from study.common import ROOT, now, write_json


def jobs():
    for gauge in fetch_data.GAUGES:
        query = urlencode(dict(format="json", sites=gauge, startDT="2026-01-01",
                               endDT="2026-11-01", parameterCd="00060", siteStatus="all"))
        yield f"usgs/{gauge}_2026.json", "https://waterservices.usgs.gov/nwis/iv/?" + query, "usgs"
    for station in ("CID", "IOW", "BRL"):
        params = dict(station=station, data=["tmpf", "dwpf", "mslp", "p01i"],
                      year1=2026, month1=1, day1=1, year2=2026, month2=11, day2=1,
                      tz="Etc/UTC", format="onlycomma", latlon="no", elev="no",
                      missing="M", trace="T", direct="no", report_type=3)
        yield f"asos/{station}_2026.csv", "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?" + urlencode(params, doseq=True), "asos"
    for pil in ("AFDDVN", "FLSDVN"):
        for month in range(1, 11):
            params = dict(pil=pil, fmt="zip", sdate=f"2026-{month:02d}-01",
                          edate=str(dt.date(2026, month + 1, 1)), limit=9999)
            yield f"reports/{pil}_2026_{month:02d}.zip", "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?" + urlencode(params), "afd"


if __name__ == "__main__":
    fetch_data.RAW = ROOT / "data/raw/followup"
    records = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for record in pool.map(fetch_data.fetch, jobs()):
            records.append(record)
            write_json(ROOT / "followup/data_manifest.json", records)
            print(json.dumps({k: v for k, v in record.items() if k != "url"}), flush=True)
    if any(r["status"] != "ok" for r in records):
        raise RuntimeError("Incomplete acquisition; no evaluation may start")
    write_json(ROOT / "followup/acquisition_complete.json",
               dict(completed_utc=now(), files=len(records), outcome_parsing=False))
