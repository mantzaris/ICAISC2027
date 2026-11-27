# ICAISC 2027 manuscript

**Final validation in progress:** the prospective IPV follow-up has completed
all five runs and 28,945 rollouts under the protocol committed as `086d73e`.
The revised source presents both stages and all follow-up results. The existing
delivery bundle remains the first-stage version until full replay, independent
audit and final manuscript validation finish.

The anonymous main draft has **13 LNCS pages and four figures**; the named version
also has **13 pages**, and the current supplement has **30 pages**. Final package
counts will be recorded after validation. ICAISC prefers around twelve pages,
rather than stating a hard maximum.

The follow-up adds a bounded influence-weighted predictive verification equation,
shared-extraction controls, a recurring collection schedule, exact-text and
second-model checks, and new synthetic/2026 native cohorts. Its equation margins
are ruled out and agent-review margins remain inconclusive. A secondary synthetic
Phi comparison supports semantic gating; human performance and a native gating
advantage are unestablished. The manuscript retains the first stage's mixed
results and does not pool the changed tasks.

Build from this directory with `make`. The small official LNCS class and bibliography style were copied from the existing project's template directory; no sibling study text or results are reused.

The compiled PDF and temporary LaTeX files are excluded from Git. Small publication figure PDFs and text sources remain tracked. The author decides when to submit and manually pushes the repository.

The review bundle is under [`../artifacts/submission/`](../artifacts/submission/).
The [package manifest](../runtime/paper_package.json) records its exact hashes,
author metadata, page counts and completed validation coverage. The named source
ZIP builds the named version by default; the repository's default build remains
anonymous. The supplement is supporting material, subject to the submission
portal's permitted uploads.

The main paper must retain at least four figures, including two complex networks
with more than twenty nodes each, as requested. Both current networks have 36
nodes; their JSON/GEXF exports and development provenance are retained. They
expand the recorded ledger for publication and are not an additional evaluated
human interface. The package manifest records the final page and figure counts.
