"""Record completion only after all scientific and publication guards pass."""
import datetime as dt
import json
from .package_checks import ROOT, completed_repair_evidence


def main():
    evidence=completed_repair_evidence(require_completion=False)
    protocol=json.loads((ROOT/"repair/protocol.json").read_text())
    record=dict(completed_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        protocol_sha256=evidence["protocol_sha256"],runs=protocol["runs"],evidence=evidence,
        pass_integrity=True,primary_joint_supported=evidence["primary_joint_supported"])
    (ROOT/"repair/postprocess_complete.json").write_text(json.dumps(record,indent=2)+"\n")
    print(json.dumps(record,indent=2))


if __name__=="__main__":main()
