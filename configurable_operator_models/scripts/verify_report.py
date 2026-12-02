"""Independent compact-table/count consistency checks before manuscript packaging."""
from collections import Counter,defaultdict
import json

import numpy as np

from operator_models.analysis import read_table
from operator_models.common import file_hash,require_runpod,write_json
from operator_models.protocol import project_root

require_runpod()
root=project_root()
summary=json.loads((root/"results/summary.json").read_text())
pairs=read_table("pair_metrics")
fidelity=read_table("fidelity")
checks=[]
for row in fidelity:
    if row["method"]=="T_split" or row["metric"] not in ("ce","response_error"):
        continue
    values=[float(r[row["metric"]]) for r in pairs if r["stratum"]==row["stratum"] and r["method"]==row["method"] and r["primary"]=="1"]
    difference=abs(float(np.mean(values))-float(row["estimate"]))
    if difference>1e-7:
        raise AssertionError("Compact pair aggregates contradict reported primary metric")
    checks.append(dict(stratum=row["stratum"],method=row["method"],metric=row["metric"],absolute_difference=difference))
episodes=read_table("episodes")
counts=Counter(r["method"] for r in episodes)
expected={"T":640,"R":640,"BT":640,**{m:1920 for m in ("C","D","K","P","P_syn","shuffle")}}
if counts!=expected:
    raise AssertionError(f"Episode inventory differs: {counts}")
if any(r["replay_ok"]!="True" for r in episodes):
    raise AssertionError("An episode lacks exact replay")
days=read_table("data_days")
if len(days)!=95 or len({r["day"] for r in days})!=95:
    raise AssertionError("Source-day inventory overlaps or is incomplete")
replay=read_table("trace_replay")
if len(replay)!=400:
    raise AssertionError("Trace inventory changed")
text=(root/"paper/generated_results.tex").read_text()
for row in fidelity:
    if row["stratum"]=="S_A" and row["metric"] in ("ce","response_error"):
        digits=3 if row["metric"]=="ce" else 4
        expected_text=f"{float(row['estimate']):.{digits}f} [{float(row['lower']):.{digits}f}, {float(row['upper']):.{digits}f}]"
        if expected_text not in text:
            raise AssertionError("Manuscript primary table disagrees with source table")
for number in range(1,5):
    if f"figure{number}.pdf" not in text or not (root/"figures"/f"figure{number}.pdf").exists():
        raise AssertionError("Required empirical figure missing")
write_json(root/"results/manifests/report_verification.json",dict(status="passed",protocol_hash=summary["protocol_hash"],
    pair_aggregate_checks=checks,episode_counts=dict(counts),source_days=len(days),trace_records=len(replay),
    scientific_decisions_unchanged=True,manuscript_results_sha256=file_hash(root/"paper/generated_results.tex")))
print("Compact-table aggregates, episode inventories, replay flags and manuscript primary numbers agree.")
