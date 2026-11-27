"""Acquire fresh catchment bytes without inspecting evaluation outcomes."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from runtime import fetch_data
from study.common import ROOT, now, write_json

SITES = ("05421000", "05422000", "05416900", "05418500", "05411850", "05412500")


def jobs():
    for year in (2021, 2022, 2023, 2024, 2025, 2026):
        for site in SITES:
            end = "2026-11-01" if year == 2026 else f"{year}-12-31"
            query = urlencode(dict(format="json", sites=site, startDT=f"{year}-01-01", endDT=end,
                                   parameterCd="00060", siteStatus="all"))
            yield f"usgs/{site}_{year}.json", "https://waterservices.usgs.gov/nwis/iv/?" + query, "usgs"


if __name__ == "__main__":
    fetch_data.RAW = ROOT / "data/raw/repair"
    records = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for record in pool.map(fetch_data.fetch, jobs()):
            records.append(record)
            write_json(ROOT / "repair/data_manifest.json", records)
            print({k: v for k, v in record.items() if k != "url"}, flush=True)
    if any(r["status"] != "ok" for r in records): raise RuntimeError("Incomplete source acquisition")
    write_json(ROOT / "repair/acquisition_complete.json", dict(completed_utc=now(), files=len(records), outcome_parsing=False))
