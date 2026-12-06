"""Match legacy renderer outputs to their verbatim table blocks in main.tex."""
import hashlib
import re
from pathlib import Path


def table_region(source, name):
    begin = f"% BEGIN TABLE {name}\n"
    end = f"% END TABLE {name}\n"
    if source.count(begin) != 1 or source.count(end) != 1:
        raise ValueError(f"Expected one table named {name} in main.tex")
    start = source.index(begin) + len(begin)
    return start, source.index(end, start)


def publication_hash(root, name):
    path = Path(name)
    if path.parent in (Path("paper"), Path("supplement")) and path.name.endswith("_table.tex"):
        source = (root / "paper/main.tex").read_text()
        start, end = table_region(source, path.stem)
        data = source[start:end].encode()
    else:
        data = (root / path).read_bytes()
    return hashlib.sha256(data).hexdigest()


def refresh():
    paper = Path(__file__).resolve().parents[1] / "paper"
    manuscript = paper / "main.tex"
    original = manuscript.read_text()
    source = original
    tables = paper.parent / "supplement"
    for path in sorted(tables.glob("*_table.tex")):
        start, end = table_region(source, path.stem)
        source = source[:start] + path.read_text() + source[end:]
    if source != original:
        manuscript.write_text(source)
    figures = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", source)
    for name in set(figures):
        data = (paper.parent / "figures" / name).read_bytes()
        target = paper / name
        if not target.exists() or target.read_bytes() != data:
            target.write_bytes(data)


if __name__ == "__main__":
    refresh()
