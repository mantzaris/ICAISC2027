.PHONY: all source-zip clean

all:
	latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex

source-zip: all
	python3 build_source_zip.py

clean:
	latexmk -c main.tex
