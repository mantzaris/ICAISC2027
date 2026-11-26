TEXINPUTS := $(CURDIR)/template/:$(TEXINPUTS)
export TEXINPUTS

all:
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error supplement.tex

clean:
	latexmk -c main.tex supplement.tex
