"""Verify the exact-reproduction archive without extracting it or using CUDA."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import tarfile

PREFIX = "human_guided_collection/"


def hash_stream(stream):
    digest = hashlib.sha256()
    count = 0
    for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
        digest.update(chunk)
        count += len(chunk)
    return digest.hexdigest(), count


def verify(path, compact_path=None):
    compact = json.loads(compact_path.read_text()) if compact_path else None
    with path.open("rb") as stream:
        archive_hash, archive_bytes = hash_stream(stream)
    if compact:
        if (archive_hash != compact["archive_sha256"]
                or archive_bytes != compact["archive_bytes"]):
            raise ValueError("Archive checksum or size differs from the compact manifest")
    observed = {}
    detailed = None
    detailed_hash = None
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            parts = PurePosixPath(member.name).parts
            if (not member.isfile() or not member.name.startswith(PREFIX)
                    or ".." in parts or PurePosixPath(member.name).is_absolute()):
                raise ValueError("Unexpected archive member: " + member.name)
            name = member.name[len(PREFIX):]
            stream = archive.extractfile(member)
            if name == "artifact_files.json":
                if detailed is not None:
                    raise ValueError("Duplicate detailed inventory")
                raw = stream.read()
                detailed_hash = hashlib.sha256(raw).hexdigest()
                detailed = json.loads(raw)
            else:
                if name in observed:
                    raise ValueError("Duplicate archive member: " + name)
                checksum, size = hash_stream(stream)
                observed[name] = {"sha256": checksum, "bytes": size}
    if detailed is None:
        raise ValueError("The archive is missing its detailed inventory")
    expected = {entry["path"]: {k: entry[k] for k in ("sha256", "bytes")}
                for entry in detailed["files"]}
    if len(expected) != len(detailed["files"]):
        raise ValueError("Duplicate file in detailed inventory")
    if observed != expected:
        missing = sorted(set(expected) - set(observed))
        extra = sorted(set(observed) - set(expected))
        changed = sorted(k for k in observed.keys() & expected.keys() if observed[k] != expected[k])
        raise ValueError(json.dumps({"missing": missing, "extra": extra, "changed": changed}))
    if compact:
        if (detailed_hash != compact["file_inventory_sha256"]
                or len(observed) + 1 != compact["member_count"]
                or detailed["protocol_sha256"] != compact["protocol_sha256"]):
            raise ValueError("Detailed inventory differs from the compact manifest")
    return {"pass": True, "verified_files": len(observed),
            "uncompressed_file_bytes": sum(entry["bytes"] for entry in observed.values()),
            "archive_sha256": archive_hash, "archive_bytes": archive_bytes,
            "compact_manifest_checked": compact is not None,
            "protocol_sha256": detailed["protocol_sha256"]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, args.manifest), indent=2))


if __name__ == "__main__":
    main()
