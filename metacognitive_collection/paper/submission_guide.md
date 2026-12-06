# ICAISC 2027 submission files

Manuscript title: **Autonomous Metacognitive Collection Orchestration for Multi-Domain Intelligence: Generative Temporal Explanations**. The subtitle names the proposed method. Multi-domain intelligence is the intended application; validation uses synthetic and real multi-sensor proxies.

This is a main-only submission, prepared on the assumption that no supplemental material will be accepted. Edit [main.tex](main.tex) directly. It contains the text, essential equations, complete primary comparison/guard tables, all five main figures and captions, and anonymous/named author block. It has no external TeX includes or references to a supplement. The single [references.bib](references.bib) holds the bibliography. The source ZIP includes only this manuscript, the five referenced figure PDFs, and required publisher/build assets. Table formatting updates marked blocks inside `main.tex`.

Open [main.pdf](main.pdf) to read the anonymous paper, or download the [named source ZIP](ICAISC2027_submission_sources.zip). All five figure PDFs, `references.bib`, `llncs.cls`, and `splncs04.bst` sit beside `main.tex`. When regenerating a figure, copy its updated PDF from `../followup/figures/` into this directory. After edits, run `make source-zip` here to refresh both the PDF and the ZIP. To build from the ZIP, extract it and run `latexmk -pdf main.tex`.

The completed package contains the files below. Packaging checks experiment counts, the frozen scientific-source hash, replay, figure inputs, and PDF anonymity, and compiles the named sources. Temporary layout checks under `.runtime/` are not submission artifacts.

| File under `../artifacts/` | Intended use |
| --- | --- |
| `ICAISC2027_anonymous_review.pdf` | Main paper for double-blind review. |
| `ICAISC2027_submission_sources.zip` | Complete `main.tex` with supplied author details, one bibliography, class/style files, and only the five used figure PDFs. |
| `ICAISC2027_author_version.pdf` | Named proof for the authors to inspect. This is not the anonymous review PDF. |
| `ICAISC2027_reproducibility.zip` | Compact study source, frozen protocol, development record, derived data, figures, and audits. |
| `ICAISC2027_run_records.tar.gz` | First-study compressed run records and source snapshots, produced with `--with-records`. |
| `ICAISC2027_followup_run_records.tar.gz` | Complete development/evaluation records for both new approaches on synthetic and real data. |
| `checksums.json` | SHA-256 hashes for the packaged files. |

The [official conference instructions](https://icaisc.eu/) specify an anonymized PDF accompanied by nonanonymized source files, and list December 22, 2026 as the paper deadline (checked November 26, 2026). The named source archive follows that instruction. The reproducibility archive contains author metadata and is not an anonymous review attachment. No files are uploaded to the conference by this workflow.

The named source uses Alexander V. Mantzaris as corresponding author, followed by James H. Korris. `main.tex` embeds the supplied affiliations and emails; `authors.json` provides validation metadata. The working source defaults to anonymous mode and the submission archive to named mode. Use `\anonymoustrue` or `\anonymousfalse` to switch output.

Both anonymous and named PDFs are **12 pages including references**, with five figures, ten labeled equations, and two primary-comparison tables. The conference asks for papers preferably around twelve pages; its public instructions do not identify a hard maximum. We therefore adopt twelve pages including references as a conservative project ceiling, enforced by packaging and independent source rebuilds. Standard Springer fonts, margins, class/style files, equation sizes, and figure widths are retained. Editing removes redundant prose, abbreviates conference names in references, and improves float placement; essential definitions, primary comparisons, and limitations remain in `main.tex`. The final counts are recorded in `runtime/delivery_validation.json`.

The paper reports large temporal-explanation improvements under corruption and favorable native bootstrap contrasts, but neither approach meets the full joint success definition. Genuine-change noninferiority remains unresolved, and secondary five-date sign-flip tests do not reject.

From the study directory, after the completed analysis:

```bash
make -C paper
python3 -m runtime.package_artifacts --with-records
python3 -m runtime.audit_delivery
```

The packager rebuilds the named source bundle and checks that both author names appear in its proof. It also checks that the anonymous PDF contains neither author's name nor email. Numerical replay verifies recorded generations, rather than promising identical fresh LLM samples on another runtime. The independent delivery audit rebuilds named and anonymous versions from the extracted ZIP, checks PDF fonts and author modes, and compares every file in both record archives with its local original. It requires exactly one TeX source and one bibliography, all essential equations and primary comparison blocks, no supplement references, and no unused figure assets. Its report is kept outside the compact ZIP because it hashes those completed archives.

All project changes remain on `main`; pushing is left to the user. Large ZIP/tar archives, raw runs, environments, and model weights are intentionally excluded from Git. Compact result tables, figure data, manuscript sources, and audit manifests accompany the source commits. Preserve both local run-record archives separately if the Pod will be removed. Model weights are retrieved by their frozen public revision instead of redistributed in the archive.

Before submission, the authors should inspect the final scientific claims, names and affiliations, and AI-assistance disclosure. The work uses fresh synthetic worlds and actual UCI room-occupancy measurements. The real evaluation is one-room episodic replay with assigned sensing constraints, not operational intelligence validation. Untouched recordings and semi-synthetic injected faults are reported separately; unresolved comparisons and failure cases remain visible.
