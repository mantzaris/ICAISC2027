.PHONY: all named supplement source-zip clean
all: main.pdf
named: named.pdf
supplement: supplement.pdf

OUTPUTS := main.pdf named.pdf supplement.pdf
FIGURES := $(filter-out $(OUTPUTS),$(wildcard *.pdf))
named.pdf: MODE := \def\NamedAuthors{1}
supplement.pdf: MODE := \def\BuildSupplement{1}
$(OUTPUTS): main.tex references.bib llncs.cls splncs04.bst $(FIGURES)
	pdflatex -jobname=$(basename $@) -interaction=nonstopmode -halt-on-error '$(MODE)\input{main.tex}'
	bibtex $(basename $@)
	pdflatex -jobname=$(basename $@) -interaction=nonstopmode -halt-on-error '$(MODE)\input{main.tex}'
	pdflatex -jobname=$(basename $@) -interaction=nonstopmode -halt-on-error '$(MODE)\input{main.tex}'

source-zip:
	python3 build_source_zip.py

clean:
	rm -f $(foreach name,main named supplement,$(addprefix $(name).,aux log out bbl blg toc)) DescriptionTexts.txt
