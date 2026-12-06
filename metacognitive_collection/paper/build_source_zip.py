"""Bundle the named submission sources after building the paper with latexmk."""
import os
import re
import tempfile
import zipfile
from pathlib import Path


def main():
    paper = Path(__file__).resolve().parent
    output = paper / 'ICAISC2027_submission_sources.zip'
    source = (paper / 'main.tex').read_text()
    named, switches = re.subn(r'^\\anonymous(?:true|false)$', r'\\anonymousfalse',
                              source, flags=re.MULTILINE)
    if switches != 1:
        raise ValueError('Expected one author-mode switch in main.tex')
    figures = re.findall(r'\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}', source)
    files = {'references.bib', 'main.bbl', 'llncs.cls', 'splncs04.bst'}
    for name in figures:
        if Path(name).name != name or Path(name).suffix != '.pdf':
            raise ValueError(f'Expected a figure PDF beside main.tex: {name}')
        files.add(name)

    entries = {name: (paper / name).read_bytes() for name in files}
    entries['main.tex'] = named.encode()
    entries['README.txt'] = (
        'Build the named paper with latexmk -pdf main.tex.\n'
        'Set \\anonymoustrue in main.tex to build the anonymous review copy.\n'
    ).encode()
    # Fixed entry timestamps keep the ZIP identical when the source is unchanged.
    with tempfile.TemporaryDirectory(dir=paper) as tmp:
        staged = Path(tmp) / output.name
        with zipfile.ZipFile(staged, 'w') as archive:
            for name, content in sorted(entries.items()):
                archive.writestr(zipfile.ZipInfo(name), content, zipfile.ZIP_DEFLATED)
        os.replace(staged, output)


if __name__ == '__main__':
    main()
