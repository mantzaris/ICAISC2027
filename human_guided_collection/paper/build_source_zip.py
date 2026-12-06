"""Package the named conference source and its anonymous supplement from main.tex."""
import re
import tempfile
import zipfile
from pathlib import Path


def main():
    paper = Path(__file__).resolve().parent
    output = paper / "ICAISC2027_named_source.zip"
    source = (paper / "main.tex").read_text()
    # The review copy in Git defaults to anonymous. The uploaded source defaults
    # to named authors for the article while the supplement stays anonymous.
    switch = "\\def\\NamedAuthors{1}\n"
    named = source if source.startswith(switch) else switch + source
    figures = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", source)
    files = {"references.bib", "llncs.cls", "splncs04.bst", "Makefile", "build_source_zip.py"}
    for name in figures:
        if Path(name).name != name or Path(name).suffix != ".pdf":
            raise ValueError(f"Expected a figure PDF beside main.tex: {name}")
        files.add(name)
    entries = {name: (paper / name).read_bytes() for name in files}
    entries["main.tex"] = named.encode()
    entries["README.txt"] = (
        "Run make or latexmk -pdf main.tex to build the named paper.\n"
        "Run make supplement to build the anonymous supporting material.\n"
    ).encode()
    with tempfile.TemporaryDirectory(dir=paper) as temp:
        staged = Path(temp) / output.name
        with zipfile.ZipFile(staged, "w") as archive:
            for name, data in sorted(entries.items()):
                archive.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED)
        staged.replace(output)


if __name__ == "__main__":
    main()
