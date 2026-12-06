"""Create local review-ready PDFs and named source archive; never submits."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pdf_info(path):
    info = subprocess.check_output(["pdfinfo", str(path)], text=True)
    return {line.split(":", 1)[0]: line.split(":", 1)[1].strip()
            for line in info.splitlines() if ":" in line}


def completed_evidence():
    required = ("protocol.json", "runtime/evaluation_queue_complete.json",
                "runtime/postprocess_complete.json", "results/primary_analysis.json",
                "results/secondary_analysis.json", "results/record_audit.json",
                "results/replay_all.json", "results/source_inventory_audit.json")
    missing = [name for name in required if not (ROOT / name).is_file()]
    if missing:
        raise ValueError("Cannot package an incomplete study; missing: " + ", ".join(missing))
    data = {name: json.loads((ROOT / name).read_text()) for name in required}
    protocol = data["protocol.json"]
    expected = set(protocol["registered_runs"])
    for name in ("runtime/evaluation_queue_complete.json", "results/secondary_analysis.json",
                 "results/record_audit.json", "results/replay_all.json"):
        if set(data[name]["runs"]) != expected:
            raise ValueError("Incomplete registered-run coverage in " + name)
    if not data["results/secondary_analysis.json"]["complete"]:
        raise ValueError("Registered control analysis is incomplete")
    for name in ("results/record_audit.json", "results/replay_all.json",
                 "results/source_inventory_audit.json"):
        if not data[name]["pass"]:
            raise ValueError("A required integrity check did not pass: " + name)
    protocol_hash = hashlib.sha256(json.dumps(protocol, sort_keys=True, separators=(",", ":"),
                                              allow_nan=False).encode()).hexdigest()
    for name in ("results/primary_analysis.json", "results/secondary_analysis.json",
                 "results/record_audit.json", "results/replay_all.json"):
        if data[name]["protocol_sha256"] != protocol_hash:
            raise ValueError("Evidence refers to a different protocol: " + name)
    audit, replay = data["results/record_audit.json"], data["results/replay_all.json"]
    if audit["episodes"] != replay["episodes"] or audit["decisions"] != replay["decisions"]:
        raise ValueError("Audit and replay coverage differ")
    return {"protocol_sha256": protocol_hash, "registered_runs": len(expected),
            "audited_and_replayed_rollouts": replay["episodes"],
            "audited_and_replayed_decisions": replay["decisions"]}


def write_named_sources(root, archive_path):
    from runtime.publication_paths import figure_names, manuscript_sources

    paper = root / "paper"
    main = paper / "main.tex"
    supplement = sorted((root / "supplement").glob("*.tex"))
    sources = set(manuscript_sources(paper)) | set(supplement)
    for source in supplement:
        sources.update(root / "figures" / name for name in figure_names(source))
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("source/paper/main.tex",
                         "% Named source for the conference source-file upload.\n\\def\\NamedAuthors{1}\n" + main.read_text())
        for path in sorted(sources - {main}):
            archive.write(path, "source/" + path.relative_to(root).as_posix())
        archive.writestr("README.txt",
                         "Run `make` in source/paper for the named ICAISC 2027 manuscript.\n"
                         "That directory contains all manuscript sources and figures.\n"
                         "Run `make supplement` from the same directory to build the supporting material.\n")


def main():
    evidence = completed_evidence()
    followup = (ROOT / "followup/protocol.json").exists()
    if followup:
        from followup.package_checks import completed_followup_evidence
        evidence["followup"] = completed_followup_evidence()
    repair = (ROOT / "repair/protocol.json").exists()
    if repair:
        from repair.package_checks import completed_repair_evidence
        evidence["repair"] = completed_repair_evidence()
    network_folder = "repair/results" if repair else "followup/results" if followup else "results"
    network_prefix = "network_repair_" if repair else "network_followup_" if followup else "network_"
    networks = json.loads((ROOT / network_folder / "network_figures.json").read_text())
    network_counts = {}
    for domain in ("synthetic", "native"):
        item = networks["figures"][domain]
        graph = json.loads((ROOT / network_folder / ("network_" + domain + ".json")).read_text())
        xml = ET.parse(ROOT / "figures" / (network_prefix + domain + ".gexf"))
        ns = {"g": "http://www.gexf.net/1.2draft"}
        count = len(graph["nodes"])
        if (count <= 20 or count != item["node_count"]
                or len({n["id"] for n in graph["nodes"]}) != count
                or len(xml.findall(".//g:node", ns)) != count
                or len(xml.findall(".//g:edge", ns)) != len(graph["edges"])):
            raise ValueError("Network diagram does not meet its node-count/export contract: " + domain)
        for filename, checksum in item["artifacts"].items():
            if digest(ROOT / filename) != checksum:
                raise ValueError("Network artifact changed: " + filename)
        network_counts[domain] = count
    paper = ROOT / "paper"
    # A clean checkout includes main.pdf. Rebuild to produce the logs audited below.
    subprocess.run(["make", "-B", "all", "named", "supplement"], cwd=paper, check=True)
    for name in ("main", "named", "supplement"):
        log = (paper / (name + ".log")).read_text()
        if re.search(r"Overfull \\[hv]box|LaTeX Warning:.*undefined|There were undefined references", log):
            raise ValueError("Unresolved publication layout/reference issue: " + name)
    for filename in ("main.pdf", "supplement.pdf"):
        info = pdf_info(paper / filename)
        if info.get("Author") != "Anonymous authors":
            raise ValueError("Anonymous author metadata is missing from " + filename)
        text = subprocess.check_output(["pdftotext", str(paper / filename), "-"], text=True)
        for identifying in ("Haley Stinebrickner", "James H. Korris", "Creative Technologies Inc.",
                            "alexander.mantzaris@ucf.edu", "haley.stinebrickner@ucf.edu", "james.korris@cretecinc.com"):
            if identifying in text:
                raise ValueError(filename + " contains author-identifying text: " + identifying)
        if filename == "main.pdf":
            figure_numbers = sorted(set(int(n) for n in re.findall(r"(?m)^Fig\.\s+(\d+)\.", text)))
            if len(figure_numbers) < 4:
                raise ValueError("The main paper must contain at least four figure captions")
    named = subprocess.check_output(["pdftotext", str(paper / "named.pdf"), "-"], text=True)
    for required in ("Alexander V. Mantzaris", "Haley Stinebrickner", "James H. Korris",
                     "Creative Technologies Inc.", "james.korris@cretecinc.com",
                     "alexander.mantzaris@ucf.edu", "haley.stinebrickner@ucf.edu"):
        if required not in named:
            raise ValueError("Named PDF is missing author information: " + required)
    output = ROOT / "artifacts/submission"
    output.mkdir(parents=True, exist_ok=True)
    for source, target in (("main.pdf", "ICAISC2027_anonymous.pdf"),
                           ("named.pdf", "ICAISC2027_named.pdf"),
                           ("supplement.pdf", "supplement_anonymous.pdf")):
        shutil.copy2(paper / source, output / target)
    archive_path = output / "ICAISC2027_named_source.zip"
    write_named_sources(ROOT, archive_path)
    files = {}
    for path in sorted(output.iterdir()):
        if path.is_file():
            item = {"bytes": path.stat().st_size, "sha256": digest(path)}
            if path.suffix == ".pdf":
                metadata = pdf_info(path)
                item.update(pages=int(metadata["Pages"]), author_metadata=metadata.get("Author", ""))
            files[path.name] = item
    manifest = {"packaged_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "completed_evidence": evidence,
                "main_figure_numbers": figure_numbers, "network_node_counts": network_counts,
                "local_directory": str(output), "files": files,
                "submission_performed": False, "push_performed": False}
    (ROOT / "runtime/paper_package.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
