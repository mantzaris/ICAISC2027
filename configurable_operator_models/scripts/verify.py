"""Run meaningful checks on RunPod and retain compact measured verification evidence."""
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

from operator_models.common import evidence_root, file_hash, now, require_runpod, write_json

require_runpod()
project = Path(__file__).resolve().parents[1]
evidence = evidence_root()
xml = evidence / "tests-current.xml"
result = subprocess.run([sys.executable, "-m", "pytest", "-q", f"--junitxml={xml}"], cwd=project, text=True, capture_output=True)
(evidence / "tests-current.log").write_text(result.stdout + result.stderr)
root = ET.parse(xml).getroot()
suites = list(root.iter("testsuite"))
report = dict(time=now(), execution_host="authorized RunPod", status="passed" if result.returncode == 0 else "failed",
              tests=sum(int(s.get("tests", 0)) for s in suites), failures=sum(int(s.get("failures", 0)) for s in suites),
              errors=sum(int(s.get("errors", 0)) for s in suites), seconds=sum(float(s.get("time", 0)) for s in suites),
              files={str(p.relative_to(project)): file_hash(p) for folder in ("src", "tests", "configs", "prompts")
                     for p in sorted((project / folder).rglob("*")) if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"})
write_json(project / "results/manifests/verification.json", report)
print(result.stdout, flush=True)
raise SystemExit(result.returncode)
