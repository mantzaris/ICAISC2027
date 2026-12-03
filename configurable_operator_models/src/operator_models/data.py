"""Bounded official public-data acquisition; test extraction requires a frozen protocol."""
from __future__ import annotations

from collections import Counter
import csv
import datetime as dt
import json
from pathlib import Path

import numpy as np

from .common import Shard, digest, evidence_root, keyed_rng, now, write_json
from .preflight import get
from .simulator import REGIONS, Request, World


def registry(config):
    result = {"schema_version": 1, "config_hash": digest(config), "seed": config["seed"], "splits": {}}
    for split, spec in config["splits"].items():
        start, end = dt.date.fromisoformat(spec["start"]), dt.date.fromisoformat(spec["end"])
        days = [(start + dt.timedelta(days=i)).isoformat() for i in range((end - start).days)]
        ranked = sorted(days, key=lambda day: digest([config["seed"], split, day]))
        result["splits"][split] = ranked[:spec["days"]]
    all_days = [d for days in result["splits"].values() for d in days]
    if len(set(all_days)) != len(all_days):
        raise ValueError("Source days overlap across splits")
    return result


def category_filter(config):
    def quote(s):
        return "'" + s.replace("'", "''") + "'"
    return "(" + " OR ".join("(complaint_type=" + quote(m["category"]) + " AND descriptor IN (" +
                             ",".join(quote(d) for d in m["descriptors"]) + "))" for m in config["mapping"]) + ")"


def classify(row, config):
    for m in config["mapping"]:
        if row.get("complaint_type") == m["category"] and row.get("descriptor") in m["descriptors"]:
            return m["family"]
    raise ValueError("Downloaded record is outside the frozen mapping")


def acquire(config, split, output_dir, limit_days=None):
    root = evidence_root()
    reg = registry(config)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    registry_path = output_dir / "split_registry.json"
    if registry_path.exists() and json.loads(registry_path.read_text()) != reg:
        raise RuntimeError("Existing registry differs; prospective amendment required")
    write_json(registry_path, reg)
    if split == "test":
        lock = root / "protocol" / "freeze.json"
        if not lock.exists() or json.loads(lock.read_text()).get("data_config_hash") != digest(config):
            raise RuntimeError("Test extraction forbidden before matching protocol freeze")
    days = reg["splits"][split]
    if limit_days is not None:
        if split == "test":
            raise ValueError("No opportunistic partial test extraction")
        days = days[:limit_days]
    summaries = []
    for day in days:
        shard = Shard(root / "data" / split, day, {"config_hash": digest(config), "day": day})
        if not shard.start():
            summaries.append(json.loads((shard.directory / "summary.json").read_text()))
            continue
        start = dt.datetime.fromisoformat(day)
        stop = start + dt.timedelta(days=1)
        base = category_filter(config)
        endpoint = f"https://data.cityofnewyork.us/resource/{config['dataset']}.json"
        queries = []
        def fetch(begin, end, select, limit):
            where = f"{base} AND created_date >= '{begin.isoformat()}' AND created_date < '{end.isoformat()}'"
            params = {"$select": select, "$where": where, "$limit": limit}
            if not select.startswith("count"):
                params["$order"] = config["extraction"]["order"]
            response = get(endpoint, params=params)
            response.raise_for_status()
            queries.append({"url": response.url, "retrieved_at": now(), "sha256": digest(response.content)})
            return response.json()
        count = int(fetch(start, stop, "count(*) as n", 1)[0]["n"])
        capped = count > config["extraction"]["per_day_cap"]
        rows = []
        if capped:
            for hour in range(24):
                rows.extend(fetch(start + dt.timedelta(hours=hour), start + dt.timedelta(hours=hour + 1),
                                  ",".join(config["fields"]), config["extraction"]["capped_day_hourly_limit"]))
        else:
            rows = fetch(start, stop, ",".join(config["fields"]), config["extraction"]["per_day_cap"])
        dedup = {}
        for row in rows:
            if set(row) - set(config["fields"]):
                raise ValueError("Unexpected field downloaded")
            if row["created_date"][:10] != day:
                raise ValueError("Record crosses registered day boundary")
            classify(row, config)
            key = row["unique_key"]
            if key in dedup and row != dedup[key]:
                raise ValueError("Conflicting source records for the same unique key")
            dedup[key] = row
        duplicate_count = len(rows) - len(dedup)
        rows = sorted(dedup.values(), key=lambda row: (row["created_date"], row["unique_key"]))
        summary = dict(day=day, split=split, population_count=count, downloaded=len(rows),
                       capped=capped, duplicates=duplicate_count,
                       eligible=len(rows) >= config["window"]["min_requests"],
                       category_counts=dict(Counter(row["complaint_type"] for row in rows)),
                       family_counts=dict(Counter(classify(row, config) for row in rows)),
                       missing={field: sum(not r.get(field) for r in rows) for field in config["fields"]},
                       provenance={"observed": config["fields"], "derived": ["family", "arrival_minutes"],
                                   "synthetic": ["urgency", "service", "deadline", "crews", "decisions", "outcomes"]},
                       timezone="NYC local calendar time (America/New_York); original strings retained",
                       config_hash=digest(config))
        write_json(shard.directory / "records.json", rows)
        write_json(shard.directory / "queries.json", queries)
        write_json(shard.directory / "summary.json", summary)
        shard.finish(["records.json", "queries.json", "summary.json"], expected=count, retained=len(rows), capped=capped)
        summaries.append(summary)
        print(json.dumps({"data_day": day, "split": split, "observed": count, "retained": len(rows)}), flush=True)
    write_json(output_dir / f"data_{split}.json", {"config_hash": digest(config), "days": summaries,
               "rows": sum(s["downloaded"] for s in summaries), "test_accessed": split == "test"})
    return summaries


def historical_world(day, split, config):
    path = evidence_root() / "data" / split / day / "records.json"
    rows = json.loads(path.read_text())
    if len(rows) < config["window"]["min_requests"]:
        raise ValueError(f"Ineligible source day {day}; no outcome-driven replacement")
    kept = sorted(rows, key=lambda r: digest([config["seed"], day, r["unique_key"]]))[:config["window"]["max_requests"]]
    kept.sort(key=lambda r: (r["created_date"], r["unique_key"]))
    origin = dt.datetime.fromisoformat(day)
    requests = []
    for i, row in enumerate(kept):
        rid = row["unique_key"]
        arrival = ((dt.datetime.fromisoformat(row["created_date"]) - origin).total_seconds() / 86400 *
                   config["window"]["simulation_arrival_span_minutes"])
        family = classify(row, config)
        srng = keyed_rng(config["seed"], day, rid, "synthetic_service")
        urgency = float(keyed_rng(config["seed"], day, rid, "synthetic_urgency").uniform(0.2, 1))
        region = row.get("borough", "UNKNOWN")
        if region not in REGIONS:
            region = "UNKNOWN"
        requests.append(Request(f"r{i:03d}", arrival, family, region, urgency, arrival + 20 + 40 * (1 - urgency),
                                tuple(float(x) for x in srng.uniform(6, 24, 2 if family == "tree" else 1)), rid, row["created_date"]))
    return World(f"H:{day}", config["seed"], "H", day, tuple(requests))
