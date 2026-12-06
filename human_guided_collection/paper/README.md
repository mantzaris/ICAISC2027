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

The anonymous and named main PDFs each have **13 LNCS pages and five figures**.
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

Read the [anonymous paper](main.pdf) or download the [named submission sources](ICAISC2027_named_source.zip). Edit [main.tex](main.tex) for the paper and its supplement. All figure PDFs, the bibliography, and the Springer class and style sit beside it.

| Command in this directory | Output |
| --- | --- |
| `make` | Anonymous paper, `main.pdf` |
| `make named` | Author version, `named.pdf` |
| `make supplement` | Anonymous supporting material, `supplement.pdf` |
| `make source-zip` | A standalone ZIP that builds the named paper by default |

After editing the manuscript, bibliography or figures, run `make all source-zip`
and commit the rebuilt `main.pdf` and named source ZIP with the changes.

The [package manifest](../runtime/paper_package.json) records evidence checks, figure hashes, author metadata, and page counts. The full packager checks for overfull content and undefined references.
