"""Recovery-guided search engine; all rollout and model work is injected.

This module never substitutes random mutation or a synthetic score for an LLM
or episode. Tests use explicit fixtures. A simulator adapter must preserve the
full snapshot state and supply audited snapshot hashes for the four probes.
"""
from __future__ import annotations

from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass, asdict
import hashlib
import json
import math
import random
from statistics import fmean
from typing import Callable


def canonical_hash(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def quantile(values, q: float) -> float:
    """R type-7 quantile, including exact endpoints."""
    values = sorted(values)
    if not values or not 0 <= q <= 1 or any(not math.isfinite(v) for v in values):
        raise ValueError("finite nonempty values and q in [0,1] required")
    index = (len(values) - 1) * q
    lo = int(index)
    return values[lo] + (values[min(lo + 1, len(values) - 1)] - values[lo]) * (index - lo)


def pilot_edges(values, bins=6):
    """Interior edges; collapsed bins fail closed until a pilot revision."""
    if bins < 2:
        raise ValueError("at least two bins required")
    edges = tuple(quantile(values, i / bins) for i in range(1, bins))
    if len(set(edges)) != len(edges) or not min(values) < edges[0] or not edges[-1] < max(values):
        raise ValueError("collapsed pilot descriptor bins; revise development protocol before freeze")
    return edges


def cell(value, edges):
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("descriptor must be finite and normalized")
    if any(not 0 <= e <= 1 for e in edges) or tuple(sorted(set(edges))) != tuple(edges):
        raise ValueError("edges must be unique and increasing within [0,1]")
    # Left-closed bins; an exact interior edge belongs to its upper bin.
    return bisect_right(edges, value)


@dataclass(frozen=True)
class EpisodeScore:
    world: str
    completion: float
    charged_credit_seconds: float
    credit_supply: int
    horizon: float
    role_changes: int
    live_agent_seconds: float
    gpu_seconds: float

    def validate(self):
        values = (self.completion, self.charged_credit_seconds, self.horizon,
                  self.live_agent_seconds, self.gpu_seconds)
        if any(not math.isfinite(v) for v in values):
            raise ValueError("nonfinite episode metric")
        if not 0 <= self.completion <= 1 or self.credit_supply < 1 or self.horizon <= 0:
            raise ValueError("invalid completion or normalization")
        if not 0 <= self.charged_credit_seconds <= self.credit_supply * self.horizon + 1e-8:
            raise ValueError("charged occupancy outside conserved bound")
        if self.role_changes < 0 or self.live_agent_seconds < 0 or self.gpu_seconds < 0:
            raise ValueError("negative counter")
        if 10 * self.role_changes > self.live_agent_seconds + 1e-8:
            raise ValueError("role hold invariant violated")


@dataclass(frozen=True)
class ProbeScore:
    world: str
    snapshot_seconds: int
    cut_id: int
    completion: float
    task_weight: float
    snapshot_hash: str
    gpu_seconds: float
    horizon: int = 30


@dataclass(frozen=True)
class Evaluation:
    episodes: tuple[EpisodeScore, ...]
    probes: tuple[ProbeScore, ...]

    def descriptors(self, panel):
        if len(self.episodes) != 4 or sorted(e.world for e in self.episodes) != sorted(panel.values()):
            raise ValueError("candidate and incumbents must use identical four-world panel")
        for e in self.episodes:
            e.validate()
        expected = {(panel[role], time, cut) for role, time in (("partition", 60), ("mixed", 120)) for cut in (0, 1)}
        keys = {(p.world, p.snapshot_seconds, p.cut_id) for p in self.probes}
        if len(self.probes) != 4 or keys != expected:
            raise ValueError("exactly two cuts from each registered snapshot required")
        for p in self.probes:
            if (not math.isfinite(p.completion) or not 0 <= p.completion <= 1 or
                    not math.isfinite(p.task_weight) or p.task_weight <= 0 or p.horizon != 30 or
                    len(p.snapshot_hash) != 64 or not math.isfinite(p.gpu_seconds) or p.gpu_seconds < 0):
                raise ValueError("invalid or empty recovery probe")
        for world, time in {(p.world, p.snapshot_seconds) for p in self.probes}:
            if len({p.snapshot_hash for p in self.probes if p.world == world and p.snapshot_seconds == time}) != 1:
                raise ValueError("paired cuts must fork identical pre-cut state")
        rho = fmean(e.charged_credit_seconds / (e.credit_supply * e.horizon) for e in self.episodes)
        live = sum(e.live_agent_seconds for e in self.episodes)
        switch = 10 * sum(e.role_changes for e in self.episodes) / live if live else 0.0
        return {"quality": fmean(e.completion for e in self.episodes), "rho": rho,
                "recovery": quantile([p.completion for p in self.probes], .1), "switch": switch,
                "gpu_seconds": sum(e.gpu_seconds for e in self.episodes) + sum(p.gpu_seconds for p in self.probes)}


@dataclass
class Candidate:
    genome: dict
    genome_hash: str
    quality: float
    rho: float
    recovery: float
    switch: float
    gpu_seconds: float

    @property
    def quality_key(self):
        return (-self.quality, self.gpu_seconds, self.genome_hash)


class Search:
    """Equal-candidate engine. Scalar baseline uses a bounded elitist population.

    propose(parent, index, rng) must return a real model proposal plus measured
    metadata in a mapping {raw, gpu_seconds, request_id}; compile_genome(raw)
    must reject invalid genomes by raising ValueError. All attempts count.
    Infrastructure errors propagate; they must be recorded/retried by JobStore.
    """
    def __init__(self, method, fixed_panel, edges, seed, scalar_lambda=0.0, population_size=36, mutation_revision="legacy_v1", archive_revision="empirical_six_bins_v1"):
        if method not in {"FULL", "ORDINARY_QD", "SCALAR_EVOLUTION"}:
            raise ValueError("unknown searched method")
        if set(fixed_panel) != {"healthy", "partition", "fault", "mixed"} or len(set(fixed_panel.values())) != 4:
            raise ValueError("four distinct balanced worlds required")
        if scalar_lambda < 0 or not math.isfinite(scalar_lambda) or population_size < 1:
            raise ValueError("invalid scalar configuration")
        if archive_revision not in ("empirical_six_bins_v1", "compact_fixed_bins_v1"):
            raise ValueError("unknown archive revision")
        for axis in ("rho", "recovery", "switch"):
            if archive_revision == "empirical_six_bins_v1":
                if axis not in edges or len(edges[axis]) != 5:
                    raise ValueError("pilot-derived six-bin edges required for every descriptor")
            elif axis not in edges or list(edges[axis]) != [.5]:
                raise ValueError("compact fixed grid requires exactly0.5 on each axis")
            cell(0.0, edges[axis])
        self.archive_revision = archive_revision
        from .mutation_policy import LEGACY_REVISION, REVISION, EXPLORATION_REVISION
        from .mutation_delta import REVISION as DELTA_REVISION
        from .mutation_emitter import REVISION as TARGET_REVISION
        if mutation_revision not in (LEGACY_REVISION, REVISION, DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION):
            raise ValueError("unsupported mutation operator revision")
        self.mutation_revision = mutation_revision
        self.mutation_backend_contract = None
        self.method, self.panel = method, dict(fixed_panel)
        self.panel_hash = canonical_hash(self.panel)
        self.edges = {k: tuple(v) for k, v in edges.items()}
        self.rng = random.Random(seed)
        self.scalar_lambda, self.population_size = scalar_lambda, population_size
        self.archive = {}
        self.population = {}
        self.history = []
        self.total_gpu_seconds = 0.0
        self.pending = None

    def _scalar_key(self, c):
        return (-(c.quality + self.scalar_lambda * c.recovery), c.gpu_seconds, c.genome_hash)

    def candidates(self):
        return list(self.population.values()) if self.method == "SCALAR_EVOLUTION" else list(self.archive.values())

    def finalists(self, n=4):
        unique = {c.genome_hash: c for c in self.candidates()}
        return sorted(unique.values(), key=lambda c: c.quality_key)[:n]

    def run(self, propose: Callable, compile_genome: Callable, evaluate: Callable, candidates=64, seed_genome=None):
        declared_revision = getattr(propose, "operator_revision", self.mutation_revision)
        if declared_revision != self.mutation_revision:
            raise ValueError("Search and mutation adapter require the same explicit operator revision")
        contract_factory = getattr(propose, "snapshot_contract", None)
        if callable(contract_factory):
            observed = contract_factory()
            if self.mutation_backend_contract is not None and self.mutation_backend_contract != observed:
                raise ValueError("mutation backend/sampling contract differs from search checkpoint")
            self.mutation_backend_contract = deepcopy(observed)
        if candidates < 0 or not isinstance(candidates, int):
            raise ValueError("nonnegative candidate budget required")
        if self.pending is not None:
            raise RuntimeError("unresolved evaluation; resume the same proposal explicitly")
        for _ in range(candidates):
            index = len(self.history)
            iteration_rng_state = self.rng.getstate()
            parents = sorted(self.candidates(), key=lambda c: c.genome_hash)
            parent = self.rng.choice(parents).genome if parents else seed_genome
            try:
                proposal = propose(deepcopy(parent), index, self.rng)
            except Exception:
                # The callback/job ledger retains and bills this infrastructure
                # attempt. An explicit retry must receive the same parent and
                # random stream, rather than a different candidate at this ID.
                self.rng.setstate(iteration_rng_state)
                raise
            cost = proposal["gpu_seconds"]
            if not math.isfinite(cost) or cost < 0 or not proposal.get("request_id"):
                raise ValueError("metered proposal and request ID required")
            self.total_gpu_seconds += cost
            event = {"proposal": index, "request_id": proposal["request_id"],
                     "raw": proposal["raw"], "mutation_gpu_seconds": cost,
                     "panel_hash": self.panel_hash, "method": self.method,
                     "metadata": deepcopy(proposal.get("metadata", {}))}
            try:
                if self.mutation_revision in ("training_feedback_delta_v3", "training_feedback_delta_v4", "training_feedback_target_v5"):
                    from .mutation_delta import apply_delta
                    from .mutation_policy import family_for
                    from .schema import DEFAULT_GENOME
                    if self.mutation_revision=="training_feedback_target_v5":
                        from .mutation_emitter import apply_target_delta
                        if self.mutation_backend_contract is None:raise ValueError("target mutation requires bound backend contract")
                        applied=apply_target_delta(proposal["raw"],parent if parent is not None else DEFAULT_GENOME,index,self.mutation_backend_contract["target_emitter"]["seed"])
                    else:applied = apply_delta(proposal["raw"], parent if parent is not None else DEFAULT_GENOME, family_for(index))
                    genome = compile_genome(applied)
                else:
                    genome = compile_genome(proposal["raw"])
                if self.mutation_revision != "legacy_v1":
                    from .schema import compile_runtime_genome
                    genome = compile_runtime_genome(genome)
                digest = canonical_hash(genome)
            except (ValueError, TypeError) as error:
                event.update(status="invalid_delta" if self.mutation_revision in ("training_feedback_delta_v3", "training_feedback_delta_v4", "training_feedback_target_v5") else "invalid_genome", error=str(error))
                self.history.append(event)
                continue
            if self.mutation_revision != "legacy_v1":
                from .mutation_policy import assess_edit, family_for, validate_feedback, sampling_for
                from .schema import DEFAULT_GENOME
                selected_parent = parent if parent is not None else DEFAULT_GENOME
                metadata = proposal.get("metadata", {})
                contract = metadata.get("mutation_contract", {})
                try:
                    if (metadata.get("operator_revision") != self.mutation_revision or
                            contract.get("revision") != self.mutation_revision or
                            contract.get("family") != family_for(index) or
                            contract.get("parent_sha256") != canonical_hash(selected_parent)):
                        raise ValueError("proposal mutation contract differs from selected parent/family/revision")
                    if self.mutation_revision in ("training_feedback_delta_v4","training_feedback_target_v5"):
                        snapshot = metadata["operator_snapshot_contract"]
                        if (contract.get("sampling") != sampling_for(self.mutation_revision) or
                                snapshot["sampling"] != sampling_for(self.mutation_revision) or
                                canonical_hash(snapshot) != contract.get("operator_snapshot_sha256")):
                            raise ValueError("prospective mutation exploration sampling differs")
                    if self.mutation_revision=="training_feedback_target_v5":
                        from .mutation_emitter import emitter_contract,target_for,public_feedback_digest
                        expected=emitter_contract(self.mutation_backend_contract["target_emitter"]["seed"])
                        if (snapshot != self.mutation_backend_contract or contract.get("target_emitter")!=expected
                                or contract.get("emitter_target")!=target_for(index,expected["seed"])):
                            raise ValueError("disclosed mutation target differs from checkpoint")
                    feedback = metadata["training_feedback"]
                    if self.mutation_revision=="training_feedback_target_v5" and contract.get("prompt_feedback_sha256")!=public_feedback_digest(feedback):
                        raise ValueError("model-facing ordinary feedback digest differs")
                    validate_feedback(feedback, canonical_hash(selected_parent), contract["runtime_contract_revision"])
                    if canonical_hash(feedback) != contract.get("feedback_sha256"):
                        raise ValueError("proposal feedback digest mismatch")
                    if self.mutation_revision in ("training_feedback_delta_v3", "training_feedback_delta_v4", "training_feedback_target_v5") and (
                            metadata.get("compiled_genome") != genome or
                            metadata.get("compiled_genome_sha256") != digest):
                        raise ValueError("recorded delta application differs from independent selected-parent decoding")
                except (ValueError, KeyError) as error:
                    event.update(status="invalid_mutation_contract", error=str(error))
                    self.history.append(event)
                    raise ValueError("metered proposal failed mutation contract") from error
                disposition = assess_edit(selected_parent, genome, family_for(index))
                event["proposal_disposition"] = disposition
                if disposition["status"] != "eligible":
                    event.update(status=disposition["status"], genome_hash=digest)
                    self.history.append(event)
                    continue
            try:
                result = evaluate(deepcopy(genome), dict(self.panel))
                metrics = result.descriptors(self.panel)
            except Exception as error:
                event.update(status="evaluation_error", error=str(error), genome_hash=digest)
                self.pending = {"genome": deepcopy(genome), "history_index": len(self.history)}
                self.history.append(event)
                raise
            self._accept(genome, digest, metrics, event)
            self.history.append(event)
        return self.finalists()

    def _accept(self, genome, digest, metrics, event):
        c = Candidate(genome, digest, **metrics)
        self.total_gpu_seconds += c.gpu_seconds
        if self.method == "SCALAR_EVOLUTION":
            previous = self.population.get(digest)
            if previous is None or self._scalar_key(c) < self._scalar_key(previous):
                self.population[digest] = c
            selected = sorted(self.population.values(), key=self._scalar_key)[:self.population_size]
            self.population = {candidate.genome_hash: candidate for candidate in selected}
            inserted = digest in self.population
            location = None
        else:
            axis = "recovery" if self.method == "FULL" else "switch"
            location = (cell(c.rho, self.edges["rho"]), cell(getattr(c, axis), self.edges[axis]))
            incumbent = self.archive.get(location)
            inserted = incumbent is None or c.quality_key < incumbent.quality_key
            if inserted:
                self.archive[location] = c
        event.update(status="evaluated", genome_hash=digest, metrics=metrics,
                     cell=location, inserted=inserted, occupied=len(self.candidates()))


    def retry_pending(self, evaluate):
        """Retry same compiled proposal after an independently registered infra repair.

        The evaluator/JobStore owns failed-attempt accounting. Mutation is not
        rerun or recharged. A correctness fault requires a new source/protocol,
        not using this helper to selectively repair confirmatory performance.
        """
        if self.pending is None:
            raise RuntimeError("no unresolved evaluation")
        genome = deepcopy(self.pending["genome"])
        result = evaluate(deepcopy(genome), dict(self.panel))
        metrics = result.descriptors(self.panel)
        event = self.history[self.pending["history_index"]]
        prior = dict(event)
        self._accept(genome, canonical_hash(genome), metrics, event)
        event["previous_evaluation_failure"] = prior["error"]
        self.pending = None
        return self.finalists()

    def state_dict(self):
        """Serializable checkpoint; preserve raw proposal history externally."""
        return {"schema": 1, "archive_revision": self.archive_revision, "method": self.method, "panel": self.panel,
                "panel_hash": self.panel_hash, "edges": self.edges,
                "scalar_lambda": self.scalar_lambda, "population_size": self.population_size,
                "mutation_revision": self.mutation_revision,
                "mutation_backend_contract": deepcopy(self.mutation_backend_contract),
                "rng_state": self.rng.getstate(), "history": deepcopy(self.history),
                "total_gpu_seconds": self.total_gpu_seconds, "pending": deepcopy(self.pending),
                "archive": [{"cell": list(key), "candidate": asdict(c)} for key, c in self.archive.items()],
                "population": [asdict(c) for c in self.population.values()]}

    @classmethod
    def from_state(cls, state):
        if state.get("schema") != 1 or canonical_hash(state["panel"]) != state["panel_hash"]:
            raise ValueError("invalid checkpoint schema/panel")
        result = cls(state["method"], state["panel"], state["edges"], 0,
                     state["scalar_lambda"], state["population_size"], state.get("mutation_revision", "legacy_v1"), state.get("archive_revision", "empirical_six_bins_v1"))
        def tuples(value):
            return tuple(tuples(v) for v in value) if isinstance(value, (list, tuple)) else value
        result.rng.setstate(tuples(state["rng_state"]))
        result.mutation_backend_contract = deepcopy(state.get("mutation_backend_contract"))
        result.history = deepcopy(state["history"])
        result.total_gpu_seconds = state["total_gpu_seconds"]
        result.pending = deepcopy(state["pending"])
        for entry in state["archive"]:
            c = Candidate(**entry["candidate"])
            if canonical_hash(c.genome) != c.genome_hash:
                raise ValueError("checkpoint genome hash mismatch")
            result.archive[tuple(entry["cell"])] = c
        for entry in state["population"]:
            c = Candidate(**entry)
            if canonical_hash(c.genome) != c.genome_hash:
                raise ValueError("checkpoint genome hash mismatch")
            result.population[c.genome_hash] = c
        return result


def select_validation(candidates, evaluate, expected_worlds, expected_realizations=(0, 1)):
    """Select once on validation quality, cost, hash; fresh probes stay diagnostic.

    Callback returns mapping with rows [{world, realization, completion}],
    eight fresh_probe_scores, and gpu_seconds. No test suites are accepted.
    """
    expected = {(w, r) for w in expected_worlds for r in expected_realizations}
    ranked = []
    for candidate in candidates:
        result = evaluate(deepcopy(candidate.genome))
        rows = result["rows"]
        if result.get("suite") != "VALIDATION" or len(rows) != len(expected):
            raise ValueError("validation-only complete panel required")
        if {(r["world"], r["realization"]) for r in rows} != expected:
            raise ValueError("missing or duplicate validation row")
        scores = [r["completion"] for r in rows]
        probes = result["fresh_probe_scores"]
        if len(probes) != 8 or any(not math.isfinite(x) or not 0 <= x <= 1 for x in scores + probes):
            raise ValueError("invalid validation or fresh-probe scores")
        cost = result["gpu_seconds"]
        if not math.isfinite(cost) or cost < 0:
            raise ValueError("invalid validation cost")
        ranked.append(((-fmean(scores), cost, candidate.genome_hash), candidate,
                       {"quality": fmean(scores), "fresh_recovery": quantile(probes, .1), "gpu_seconds": cost}))
    return sorted(ranked, key=lambda row: row[0])
