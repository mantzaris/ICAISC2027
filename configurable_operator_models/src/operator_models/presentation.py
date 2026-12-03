"""Independent generative claim checks and Pod-local vision checks of figures."""
from __future__ import annotations

import base64
import copy
import json
from concurrent.futures import ThreadPoolExecutor

from .common import canonical, digest, evidence_root, file_hash, write_json
from .generative import LocalGenerator, parse_record
from .protocol import project_root, require_test

CLAIM_RUBRIC="""Audit this manuscript claim against the supplied numerical evidence and declared rule. You are an independent automated reviewer, not a human adjudicator. A statement that a target was NOT ESTABLISHED can be supported by a failed gate or an interval crossing its target. Do not convert non-significance into proof of equality. H1 requires the error-contrast upper 97.5% bound below zero and CE-difference upper bound below 0.05. Hprev has both analogous guards; the stronger headline requires H1 and Hprev. Hmix additionally requires Holm adjusted p below .05. H2 requires both judges' effect upper bounds below -.10, >=100 eligible, >=80% ledger coverage, both calibration gates, numeric replay and adjusted p below .05. H3 requires log(10)-log(speedup) upper bound below zero, valid matched timing, and adjusted p below .05. Synthetic-model agreement is not human validation; observed arrival records are not observed outcomes. Return only JSON {"verdict":"supported","issues":[]} with verdict supported, unsupported, or inconclusive; at most four brief issues."""

VISION_RUBRIC="""Inspect this rendered empirical research figure. Check cropped labels, readability at conference print size, missing units, misleading axes, crowded annotations/legends, and contradictions with the supplied caption. Do not invent measurements that are not legible. Return only JSON {"verdict":"pass","issues":[]} where verdict is pass, revise, or uncertain and issues contains at most five concise concrete observations. Preserve uncertainty."""


def audit_presentation(config,endpoint,role="auditor_1"):
    require_test(config)
    root=project_root()
    audit_config=copy.deepcopy(config)
    audit_config["decoding"]["temperature"]=0.0
    generator=LocalGenerator(role,"presentation",audit_config,endpoint)
    ledger=json.loads((root/"results/claim_ledger.json").read_text())
    def claim_audit(row):
        # Large call-account tables are not necessary for this scope claim.
        packet=copy.deepcopy(row)
        if row["id"]=="economic_scope":
            packet["evidence"]={k:v for k,v in row["evidence"].items() if k!="calls_by_stage"}
        if row["id"]=="H2":
            for judge in packet["evidence"]["test"]["calibration"].values():
                judge.pop("by_corruption",None)
        messages=[dict(role="system",content=CLAIM_RUBRIC),dict(role="user",content=canonical(packet).decode())]
        raw=generator.generate(f"claim:{role}:{row['id']}:{digest(packet)[:16]}",messages,int(digest(row["id"])[:8],16),256)
        try:
            if raw["http_status"]!=200 or raw["response"]["choices"][0]["finish_reason"]!="stop":
                raise ValueError("invalid_claim_audit_response")
            result=parse_record(raw["response"]["choices"][0]["message"]["content"])
            if set(result)!={"verdict","issues"} or result["verdict"] not in ("supported","unsupported","inconclusive") or not isinstance(result["issues"],list):
                raise ValueError("invalid_claim_audit_schema")
            valid=True
        except (ValueError,KeyError,TypeError,IndexError) as exc:
            result=dict(verdict="inconclusive",issues=[str(exc)])
            valid=False
        return dict(id=row["id"],judge=role,result=result,valid=valid,call_id=raw["call_id"],claim_hash=digest(row))
    with ThreadPoolExecutor(max_workers=4) as pool:
        claims=list(pool.map(claim_audit,ledger["claims"]))
    figures=[]
    if role=="auditor_1":
        captions={1:"Configuration responses, delay CDF, response-error heatmap, registered contrasts with cluster intervals.",
                  2:"Observed versus generated arrivals and categories, simulated profile effects, historical P versus synthetic-only training, retention and CE guard.",
                  3:"Explanation coverage and failure, numerical replay, two auditors' held-out corruption detection and disagreement.",
                  4:"Complete-episode speed and response error, measured compute amortization, separate adapter fidelity, episode timing components."}
        for number in range(1,5):
            path=root/"figures"/f"figure{number}.png"
            encoded=base64.b64encode(path.read_bytes()).decode()
            messages=[dict(role="system",content=VISION_RUBRIC),dict(role="user",content=[
                dict(type="text",text=f"Figure {number}. {captions[number]}"),
                dict(type="image_url",image_url=dict(url="data:image/png;base64,"+encoded))])]
            raw=generator.generate(f"vision:{number}:{file_hash(path)[:16]}",messages,config["seed"]+number,256)
            try:
                if raw["http_status"]!=200 or raw["response"]["choices"][0]["finish_reason"]!="stop":
                    raise ValueError("invalid_vision_response")
                result=parse_record(raw["response"]["choices"][0]["message"]["content"])
                valid=result.get("verdict") in ("pass","revise","uncertain") and isinstance(result.get("issues"),list)
            except (ValueError,KeyError,TypeError,IndexError) as exc:
                result=dict(verdict="uncertain",issues=[str(exc)])
                valid=False
            figures.append(dict(figure=number,judge=role,result=result,valid=valid,call_id=raw["call_id"],sha256=file_hash(path)))
    report=dict(judge=role,claims=claims,figures=figures,
                limitation="Generative quality checks supplement executable measurements; disagreements do not change frozen statistical decisions.")
    destination=root/"results/manifests"/f"presentation_{role}.json"
    write_json(destination,report)
    write_json(evidence_root()/"presentation"/f"{role}_{digest(report)[:16]}.json",report)
    print(json.dumps(report,indent=2),flush=True)
