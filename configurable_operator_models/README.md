# Configurable civilian operator models

Implementation of the prospective [research](research_plan.md) and
[computational](computational_plan.md) specifications. Read [HANDOFF.md](HANDOFF.md)
for the actual execution state. No result is implied by an implemented method.

Scientific CLI commands require RunPod. The workstation is used only for editing,
Git, source transfer and evidence backup. Set `OPERATOR_EVIDENCE` to an absolute
directory **outside** the source checkout; the default is
`/workspace/operator_models_evidence`. That path is working storage, not a claim
of persistence. Irreplaceable evidence must also be verified in the external
backup recorded in the artifact manifest.

Install on the Pod with `python -m pip install -e .`. Commands and dependencies
will be locked after the bounded development pilot, before any test access.
Only implemented CLI stages are exposed; later-stage commands are not stubs.
