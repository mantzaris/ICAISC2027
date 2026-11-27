# ICAISC 2027 manuscript

**Revision in progress:** the prospective IPV follow-up is running from the
protocol committed as `086d73e`. The TeX source is being revised to present both
stages. The existing compiled bundle below is the completed first-stage version;
it will be replaced only after the fixed follow-up evaluation, audits, replay,
browser checks and manuscript validation finish.

The completed draft is prepared for author review, with an anonymous submission version. All 27 registered runs and full numerical replay are complete; results come from the frozen outputs. The anonymous main paper has **13 LNCS pages and four figures**; the named version has **14 pages**, and the supplement has **20 pages**. The conference preference is around twelve pages, rather than a stated hard maximum.

Build from this directory with `make`. The small official LNCS class and bibliography style were copied from the existing project's template directory; no sibling study text or results are reused.

The compiled PDF and temporary LaTeX files are excluded from Git. Small publication figure PDFs and text sources remain tracked. The author decides when to submit and manually pushes the repository.

The review bundle is under [`../artifacts/submission/`](../artifacts/submission/).
The [package manifest](../runtime/paper_package.json) records its exact hashes,
author metadata, page counts and completed validation coverage. The named source
ZIP builds the named version by default; the repository's default build remains
anonymous. The supplement is supporting material, subject to the submission
portal's permitted uploads.

The main paper must retain at least four figures, including two complex networks
with more than twenty nodes each, as requested. The current networks have 44 and
32 nodes; their JSON/GEXF exports and development provenance are retained. They
expand the recorded ledger for publication and are not an additional evaluated
human interface. The package manifest records the final page and figure counts.
