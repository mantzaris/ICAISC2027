"""Rebuild the named source ZIP independently and compare published text."""
import datetime as dt
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pdftext(path):
    return subprocess.check_output(["pdftotext",str(path),"-"],text=True)


def main():
    archive=ROOT/"artifacts/submission/ICAISC2027_named_source.zip"
    reference=ROOT/"artifacts/submission/ICAISC2027_named.pdf"
    supplement=ROOT/"artifacts/submission/supplement_anonymous.pdf"
    with tempfile.TemporaryDirectory(prefix="icaisc-repair-source-",dir="/tmp") as temporary:
        folder=Path(temporary)
        with zipfile.ZipFile(archive) as bundle:
            if bundle.testzip():raise ValueError("Source ZIP CRC failure")
            for entry in bundle.infolist():
                path=PurePosixPath(entry.filename)
                if path.is_absolute() or ".." in path.parts or stat.S_ISLNK(entry.external_attr>>16):
                    raise ValueError("Unsafe source ZIP path")
            bundle.extractall(folder)
            members=len(bundle.infolist())
        # Older submission ZIPs used a source/paper directory.
        paper = folder if (folder / "main.tex").is_file() else folder / "source/paper"
        with (ROOT/".runtime/repair_source_build.log").open("w") as log:
            subprocess.run(["make","all","named","supplement"],cwd=paper,stdout=log,stderr=subprocess.STDOUT,check=True)
        for name in ("main","named","supplement"):
            log=(paper/(name+".log")).read_text()
            if re.search(r"Overfull \\[hv]box|LaTeX Warning:.*undefined|There were undefined references",log):
                raise ValueError("Source rebuild has unresolved layout or references")
        if pdftext(paper/"main.pdf")!=pdftext(reference):
            raise ValueError("Default source ZIP does not reproduce named paper text")
        if pdftext(paper/"named.pdf")!=pdftext(reference):
            raise ValueError("Named build text differs")
        if pdftext(paper/"supplement.pdf")!=pdftext(supplement):
            raise ValueError("Supplement text differs")
        record=dict(checked_utc=dt.datetime.now(dt.timezone.utc).isoformat(),pass_=True,
            source_zip_sha256=sha(archive),named_reference_sha256=sha(reference),
            supplement_reference_sha256=sha(supplement),zip_members=members,
            default_build_named=True,named_text_identical=True,supplement_text_identical=True,
            clean_latex=True,scope="Independent ZIP extraction/build and PDF text comparison; binary PDF bytes may contain different build timestamps.")
    record["pass"]=record.pop("pass_")
    (ROOT/"repair/results/source_bundle_validation.json").write_text(json.dumps(record,indent=2)+"\n")
    print(json.dumps(record,indent=2))


if __name__=="__main__":main()
