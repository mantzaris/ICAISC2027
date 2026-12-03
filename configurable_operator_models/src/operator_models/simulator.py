"""Small stochastic dispatch world with a strict observable/evaluator boundary.

Tie order is completions, executions, arrivals, delivered updates, then decisions.
The queue adapter rounds exogenous events upward to the half-minute grid; the
regional adapter keeps continuous times and adds keyed synthetic travel.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import heapq
import math

import numpy as np

from .common import digest, keyed_rng

DELAYS = (1, 2, 4, 8)
SKILLS = (("drainage", "clearance"), ("clearance", "debris"), ("drainage", "debris"))
REGIONS = ("BRONX", "BROOKLYN", "MANHATTAN", "QUEENS", "STATEN ISLAND", "UNKNOWN")


@dataclass(frozen=True)
class Profile:
    profile_id: str = "nominal"
    proficiency: float = 0.5
    distraction: float = 0.5
    latency: float = 0.5
    priority: float = 0.5
    information_loss: float = 0.0
    policy: str = "standard"


@dataclass(frozen=True)
class Request:
    request_id: str
    arrival: float
    family: str
    region: str
    urgency: float
    deadline: float
    services: tuple[float, ...]
    source_id: str | None = None
    original_time: str | None = None


@dataclass(frozen=True)
class World:
    world_id: str
    seed: int
    source: str
    cluster_id: str
    requests: tuple[Request, ...]
    horizon: float = 128.0
    situation: str = "mixed"


def synthetic_world(seed, world_id, situation="mixed", n_requests=None):
    rng = keyed_rng(seed, world_id, "arrivals")
    n = int(rng.integers(18, 49)) if n_requests is None else n_requests
    arrivals = np.sort(np.concatenate((rng.uniform(0, 100, n // 2),
                                      np.clip(rng.normal(40, 12, n - n // 2), 0, 100))))
    rows = []
    for i, arrival in enumerate(arrivals):
        family = "drainage" if situation == "drainage" else "tree" if situation == "tree" else str(rng.choice(["drainage", "tree"]))
        srng = keyed_rng(seed, world_id, i, "service")
        urgency = float(keyed_rng(seed, world_id, i, "urgency").uniform(0.2, 1))
        rows.append(Request(f"r{i:03d}", float(arrival), family, str(rng.choice(REGIONS[:5])), urgency,
                            float(arrival + 20 + 40 * (1 - urgency)),
                            tuple(float(x) for x in srng.uniform(6, 24, 2 if family == "tree" else 1))))
    return World(world_id, seed, "S", world_id, tuple(rows), situation=situation)


class DispatchAdapter:
    name = "A"

    def reset(self, seed, scenario: World, profile: Profile | None = None):
        self.world, self.profile, self.seed = scenario, profile or Profile(), seed
        self.time = 0.0
        self.events, self.heap, self.sequence = [], [], 0
        self.pending = None
        self.history = []
        self.state = {r.request_id: {"request": r, "arrived": False, "stage": 0,
                                   "active": False, "completed": None, "verified": None}
                      for r in scenario.requests}
        self.invisible = {r.request_id for r in scenario.requests
                          if keyed_rng(scenario.seed, scenario.world_id, r.request_id, "visibility").random() < self.profile.information_loss}
        self.reported_urgency = {}
        for r in scenario.requests:
            noise = float(keyed_rng(scenario.seed, scenario.world_id, r.request_id, "report_noise").normal(0, 0.12))
            missing = keyed_rng(scenario.seed, scenario.world_id, r.request_id, "urgency_missing").random() < self.profile.information_loss
            self.reported_urgency[r.request_id] = None if missing else round(float(np.clip(r.urgency + noise, 0, 1)), 3)
        self.crews = [{"id": f"c{i}", "busy": False, "region": REGIONS[i], "busy_minutes": 0.0}
                      for i in range(3)]
        self.reports = {c["id"]: {"free": True, "time": 0.0, "region": c["region"]} for c in self.crews}
        for r in scenario.requests:
            self._schedule(r.arrival, 2, "arrival", {"request_id": r.request_id})
        self.advance(0)
        return self

    def _clock(self, time):
        return math.ceil(time * 2 - 1e-9) / 2 if self.name == "A" else float(time)

    def _schedule(self, time, priority, kind, payload):
        self.sequence += 1
        heapq.heappush(self.heap, (self._clock(time), priority, self.sequence, kind, payload))

    def _log(self, kind, **values):
        self.events.append(dict(event_id=len(self.events), time=self.time, kind=kind, **values))

    def _task(self, state):
        family = state["request"].family
        return family if family in ("drainage", "debris") else ("clearance" if state["stage"] == 0 else "debris")

    def _visible(self, state):
        r = state["request"]
        lost = r.request_id in self.invisible
        return state["arrived"] and not lost and state["completed"] is None and not state["active"]

    def advance(self, until):
        if until < self.time:
            raise ValueError("Time cannot run backwards")
        while self.heap and self.heap[0][0] <= min(until, self.world.horizon):
            self.time, _, _, kind, payload = heapq.heappop(self.heap)
            if kind == "arrival":
                self.state[payload["request_id"]]["arrived"] = True
                self._log(kind, **payload)
            elif kind == "completion":
                state = self.state[payload["request_id"]]
                state["active"] = False
                state["stage"] += 1
                if state["stage"] == len(state["request"].services):
                    state["completed"] = self.time
                crew = self.crews[payload["crew"]]
                crew["busy"] = False
                crew["region"] = state["request"].region
                self._log(kind, **payload, parent_complete=state["completed"] is not None)
                self._schedule(self.time + 4, 3, "report", {"crew": payload["crew"], "free": True,
                               "region": crew["region"], "observed_time": self.time})
            elif kind == "report":
                c = self.crews[payload["crew"]]
                # Delivered messages describe their measurement time, never current hidden state.
                if payload["observed_time"] >= self.reports[c["id"]]["time"]:
                    self.reports[c["id"]] = {"free": payload["free"], "time": payload["observed_time"], "region": payload["region"]}
                self._log(kind, **payload)
            elif kind == "verify":
                for rid in payload["request_ids"]:
                    self.state[rid]["verified"] = payload["observed_time"]
                self._log(kind, **payload)
            elif kind == "execute":
                self._execute(payload)
                self.pending = None
        self.time = min(float(until), self.world.horizon)

    def candidate_actions(self):
        actions = [{"id": "wait", "kind": "wait"}, {"id": "update", "kind": "update"}]
        # Selection is profile-independent; interventions preserve the physical menu.
        visible = sorted((s for s in self.state.values() if self._visible(s)),
                         key=lambda s: (s["request"].arrival, s["request"].request_id))
        for state in visible:
            r = state["request"]
            for i, c in enumerate(self.crews):
                if self.reports[c["id"]]["free"] and self._task(state) in SKILLS[i]:
                    actions.append({"id": f"assign:{c['id']}:{r.request_id}:{state['stage']}",
                                    "kind": "assign", "crew": c["id"], "request_id": r.request_id,
                                    "stage": state["stage"], "task": self._task(state)})
                    if len(actions) == 8:
                        return actions
        return actions

    def observe(self):
        visible = sorted((s for s in self.state.values() if self._visible(s)), key=lambda s: s["request"].request_id)
        requests, evidence = [], []
        for state in visible:
            r = state["request"]
            age = self.time - self._clock(r.arrival)
            urgency = self.reported_urgency[r.request_id]
            timestamp = self._clock(r.arrival)
            eid = f"{r.request_id}:urgency"
            requests.append(dict(id=r.request_id, family=r.family, region=r.region,
                                 task=self._task(state), age=age, urgency=urgency,
                                 urgency_evidence=eid, verified_at=state["verified"]))
            evidence.append(dict(id=eid, field="urgency", request_id=r.request_id, value=urgency,
                                 observed_at=timestamp, delivered_at=timestamp, missing=urgency is None,
                                 provenance="synthetic_report"))
        candidates = self.candidate_actions()
        order = keyed_rng(self.world.seed, self.world.world_id, self.time, "menu_order").permutation(len(candidates))
        observation = dict(schema_version=1, world_id=self.world.world_id,
                           decision_id=f"{self.world.world_id}:{self.time:g}", time=self.time,
                           source=self.world.source, cluster_id=self.world.cluster_id,
                           profile=asdict(self.profile), workload=min(1.0, len(visible) / 12 + self.profile.distraction / 2),
                           requests=requests, crews=[dict(id=k, **v) for k, v in self.reports.items()],
                           evidence=evidence, candidates=[candidates[int(i)] for i in order],
                           history=self.history[-4:])
        validate_observation(observation)
        return observation

    def apply(self, action, delay):
        if self.pending is not None:
            raise RuntimeError("A decision is already pending")
        if delay not in DELAYS:
            raise ValueError("Unregistered delay")
        available = {a["id"]: a for a in self.candidate_actions()}
        proposal = available.get(action, {"id": action, "kind": "invalid"})
        violation = False
        if proposal["kind"] == "assign" and self.profile.policy == "verify_stale":
            state = self.state[proposal["request_id"]]
            last = state["verified"] if state["verified"] is not None else self._clock(state["request"].arrival)
            violation = self.time - last > 12
        self.pending = dict(proposal=proposal, proposed_at=self.time, delay=delay, policy_violation=violation)
        self._log("proposal", action=action, delay=delay, policy_violation=violation)
        queue = sum(self._visible(s) for s in self.state.values())
        self.history.append(dict(time=self.time, visible_queue=queue,
                                 action_kind=proposal["kind"], delay=delay, workload=min(1, queue / 12 + self.profile.distraction / 2)))
        self._schedule(self.time + delay, 1, "execute", self.pending)

    def _execute(self, payload):
        a = payload["proposal"]
        fallback = "unknown_action" if a["kind"] == "invalid" else None
        if a["kind"] == "assign":
            state = self.state.get(a["request_id"])
            crew_index = int(a["crew"][1:])
            crew = self.crews[crew_index]
            if state is None or not state["arrived"] or state["active"] or state["completed"] is not None or state["stage"] != a["stage"]:
                fallback = "request_unavailable"
            elif crew["busy"]:
                fallback = "crew_busy"
            elif self._task(state) not in SKILLS[crew_index]:
                fallback = "incompatible_crew"
            else:
                state["active"], crew["busy"] = True, True
                duration = state["request"].services[state["stage"]]
                if self.name == "B" and crew["region"] != state["request"].region:
                    duration += float(keyed_rng(self.world.seed, self.world.world_id, state["request"].request_id,
                                               state["stage"], crew_index, "travel").uniform(1, 8))
                end = self._clock(self.time + duration)
                crew["busy_minutes"] += max(0, min(end, self.world.horizon) - self.time)
                self.reports[crew["id"]] = dict(free=False, time=self.time, region=crew["region"])
                self._schedule(end, 0, "completion", {"request_id": a["request_id"], "crew": crew_index})
        elif a["kind"] == "update":
            for i, crew in enumerate(self.crews):
                self._schedule(self.time + 4, 3, "report", {"crew": i, "free": not crew["busy"],
                               "region": crew["region"], "observed_time": self.time})
            self._schedule(self.time + 4, 3, "verify", {"request_ids": [s["request"].request_id for s in self.state.values() if self._visible(s)],
                           "observed_time": self.time})
        self._log("execution", proposed=a["id"], executed="wait" if fallback else a["id"], fallback=fallback)

    def export_events(self):
        return list(self.events)

    def outcomes(self):
        states = list(self.state.values())
        due = [s for s in states if s["request"].deadline <= self.world.horizon]
        missed = sum(s["completed"] is None or s["completed"] > s["request"].deadline for s in due)
        return dict(parents=len(states), due_parents=len(due), missed_parents=missed,
                    miss_fraction=missed / len(due) if due else None,
                    beyond_horizon=len(states) - len(due), unfinished=sum(s["completed"] is None for s in states),
                    weighted_unfinished=sum(s["request"].urgency for s in states if s["completed"] is None),
                    idle_fraction=1 - sum(c["busy_minutes"] for c in self.crews) / (3 * self.world.horizon),
                    proposal_violations=sum(e.get("policy_violation", False) for e in self.events),
                    execution_repairs=sum(e.get("fallback") is not None for e in self.events),
                    skipped_opportunities=sum(e["kind"] == "pending_skip" for e in self.events))


class RegionalAdapter(DispatchAdapter):
    name = "B"


def validate_observation(observation):
    for e in observation["evidence"]:
        if e["observed_at"] > e["delivered_at"] or e["delivered_at"] > observation["time"]:
            raise ValueError("Future evidence crossed observation boundary")
    if any(c["time"] > observation["time"] for c in observation["crews"]):
        raise ValueError("Future crew message")
    ids = [a["id"] for a in observation["candidates"]]
    if len(ids) != len(set(ids)) or "wait" not in ids or len(ids) > 8:
        raise ValueError("Invalid candidate identities")
    forbidden = {"services", "deadline", "future_arrivals", "completion_time", "true_urgency"}
    def visit(value):
        if isinstance(value, dict):
            if forbidden.intersection(value):
                raise ValueError("Evaluator-only field leaked")
            for v in value.values():
                visit(v)
        elif isinstance(value, list):
            for v in value:
                visit(v)
    visit(observation)


def rollout(world, profile, operator, adapter="A", replicate=0, saved=None):
    env = (DispatchAdapter() if adapter == "A" else RegionalAdapter()).reset(world.seed, world, profile)
    records, cursor = [], 0
    for time in range(0, int(world.horizon), 4):
        env.advance(time)
        if env.pending is not None:
            env._log("pending_skip")
            continue
        observation = env.observe()
        if saved is None:
            action, delay, extras = operator(observation, keyed_rng(world.seed, world.world_id, profile.profile_id, replicate, time, "operator"))
        else:
            row = saved[cursor]
            if row["input_hash"] != digest(observation):
                raise AssertionError("Replay observation mismatch")
            action, delay, extras = row["action"], row["delay"], row["extras"]
        records.append(dict(observation=observation, input_hash=digest(observation), action=action, delay=delay, extras=extras))
        env.apply(action, delay)
        cursor += 1
    env.advance(world.horizon)
    if saved is not None and cursor != len(saved):
        raise AssertionError("Replay decision count differs")
    return {"world_id": world.world_id, "cluster_id": world.cluster_id, "source": world.source,
            "adapter": adapter, "profile": asdict(profile), "records": records,
            "events": env.export_events(), "outcomes": env.outcomes()}
