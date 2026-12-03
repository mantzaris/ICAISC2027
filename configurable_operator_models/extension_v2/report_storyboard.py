"""Draw the application overview locally; no new scenario or outcome selection."""
from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.text import Text

from report_environment import execution, file_hash, now, PROJECT, require_lock, write_json
from report_paper import replace_block, sync_figure


PAPER_TITLE = "From Generative Models to Dispatch Exercises: Configurable Operators with Auditable Decision Traces"
BID_TITLE = "Configurable Operator Decision Models for Constructive Test and Evaluation Simulations"
BID_URL = "https://www.sbir.gov/topics/13095"
INK = "#26374b"
MUTED = "#536477"
LINE = "#cbd6df"
BLUE = "#3d709c"
TEAL = "#187d80"
GOLD = "#ba772b"
PURPLE = "#79559b"
MIN_FONT = 13.5


def main():
    lock = require_lock()
    results = PROJECT / "results/extension_v2"
    case_path = results / "illustrative_case.json"
    case = json.loads(case_path.read_text())
    previous = json.loads((results / "storyboard.json").read_text())
    if (previous["case_source_sha256"] != file_hash(case_path)
            or previous["trace_id"] != case["trace_id"]
            or previous["protocol_hash"] != lock["protocol_hash"]):
        raise RuntimeError("Recorded storyboard evidence changed")
    claim = case["explanation"]["claims"][0]
    ledger = previous["source_ledger_item"]
    probability_change_pp = -100 * claim["action_probability_effect"]
    assert previous["inset"]["hidden_minus_base_probability_pp"] == probability_change_pp
    assert previous["inset"]["sampled_delay_minutes"] == case["delay"] == 4
    assert previous["inset"]["action"] == case["action"] == "wait"
    assert previous["inset"]["operator"] == "project_P"
    # Reuse the prospectively chosen case and previously verified ledger metadata.
    # Do not select another trace or rerun any model locally.

    caption = (
        "Application storyboard for configurable operator decision models. "
        "(1) Assemble municipal requests and available crews. (2) Set synthetic operator profiles. "
        "(3) Repeat scenarios with shared random seeds and save actions and delays. "
        "(4) Replay decisions, compare simulated outcomes and inspect evidence contrasts. "
        "The map and run paths are schematic. The inset uses the prospectively selected nominal "
        f"controlled-operator trace from a synthetic world: a {case['delay']}-minute wait and a "
        f"{abs(probability_change_pp):.2f} percentage-point decrease in wait probability when one "
        "reported urgency is hidden. This is a model-output contrast; pp denotes percentage points. "
        "NYC arrivals are observed where used; decisions and service outcomes are simulated."
    )
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": MIN_FONT,
        "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "operator-storyboard-v1"})
    fig = plt.figure(figsize=(7.8, 6.63), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 1000), ylim=(0, 850))
    ax.set_axis_off()
    labels = []

    def text(x, y, value, size=MIN_FONT, color=INK, weight="normal", ha="left", va="center", **kwargs):
        item = ax.text(x, y, value, fontsize=size, color=color, weight=weight,
            ha=ha, va=va, linespacing=1.12, **kwargs)
        labels.append(item)
        return item

    def box(x, y, w, h, fill="white", edge=LINE, radius=10, lw=1):
        item = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}",
            linewidth=lw, edgecolor=edge, facecolor=fill)
        ax.add_patch(item)
        return item

    def arrow(start, end, color=LINE, lw=1.7, style="-|>", **kwargs):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=13,
            linewidth=lw, color=color, **kwargs))

    def panel(x, y, n, title, h):
        box(x, y, 460, h, fill="#f7f9fb", radius=14)
        ax.add_patch(Circle((x+31, y+h-35), 17, color=INK))
        text(x+31, y+h-35, str(n), color="white", weight="bold", ha="center")
        text(x+61, y+h-35, title, size=16.5, weight="bold")

    def tree(x, y, scale=1):
        ax.plot([x, x+10*scale], [y, y+24*scale], color="#86644d", lw=3)
        for dx, dy, r in ((-2, 24, 12), (12, 32, 15), (24, 24, 11)):
            ax.add_patch(Circle((x+dx*scale, y+dy*scale), r*scale, fc="#77a98a", ec="none"))

    def truck(x, y, color=BLUE):
        ax.add_patch(Rectangle((x, y), 40, 23, fc=color, ec="none"))
        ax.add_patch(Polygon([(x+40,y), (x+57,y), (x+57,y+15), (x+47,y+23), (x+40,y+23)], fc=color))
        ax.add_patch(Rectangle((x+44, y+12), 9, 7, fc="#e6f1f5", ec="none"))
        for dx in (11, 46): ax.add_patch(Circle((x+dx, y), 6, fc=INK, ec="white", lw=.7))

    def person(x, y, color):
        ax.add_patch(Circle((x, y+8), 10, fc=color, ec="none"))
        ax.add_patch(FancyBboxPatch((x-16, y-21), 32, 19,
            boxstyle="round,pad=0,rounding_size=8", fc=color, ec="none"))

    text(500, 817, "One scenario, configurable operators", size=21, weight="bold", ha="center")
    text(500, 783, "Municipal dispatch as a constructive simulation example", color=MUTED, ha="center")
    panel(20, 465, 1, "Define a scenario", 285)
    panel(520, 465, 2, "Configure operators", 285)
    panel(20, 92, 3, "Run matched exercises", 320)
    panel(520, 92, 4, "Inspect and compare", 320)
    arrow((485,607), (515,607), color=MUTED)
    # Connect the two rows in reading order, with a labelled shared-input link.
    ax.plot([750,750,250,250], [460,439,439,419], color=LINE, lw=1.4)
    arrow((250,439),(250,416), color=MUTED)
    text(500,439,"Shared scenario + random seeds",color=MUTED,ha="center",
        bbox=dict(facecolor="white",edgecolor="none",pad=2))
    arrow((485,245),(515,245),color=MUTED)

    # A schematic town: no real coordinates or invented measured outcome paths.
    box(42,535,225,153,fill="#eef3f2",edge="none",radius=7)
    for y in (563,622,670): ax.plot([45,264],[y,y],color="white",lw=6,solid_capstyle="butt",zorder=1.1)
    for x in (84,160,235): ax.plot([x,x],[538,685],color="white",lw=6,solid_capstyle="butt",zorder=1.1)
    for x,y,w,h in ((47,636,24,22),(98,637,42,20),(178,635,40,25),(101,575,36,28),(179,576,38,27)):
        box(x,y,w,h,fill="#cdd8dc",edge="none",radius=3)
    tree(105,652,.75)
    truck(185,553)
    for item in ax.patches[-7:]:item.set_zorder(1.2)
    for y in (591,598,605):
        ax.plot([48,54,60,66,72],[y,y+2,y,y+2,y],color="#509bb9",lw=1.5)
    # Match request icons with direct labels, rather than a separate legend.
    tree(284,654,.55)
    text(322,667,"Fallen trees")
    for y in (612,619):ax.plot([286,293,300,307],[y,y+3,y,y+3],color="#509bb9",lw=1.8)
    text(322,617,"Drainage")
    truck(279,557)
    text(345,568,"Crews")
    text(42,507,"NYC arrivals + synthetic worlds",color=MUTED)
    text(42,481,"Requests compete for crews",color=MUTED)

    profile_specs = [
        ("quick","Quick","Short decision delay",GOLD),
        ("careful","Careful","Verify stale reports",TEAL),
        ("low_information","Limited information","Some reports hidden",PURPLE),
    ]
    for (key,name,description,color), y in zip(profile_specs,(635,565,495)):
        box(542,y,416,61,fill="white",edge="#dfe5eb",radius=8)
        person(570,y+31,color)
        text(604,y+41,name,size=14.5,weight="bold",color=color)
        text(604,y+17,description,color=MUTED)

    # Process lanes are schematic; their node positions encode no timing metric.
    for x,name in ((218,"View"),(319,"Decide"),(420,"Act")):
        text(x,329,name,size=MIN_FONT,ha="center",color=MUTED)
    for (key,name,description,color),y in zip(profile_specs,(280,220,160)):
        label="Limited\ninfo." if key=="low_information" else name
        text(45,y,label,color=color,weight="bold")
        for a,b in ((232,303),(333,404)):arrow((a,y),(b,y),color=color,lw=1.4)
        for x in (218,319,420):
            ax.add_patch(Circle((x,y),13,fc="white",ec=color,lw=1.8))
            ax.add_patch(Circle((x,y),4,fc=color,ec="none"))
    text(250,112,"Save each action and its delay",color=MUTED,ha="center")

    # Only this inset contains measured values, from the prospectively fixed case.
    box(542,231,416,111,fill="white",edge="#99bbb8",radius=8,lw=1.1)
    text(558,322,"Recorded nominal trace",color=TEAL,weight="bold")
    text(558,295,f"Action: wait  |  Delay: {case['delay']} min",weight="bold")
    text(558,268,"Hide one urgency report:",color=MUTED)
    text(558,246,f"Wait probability falls {abs(probability_change_pp):.2f} pp",color=TEAL)
    for y,label in ((202,"Replay the decision sequence"),(166,"Compare scenario consequences"),(130,"Inspect supporting evidence")):
        ax.add_patch(Circle((553,y),4,fc=TEAL,ec="none"))
        text(568,y,label)

    text(500,54,"Repeatable exercises  /  sensitivity analysis  /  trace inspection",ha="center",weight="bold")
    text(500,26,"Schematic workflow; inset from a recorded synthetic run",ha="center",color=MUTED)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    canvas = fig.bbox
    outside = [t.get_text() for t in labels if not canvas.contains(*t.get_window_extent(renderer).get_points()[0])
        or not canvas.contains(*t.get_window_extent(renderer).get_points()[1])]
    if outside:raise RuntimeError(f"Cropped text: {outside}")
    scale = (122/25.4)/fig.get_size_inches()[0]
    minimum = min(t.get_fontsize()*scale for t in labels)
    if minimum < 8:raise RuntimeError("Overview text below eight points in the paper")
    output = PROJECT / "figures/extension_v2"
    for suffix in ("pdf","svg","png"):
        options = dict(dpi=180)
        if suffix=="pdf": options["metadata"]=dict(Title="One scenario, configurable operators",Creator="Local Matplotlib",CreationDate=None,ModDate=None)
        if suffix=="svg": options["metadata"]=dict(Date=None)
        fig.savefig(output/f"application_storyboard.{suffix}",**options)
    plt.close(fig)
    sync_figure("application_storyboard.pdf")
    narrative = (
        "Figure~\\ref{fig:application} illustrates the intended application: an exercise designer "
        "configures synthetic participants, runs matched municipal scenarios, and inspects "
        "their decisions and consequences. Its recorded inset uses the same prospectively "
        "selected case discussed in the results.\n\n"
        "\\begin{figure}[tbp]\\centering\n"
        "\\includegraphics[width=\\linewidth]{application_storyboard.pdf}\n"
        "\\Description{Four connected panels show municipal scenario setup, synthetic operator configuration, repeated runs with shared seeds, and decision replay with evidence contrasts. The recorded inset shows a four-minute wait and a 1.14 percentage-point decrease in wait probability when reported urgency is hidden. The map and paths are schematic; the inset is a model-output contrast.}\n"
        "\\caption{"+caption.replace("%",r"\%")+"}\\label{fig:application}\n"
        "\\end{figure}\n"
    )
    replace_block("STORYBOARD",narrative)
    record=dict(timestamp=now(),execution=execution(),matplotlib_version=matplotlib.__version__,protocol_hash=lock["protocol_hash"],scientific_source_commit=lock["source_commit"],
        paper_title=PAPER_TITLE,bid_title=BID_TITLE,bid_url=BID_URL,caption=caption,
        width_inches=7.8,minimum_printed_text_points=minimum,all_text_inside_canvas=True,
        source_sha256=file_hash(Path(__file__)),case_source_sha256=file_hash(case_path),
        trace_id=case["trace_id"],case_selection_rule=case["selection_rule"],
        source_record_sha256=previous["source_record_sha256"],source_ledger_item=ledger,
        inset=dict(profile=case["profile"],operator=previous["inset"]["operator"],action=case["action"],
            sampled_delay_minutes=case["delay"],evidence_id=claim["evidence_id"],
            hidden_minus_base_probability_pp=probability_change_pp,directionally_eligible=case["eligible"]),
        profile_ids=[p[0] for p in profile_specs],
        scope="Presentation-only storyboard; schematic geography and run paths. Only the labelled inset reports an existing recorded case. No new outcomes, tests, case selection, or human-learning claims.",
        files={s:file_hash(output/f"application_storyboard.{s}") for s in ("pdf","svg","png")})
    write_json(results/"storyboard.json",record)
    print(json.dumps(dict(files=list(record["files"]),minimum_printed_text_points=minimum,inset=record["inset"])),flush=True)


if __name__=="__main__":main()
