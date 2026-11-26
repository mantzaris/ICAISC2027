"""Frozen lexical report comparator; no hidden regime or outcome access."""
import json
import re
from .common import digest

def messages(view):
    return [{"role":"system","content":"Deterministic lexical annotation rules v1; moderate confidence 0.65."},
            {"role":"user","content":json.dumps(view,separators=(",",":"),ensure_ascii=False)}]

def propose(view):
    proposal={"report_id":"none","predicate":"abstain","quote":"","confidence":.5,
              "select":-1,"reason":"No scoped lexical rule matched."}
    for report in reversed(view["reports"]):
        for passage in re.split(r"(?<=[.!?])\s+",report["text"]):
            lower=passage.lower();predicate=None
            if view["domain"]=="synthetic":
                if ("a and b" in lower and any(s in lower for s in ("same","one service","common"))):
                    predicate="shared_AB"
                elif any(s in lower for s in ("genuine change","actual transition")):
                    predicate="world_change"
                elif any(s in lower for s in ("reverse","reversed","polarity swapped","opposite sign")):
                    if any(s in lower for s in ("source a", "channel a")):predicate="fault_A"
                    elif any(s in lower for s in ("source b", "channel b")):predicate="fault_B"
                elif any(s in lower for s in ("no special maintenance","no exceptional source")):
                    predicate="nominal"
            else:
                # A conservative context-only baseline, not a calibrated flood forecast.
                if "river" in lower and any(s in lower for s in ("no flooding","below flood")):
                    predicate="low_flow"
                elif "river" in lower and any(s in lower for s in ("minor flooding","moderate flooding","major flooding")):
                    predicate="high_flow"
            if predicate and len(passage)<=180:
                proposal.update(report_id=report["id"],predicate=predicate,quote=passage,
                                confidence=.65,reason="Matched frozen scoped lexical rule.")
                break
        if proposal["report_id"]!="none":break
    msg=messages(view)
    return {"text":json.dumps(proposal),"finish_reason":"stop","messages":msg,
            "prompt_sha256":digest(msg),"prompt_tokens":0,"output_tokens":0,"seed":0,
            "batch_seconds":0.,"batch_size":1}

def oracle(view,predicate):
    record=propose({**view,"reports":[]})
    record["messages"]=messages(view)
    report=next((r for r in view["reports"] if r["id"]=="r3"),None)
    if report:
        record["text"]=json.dumps({"report_id":"r3","predicate":predicate,"quote":report["text"],
            "confidence":.95,"select":-1,"reason":"Evaluator-only oracle; mechanism known, target state hidden."})
    record["prompt_sha256"]=digest(record["messages"])
    return record
