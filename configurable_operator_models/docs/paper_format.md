# ICAISC 2027 paper layout

Verified on December 2, 2026 against the [ICAISC author instructions](https://icaisc.eu/#submission),
the [Springer author page](https://link.springer.com/series/558/information-for-authors-and-editors)
and its official downloaded LaTeX template. ICAISC requests an anonymous PDF
with nonanonymous source files for double-blind review. It prefers full papers
around 12 pages; the published instructions state no hard maximum.
The current anonymous and identified drafts are both 13 pages, as requested.
Editorial condensation preserves every equation, table, result, citation and
figure/caption; no margin, type-size or figure-size reduction was used.

`paper/main.tex` is the sole manuscript text source. Its local dependencies are
`references.bib`, the application storyboard and four empirical figure PDFs,
`llncs.cls`, and `splncs04.bst`. The latest anonymous PDF is `paper/main.pdf`.
The build copies these files to clean directories and compiles three versions:
the exact repository source, stripped anonymous source, and identified source.
Both source ZIPs are flat and have one `main.tex`; the identified one enables
the inline author block by default. Production figure descriptions are included
in the ZIPs as `DescriptionTexts.txt` and in the manuscript's `\Description`
commands. This is not a claim of fully tagged PDF accessibility.

The class (v2.25, September 3, 2026) and bibliography style match the publisher's
ZIP byte for byte. The paper uses its prescribed 12.2 by 19.3 cm printing area,
standard type sizes, T1 encoding, Times-style `newtxtext` and `newtxmath` with
`varvw`, numbered citations, and title-case section headings. Table captions
precede tables; figure captions follow figures. All five figures are vectors;
their smallest printed labels exceed 8 points. Build checks reject unresolved
references, bitmap fonts, missing descriptions and external manuscript inputs.

Alexander V. Mantzaris is first and corresponding author, followed by Haley
Stinebrickner and James H. Korris. The author confirmed that no competing
interests apply on December 2. Contact details and the supplied ORCID are in
the identified version; the review PDF remains anonymous. The disclosure uses
Springer's `credits` environment.

All compilation and checks run on RunPod. The existing TeX Live installation
needs `latexmk`, BibTeX, Poppler utilities and the standard packages named in
`main.tex`. The missing `newtx`, `tex-gyre` and `kastrup` packages were installed
from individual TeX Live archives into `/usr/local/share/texmf`, followed by
`mktexlsr` and `updmap-sys`; this avoids the 1.7 GB fonts-extra bundle. Exact
package hashes, maps, installation instructions and official-source snapshots
are retained outside Git under
`/workspace/operator_models_evidence/extension_v2/sources/conference_format/`.

[conference_format.json](../results/extension_v2/conference_format.json) records
the executed checks and final page counts. [paper_layout_migration.json](../results/extension_v2/paper_layout_migration.json)
records that flattening the previous draft preserved its rendered text exactly
before the template font, heading, author and declaration changes. No experiment,
hypothesis, result, figure byte or scientific source changed. Rebuild with the
commands in the [README](../README.md); use the historical source archives for
the superseded first-study manuscript.

[page_reduction.json](../results/extension_v2/page_reduction.json) verifies the
13-page revision against the preceding 14-page source. The preamble, abstract,
equations, tables, complete results block, figure environments, citation commands
and numerical tokens are preserved. Introductory context, methods exposition,
discussion and conclusion are shorter; the frozen methodology is unchanged.
