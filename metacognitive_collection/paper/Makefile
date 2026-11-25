TEXINPUTS := $(CURDIR)/template/:$(TEXINPUTS)
export TEXINPUTS

all:
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

clean:
	latexmk -c main.tex
