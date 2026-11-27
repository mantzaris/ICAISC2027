# Reproducing selective structural review

Use this guide for the third stage. The original and IPV protocols/runs remain
separate; see the parent reproduction guide and followup/REPRODUCE.md.
The environment is Python 3.12, PyTorch 2.8/CUDA 12.8 and vLLM .11 on an
RTX 6000 Ada. Scientific tensors require CUDA; parsing and rendering use CPU.

## Verify the retained snapshot

From the project root, the archive can be verified without CUDA:

    python3 runtime/verify_archive.py artifacts/repair_exact_reproduction.tar.gz \
      --manifest repair/artifact_inventory.json

Extract into a separate directory. The archive contains all third-stage raw
USGS bytes, processed snapshots, editor records and trajectory chunks, plus
scientific source, compact evidence and the manuscript package. It excludes
weights, environments and the redundant shared generation cache. Earlier
full trajectories are in the two separate, unchanged archives. Verification
and session-completion records created after the snapshot remain in Git.

## Replay recorded numerical decisions

After installing the recorded environment, run from the extracted project:

    source runtime/env.sh
    .venv/bin/python -c 'from repair.freeze import verify; from repair.audit import replay; replay(verify())'

This replays every numerical trajectory from saved editor outputs. It needs no
fresh language-model generation. It writes a new replay checkpoint/result in the
extracted copy; keep the delivered snapshot intact.

Raw-data reconstruction is separate:

    .venv/bin/python -c 'from repair.freeze import verify; from repair.audit import reconstruct; reconstruct(verify())'

The complete python -m repair.audit also reconstructs tokenizer-rendered prompts
and freshly evaluates the four distinct entailment pairs. It requires the pinned
Qwen/Phi tokenizers and DeBERTa model at the paths set by the retained download
tools. See runtime/model_manifest*.json and followup/nli_manifest.json.
It does not require fresh Qwen/Phi inference. Fresh generations can differ across
hardware despite saved seeds; saved-output replay is the exactness claim.

The initial source lock and the pre-scoring seed-boundary amendment are under
repair/amendments/. The freeze verifier checks source and resource hashes.
Do not run development selection or rewrite the unit-check record in the frozen
snapshot. To exercise scientific checks without overwriting that record:

    .venv/bin/python -m unittest repair.test_repair

The original execution deadline remains November 27, 2026, 22:13:07 UTC.
Fresh generative execution requires a separately authorized execution window;
do not reset the archived deadline to continue this study.

## Open the human workbench

On the CUDA host:

    source runtime/env.sh
    .venv/bin/python -m repair.server --port 8767

The server binds only to loopback. For the authorized Pod, forward it locally:

    ssh -N -L 18780:127.0.0.1:8767 -p 40636 \
      -i ~/.ssh/id_ed25519 root@195.26.233.54

Visit http://127.0.0.1:18780. Choose a development context, select a node or list
entry, and inspect the linked evidence/options. Opening a report spends a tick.
Select its exact passage and operation, preview the changes, then commit or
abstain. The preview compares against abstention after the same charged tick.
Acquiring a source reveals only that feature. The ledger and GEXF preserve the
decision, alternatives, typed links, citation hashes and model weights.

Human attestations are distinct from the evaluated agent's semantic gate.
The demonstration never reveals true structure or target and does not enter
scientific traces. The agent study is not a graph-versus-list visual experiment.

## Figures, paper and packaging

The repair.plots module rebuilds four figures and the complete tables from the
retained outputs and fixed development demonstrations. Renderer and input hashes
are stored in repair/results/publication_figures.json. GEXF exports have named
node attributes, typed relationships and standard visualization positions.

Run python3 -m runtime.package_paper to check all three stages before building the
anonymous/named PDFs, anonymous supplement and named source ZIP. It does not
submit or publish. Source defaults to anonymous; the conference source ZIP
defaults to named authors. No weights, data or run records belong in Git.

Before making a new archive, stop all third-stage writers, ensure final PDFs and
metadata have been copied to the CUDA host, and use a fresh destination.
The repair.archive module refuses to overwrite the delivered archive.

The delivered archive is 72,877,637 bytes, SHA-256
fb6f16244b84644f87cb2e24da0ef4b0bd95ce851dae05db15987cb51581def9.
All 804 evidence files passed independent local and remote streaming verification.
Post-snapshot completion/transfer checks remain in the repository; the archive
is not rewritten to include its own verification.
