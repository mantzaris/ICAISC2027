"""Build figures, manuscript and submission packages on the local workstation."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

from report_environment import PROJECT, file_hash, paths, require_lock


def restore_template_sources(root):
    """Read retained publisher material; do not redownload or replace provenance."""
    sources = root / "sources/conference_format"
    manifest = sources / "source_manifest.json"
    if not manifest.exists():
        archive = Path.home() / "Documents/ICAISC2027-operator-evidence/capability-self-contained-paper-6a447ae92546.tar.gz"
        expected = "f997c2828f420d167b980a8f7dbccf7dc0153d1fe898d385ab282469a568a01e"
        if file_hash(archive) != expected:
            raise RuntimeError("The retained publisher-source archive failed its checksum")
        sources.mkdir(parents=True, exist_ok=True)
        prefix = "extension_v2/sources/conference_format/"
        with tarfile.open(archive) as bundle:
            for member in bundle:
                if member.isfile() and member.name.startswith(prefix):
                    name = member.name[len(prefix):]
                    if "/" in name or name in (".", ".."):
                        raise RuntimeError("Unexpected publisher snapshot path")
                    (sources / name).write_bytes(bundle.extractfile(member).read())
    provenance = json.loads(manifest.read_text())
    if not all(file_hash(sources / Path(r["path"]).name) == r["sha256"]
               for r in provenance["records"]):
        raise RuntimeError("A retained publisher source no longer matches its provenance")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paper-only", action="store_true", help="Reuse current local figure files")
    args = parser.parse_args()
    require_lock()
    root, _ = paths()
    restore_template_sources(root)
    env = dict(os.environ, MPLCONFIGDIR=str(root / "matplotlib-cache"))
    stages = [] if args.paper_only else ["report_figures.py", "report_storyboard.py"]
    stages += ["report_build.py", "report_format.py", "report_local_verify.py"]
    for name in stages:
        print(f"Local presentation: {name}", flush=True)
        subprocess.run([sys.executable, str(PROJECT / "extension_v2" / name)],
            cwd=PROJECT, env=env, check=True)


if __name__ == "__main__":
    main()
