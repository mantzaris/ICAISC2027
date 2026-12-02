"""Maintain the single manuscript source and its local figure assets."""
import shutil

from operator_models.common import require_runpod
from study import PROJECT


PAPER = PROJECT / "paper"
FIGURES = ["application_storyboard.pdf", *[f"figure{i}.pdf" for i in range(1, 5)]]


def replace_block(name, content):
    """Refresh one explicit data-derived block without rewriting authored sections."""
    require_runpod()
    path = PAPER / "main.tex"
    text = path.read_text()
    start = f"% BEGIN GENERATED: {name.upper()}"
    end = f"% END GENERATED: {name.upper()}"
    if text.count(start) != 1 or text.count(end) != 1:
        raise RuntimeError(f"The sole manuscript source must contain one {name} block")
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    clean = "\n".join(line.rstrip() for line in content.strip().splitlines())
    path.write_text(before + start + "\n" + clean + "\n" + end + after)


def sync_figure(name):
    require_runpod()
    if name not in FIGURES:
        raise ValueError(f"Unexpected paper figure: {name}")
    shutil.copyfile(PROJECT / "figures/extension_v2" / name, PAPER / name)
