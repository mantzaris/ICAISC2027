# ICAISC 2027 manuscript

The current paper is **Selective Structural Review for Collection with Limited
Operator Attention**. It presents cited executable dependency edits, downstream
review-gain planning, a functional graph/list workbench and the third GPU study.
The current framing treats review counts as a proxy for potential attention
demands. Visual clutter, human workload and cognitive fatigue remain unmeasured.
The supplement adds a proposed focused-display design and separate human
validation requirements; no primary result has changed.
Earlier experiments, failed hypotheses and complete controls remain in the
supplement and their unchanged evidence archives.

The anonymous and named main PDFs each have **13 LNCS pages and four figures**.
The anonymous supplement has **43 pages**. Both main network diagrams have
**40 nodes and 58 typed links**, with JSON/GEXF exports. The official preference
is around twelve pages, not a stated hard maximum.

The results support review efficiency against always-review: 57.3% fewer
synthetic reviews and no semi-native reviews within the prespecified quality
tolerance. Overall synthetic Brier improves in a corrected secondary test.
The changed-structure target fails, so the joint primary claim is unsupported.
The manuscript identifies the shared semantic-gate failure, competing simple
policy, native never-review equivalence and report-reliability stress.
Human usability, visual-comprehension gains and arbitrary deception robustness
are not claimed.

Build with make, make named and make supplement from this directory.
The repository defaults to anonymous authors. The [review bundle](../artifacts/submission/)
includes anonymous/named PDFs, an anonymous supplement, and a source ZIP
that builds named authors by default, as required for the conference source
upload. Submission remains the author's decision.

The [package manifest](../runtime/paper_package.json) checks all three studies,
frozen sources, replay/audits, figure hashes, author metadata and counts.
The builder rejects overfull content and undefined references.
Compiled manuscript PDFs, temporary LaTeX output and archives are ignored.
Small publication figure PDFs and source text are tracked on main.
