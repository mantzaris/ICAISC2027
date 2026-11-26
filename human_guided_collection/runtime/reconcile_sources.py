"""Verify original bytes, preserving the frozen manifest and download history.

The frozen processed benchmark includes flood reports. The separately frozen
raw-file manifest retained the initial 170 entries; recover the additional 60
from the pre-freeze download log without rewriting that frozen resource.
"""
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.fetch_data import jobs


def checksum(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def write(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, indent=2) + "\n")
    temporary.replace(path)


def main():
    protocol = json.loads((ROOT / "protocol.json").read_text())
    frozen_path = ROOT / "runtime/data_manifest.json"
    frozen_hash = checksum(frozen_path)
    assert frozen_hash == protocol["resource_hashes"]["runtime/data_manifest.json"]
    original = json.loads(frozen_path.read_text())
    original_by_path = {entry["path"]: entry for entry in original}
    log_path = ROOT / ".runtime/data_fetch_v2.log"
    logged = {}
    for line in log_path.read_text().splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict) and "path" in entry:
            assert entry["path"] not in logged
            logged[entry["path"]] = entry
    urls = {name: url for name, url, kind in jobs()}
    assert set(logged) == set(urls) and set(original_by_path) <= set(logged)
    frozen_at = dt.datetime.fromisoformat(protocol["frozen_utc"])
    additional = []
    total_bytes = 0
    for name, entry in logged.items():
        assert entry["status"] == "ok"
        assert dt.datetime.fromisoformat(entry["retrieved_utc"]) < frozen_at
        assert dt.datetime.fromisoformat(entry["verified_utc"]) < frozen_at
        path = ROOT / "data/raw" / name
        assert checksum(path) == entry["sha256"] and path.stat().st_size == entry["bytes"]
        total_bytes += entry["bytes"]
        if name in original_by_path:
            assert original_by_path[name]["sha256"] == entry["sha256"]
            assert original_by_path[name]["bytes"] == entry["bytes"]
        else:
            additional.append({**entry, "url": urls[name]})
    additional.sort(key=lambda entry: entry["path"])
    supplement = ROOT / "runtime/source_inventory_supplement.json"
    metadata = {"scope": "Reconciled after protocol freeze from the retained pre-freeze download log. The frozen 170-entry manifest is unchanged; the full processed native benchmark was already hashed at freeze.",
                "frozen_manifest_sha256": frozen_hash,
                "download_log": str(log_path.relative_to(ROOT)),
                "download_log_sha256": checksum(log_path),
                "url_origin": "URLs reconstructed from the acquisition recipe; the retained log records file names, bytes, checksums and acquisition/verification times.",
                "records": additional}
    if supplement.exists():
        saved = json.loads(supplement.read_text())
        assert all(saved[key] == value for key, value in metadata.items())
    else:
        write(supplement, {"reconciled_utc": dt.datetime.now(dt.timezone.utc).isoformat(), **metadata})
    unused = sorted(str(p.relative_to(ROOT / "data/raw")) for p in (ROOT / "data/raw").rglob("*")
                    if p.is_file() and str(p.relative_to(ROOT / "data/raw")) not in logged)
    assert all(name.startswith("feasibility/") for name in unused)
    result = {"checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "pass": True,
              "auditor_sha256": checksum(Path(__file__)),
              "frozen_manifest_files_matched": len(original),
              "additional_pre_freeze_files_matched": len(additional),
              "acquisition_files_matched": len(logged), "acquisition_bytes": total_bytes,
              "additional_inventory_sha256": checksum(supplement),
              "download_log_sha256": checksum(log_path),
              "unscored_feasibility_files": unused,
              "frozen_manifest_unchanged": checksum(frozen_path) == frozen_hash}
    write(ROOT / "results/source_inventory_audit.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
