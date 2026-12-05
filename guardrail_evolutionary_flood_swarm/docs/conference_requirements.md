# ICAISC 2027 manuscript requirements

Checked on December 4, 2026 for the 26th International Conference on Artificial Intelligence and Soft Computing, June 20–24, 2027.

## Initial submission

ICAISC requests a full paper in English, preferably around 12 pages, with an abstract, prior work, research objective, methods, results and references. Double-blind review requires an anonymous PDF and a separate set of sources containing the authors’ identities. Identifying details in acknowledgments, links and self-references should be removed from the review PDF. The conference lists December 22, 2026 as the submission date. [ICAISC author instructions and dates](https://icaisc.eu/)

The current [review PDF](../manuscript/main.pdf) is 12 pages including references. Its title page, running heads and PDF author metadata are anonymous. The manuscript directory contains the PDF, a single LaTeX source, one BibTeX database, the four figure PDFs and the named source ZIP.

## Springer proceedings format

ICAISC publishes in Lecture Notes in Artificial Intelligence, which uses the Springer LNCS proceedings template. The review PDF was built with the class and bibliography style from the publisher’s LaTeX download, LLNCS v2.25 (September 3, 2026) and `splncs04`. It uses the template’s Times text and math fonts, heading styles, caption spacing and 122 × 193 mm text area. [Springer instructions and template](https://link.springer.com/series/558/information-for-authors-and-editors)

The four vector figures have source descriptions and text callouts. Both tables and the displayed equations are editable LaTeX. All PDF fonts are embedded. The smallest figure lettering exceeds 6 points at its printed size. Figures 2 and 4 use 9-point plot labels for the legends and bar annotations that previously fell below the minimum after scaling. The recorded plot data match the original publication report. [Springer author instructions](https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/27852130/data/Instructions%20for%20Authors%20PDF)

The first page points to the AI assistance disclosure before the references. The figure and table captions state how Codex assisted. [Springer guidance for books and proceedings](https://cms-resources.apps.public.k8s.springernature.io/springer-cms/rest/v1/content/53830640/data/)

## Author information and final files

The review source keeps the publication-order author list and affiliations in LaTeX comments. To produce the named sources, replace the anonymous header with this commented block and compile with the same figures and bibliography. The [named source ZIP](../manuscript/named-source.zip) includes the publisher’s class and bibliography style in addition to the six manuscript inputs. Alexander V. Mantzaris is the corresponding author and James H. Korris is the second author. Both versions include the authors’ confirmed disclosure of no relevant competing interests. [ICAISC review policy](https://icaisc.eu/) and [Springer author instructions](https://link.springer.com/series/558/information-for-authors-and-editors)

After acceptance, ICAISC asks for the final LaTeX sources, figures, applicable templates and fonts, matching PDF and a consent-to-publish form signed by the corresponding author. [ICAISC final-paper requirements](https://icaisc.eu/)
