# ICAISC 2027 submission files

The completed package contains the files below. Packaging checks experiment counts, the frozen scientific-source hash, replay, figure inputs, and PDF anonymity, and compiles the named sources. Temporary layout checks under `.runtime/` are not submission artifacts.

| File under `../artifacts/` | Intended use |
| --- | --- |
| `ICAISC2027_anonymous_review.pdf` | Main paper for double-blind review. |
| `ICAISC2027_submission_sources.zip` | LaTeX sources with the supplied author details, bibliography, class/style files, and figure PDFs. |
| `ICAISC2027_author_version.pdf` | Named proof for the authors to inspect. This is not the anonymous review PDF. |
| `ICAISC2027_anonymous_supplement.pdf` | Full comparisons, controller details, calibration, and the prespecified worst-case illustration; use if the submission system accepts supplementary material. |
| `ICAISC2027_reproducibility.zip` | Compact study source, frozen protocol, development record, derived data, figures, and audits. |
| `ICAISC2027_run_records.tar.gz` | Full compressed run records and source snapshots, produced with `--with-records`. |
| `checksums.json` | SHA-256 hashes for the packaged files. |

The [official conference instructions](https://icaisc.eu/) specify an anonymized PDF accompanied by nonanonymized source files, and currently list December 22, 2026 as the paper deadline. The named source archive follows that instruction. The reproducibility archive contains author metadata and is not an anonymous review attachment. No files are uploaded to the conference by this workflow.

The named sources use Alexander V. Mantzaris as corresponding author, followed by James H. Korris. Affiliations and emails come from the supplied author details in `authors.json`. The main working source defaults to anonymous mode. The source archive defaults to named mode and includes instructions for switching it.

The anonymous main paper has 13 pages, including references, and five main figures. The supplement has six pages and two further figures. The conference asks for papers preferably around twelve pages; the public instructions do not state a strict twelve-page cap. The results retain the unsuccessful hypotheses and do not claim established superiority over the temporal BED comparator.

From the study directory, after the completed analysis:

```bash
make -C paper
python3 -m runtime.package_artifacts --with-records
```

The packager rebuilds the named source bundle and checks that both author names appear in its proof. It also checks that the anonymous PDFs contain neither author's name nor email. Numerical replay verifies recorded generations, rather than promising identical fresh LLM samples on another runtime.

All project changes remain on `main`; pushing is left to the user. Large ZIP/tar archives, raw runs, environments, and model weights are intentionally excluded from Git. Compact result tables, figure data, manuscript sources, and audit manifests accompany the source commits. Preserve the local run-record archive separately if the Pod will be removed. Model weights are retrieved by their frozen public revision instead of redistributed in the archive.

Before submission, the authors should inspect the final scientific claims, names and affiliations, and AI-assistance disclosure. The work makes claims only about the recorded synthetic benchmark; the paper and supplement retain unresolved comparisons and failure cases.
