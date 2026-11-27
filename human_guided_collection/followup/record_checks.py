"""Record actual successful CUDA checks for the protocol freeze prerequisite."""
import json
import xml.etree.ElementTree as ET
from study.common import ROOT, digest, write_json, now
from .run import source_hashes

if __name__ == "__main__":
    file = ROOT / ".runtime/followup_tests.xml"
    suite = ET.parse(file).getroot().find("testsuite")
    values = {k: int(suite.attrib[k]) for k in ("tests", "failures", "errors", "skipped")}
    if values["tests"] < 12 or any(values[k] for k in ("failures", "errors", "skipped")):
        raise RuntimeError("Required CUDA checks did not all pass")
    output = dict(recorded_utc=now(), **values, seconds=float(suite.attrib["time"]),
                  source_hashes=source_hashes(), test_source_sha256=digest((ROOT / "followup/test_followup.py").read_bytes()),
                  junit_sha256=digest(file.read_bytes()), device="cuda", passed=True)
    write_json(ROOT / "followup/test_results.json", output)
    print(json.dumps({k: v for k, v in output.items() if k != "source_hashes"}), flush=True)
