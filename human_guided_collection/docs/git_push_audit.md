# Repository size and manuscript-source audit

The next manual push includes the research code, LaTeX sources, bibliography,
templates, compact result summaries and publication figures. Large archives,
model weights, trajectories, execution logs and caches remain local and ignored.
The fatigue-model README's 133,380-byte PNG preview is explicitly retained so
its embedded figure also displays on GitHub.

The science checkpoint `720220d` was audited against GitHub's confirmed `main`
tip `a5d5329bcf2b397b1ba8eb40302bbcca0982aa2e` on November 28, 2026 UTC:

| Scope | Result |
| --- | ---: |
| Unpushed commits at the science checkpoint | 92 |
| Uncompressed file contents across those commits | 8,947,183 bytes |
| Estimated incremental Git pack before this audit/preview addition | 1,638,890 bytes |
| Largest file object anywhere in the unpushed history | 418,706 bytes |
| Largest file object in all reachable repository history | 931,630 bytes |
| Total tracked working-tree file contents before this audit addition | 10,335,943 bytes |
| Tracked logs, caches, run directories or model-weight files | 0 |
| Missing source files outside generated/dependency directories | 0 |

The history scan includes older versions and files removed from the current
tree. No history rewrite or large-file removal is needed. The local `.git`
directory and ignored evidence folders are not the size of a push. The pack
estimate is measured locally with `git pack-objects`; actual transfer size can
vary with negotiation and packing. The small audit and preview addition changes
these totals slightly; it does not add any large artifacts.

At that checkpoint the tree contains 180 Python files, six shell scripts, 56
LaTeX files, two bibliographies, four LaTeX class/bibliography-style files, 26
publication figure PDFs and six GEXF network exports. The two HTML workbenches
are also tracked. These sources and figures are preserved by this change.

A fresh `git archive HEAD` was extracted into a temporary directory, without
ignored local files. The following builds succeeded and reproduced the text of
the local PDFs exactly:

- `human_guided_collection/paper`: `make all named supplement`.
- `metacognitive_collection/paper`: `make all`.

This demonstrates that the paper build does not depend on local evidence
archives or cached figures. Reproducing all experiments still requires the
separately retained datasets, run archives and environment described in each
study's reproduction guide. The five human-guided-study evidence archives and
submission bundles are intentionally excluded from Git; preserve their local
copies separately.

GitHub warns for files over 50 MiB and blocks files over 100 MiB; individual
pushes have a 2 GB limit. The audited history is well below those thresholds.
[File limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github),
[push limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits).
These are GitHub's documented limits, not an assertion about a separate custom
organization quota. No push or remote mutation was performed.
