"""Fresh synthetic tasks and native chronological data preparation on CUDA."""
from dataclasses import dataclass
import bisect
import csv
import datetime as dt
import io
import json
import re
import zipfile
import torch
from study.common import ROOT, tensor, digest, write_json
from study.real import CATCHMENTS, timestamp, scoped_report

UTC = dt.timezone.utc
START = dt.datetime(2021, 1, 1, tzinfo=UTC)
END = dt.datetime(2026, 11, 1, tzinfo=UTC)
N = int((END - START).total_seconds() // 900)
PREDICATES = ("nominal", "fault_A", "fault_B", "shared_AB", "world_change")
NATIVE_PREDICATES = ("rain_likely", "rain_unlikely", "upstream_rising", "downstream_rising")
SEED_BASE = {"development": 8700000, "evaluation": 19800000}
SITE_LABELS = {
    "Cedar": ("Cedar River at Waterloo, IA", "Cedar River at Cedar Rapids, IA"),
    "Iowa": ("Iowa River at Iowa City, IA", "Iowa River at Wapello, IA"),
    "Skunk": ("South Skunk River near Oskaloosa, IA", "Skunk River at Augusta, IA")}


@dataclass
class World:
    key: str
    split: str
    group: str
    domain: str
    condition: str
    regime: str
    values: torch.Tensor
    truth: int
    reports: list
    hypotheses: torch.Tensor
    target: torch.Tensor
    prior: torch.Tensor
    features: torch.Tensor
    source_names: list
    start_time: str = ""
    context: str = ""


def synthetic(split, per_regime=8):
    entries = [[z, 0, 99] for z in (0, 1)]
    entries += [[z, cause, onset] for z in (0, 1) for cause in range(1, 5) for onset in (4, 8)]
    hypotheses = tensor(entries, dtype=torch.long)
    z, cause, onset = hypotheses.T
    time = torch.arange(12, device="cuda")[:, None]
    active = time >= onset[None, :]
    process = z[None, :].expand(12, -1).clone()
    process = torch.where((cause == 4)[None, :] & ~active, 1 - process, process)
    a = torch.where(((cause == 1) | (cause == 3))[None, :] & active, 1 - process, process)
    b = torch.where(((cause == 2) | (cause == 3))[None, :] & active, 1 - process, process)
    diagnostic = ((cause >= 1) & (cause <= 3))[None, :] & active
    signals = torch.stack((a, b, diagnostic.expand(12, -1).long(), process), -1)
    accuracy = tensor([.85, .90, .95, .95])
    likelihood = torch.where(signals.bool(), accuracy, 1 - accuracy)
    prior = torch.where(cause == 0, tensor(.2), tensor(.0375)); prior /= prior.sum()
    worlds = []
    seed_base = SEED_BASE[split]
    for regime, name in enumerate(("stable", "single_fault", "shared_fault", "change")):
        for index in range(per_regime):
            generator = torch.Generator(device="cuda").manual_seed(seed_base + regime * 10000 + index)
            truth = int(torch.randint(2, (), device="cuda", generator=generator))
            start = 4 if index % 2 == 0 else 8
            code = (0, 1 if (index // 2) % 2 == 0 else 2, 3, 4)[regime]
            match = (z == truth) & (cause == code)
            if code: match &= onset == start
            actual = likelihood[:, int(match.nonzero()[0]), :]
            values = (torch.rand((12, 4), device="cuda", generator=generator) < actual).long()
            for condition in ("useful", "misleading", "irrelevant"):
                claim = code if condition == "useful" else (code + 2) % 5
                terms = (
                    "Instrument inspection found correct polarity on A and B, and the process operator expects its state to remain unchanged throughout this interval.",
                    f"Source A may report the opposite polarity starting at epoch {start}; this servicing does not affect B.",
                    f"Source B may report the opposite polarity starting at epoch {start}; this servicing does not affect A.",
                    f"Sources A and B may both reverse polarity from epoch {start} because they share a serviced relay.",
                    f"The process itself may change to its opposite state at epoch {start}; this is not a sensor polarity fault."
                )
                if split == "evaluation":
                    terms = (
                        "A status check found the two process indicators correctly signed; no change of the monitored process is expected during the interval.",
                        f"A calibration operation could invert A's sign beginning at epoch {start}. Channel B has separate equipment.",
                        f"Channel B's sign could be inverted by calibration beginning at epoch {start}. A uses separate equipment.",
                        f"A common relay intervention beginning at epoch {start} can invert both A and B, making agreement misleading.",
                        f"A genuine change of process state is possible at epoch {start}. Differing readings need not imply a failed sensor."
                    )
                body = terms[claim] if condition != "irrelevant" else "The cafeteria menu and office wall colors will change; this notice makes no claim about sensors or process state."
                reports = [dict(id="r0", arrival=0, expires=12, group="protocol",
                                text="Operational protocol: sensor C tests whether a polarity fault is active. It does not directly measure process state. This protocol asserts no particular fault or process state."),
                           dict(id="r1", arrival=3, expires=12, group="operations", text=body),
                           dict(id="r2", arrival=7, expires=12, group="operations", text="Reissued advisory: " + body)]
                for report in reports:
                    report.update(sha256=digest(report["text"].encode()), issue_time=report["arrival"])
                    # Evaluator-only semantic labels; actors see only passage fields.
                    report["semantic_label"] = (None if report["id"] == "r0" or condition == "irrelevant"
                        else dict(predicate=PREDICATES[claim], onset=99 if claim == 0 else start))
                group = f"fresh_{split}_{name}_{index:04d}"
                worlds.append(World(group + "_" + condition, split, group, "synthetic", condition, name,
                    values.clone(), truth, reports, hypotheses, z.double(), prior, likelihood,
                    ["A fast process indicator", "B second process indicator", "C polarity-fault diagnostic", "D independent process check"],
                    context="A/B report the process, C detects any active A/B polarity fault, and D independently measures the process. Accuracy A=.85, B=.90, C=.95, D=.95. The terminal process is the target. Fault onset can be epoch 4 or 8."))
    return worlds


def paths(kind, pattern, include_fresh):
    found = list((ROOT / "data/raw" / kind).glob(pattern))
    if include_fresh: found += list((ROOT / "data/raw/followup" / kind).glob(pattern))
    return sorted(found)


def grid(records, age):
    if not records: raise ValueError("Empty native record set")
    times = tensor([r[0] for r in records]); values = tensor([r[1] for r in records])
    order = times.argsort(stable=True); times = times[order]; values = values[order]
    clocks = torch.arange(N, device="cuda", dtype=torch.float64) * 900
    index = torch.searchsorted(times, clocks, right=True) - 1
    valid = (index >= 0) & (clocks - times[index.clamp_min(0)] <= age)
    return torch.where(valid, values[index.clamp_min(0)], tensor(float("nan")))


def water(site, include_fresh):
    records = []
    for path in paths("usgs", site + "_*.json", include_fresh):
        years = ("2021", "2022", "2026") if include_fresh else ("2021", "2022", "2023")
        if not path.stem.endswith(years): continue
        for series in json.loads(path.read_text())["value"]["timeSeries"]:
            missing = float(series["variable"]["noDataValue"])
            for block in series["values"]:
                for row in block["value"]:
                    value = float(row["value"])
                    if value != missing:
                        records.append(((timestamp(row["dateTime"]) - START).total_seconds(), value))
    return grid(records, 1800)


def weather(station, include_fresh):
    records = []
    for path in paths("asos", station + "_*.csv", include_fresh):
        years = ("2021", "2022", "2026") if include_fresh else ("2021", "2022", "2023")
        if not path.stem.endswith(years): continue
        for row in csv.DictReader(io.StringIO(path.read_text())):
            value = row["p01i"]
            if value in ("M", ""): continue
            records.append(((timestamp(row["valid"] + "+00:00") - START).total_seconds(),
                            0. if value == "T" else float(value)))
    return grid(records, 5400)


def report_index(include_fresh):
    records = []
    for path in paths("reports", "*DVN_*.zip", include_fresh):
        years = ("2021", "2022", "2026") if include_fresh else ("2021", "2022", "2023")
        if not any("_" + year + "_" in path.name for year in years): continue
        with zipfile.ZipFile(path) as archive:
            for member in archive.namelist():
                match = re.search(r"_(\d{12})", member)
                if not match: continue
                issued = dt.datetime.strptime(match[1], "%Y%m%d%H%M").replace(tzinfo=UTC)
                text = " ".join(archive.read(member).decode("utf-8", errors="replace").split())
                records.append(dict(issued=issued, full_text=text, text=text[:6000], product=path.name.split("_")[0],
                                    archive=str(path.relative_to(ROOT)), member=member, full_sha256=digest(text.encode())))
    records.sort(key=lambda r: (r["issued"], r["product"], r["member"]))
    return records


def native_reports(records, keys, instant, name):
    lower = bisect.bisect_left(keys, instant - dt.timedelta(hours=12))
    upper = bisect.bisect_right(keys, instant + dt.timedelta(hours=22) - dt.timedelta(minutes=5))
    # Selection is causal at each review: latest AFD and latest river-specific FLS.
    candidates = records[lower:upper]; selected = {}
    for epoch in (0, 4, 8):
        current = instant + dt.timedelta(hours=2 * epoch) - dt.timedelta(minutes=5)
        for product in ("AFDDVN", "FLSDVN"):
            eligible = [r for r in candidates if r["product"] == product and r["issued"] <= current
                        and (product != "FLSDVN" or (name + " River").lower() in r["full_text"].lower())]
            if not eligible: continue
            row = eligible[-1]; key = (row["issued"], row["product"])
            if key in selected: continue
            item = scoped_report(row, name) if product == "FLSDVN" else {k: v for k, v in row.items() if k != "full_text"}
            issued = item.pop("issued")
            arrival = max(0, int(((issued + dt.timedelta(minutes=5) - instant).total_seconds() + 7199) // 7200))
            item.update(id=f"r{len(selected)}", arrival=arrival, expires=min(12, epoch + 4),
                        group="NWS_DVN", issue_time=issued.isoformat(), sha256=digest(item["text"].encode()))
            selected[key] = item
    return list(selected.values())


def prepare_native(split):
    if split not in ("development", "evaluation"): raise ValueError(split)
    if split == "evaluation" and not (ROOT / "followup/protocol.json").exists():
        raise RuntimeError("Fresh native outcomes must remain unopened until follow-up freeze")
    source_signature = digest((ROOT / "followup/data.py").read_bytes())[:12]
    cache = ROOT / "data/processed" / f"followup_{split}_{source_signature}.pt"
    if cache.exists(): return torch.load(cache, map_location="cuda", weights_only=False)
    fresh = split == "evaluation"
    records = report_index(fresh); keys = [r["issued"] for r in records]
    worlds = []; metadata = []
    for config in CATCHMENTS:
        down = water(config["down"], fresh); up = water(config["up"], fresh); rain = weather(config["station"], fresh)
        def ratio_change(x, lag):
            y = x / torch.roll(x, lag).clamp_min(1e-6) - 1
            y[:lag] = float("nan")
            return y
        raw = torch.stack((ratio_change(up, 12), ratio_change(up, 96), rain, ratio_change(down, 12)), -1)
        threshold = tensor([.02, .05, .01, .02])
        encoded = torch.where(torch.isfinite(raw), (raw > threshold).long(), torch.full_like(raw, -1, dtype=torch.long))
        episodes = []
        ranges = [("calibration", dt.datetime(2021, 1, 3, 12, tzinfo=UTC), dt.datetime(2022, 12, 29, tzinfo=UTC), 1)]
        ranges += [(split, dt.datetime(2023 if split == "development" else 2026, 1, 3, 12, tzinfo=UTC),
                    dt.datetime(2023, 12, 29, tzinfo=UTC) if split == "development" else dt.datetime(2026, 10, 29, tzinfo=UTC),
                    14 if split == "development" else 3)]
        for partition, current, end, days in ranges:
            while current < end:
                index = int((current - START).total_seconds() // 900)
                target_index = index + 46 * 4
                values = encoded[index:index + 12 * 8:8].clone()
                if (target_index < N and torch.isfinite(down[target_index]) and torch.isfinite(down[index])
                        and float(down[index]) > 0 and bool((values >= 0).any(0).all())):
                    target = int(down[target_index] > 1.10 * down[index])
                    episodes.append(dict(key=f"extended_{config['name']}_{current.date()}", split=partition,
                        start=current, values=values, truth=target,
                        reports=[] if partition == "calibration" else native_reports(records, keys, current, config["name"])))
                current += dt.timedelta(days=days)
        calibration = [e for e in episodes if e["split"] == "calibration"]
        features = torch.stack([e["values"] for e in calibration]).permute(1, 0, 2)
        target = tensor([e["truth"] for e in calibration])
        months = tensor([e["start"].month for e in calibration])
        for episode in episodes:
            if episode["split"] != split: continue
            instant = episode["start"]
            prior = (2 * torch.cos((months - instant.month) * (2 * torch.pi / 12))).softmax(0)
            group = f"fortnight_{(instant.date() - dt.date(2026 if fresh else 2023, 1, 1)).days // 14}"
            context = (f"Catchment: {config['name']} River. Upstream gauge {config['up']} ({SITE_LABELS[config['name']][0]}); downstream gauge {config['down']} ({SITE_LABELS[config['name']][1]}); rain station {config['station']}. "
                "Target: downstream discharge 46 hours after episode start is more than 10% greater than at start. Decision deadline is +22 hours. "
                "Each epoch is two hours. Predicates describe the next eight hours relative to the current review. Regional rain is contextual evidence; a flood-stage statement is not evidence of a 10% rise. "
                "Rain means hourly precipitation greater than 0.01 inch; rising means a 3-hour discharge increase greater than 2%.")
            worlds.append(World(episode["key"], split, group, "real", "native", config["name"],
                episode["values"], episode["truth"], episode["reports"],
                torch.stack((target.long(), torch.zeros_like(target).long(), torch.full_like(target, 99).long()), -1),
                target, prior, features,
                [f"A: upstream {config['up']} 3-hour rise >2%", f"B: upstream {config['up']} 24-hour rise >5%",
                 f"C: ASOS {config['station']} hourly rain >0.01 inch", f"D: downstream {config['down']} 3-hour rise >2%"],
                instant.isoformat(), context))
        metadata.append(dict(catchment=config, calibration_cases=len(calibration), calibration_positive=int(target.sum()),
                             cases=sum(e["split"] == split for e in episodes)))
    cache.parent.mkdir(parents=True, exist_ok=True)
    torch.save(worlds, cache)
    write_json(ROOT / "followup" / f"native_{split}_inventory.json",
               dict(split=split, summary=metadata, cases=len(worlds), case_ids=[w.key for w in worlds],
                    cache_path=str(cache.relative_to(ROOT)), cache_sha256=digest(cache.read_bytes()), labels_summarized=False))
    return worlds


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument("split", choices=["development", "evaluation"])
    args = parser.parse_args(); prepare_native(args.split)
    print((ROOT / "followup" / f"native_{args.split}_inventory.json").read_text())
