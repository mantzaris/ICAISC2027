# ICAISC 2027 submission files

Manuscript title: **Autonomous Metacognitive Collection Orchestration for Multi-Domain Intelligence: Generative Temporal Explanations**. The subtitle names the proposed method. Multi-domain intelligence is the intended application; validation uses synthetic and real multi-sensor proxies.

Edit the complete [main.tex](main.tex) and [supplement.tex](supplement.tex) directly. Each contains all of its text, equations, tables, captions, and anonymous/named author block, with no external TeX includes. The single [references.bib](references.bib) holds all bibliography entries. Figure PDFs and publisher class/style files remain separate assets. Table-formatting commands update marked blocks inside `supplement.tex`; they do not recreate section or table fragments. The submission ZIP has the same two complete TeX files and one bibliography.

The completed package contains the files below. Packaging checks experiment counts, the frozen scientific-source hash, replay, figure inputs, and PDF anonymity, and compiles the named sources. Temporary layout checks under `.runtime/` are not submission artifacts.

| File under `../artifacts/` | Intended use |
| --- | --- |
| `ICAISC2027_anonymous_review.pdf` | Main paper for double-blind review. |
| `ICAISC2027_submission_sources.zip` | LaTeX sources with the supplied author details, bibliography, class/style files, and figure PDFs. |
| `ICAISC2027_author_version.pdf` | Named proof for the authors to inspect. This is not the anonymous review PDF. |
| `ICAISC2027_anonymous_supplement.pdf` | Full follow-up comparisons, temporal rules, sole native-transition example, and preserved first-study details; use if the submission system accepts supplementary material. |
| `ICAISC2027_reproducibility.zip` | Compact study source, frozen protocol, development record, derived data, figures, and audits. |
| `ICAISC2027_run_records.tar.gz` | First-study compressed run records and source snapshots, produced with `--with-records`. |
| `ICAISC2027_followup_run_records.tar.gz` | Complete development/evaluation records for both new approaches on synthetic and real data. |
| `checksums.json` | SHA-256 hashes for the packaged files. |

The [official conference instructions](https://icaisc.eu/) specify an anonymized PDF accompanied by nonanonymized source files, and list December 22, 2026 as the paper deadline (checked November 25, 2026). The named source archive follows that instruction. The reproducibility archive contains author metadata and is not an anonymous review attachment. No files are uploaded to the conference by this workflow.

The named sources use Alexander V. Mantzaris as corresponding author, followed by James H. Korris. Both complete TeX files embed the supplied affiliations and emails; `authors.json` provides validation metadata. Working sources default to anonymous mode. In the submission archive, `main.tex` defaults to named mode and `supplement.tex` to anonymous mode; either source can be switched with `\anonymoustrue` or `\anonymousfalse`.

The updated anonymous main paper has 13 pages and five new figures. The anonymous supplement has 13 pages. The supplement enlarges the sole native-transition window (both prespecified selection rules coincide) and retains the original study's calibration and adverse-case figures. The final page counts are recorded in `runtime/delivery_validation.json`. The conference asks for papers preferably around twelve pages; the public instructions do not state a strict twelve-page cap. The paper reports large temporal-explanation improvements under corruption and favorable native bootstrap contrasts, but neither approach meets the full joint success definition. Genuine-change noninferiority remains unresolved, and secondary five-date sign-flip tests do not reject.

From the study directory, after the completed analysis:

```bash
make -C paper
python3 -m runtime.package_artifacts --with-records
python3 -m runtime.audit_delivery
```

The packager rebuilds the named source bundle and checks that both author names appear in its proof. It also checks that the anonymous PDFs contain neither author's name nor email. Numerical replay verifies recorded generations, rather than promising identical fresh LLM samples on another runtime. The independent delivery audit rebuilds both complete TeX files from the extracted ZIP, verifies the main source's anonymity switch, checks PDF fonts and author modes, and compares every file in both record archives with its local original. It also requires exactly two TeX sources and one bibliography, with no external TeX includes. Its report is kept outside the compact ZIP because it hashes those completed archives.

All project changes remain on `main`; pushing is left to the user. Large ZIP/tar archives, raw runs, environments, and model weights are intentionally excluded from Git. Compact result tables, figure data, manuscript sources, and audit manifests accompany the source commits. Preserve both local run-record archives separately if the Pod will be removed. Model weights are retrieved by their frozen public revision instead of redistributed in the archive.

Before submission, the authors should inspect the final scientific claims, names and affiliations, and AI-assistance disclosure. The work uses fresh synthetic worlds and actual UCI room-occupancy measurements. The real evaluation is one-room episodic replay with assigned sensing constraints, not operational intelligence validation. Untouched recordings and semi-synthetic injected faults are reported separately; unresolved comparisons and failure cases remain visible.
