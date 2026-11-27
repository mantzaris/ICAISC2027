# Selective structural review

The third stage changes the objective to **when review is worth its collection time**.
A cited operation compiles a candidate joint measurement model, retaining copied-source
dependence. Downstream structural-review gain compares a review with sensing or stopping,
including later contingent decisions. This specializes established Bayesian
value-of-information planning; it is not a new Bellman theorem.

The [prospective plan](analysis_plan.md), [derivation](derivation.md),
[protocol](protocol.json), [development selection](selection.json) and
[pre-scoring correction](amendments/pre_scoring_seed_boundary.json) preserve the
design. The initial lock was committed as 632a104; the seed-boundary correction
as 17e5396, before numerical evaluation. The correction changed neither the
development grid nor its selection. Earlier studies remain unchanged.

All four runs are complete: 220,984 rollouts and 883,936 decisions. Full numerical
replay has zero error. Independent public-input reconstruction checks 38,432
editor inputs; raw reconstruction reproduces 354 snapshots from 36 files.

| Primary requirement | Estimate and 99% cluster interval | Result |
| --- | --- | --- |
| Synthetic Brier difference vs both reviews, below +.005 | −.00211 [−.00525, +.00104] | Supported |
| Synthetic review saving, above 30% | 57.3% [54.6%, 60.0%] | Supported |
| Semi-native Brier difference vs both reviews, below +.005 | −.00400 [−.00932, +.00102] | Supported |
| Semi-native review saving, above 30% | 100% [100%, 100%] | Supported |
| Changed-synthetic benefit vs sensor mixture, below −.005 | +.00071 [−.00431, +.00575] | Target ruled out |

**Four of five pass; the joint primary claim fails.** Native selective review
exactly equals never-review. These are simulated review-call savings, not measured
human workload or per-policy GPU savings.

Across all synthetic structures, selective Brier is .09773 versus .10650 for
the strong sensor mixture (secondary Holm p=.0014). Fixed polarity has slightly
lower mean loss, .09721, with one review rather than .854; superiority over that
simpler method is not established. The complete [results](results/final.json)
retain all 28 corrected secondary comparisons and prespecified subgroups.

Both language models interpret the four held-out notice templates correctly.
Their shared verifier rejects every copied-source declaration, 4,810 instances
per model; repeated instances do not create independent semantic evidence.
Exact-text interpretation lowers selective synthetic Brier to .09338.
When notice truth falls from .90 to .55 while the planner assumes .90, it rises
to .13534. Neither general deception robustness nor native predictive improvement
is supported.

The [workbench](interface/index.html) links nodes, connections, citations and
a list of actions. A user can open a charged review, preview an executable edit,
commit or abstain, override collection and export the complete trace/GEXF.
Fifteen scripted browser checks pass; no human participants were evaluated.
Both publication networks have 40 nodes and 58 typed links.

See [REPRODUCE.md](REPRODUCE.md) for numerical replay and interface launch.
Bulk traces, data and models are ignored by Git. All commits stay on main;
nothing is pushed or submitted by this workflow.

The separate reproduction archive is 72,877,637 bytes. All 804 evidence files
passed verification locally and on the Pod; see the [inventory](artifact_inventory.json).
The original two archives remain byte-identical. Study jobs are stopped; the
Pod remains running. [Completion record](session.json).
