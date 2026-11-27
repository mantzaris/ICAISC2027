export TEXINPUTS := ./template:
export BSTINPUTS := ./template:
export BIBINPUTS := ../:

.PHONY: all named supplement clean
all: main.pdf
named: named.pdf
supplement: supplement.pdf
TEX_SOURCES := $(wildcard *.tex) ../references.bib $(wildcard ../figures/*.pdf)

main.pdf: $(TEX_SOURCES)
	pdflatex -interaction=nonstopmode -halt-on-error main.tex
	bibtex main
	pdflatex -interaction=nonstopmode -halt-on-error main.tex
	pdflatex -interaction=nonstopmode -halt-on-error main.tex

named.pdf: $(TEX_SOURCES)
	pdflatex -jobname=named -interaction=nonstopmode -halt-on-error '\def\NamedAuthors{1}\input{main.tex}'
	bibtex named
	pdflatex -jobname=named -interaction=nonstopmode -halt-on-error '\def\NamedAuthors{1}\input{main.tex}'
	pdflatex -jobname=named -interaction=nonstopmode -halt-on-error '\def\NamedAuthors{1}\input{main.tex}'

supplement.pdf: $(TEX_SOURCES)
	pdflatex -interaction=nonstopmode -halt-on-error supplement.tex
	bibtex supplement
	pdflatex -interaction=nonstopmode -halt-on-error supplement.tex
	pdflatex -interaction=nonstopmode -halt-on-error supplement.tex

clean:
	rm -f main.aux main.log main.out main.bbl main.blg main.toc named.aux named.log named.out named.bbl named.blg named.toc supplement.aux supplement.log supplement.out DescriptionTexts.txt
