.PHONY: all named supplement clean
all: main.pdf
named: named.pdf
supplement: supplement.pdf

STYLES := llncs.cls splncs04.bst
FIGURES := $(filter-out main.pdf named.pdf supplement.pdf,$(wildcard *.pdf))
PAPER_INPUTS := main.tex references.bib $(STYLES) $(FIGURES)
LATEX_SOURCE := main.tex

main.pdf named.pdf: $(PAPER_INPUTS)
named.pdf: LATEX_SOURCE := \def\NamedAuthors{1}\input{main.tex}

supplement.pdf: ../supplement/supplement.tex $(wildcard ../supplement/*.tex ../figures/*.pdf) references.bib $(STYLES)
supplement.pdf: export TEXINPUTS := .:../supplement:
supplement.pdf: LATEX_SOURCE := ../supplement/supplement.tex

main.pdf named.pdf supplement.pdf:
	pdflatex -interaction=nonstopmode -halt-on-error -jobname=$(basename $@) '$(LATEX_SOURCE)'
	bibtex $(basename $@)
	pdflatex -interaction=nonstopmode -halt-on-error -jobname=$(basename $@) '$(LATEX_SOURCE)'
	pdflatex -interaction=nonstopmode -halt-on-error -jobname=$(basename $@) '$(LATEX_SOURCE)'

clean:
	$(RM) $(foreach job,main named supplement,$(addprefix $(job).,aux log out bbl blg toc fls fdb_latexmk synctex.gz)) DescriptionTexts.txt
