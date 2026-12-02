"""Presentation-only print sizing; frozen estimators, data and plot definitions.

Registered from the artificial reporting dry run before empirical analysis:
PDFs are scaled from 6.1 inches to the 4.8-inch LNCS text width. Enforce an
approximately 8-point minimum printed label and show both H2 effect intervals.
No data filtering, estimators, hypotheses or method selections are changed.
"""
import json

from matplotlib.figure import Figure
from matplotlib.text import Text
import yaml

from operator_models.common import file_hash,require_runpod,write_json
from operator_models.figures import build_figures
from operator_models.protocol import project_root

require_runpod()
root=project_root()
summary=json.loads((root/"results/summary.json").read_text())
original_save=Figure.savefig


def save_with_print_sizes(figure,filename,*args,**kwargs):
    if "figure3." in str(filename) and not getattr(figure,"_operator_h2_interval_label",False):
        labels=[]
        for role,name in (("auditor_1","Gemma"),("auditor_2","Ministral")):
            result=summary["H2"]["judges"][role]["effect"]
            if result["estimate"] is None:
                labels.append(f"{name}: no eligible cases")
            else:
                labels.append(f"{name}: {result['estimate']:.2f} [{result['lower']:.2f}, {result['upper']:.2f}]")
        figure.suptitle("Ledger − record failure difference (95% interval)\n"+"; ".join(labels),fontsize=10.2)
        figure._operator_h2_interval_label=True
    for text in figure.findobj(Text):
        if text.get_fontsize()<10.2:
            text.set_fontsize(10.2)
    return original_save(figure,filename,*args,**kwargs)


Figure.savefig=save_with_print_sizes
build_figures(yaml.safe_load((root/"configs/protocol.yaml").read_text()))
path=root/"results/manifests/figures.json"
manifest=json.loads(path.read_text())
manifest["presentation_extension"]=dict(script="scripts/render_print_figures.py",sha256=file_hash(__file__),
    purpose="Print font sizing and display of both already-computed H2 intervals; no scientific-result changes.")
write_json(path,manifest)
