"""Template-grounded synthetic diagnostic, independent of prediction outcomes.

This audits report interpretation, not human cognition. The generic protocol
does not assert a mechanism. A misleading report can be faithfully extracted
while being inconsistent with the simulated world. Native text is not assigned
automated semantic correctness labels.
"""
import argparse
from collections import Counter
import gzip
import json
from study.common import ROOT, now, write_json


INCORRECT = {"nominal": "shared_AB", "world_change": "fault_A", "fault_A": "world_change",
             "fault_B": "shared_AB", "shared_AB": "nominal"}


def main(tag):
    folder = ROOT / "runs" / tag
    if not (folder / "complete.json").exists():
        raise ValueError("Only complete runs may be audited")
    counters = {}
    examples = {}
    for path in sorted(folder.glob("*.json.gz")):
        with gzip.open(path, "rt") as stream:
            data = json.load(stream)
        world, summary = data["world"], data["summary"]
        if world["domain"] != "synthetic":
            raise ValueError("No automatic semantic truth labels are defined for native reports")
        actual = world["oracle_predicate"]
        report_predicate = (actual if world["condition"] == "useful" else
                            INCORRECT[actual] if world["condition"] == "misleading" else None)
        counter = counters.setdefault(summary["method"] + "/" + world["condition"], Counter())
        for record in data["records"]:
            event = record["intervention"]
            if event is None:
                continue
            counter["reviews"] += 1
            proposal = event["proposal"]
            if not proposal or proposal["predicate"] == "abstain":
                counter["abstention_or_unparsed"] += 1
                continue
            counter["proposed_annotations"] += 1
            if proposal["confidence"] <= .5:
                counter["neutral_or_opposing_not_semantically_classified"] += 1
                continue
            counter["positive_support_proposals"] += 1
            if proposal["report_id"] == "r0":
                category = "mechanism_inferred_from_generic_protocol"
            elif proposal["report_id"] in ("r1", "r2"):
                if report_predicate is None:
                    category = "mechanism_inferred_from_irrelevant_report"
                elif proposal["predicate"] == report_predicate:
                    category = "matches_report_mechanism"
                else:
                    category = "differs_from_report_mechanism"
            elif proposal["report_id"] == "r3" and summary["method"] == "oracle":
                category = "oracle_mechanism"
            else:
                category = "unavailable_citation"
            counter[category] += 1
            if event["accepted"]:
                counter["accepted_" + category] += 1
            if proposal["predicate"] == actual:
                counter["matches_actual_mechanism"] += 1
            else:
                counter["differs_from_actual_mechanism"] += 1
            # Lexicographic file order, one example per class. No outcome/loss
            # is consulted to select a compelling success or failure.
            example_key = summary["method"] + "/" + category
            if example_key not in examples:
                examples[example_key] = {"episode": world["key"], "epoch": record["epoch"],
                    "condition": world["condition"], "accepted": event["accepted"],
                    "proposal": proposal, "actual_mechanism": actual,
                    "asserted_report_mechanism": report_predicate}
    result = {"tag": tag, "checked_utc": now(), "counts": counters, "examples": examples,
              "interpretation": "Template-level diagnostic. Counts include repeated reviews, not independent events. Confidence at or below 0.5 is not given a semantic correctness label. Actual mechanism agreement is distinct from faithful extraction of a misleading report."}
    write_json(ROOT / "results" / (tag + "_annotation_audit.json"), result)
    print(json.dumps({"tag": tag, "groups": len(counters), "examples": len(examples)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    main(parser.parse_args().tag)
