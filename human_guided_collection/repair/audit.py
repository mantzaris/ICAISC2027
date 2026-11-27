"""Full replay, public-input audit, fresh semantic checks and raw reconstruction."""
import json
from pathlib import Path
import torch
from transformers import AutoTokenizer
from study.common import ROOT, now, tensor, digest, write_json
from followup.entailment import Entailment
from .freeze import verify
from .run import inputs
from .engine import evaluate
from .actors import public_view, messages, schema, parse, seed
from .data import synthetic, native_snapshots, cases


def compare(a, b, path=""):
    if isinstance(a, dict):
        if set(a) != set(b): raise AssertionError("Keys differ: " + path)
        return max([compare(a[k], b[k], path+"/"+k) for k in a] or [0.])
    if isinstance(a, list):
        if len(a) != len(b): raise AssertionError("Length differs: " + path)
        return max([compare(x,y,path+"/"+str(i)) for i,(x,y) in enumerate(zip(a,b))] or [0.])
    if isinstance(a, float):
        error = abs(a-b)
        if error > 1e-12: raise AssertionError(f"Numerical mismatch {path}: {error}")
        return error
    if a != b: raise AssertionError("Value differs: " + path)
    return 0.


def replay(protocol):
    selection = json.loads((ROOT/"repair/selection.json").read_text())
    settings = {k:selection[k] for k in ("fixed_topic", "entropy_threshold")}
    total = dict(rollouts=0, decisions=0, maximum_error=0., runs=[])
    for tag,spec in protocol["runs"].items():
        cs, interpretations, confusion = inputs(protocol, spec); lookup = {c.key:c for c in cs}
        manifest = json.loads((ROOT/"runs/repair"/tag/"manifest.json").read_text())
        run = dict(tag=tag, rollouts=0, decisions=0, maximum_error=0.)
        seen = set()
        for c in manifest["chunks"]:
            path = ROOT/c["path"]
            if digest(path.read_bytes()) != c["sha256"]: raise AssertionError("Chunk changed")
            saved = json.loads(path.read_text())
            if saved["protocol_sha256"] != digest(protocol): raise AssertionError("Wrong protocol")
            subset = [lookup[k] for k in saved["cases"]]
            if seen.intersection(saved["cases"]): raise AssertionError("Repeated cases")
            seen.update(saved["cases"])
            rows = evaluate(subset, interpretations, confusion, selection["review_cost"], settings, spec["methods"])
            run["maximum_error"] = max(run["maximum_error"],compare(rows,saved["rows"]))
            for row in rows:
                run["rollouts"] += 1; run["decisions"] += len(row["history"])
                actions = [h["action"] for h in row["history"] if h["action"] >= 0]
                if len(actions) != len(set(actions)) or row["ticks"] > 4 or row["sensors"] > 3 or row["reviews"] > 2:
                    raise AssertionError("Resource boundary failed")
            write_json(ROOT/"repair/replay_checkpoint.json", dict(updated_utc=now(), current=run, completed=total))
        if seen != set(lookup): raise AssertionError("Incomplete replay cases")
        total["runs"].append(run); total["rollouts"] += run["rollouts"]; total["decisions"] += run["decisions"]
        total["maximum_error"] = max(total["maximum_error"],run["maximum_error"])
    total.update(completed_utc=now(),protocol_sha256=digest(protocol),pass_=True)
    total["pass"] = total.pop("pass_")
    write_json(ROOT/"repair/results/replay_all.json",total)
    return total


def editor_audit(protocol):
    pairs = {}; audited = 0; results = []; mismatch = 0
    cs = cases(synthetic("evaluation",protocol["synthetic_evaluation_contexts"])+native_snapshots("evaluation"))
    for model in ("primary", "secondary"):
        suffix = "" if model == "primary" else "_secondary"
        tokenizer = AutoTokenizer.from_pretrained((ROOT/f".runtime/model_path{suffix}.txt").read_text().strip(),local_files_only=True,trust_remote_code=False)
        path = ROOT/"runs/repair"/f"editor_evaluation_{model}.json"
        records = json.loads(path.read_text()); expected_keys = {c.key+f":r{t}" for c in cs for t in range(2)}
        if set(records) != expected_keys: raise AssertionError("Incomplete editor inventory")
        counts = dict(accepted=0,abstention=0,correct_interpretation=0,incorrect_interpretation=0,inputs=len(records))
        for c in cs:
            for topic in range(2):
                r = records[c.key+f":r{topic}"]; view = public_view(c,topic); generation = r["generation"]
                if r["view"] != view or r["input_sha256"] != digest(view): raise AssertionError("Public view changed")
                prompt = tokenizer.apply_chat_template(messages(view,topic),tokenize=False,add_generation_prompt=True,enable_thinking=False)
                if generation["prompt_sha256"] != digest(prompt.encode()): raise AssertionError("Prompt mismatch")
                if generation["schema_sha256"] != digest(schema(topic)) or generation["seed"] != seed(c.key,topic):
                    raise AssertionError("Generation contract mismatch")
                proposal,status = parse(generation,view,topic)
                if proposal != r["proposal"]: raise AssertionError("Proposal parsing mismatch")
                if proposal:
                    score = r["nli"]; pair = [proposal["quote"],proposal["claim"]]
                    if score["pair_sha256"] != digest(pair) or pair != [score["premise"],score["hypothesis"]]:
                        raise AssertionError("Citation/semantic pair mismatch")
                    accepted = score["probabilities"]["entailment"] >= .70
                    if accepted != score["accepted"]: raise AssertionError("Semantic threshold mismatch")
                    if digest(pair) not in pairs: pairs[digest(pair)] = []
                    pairs[digest(pair)].append(score)
                else: accepted = False
                output = proposal["bit"] if accepted else 2
                if output != r["output"]: raise AssertionError("Annotation output mismatch")
                counts["accepted" if accepted else "abstention"] += 1
                if accepted: counts["correct_interpretation" if output==c.reports[topic]["declared_bit"] else "incorrect_interpretation"] += 1
                audited += 1
        results.append(dict(model=model,**counts))
    model = Entailment(); keys=list(pairs); maximum=0.
    for begin in range(0,len(keys),32):
        selected=keys[begin:begin+32]; fresh=model.score([[pairs[k][0]["premise"],pairs[k][0]["hypothesis"]] for k in selected])
        for key,score in zip(selected,fresh):
            for saved in pairs[key]:
                maximum=max(maximum,max(abs(score["probabilities"][n]-saved["probabilities"][n]) for n in score["probabilities"]))
                mismatch += score["accepted"] != saved["accepted"]
    if mismatch or maximum>1e-4: raise AssertionError("Fresh semantic replay mismatch")
    return dict(inputs=audited,models=results,unique_nli_pairs=len(keys),fresh_nli_max_error=maximum,fresh_nli_decision_mismatches=mismatch)


def reconstruct(protocol):
    for item in protocol["raw_sources"]:
        if digest((ROOT/"data/raw/repair"/item["path"]).read_bytes()) != item["sha256"]:
            raise AssertionError("Raw source changed: "+item["path"])
    before=native_snapshots("evaluation")
    from . import data
    signature=digest(Path(data.__file__).read_bytes())[:12]
    path=ROOT/"data/processed"/f"repair_evaluation_{signature}.pt"; saved=path.with_suffix(".audit_saved")
    inventory=ROOT/"repair/native_evaluation_inventory.json"; inventory_bytes=inventory.read_bytes()
    if saved.exists(): raise ValueError("Prior reconstruction still pending")
    path.replace(saved)
    try:
        after=native_snapshots("evaluation")
        if len(before)!=len(after): raise AssertionError("Native reconstruction count differs")
        maximum=0.; tensors=0; metadata=0
        for a,b in zip(before,after):
            for name in ("key","group","split","domain","truth","context","start_time"):
                if getattr(a,name)!=getattr(b,name): raise AssertionError("Native metadata changed")
                metadata+=1
            for name in ("base","values"):
                maximum=max(maximum,float((getattr(a,name)-getattr(b,name)).abs().max()));tensors+=1
        if maximum>1e-12: raise AssertionError("Native tensors changed")
    finally:
        path.unlink(missing_ok=True); saved.replace(path); inventory.write_bytes(inventory_bytes)
    result=dict(completed_utc=now(),pass_=True,raw_files=len(protocol["raw_sources"]),cases=len(before),tensor_checks=tensors,
        metadata_checks=metadata,maximum_error=maximum)
    result["pass"]=result.pop("pass_");write_json(ROOT/"repair/results/raw_reconstruction.json",result)
    return result


if __name__ == "__main__":
    p=verify(); numerical=replay(p); editors=editor_audit(p); raw=reconstruct(p)
    result=dict(completed_utc=now(),protocol_sha256=digest(p),runs=list(p["runs"]),
        rollouts=numerical["rollouts"],decisions=numerical["decisions"],maximum_replay_error=numerical["maximum_error"],**editors)
    result["pass"]=True;write_json(ROOT/"repair/results/record_audit.json",result);print(json.dumps(result),flush=True)
