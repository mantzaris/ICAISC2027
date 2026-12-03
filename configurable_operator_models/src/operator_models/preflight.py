"""Read-only source/model checks and a bounded, train-period vocabulary query."""
from __future__ import annotations

import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import time

import requests

from .common import digest, evidence_root, now, write_json

SOURCES = {
    "conference": "https://icaisc.eu/",
    "controllable": "https://arxiv.org/html/2605.11519v2",
    "tree_supervision": "https://arxiv.org/html/2610.39775v1",
    "behavioral_coherence": "https://arxiv.org/abs/2509.03736v3",
    "human_proxy_limits": "https://arxiv.org/abs/2601.17087v2",
    "rkd": "https://arxiv.org/pdf/1904.05068",
    "rkd_author_code": "https://raw.githubusercontent.com/lenscloth/RKD/master/metric/loss.py",
    "sobolev": "https://papers.nips.cc/paper_files/paper/2017/file/758a06618c69880a6cee5314ee42d52f-Paper.pdf",
    "flooding": "https://repository.library.noaa.gov/view/noaa/57721",
    "technician": "https://pubsonline.informs.org/doi/10.1287/trsc.2024.0844",
    "reporting_bias": "https://cs.nyu.edu/~neill/papers/AOAS2003.pdf",
    "catch_basins": "https://portal.311.nyc.gov/article/?kanumber=KA-01084",
    "fallen_trees": "https://portal.311.nyc.gov/article/?kanumber=KA-02138",
    "noaa": "https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily",
    "storage": "https://docs.runpod.io/pods/storage/types",
}


def get(url, **kwargs):
    for attempt in range(3):
        try:
            response = requests.get(url, timeout=60, **kwargs)
            if response.status_code not in (429, 500, 502, 503, 504):
                return response
        except requests.RequestException:
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)
    return response


def run(config, output):
    root = evidence_root()
    directory = root / "preflight"
    directory.mkdir(exist_ok=True)
    report = {"schema_version": 1, "time": now(), "test_accessed": False,
              "python": platform.python_version(), "packages": {}, "sources": {}, "models": {}}
    for package in ("torch", "transformers", "vllm", "numpy", "scipy", "scikit-learn",
                    "huggingface-hub", "requests", "matplotlib", "pytest"):
        try:
            report["packages"][package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            report["packages"][package] = None
    for name, command in {
        "gpu": ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
        "workspace_mount": ["findmnt", "-T", "/workspace", "-o", "TARGET,FSTYPE"],
        "disk": ["df", "-h", "/workspace"],
    }.items():
        report[name] = subprocess.run(command, capture_output=True, text=True).stdout.strip()
    report["storage_durable"] = False  # Overlay has no independent lifetime; external mirror required.
    for key, url in SOURCES.items():
        try:
            response = get(url)
            path = directory / (key + (".pdf" if "application/pdf" in response.headers.get("content-type", "") else ".txt"))
            path.write_bytes(response.content)
            report["sources"][key] = dict(url=url, final_url=response.url, status=response.status_code,
                                           sha256=digest(response.content), bytes=len(response.content))
        except requests.RequestException as exc:
            report["sources"][key] = dict(url=url, error=str(exc))
        write_json(directory / "progress.json", report)
        print(json.dumps({"checked": key, **report["sources"][key]}), flush=True)
    for role, model_id in config["models"].items():
        response = get("https://huggingface.co/api/models/" + model_id)
        item = {"id": model_id, "http_status": response.status_code}
        if response.ok:
            metadata = response.json()
            write_json(directory / (role + "_metadata.json"), metadata)
            item.update(revision=metadata.get("sha"), gated=metadata.get("gated"),
                        license=metadata.get("cardData", {}).get("license"),
                        library=metadata.get("library_name"))
            for filename in ("config.json", "tokenizer_config.json", "README.md"):
                r = get(f"https://huggingface.co/{model_id}/resolve/{item['revision']}/{filename}")
                (directory / f"{role}_{filename}").write_bytes(r.content)
                item[filename] = {"status": r.status_code, "sha256": digest(r.content)}
        report["models"][role] = item
    dataset = config["data"]["dataset"]
    response = get(f"https://data.cityofnewyork.us/api/views/{dataset}.json")
    response.raise_for_status()
    metadata = response.json()
    write_json(directory / "nyc_metadata.json", metadata)
    report["data_fields"] = {c["fieldName"]: c["dataTypeName"] for c in metadata["columns"]}
    missing = set(config["data"]["fields"]) - set(report["data_fields"])
    if missing:
        raise RuntimeError(f"Missing required NYC fields: {missing}")
    params = {"$select": "complaint_type,count(*) as n",
              "$where": "created_date >= '2026-04-01T00:00:00' AND created_date < '2026-07-01T00:00:00'",
              "$group": "complaint_type", "$order": "n DESC", "$limit": 1000}
    response = get(f"https://data.cityofnewyork.us/resource/{dataset}.json", params=params)
    response.raise_for_status()
    report["training_vocabulary_query"] = response.url
    report["training_vocabulary"] = response.json()
    write_json(directory / "summary.json", report)
    write_json(output, report)
    print(json.dumps(report, indent=2), flush=True)
