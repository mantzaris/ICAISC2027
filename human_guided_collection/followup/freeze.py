"""Freeze follow-up hypotheses, exact source/data/model bytes and run registry."""
import json
from study.common import ROOT, digest, now, write_json, check_deadline
from .run import source_hashes, parser


def make_args(tag, domain, model="primary", per_regime=128, methods=""):
    return vars(parser().parse_args(["--tag", tag, "--split", "evaluation", "--domain", domain,
                                    "--model", model, "--per-regime", str(per_regime),
                                    "--batch", "48", "--methods", methods]))


if __name__ == "__main__":
    check_deadline(reserve_minutes=240)
    path = ROOT / "followup/protocol.json"
    if path.exists(): raise RuntimeError("Follow-up is already frozen")
    required = ["followup/selection.json", "followup/selection_details.json",
                "followup/native_development_inventory.json", "followup/acquisition_complete.json",
                "followup/test_results.json"]
    for name in required:
        if not (ROOT / name).exists(): raise RuntimeError("Missing prerequisite " + name)
    checks = json.loads((ROOT / "followup/test_results.json").read_text())
    if not checks["passed"] or checks["source_hashes"] != source_hashes():
        raise RuntimeError("CUDA checks refer to different scientific source")
    if checks["test_source_sha256"] != digest((ROOT / "followup/test_followup.py").read_bytes()):
        raise RuntimeError("Test source changed after its successful execution")
    selection = json.loads((ROOT / "followup/selection.json").read_text())
    raw = {}
    for kind, patterns in {"usgs": [s + "_*.json" for s in ("05464500", "05464000", "05465500", "05454500", "05474000", "05471500")],
                           "asos": [s + "_*.csv" for s in ("CID", "IOW", "BRL")],
                           "reports": ["AFDDVN_*.zip", "FLSDVN_*.zip"]}.items():
        for pattern in patterns:
            for file in sorted((ROOT / "data/raw" / kind).glob(pattern)):
                if any(year in file.stem for year in ("2021", "2022", "2023")):
                    raw[str(file.relative_to(ROOT))] = digest(file.read_bytes())
    acquisition = json.loads((ROOT / "followup/data_manifest.json").read_text())
    for item in acquisition:
        file = ROOT / "data/raw/followup" / item["path"]
        actual = digest(file.read_bytes())
        if item["status"] != "ok" or actual != item["sha256"]: raise RuntimeError("Raw acquisition checksum mismatch")
        raw[str(file.relative_to(ROOT))] = actual
    primary = []
    for domain, tag in (("synthetic", "followup_eval_synthetic"), ("real", "followup_eval_real")):
        for code, method, reference in (("equation", "auto_ipv", "auto_eig"), ("review", "review_ipv", "auto_ipv")):
            primary.append(dict(id=f"{code}_{domain}", tag=tag, method=method, reference=reference,
                                conditions=["useful", "misleading"] if domain == "synthetic" else None, margin=.005))
    runs = {"followup_eval_synthetic": make_args("followup_eval_synthetic", "synthetic"),
            "followup_eval_real": make_args("followup_eval_real", "real"),
            "followup_eval_phi_synthetic": make_args("followup_eval_phi_synthetic", "synthetic", "secondary", 32,
                                                     "auto_eig,auto_ipv,review_ipv,ungated_ipv"),
            "followup_eval_phi_real": make_args("followup_eval_phi_real", "real", "secondary", 128,
                                                "auto_eig,auto_ipv,review_ipv,ungated_ipv"),
            "followup_eval_semantic_control": make_args("followup_eval_semantic_control", "synthetic", "primary", 128,
                                                         "gold_eig,gold_ipv")}
    hashes = {name: digest((ROOT / name).read_bytes()) for name in required +
              ["runtime/model_manifest.json", "runtime/model_manifest_secondary.json", "followup/nli_manifest.json", "followup/analysis_plan.md",
               "followup/analyze.py", "followup/test_followup.py", "followup/derivation.md"]}
    value = dict(frozen_utc=now(), original_protocol_sha256=digest((ROOT / "protocol.json").read_bytes()),
                 original_final_commit="5e17447", deadline_utc="2026-11-27T22:13:07Z", selection=selection,
                 source_hashes=source_hashes(), resource_hashes=hashes, raw_sources=raw,
                 primary_comparisons=primary, runs=runs,
                 interpretation="Separate prospective follow-up motivated by completed first-stage results; not a replacement of their claims.")
    write_json(path, value)
    print(json.dumps(dict(frozen_utc=value["frozen_utc"], protocol_sha256=digest(value), raw_files=len(raw), runs=list(runs))), flush=True)
