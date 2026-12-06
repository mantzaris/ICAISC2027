"""Resolve publication files recorded before the supplement got its own directory."""
import hashlib
from pathlib import Path
import re
from runtime.publication_tables import publication_hash


def figure_names(source):
    return re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", source.read_text())


def manuscript_sources(paper):
    main = paper / "main.tex"
    names = ["references.bib", "llncs.cls", "splncs04.bst", "Makefile", "build_source_zip.py", *figure_names(main)]
    return [main, *(paper / name for name in names)]


def verify_publication(root, renderer, receipt):
    source = (root / renderer).read_bytes()
    expected = receipt["script_sha256"]
    old_tables = any(name.startswith("paper/") and name.endswith(".tex")
                     for name in receipt["artifacts"])
    if hashlib.sha256(source).hexdigest() != expected and old_tables:
        # Earlier receipts hash the same renderer with its original table directory.
        # Reconstruct those exact bytes so that all other source changes still fail.
        source = source.replace(b'"supplement/', b'"paper/').replace(b'"supplement"', b'"paper"')
    if hashlib.sha256(source).hexdigest() != expected:
        raise ValueError("Publication renderer differs from its recorded source: " + renderer)

    for field in ("source_artifacts", "source_hashes", "artifacts"):
        for name, checksum in receipt.get(field, {}).items():
            path = Path(name)
            if path.parent == Path("paper") and path.suffix == ".tex" and path.name != "main.tex":
                path = Path("supplement") / path.name
            if hashlib.sha256((root / path).read_bytes()).hexdigest() != checksum:
                raise ValueError("Publication artifact changed: " + name)
            if path.parent == Path("supplement") and path.name.endswith("_table.tex"):
                if publication_hash(root, path) != checksum:
                    raise ValueError("Manuscript table differs from its recorded source: " + name)
