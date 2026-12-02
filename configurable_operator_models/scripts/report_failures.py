"""Describe retained failures without changing the fixed experiment or denominators."""
from collections import Counter
import json

from operator_models.common import evidence_root, now, require_runpod, write_json
from operator_models.protocol import project_root

require_runpod()
root = evidence_root()
project = project_root()
rendered = json.loads((root / "audit/rendered.json").read_text())
rendering = {}
for condition in ("record", "ledger"):
    rows = [row for row in rendered if row["condition"] == condition]
    rendering[condition] = dict(
        scheduled=len(rows), invalid=sum(not row["valid"] for row in rows),
        retries=sum(len(row["attempts"]) - 1 for row in rows),
        valid_abstentions=sum(bool(row["valid"] and row["packet"]["explanation"]["abstain"]) for row in rows),
        renderer_covered=sum(row["coverage"] for row in rows),
        all_attempt_errors=dict(Counter(error for row in rows for error in row["errors"])),
        final_invalid_reasons=dict(Counter(row["errors"][-1] for row in rows if not row["valid"])),
    )
auditors = {}
for role in ("auditor_1", "auditor_2"):
    rows = json.loads((root / "audit" / f"{role}_final.json").read_text())
    auditors[role] = dict(scheduled=len(rows), invalid=sum(not row["valid"] for row in rows),
                         abstentions=sum(row["result"]["abstain"] for row in rows),
                         calibration=json.loads((project / "results/manifests" / f"{role}_final.json").read_text()))
episodes = json.loads((root / "evaluation/reference.json").read_text())["episodes"]
episodes += json.loads((root / "evaluation/compact.json").read_text())["episodes"]
episode_totals = {}
for method in sorted({row["method"] for row in episodes}):
    rows = [row for row in episodes if row["method"] == method]
    episode_totals[method] = dict(episodes=len(rows),
        invalid_decisions=sum(row["invalid_decisions"] for row in rows),
        execution_repairs=sum(row["execution_repairs"] for row in rows),
        failed_replays=sum(not row["replay_ok"] for row in rows))
report = dict(timestamp=now(), rendering=rendering, auditors=auditors, episodes=episode_totals,
              interpretation="Descriptive accounting only; original records, eligibility and registered hypothesis decisions are unchanged.")
write_json(project / "results/manifests/failures.json", report)
print(json.dumps(report, indent=2), flush=True)
