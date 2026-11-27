"""Fresh synthetic contexts and explicitly semi-synthetic USGS snapshots."""
from dataclasses import dataclass
import datetime as dt
import json
from pathlib import Path
import torch
from study.common import ROOT, tensor, digest, write_json
from study.real import timestamp
from .numerics import base_distribution, grids

UTC = dt.timezone.utc
CATCHMENTS = (("Wapsipinicon", "05421000", "05422000"),
              ("Maquoketa", "05416900", "05418500"),
              ("Turkey", "05411850", "05412500"))
SEEDS = {"development": 33000000, "evaluation": 44000000}


@dataclass
class Snapshot:
    key: str
    group: str
    split: str
    domain: str
    base: torch.Tensor
    values: torch.Tensor
    truth: int
    context: str
    start_time: str


@dataclass
class Case:
    key: str
    group: str
    snapshot: Snapshot
    structure: int
    values: torch.Tensor
    reports: list


def synthetic(split, count=64):
    result = []
    for index in range(count):
        generator = torch.Generator(device="cuda").manual_seed(SEEDS[split] + index)
        # Public calibration context varies independently of the sampled target.
        regime = ("specialist", "specialist", "redundant", "already_certain")[index % 4]
        u = torch.rand((), generator=generator, device="cuda", dtype=torch.float64)
        prior = (.25 + .50 * u if regime == "specialist" else .10 + .80 * u
                 if regime == "redundant" else .02 if index % 8 == 3 else .98)
        low = [.58, .94, .56, .58] if regime != "redundant" else [.88, .88, .75, .75]
        span = [.12, .05, .12, .12] if regime != "redundant" else [.08, .08, .10, .10]
        accuracy = tensor(low) + tensor(span) * torch.rand(4, generator=generator, device="cuda", dtype=torch.float64)
        base = base_distribution(prior, accuracy)[0]
        target = int(torch.rand((), generator=generator, device="cuda") < prior)
        match = torch.rand(4, generator=generator, device="cuda") < accuracy
        values = torch.where(match, tensor(target, dtype=torch.long), tensor(1 - target, dtype=torch.long))
        key = f"repair_{split}_synthetic_{index:04d}"
        result.append(Snapshot(key, key, split, "synthetic", base, values, target,
            "Four snapshot features A/B/C/D predict a binary target. B may use its original feature, a copy of A, a polarity reversal, or both edits. Report metadata identifies only its topic. Calibration regime: " + regime + ".", ""))
    return result


def reports(snapshot, structure, index, report_truth=.90):
    alias, flip = grids()["models"][structure].tolist()
    generator = torch.Generator(device="cuda").manual_seed(SEEDS[snapshot.split] + 900000 + index * 17 + structure)
    faithful = (torch.rand(2, generator=generator, device="cuda") < report_truth).tolist()
    bits = [alias if faithful[0] else 1 - alias, flip if faithful[1] else 1 - flip]
    text_sets = {
        "development": [
            ["Current lineage check: B retains its own feature computation. It is not copied from A. This describes processing lineage, not statistical independence of environmental variables.",
             "Current lineage check: B now republishes A's binary feature instead of its original feature. The same underlying reading therefore appears on both channels."],
            ["Current calibration check: B preserves its input polarity. A binary one stays one and a zero stays zero; no sign inversion is applied.",
             "Current calibration check: B reverses the polarity of its input. A binary one becomes zero and a zero becomes one after any copying step."]],
        "evaluation": [
            ["Routing declaration for this snapshot: B is produced by its own feature calculation; A is not its input. This declaration concerns implementation lineage, not unconditional statistical independence.",
             "Routing declaration for this snapshot: the feature on A is reused as B's input, replacing B's usual calculation. Agreement can therefore reflect a duplicated source."],
            ["Encoding declaration for this snapshot: B's input bits are passed through unchanged. There is no complement operation, including when an upstream channel supplies its input.",
             "Encoding declaration for this snapshot: the binary input to B is complemented before delivery: 0 maps to 1 and 1 maps to 0. Routing, if any, is applied before this complement."]]
    }
    result = []
    for topic in range(2):
        text = text_sets[snapshot.split][topic][bits[topic]]
        result.append(dict(id=f"r{topic}", topic=("lineage", "polarity")[topic], source="processing_desk_" + str(topic),
            issued=snapshot.start_time or "snapshot_start", arrival=0, expires=4, text=text,
            sha256=digest(text.encode()), declared_bit=bits[topic], faithful_to_structure=faithful[topic],
            provenance="Generated controlled processing notice; not a native operational report."))
    return result


def cases(snapshots, report_truth=.90):
    result = []
    domain_indices = {}
    for snapshot in snapshots:
        index = domain_indices.get(snapshot.domain, 0)
        domain_indices[snapshot.domain] = index + 1
        for structure in range(4):
            alias, flip = grids()["models"][structure].tolist()
            values = snapshot.values.clone()
            values[1] = (values[0] if alias else values[1]) ^ flip
            result.append(Case(snapshot.key + f"_g{structure}", snapshot.group, snapshot, structure,
                               values, reports(snapshot, structure, index, report_truth)))
    return result


def water(site, year):
    path = ROOT / "data/raw/repair/usgs" / f"{site}_{year}.json"
    rows = []; site_names = set()
    start = dt.datetime(year, 1, 1, tzinfo=UTC)
    end = dt.datetime(year + 1, 1, 1, tzinfo=UTC)
    for series in json.loads(path.read_text())["value"]["timeSeries"]:
        site_names.add(series["sourceInfo"]["siteName"])
        missing = float(series["variable"]["noDataValue"])
        for block in series["values"]:
            for row in block["value"]:
                value = float(row["value"])
                if value != missing:
                    rows.append(((timestamp(row["dateTime"]) - start).total_seconds(), value))
    if not rows: raise ValueError("No source observations: " + str(path))
    times = tensor([r[0] for r in rows]); values = tensor([r[1] for r in rows]); order = times.argsort(stable=True)
    times = times[order]; values = values[order]
    clocks = torch.arange(int((end - start).total_seconds() / 900), device="cuda", dtype=torch.float64) * 900
    indices = torch.searchsorted(times, clocks, right=True) - 1
    valid = (indices >= 0) & ((clocks - times[indices.clamp_min(0)]) <= 1800)
    grid = torch.where(valid, values[indices.clamp_min(0)], tensor(float("nan")))
    return grid, sorted(site_names)


def native_snapshots(split):
    if split == "evaluation" and not (ROOT / "repair/protocol.json").exists():
        raise RuntimeError("New catchment evaluation outcomes remain closed until freeze")
    signature = digest(Path(__file__).read_bytes())[:12]
    path = ROOT / "data/processed" / f"repair_{split}_{signature}.pt"
    if path.exists(): return torch.load(path, map_location="cuda", weights_only=False)
    worlds = []; inventory = []
    for name, upstream, downstream in CATCHMENTS:
        all_rows = []
        for year in ((2021, 2022, 2023) if split == "development" else (2021, 2022, 2024, 2025, 2026)):
            up, up_names = water(upstream, year); down, down_names = water(downstream, year)
            def change(values, lag):
                previous = torch.roll(values, lag)
                changed = values / previous.clamp_min(1e-12) - 1
                changed[(previous <= 0) | ~torch.isfinite(previous)] = float("nan")
                changed[:lag] = float("nan")
                return changed
            raw = torch.stack((change(down, 12), change(down, 96), change(up, 12), change(up, 96)), -1)
            encoded = (raw > tensor([.02, .05, .02, .05])).long()
            start = dt.datetime(year, 1, 1, tzinfo=UTC)
            current = dt.datetime(year, 1, 3, 12, tzinfo=UTC)
            ending = dt.datetime(year, 12, 29, tzinfo=UTC) if year != 2026 else dt.datetime(2026, 10, 29, tzinfo=UTC)
            step = 1 if year < 2023 else 14 if year == 2023 else 7
            while current < ending:
                i = int((current - start).total_seconds() / 900); future = i + 46 * 4
                eligible = (future < len(down) and bool(torch.isfinite(raw[i]).all()) and
                    bool(torch.isfinite(down[i])) and float(down[i]) > 0 and bool(torch.isfinite(down[future])))
                if eligible:
                    all_rows.append(dict(year=year, start=current, values=encoded[i].clone(), truth=int(down[future] > 1.10 * down[i])))
                current += dt.timedelta(days=step)
        calibration = [r for r in all_rows if r["year"] < 2023]
        features = torch.stack([r["values"] for r in calibration]); labels = tensor([r["truth"] for r in calibration])
        months = tensor([r["start"].month for r in calibration]); bits = grids()["bits"]
        # Declared smoothing around native calibration prototypes, no fitted claim of sensor accuracy.
        observation = torch.where(features[:, None, :] == bits[None, :, :], tensor(.90), tensor(.10)).prod(-1)
        retained = []
        for row in all_rows:
            if row["year"] < 2023: continue
            weights = (2 * torch.cos((months - row["start"].month) * (2 * torch.pi / 12))).softmax(0)
            base = torch.stack([((weights * (labels == z))[:, None] * observation).sum(0) for z in (0, 1)])
            key = f"repair_{split}_{name}_{row['start'].date()}"
            group = "fortnight_" + str((row["start"].date() - dt.date(2000, 1, 1)).days // 14)
            context = (f"{name}: original USGS upstream {upstream} ({up_names[0]}) and downstream {downstream} ({down_names[0]}). "
                       "A=downstream 3h rise; B=downstream 24h rise; C=upstream 3h rise; D=upstream 24h rise. "
                       "Reports describe controlled feature routing/encoding, not genuine station incidents.")
            worlds.append(Snapshot(key, group, split, "semi_native", base, row["values"], row["truth"], context, row["start"].isoformat()))
            retained.append(dict(key=key, start=row["start"].isoformat()))
        inventory.append(dict(catchment=name, upstream=upstream, downstream=downstream, calibration=len(calibration), eligible=len(retained), cases=retained))
    path.parent.mkdir(parents=True, exist_ok=True); torch.save(worlds, path)
    write_json(ROOT / "repair" / ("native_" + split + "_inventory.json"),
               dict(source_sha256=digest(Path(__file__).read_bytes()), cache_sha256=digest(path.read_bytes()),
                    cases=len(worlds), catchments=inventory, scope="Native observations and targets, controlled feature transformations and generated notices."))
    return worlds
