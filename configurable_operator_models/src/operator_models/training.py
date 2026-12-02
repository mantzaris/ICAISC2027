"""Matched fitting/tuning budgets; selection uses development data exclusively."""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import pickle
import time

import numpy as np
import torch

from .common import digest, evidence_root, file_hash, keyed_rng, write_json
from .models import (ConditionalModel, JointStudent, ProbabilisticTree, action_order, joint_ce,
                     objective, response_error, response_features, rule_probabilities, tensor_batch)

METHODS = ("C", "D", "K", "BT", "P", "P_syn", "shuffle")


def pool_indices(pairs, method):
    pools = {"S_common", "S_extra"} if method == "P_syn" else {"S_common", "H_train"}
    indices = [i for i, p in enumerate(pairs) if p["pool"] in pools]
    if len(indices) != 800:
        raise ValueError(f"{method} has {len(indices)} pairs, expected exactly 800")
    return indices


def score(p, q, source):
    p, q = torch.as_tensor(p, dtype=torch.float64), torch.as_tensor(q, dtype=torch.float64)
    ce = joint_ce(p, q).mean(1).numpy()
    error = response_error(p, q).numpy()
    source = np.asarray(source)
    return dict(ce=float(np.mean([ce[source == s].mean() for s in np.unique(source)])),
                error=float(np.mean([error[source == s].mean() for s in np.unique(source)])),
                source_scores={s: {"ce": float(ce[source == s].mean()), "error": float(error[source == s].mean())} for s in np.unique(source)})


def grid(method, config):
    t = config["training"]
    if method == "BT":
        return [dict(depth=d, leaf=l, smoothing=s) for d, l, s in t["tree_grid"]]
    if method in ("D", "C"):
        rates = t["conventional_learning_rates"] if method == "C" else t["learning_rates"]
        return [dict(lr=lr, coefficient=0.0, decay=decay) for lr in rates for decay in t["ordinary_weight_decays"]]
    return [dict(lr=lr, coefficient=coefficient, decay=t["shared_weight_decay"])
            for coefficient in t["coefficients"] for lr in t["learning_rates"]]


def shuffle_targets(pairs, target, seed):
    buckets = defaultdict(list)
    for i, pair in enumerate(pairs):
        actions = action_order(pair["observations"][0])
        schema = tuple((a["kind"], a.get("crew"), a.get("task")) for a in actions)
        buckets[(pair["source"], schema)].append(i)
    permutation = np.arange(len(pairs))
    for key, indices in buckets.items():
        ranked = keyed_rng(seed, "shuffle", str(key)).permutation(indices)
        if len(ranked) > 1:
            permutation[ranked] = np.roll(ranked, 1)
    delta = response_features(target[:, 1]) - response_features(target[:, 0])
    return delta[torch.as_tensor(permutation, device=target.device)], float(np.mean(permutation != np.arange(len(pairs))))


def fit_neural(method, pairs, q, parameters, config, seed, checkpoint):
    device = "cuda"
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.benchmark = False
    model = (ConditionalModel() if method == "C" else JointStudent()).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=parameters["lr"], weight_decay=parameters["decay"])
    batch = tensor_batch([o for pair in pairs for o in pair["observations"]], device)
    target = torch.as_tensor(q, device=device)
    source = torch.tensor([p["source"] == "H" for p in pairs], device=device)
    shuffled, shuffled_fraction = shuffle_targets(pairs, target, seed)
    start_step = 0
    prior_seconds, previous_loss = 0.0, None
    checkpoint = Path(checkpoint)
    expected = digest(dict(method=method, parameters=parameters, config=config, seed=seed,
                           pairs=[p["pair_id"] for p in pairs], q=digest(np.asarray(q).tobytes())))
    if checkpoint.exists():
        saved = torch.load(checkpoint, map_location=device, weights_only=False)
        if saved["input_hash"] != expected:
            raise RuntimeError("Training checkpoint inputs changed")
        model.load_state_dict(saved["state_dict"])
        optimizer.load_state_dict(saved["optimizer"])
        start_step = saved["step"]
        prior_seconds = saved.get("optimization_seconds", 0.0)
        previous_loss = saved.get("final_loss")
    strata = defaultdict(list)
    for i, pair in enumerate(pairs):
        strata[(pair["source"], pair["axis"])].append(i)
    torch.cuda.synchronize()
    started = time.perf_counter()
    final_loss = previous_loss
    for step in range(start_step, config["training"]["steps"]):
        # Equal sources and axes in every batch; P_syn has only synthetic strata.
        per_stratum = config["training"]["pair_batch_size"] // len(strata)
        indices = np.concatenate([keyed_rng(seed, step, str(key), "batch").choice(values, per_stratum)
                                  for key, values in sorted(strata.items())])
        ix = torch.as_tensor(indices, device=device)
        endpoint_ix = torch.stack([2 * ix, 2 * ix + 1], -1).flatten()
        optimizer.zero_grad(set_to_none=True)
        p = model(*(b[endpoint_ix] for b in batch)).reshape(-1, 2, 8, 4)
        loss = objective(p, target[ix], parameters["coefficient"], "P" if method == "P_syn" else method,
                         source[ix], shuffled[ix] if method == "shuffle" else None)
        if not torch.isfinite(loss):
            raise RuntimeError(f"Nonfinite training loss at step {step}; preserve failure")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        optimizer.step()
        final_loss = float(loss.detach())
        if (step + 1) % 100 == 0 or step + 1 == config["training"]["steps"]:
            checkpoint.parent.mkdir(parents=True, exist_ok=True)
            temporary = checkpoint.with_suffix(".tmp")
            torch.save(dict(input_hash=expected, state_dict=model.state_dict(), optimizer=optimizer.state_dict(),
                            step=step + 1, method=method, seed=seed, parameters=parameters,
                            optimization_seconds=prior_seconds + time.perf_counter() - started,
                            final_loss=final_loss), temporary)
            temporary.replace(checkpoint)
    torch.cuda.synchronize()
    model.eval()
    return model, {"seconds": prior_seconds + time.perf_counter() - started, "steps": config["training"]["steps"],
                   "final_loss": final_loss, "shuffled_fraction": shuffled_fraction if method == "shuffle" else None,
                   "input_hash": expected, "checkpoint_sha256": file_hash(checkpoint)}


def predict_neural(model, observations, batch_size=256):
    values = []
    device = next(model.parameters()).device
    with torch.inference_mode():
        for start in range(0, len(observations), batch_size):
            p = model(*tensor_batch(observations[start:start + batch_size], device))
            values.append(p.cpu().numpy())
    return np.concatenate(values) if values else np.empty((0, 8, 4))


def fit_all(config, train_pairs, train_q, dev_pairs, dev_q, methods=METHODS):
    root = evidence_root() / "training"
    root.mkdir(exist_ok=True)
    dev_obs = [o for pair in dev_pairs for o in pair["observations"]]
    dev_sources = [p["source"] for p in dev_pairs]
    report = dict(config_hash=digest(config), methods={}, bstar=None, test_accessed=False)
    if (root / "selection.json").exists():
        report = json.loads((root / "selection.json").read_text())
        if report["config_hash"] != digest(config):
            raise RuntimeError("Existing fitting configuration differs")
    rule_started = time.perf_counter()
    rule = np.array([rule_probabilities(o) for o in dev_obs]).reshape(-1, 2, 8, 4)
    rule_seconds = time.perf_counter() - rule_started
    report["methods"].setdefault("R", dict(development=score(rule, dev_q, dev_sources), runtime_seconds=rule_seconds))
    for method in methods:
        if method in report["methods"] and report["methods"][method].get("final"):
            for run in report["methods"][method]["final"]:
                if file_hash(run["checkpoint"]) != run["checkpoint_sha256"]:
                    raise RuntimeError("Completed method checkpoint changed")
            continue
        indices = pool_indices(train_pairs, method)
        pairs = [train_pairs[i] for i in indices]
        target = train_q[indices]
        trials = []
        for trial, parameters in enumerate(grid(method, config)):
            started = time.perf_counter()
            if method == "BT":
                model = ProbabilisticTree(parameters["depth"], parameters["leaf"], parameters["smoothing"], config["student_seeds"][0])
                model.fit([o for p in pairs for o in p["observations"]], target.reshape(-1, 8, 4))
                predictions = model.predict(dev_obs).reshape(-1, 2, 8, 4)
                info = {"seconds": time.perf_counter() - started}
            else:
                model, info = fit_neural(method, pairs, target, parameters, config, config["student_seeds"][0], root / method / f"tuning_{trial}.pt")
                predictions = predict_neural(model, dev_obs).reshape(-1, 2, 8, 4)
            metrics = score(predictions, dev_q, dev_sources)
            trials.append(dict(trial=trial, parameters=parameters, development=metrics, fit=info,
                               selection_score=metrics["ce"] + metrics["error"]))
            np.savez_compressed(root / f"{method}_trial{trial}_development.npz", predictions=predictions)
            write_json(root / f"{method}_trials.json", trials)
            del model
            torch.cuda.empty_cache()
        best = min(trials, key=lambda row: (row["selection_score"], row["trial"]))
        final = []
        final_predictions = []
        for seed in ([config["student_seeds"][0]] if method == "BT" else config["student_seeds"]):
            parameters = best["parameters"]
            if method == "BT":
                model = ProbabilisticTree(parameters["depth"], parameters["leaf"], parameters["smoothing"], seed)
                model.fit([o for p in pairs for o in p["observations"]], target.reshape(-1, 8, 4))
                checkpoint = root / method / f"seed_{seed}.pkl"
                checkpoint.parent.mkdir(exist_ok=True)
                with checkpoint.open("wb") as stream:
                    pickle.dump(model, stream)
                predictions = model.predict(dev_obs).reshape(-1, 2, 8, 4)
                info = {"checkpoint_sha256": file_hash(checkpoint)}
            else:
                checkpoint = root / method / f"seed_{seed}.pt"
                model, info = fit_neural(method, pairs, target, parameters, config, seed, checkpoint)
                predictions = predict_neural(model, dev_obs).reshape(-1, 2, 8, 4)
            t0 = time.perf_counter()
            if method == "BT":
                model.predict(dev_obs)
            else:
                predict_neural(model, dev_obs)
            prediction_seconds = time.perf_counter() - t0
            metrics = score(predictions, dev_q, dev_sources)
            final.append(dict(seed=seed, checkpoint=str(checkpoint), development=metrics,
                              prediction_seconds=prediction_seconds, **info))
            final_predictions.append(predictions)
            del model
            torch.cuda.empty_cache()
        np.savez_compressed(root / f"{method}_development.npz", predictions=np.asarray(final_predictions))
        # Seed-level loss/error averages, not metrics of an ensemble prediction.
        report["methods"][method] = dict(trials=trials, selected=best["parameters"], final=final,
                    development={metric: float(np.mean([f["development"][metric] for f in final])) for metric in ("ce", "error")},
                    runtime_seconds=float(np.mean([f["prediction_seconds"] for f in final])),
                    teacher_pair_ids_hash=digest([p["pair_id"] for p in pairs]), training_pairs=len(pairs))
        write_json(root / "selection.json", report)
        print(json.dumps({"trained": method, "development": report["methods"][method]["development"]}), flush=True)
    if set(config["training"]["bstar_candidates"]).issubset(report["methods"]):
        limit = report["methods"]["D"]["development"]["ce"] + config["training"]["bstar_ce_margin"]
        eligible = [m for m in config["training"]["bstar_candidates"] if report["methods"][m]["development"]["ce"] <= limit]
        report["bstar"] = min(eligible, key=lambda m: (report["methods"][m]["development"]["error"], report["methods"][m]["runtime_seconds"]))
        report["bstar_eligible"] = eligible
        write_json(root / "selection.json", report)
    return report
