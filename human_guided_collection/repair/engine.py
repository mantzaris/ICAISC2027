"""Policies see only acquired observations; the simulator alone has outcomes."""
import torch
from study.common import tensor
from .numerics import tables, solve, grids, state_index, condition_trace

METHODS = ("closed_graph", "sensor_mixture", "all_review", "fixed_one",
           "entropy_review", "myopic_review", "independent_edit", "selective_value")


def choose(method, state, table, sensor, full, row, fixed_topic=1, entropy_threshold=.20):
    i = state_index(state); available = grids()["available"][i]
    if method == "all_review":
        for a in (4, 5):
            if bool(available[a]): return a
        return int(sensor["action"][row, i])
    if method == "fixed_one" and bool(available[4 + fixed_topic]): return 4 + fixed_topic
    if method in ("entropy_review", "myopic_review"):
        immediate = table["risk"][row, i] - (table["branches"][row, i] * table["risk"][row, grids()["children"][i]]).sum(-1)
        candidates = [a for a in (5, 4) if bool(available[a])]
        if candidates:
            best = candidates[0]
            for a in candidates[1:]:
                if float(immediate[a]) > float(immediate[best]) + 1e-12: best = a
            if ((method == "entropy_review" and float(table["risk"][row, i]) > entropy_threshold)
                    or (method == "myopic_review" and float(immediate[best]) > full["review_cost"] + 1e-12)):
                return best
    return int((full if method in ("selective_value", "independent_edit") else sensor)["action"][row, i])


def rollout(case, method, outputs, table, sensor, full, row, settings, trace=True):
    state = [0] * 6; history = []
    for tick in range(4):
        action = choose(method, state, table, sensor, full, row, **settings)
        record = condition_trace(table, full, row, state) if trace else {}
        record.update(tick=tick, action=action)
        if action < 0:
            if trace: history.append(record)
            break
        if not bool(grids()["available"][state_index(state), action]): raise ValueError("Infeasible action")
        # This is the only acquisition boundary. The selector above has neither
        # a Case object nor a report body/response nor latent outcome access.
        result = int(case.values[action]) if action < 4 else int(outputs[action - 4])
        if action >= 4: record.update(report_id=case.reports[action - 4]["id"], report_sha256=case.reports[action - 4]["sha256"])
        state[action] = result + 1
        record.update(result=result, next_state=list(state))
        if trace: history.append(record)
    i = state_index(state); probability = float(table["probability"][row, i])
    return dict(id=case.key, group=case.group, domain=case.snapshot.domain, structure=case.structure,
        method=method, truth=case.snapshot.truth, probability=probability,
        brier=(probability - case.snapshot.truth)**2, reviews=sum(x != 0 for x in state[4:]),
        sensors=sum(x != 0 for x in state[:4]), ticks=sum(x != 0 for x in state),
        emissions=int(state[3] != 0), final_state=state, history=history)


def evaluate(cases, interpretations, confusion, review_cost, settings=None, methods=METHODS, trace=True):
    settings = settings or dict(fixed_topic=1, entropy_threshold=.20)
    snapshots = {}; grouped = {}
    for case in cases:
        snapshots[case.snapshot.key] = case.snapshot
        grouped.setdefault(case.snapshot.key, []).append(case)
    names = list(snapshots); rows = []
    for begin in range(0, len(names), 32):
        selected = names[begin:begin + 32]
        base = torch.stack([snapshots[k].base for k in selected])
        table = tables(base, confusion); sensor = solve(table, allow_review=False)
        full = solve(table, review_cost); full["review_cost"] = review_cost
        closed = tables(base, confusion, model_prior=[1., 0., 0., 0.])
        closed_policy = solve(closed, allow_review=False); closed_policy["review_cost"] = review_cost
        if "independent_edit" in methods:
            independent = tables(base, confusion, independent=True)
            independent_full = solve(independent, review_cost); independent_full["review_cost"] = review_cost
            independent_sensor = solve(independent, allow_review=False)
        oracle = {}
        if "structural_oracle" in methods:
            for m in range(4):
                prior = [0.] * 4; prior[m] = 1.
                t = tables(base, confusion, model_prior=prior); p = solve(t, allow_review=False); p["review_cost"] = review_cost
                oracle[m] = t, p
        for row, key in enumerate(selected):
            for case in grouped[key]:
                output = interpretations[case.key]
                for method in methods:
                    t, s, f = table, sensor, full
                    if method == "closed_graph": t, s, f = closed, closed_policy, closed_policy
                    if method == "independent_edit": t, s, f = independent, independent_sensor, independent_full
                    if method == "structural_oracle": t, s = oracle[case.structure]; f = s
                    rows.append(rollout(case, method, output, t, s, f, row, settings, trace))
    return rows
