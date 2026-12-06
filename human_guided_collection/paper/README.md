# ICAISC 2027 manuscript

The current paper is **Cognitive Fatigue Modeling for Human-Guided Multi-Domain
Intelligence Orchestration**. It presents cited executable dependency edits, downstream
review-gain planning, a functional graph/list workbench and the third GPU study.
The current framing treats review counts as a proxy for potential attention
demands. A separately locked conditional model adds an accumulated fatigue-load
proxy, four effort scenarios and a 12,915-setting sensitivity analysis. It is
uncalibrated: visual clutter, human workload and experienced fatigue remain unmeasured.
The supplement adds a proposed focused-display design and separate human
validation requirements; no primary result has changed.
Earlier experiments, failed hypotheses and complete controls remain in the
supplement and their unchanged evidence archives.

The anonymous and named main PDFs each have **14 LNCS pages and five figures**.
The anonymous supplement has **55 pages**. Both main network diagrams have
**40 nodes and 58 typed links**, with JSON/GEXF exports. The official preference
is around twelve pages, not a stated hard maximum.
The title has eight words, or ten when both hyphenated terms are split.
No numerical title-word cap was found in the public ICAISC or linked Springer
instructions; see [the recorded check](../docs/submission_notes.md).

The results support review efficiency against always-review: 57.3% fewer
synthetic reviews and no semi-native reviews within the prespecified quality
tolerance. Overall synthetic Brier improves in a corrected secondary test.
The changed-structure target fails, so the joint primary claim is unsupported.
The manuscript identifies the shared semantic-gate failure, competing simple
policy, native never-review equivalence and report-reliability stress.
Human usability, visual-comprehension gains and arbitrary deception robustness
are not claimed.

Edit the complete manuscript in `main.tex` and its bibliography in `references.bib`.
The five figure PDFs, LNCS class and bibliography style sit beside them. Copy this
directory on its own and run `make` for the anonymous paper or `make named` for
the author version. In the repository, `make supplement` builds the separate
[supplement](../supplement/supplement.tex).
The repository defaults to anonymous authors. The [review bundle](../artifacts/submission/)
includes anonymous/named PDFs, an anonymous supplement, and a source ZIP
that builds named authors by default, as required for the conference source
upload. Submission remains the author's decision.

The [package manifest](../runtime/paper_package.json) checks all three studies,
frozen sources, replay/audits, figure hashes, author metadata and counts.
The builder rejects overfull content and undefined references.
After editing the manuscript, bibliography or figures, run `make` and commit
the updated `main.pdf` with its source changes. [Compiled review PDF](main.pdf)
