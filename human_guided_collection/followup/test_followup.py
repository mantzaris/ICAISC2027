"""Checks for mathematical properties, temporal access, and attribution."""
import json
import torch
import pytest
from study.common import tensor
from .numerics import scores, native_conditional
from .data import synthetic, SEED_BASE
from .engine import Episode
from . import actors


def test_predictive_term_nonnegative_and_bounded():
    generator = torch.Generator(device="cuda").manual_seed(441)
    for _ in range(30):
        p = torch.rand((4, 7), device="cuda", dtype=torch.float64, generator=generator); p /= p.sum(-1, keepdim=True)
        likelihood = torch.rand((5, 7), device="cuda", dtype=torch.float64, generator=generator)
        target = tensor([0, 0, 0, 1, 1, 1, 1])
        out = scores(p, likelihood, target, tensor([.2, .5, .8]), 4, "ipv")
        assert bool((out["ipv"] >= 0).all()) and bool((out["ipv"] <= 1 + 1e-12).all())
        assert bool((out["score"] >= out["gain"] - 1e-12).all())


def test_target_irrelevance_and_identical_predictions_are_zero():
    p = tensor([[.4, .1, .1, .4], [.1, .4, .4, .1]])
    out = scores(p, tensor([[.9, .9, .1, .1], [.9, .1, .1, .9]]), tensor([0, 0, 1, 1]), tensor([1]), 16, "ipv")
    assert torch.allclose(out["ipv"], tensor([0, 0]), atol=1e-12)
    p = tensor([[.9, .1], [.1, .9]])
    out = scores(p, tensor([[.5, .5], [.1, .9]]), tensor([0, 1]), tensor([1]), 1, "ipv")
    assert abs(float(out["ipv"][0])) < 1e-12 and float(out["ipv"][1]) > 0


def test_brier_gain_matches_enumerated_expected_loss():
    p = tensor([[.3, .7]])
    out = scores(p, tensor([[.2, .8]]), tensor([0, 1]), tensor([]), 0, "brier")
    q = .3 * .2 + .7 * .8; high = .7 * .8 / q; low = .7 * .2 / (1 - q)
    expected = .7 * .3 - (q * high * (1 - high) + (1 - q) * low * (1 - low))
    assert abs(float(out["brier_gain"][0]) - expected) < 1e-12


def test_native_repeats_are_conditioned_not_independent():
    features = tensor([[[0, 0, 0, 0], [1, 1, 1, 1]]] * 12, dtype=torch.long)
    initial = native_conditional(features, 0, [])
    after = native_conditional(features, 2, [dict(source=0, acquired=0, value=1)])
    assert float(after[0, 0]) > float(initial[0, 0])
    assert float(after[0, 1]) > float(initial[0, 1])
    assert torch.equal(after[1:], initial[1:])
    assert bool(((after > 0) & (after < 1)).all())


def test_every_method_has_late_collection_capacity_and_no_future_report():
    world = synthetic("development", 1)[0]
    episode = Episode(world, "test", rule="eig", interaction="none")
    for epoch in range(12):
        episode.receive(); view = episode.public_view()
        encoded = json.dumps(view)
        assert '"truth"' not in encoded and 'semantic_label' not in encoded and world.key not in encoded
        if epoch < 3: assert "r1:p" not in encoded
        record = episode.step()
        assert min(record["budget_after"]) >= 0
    assert episode.result()["post_review_actions"] >= 2
    assert all(r["epoch"] % 2 == 0 for r in episode.records if r["action"] >= 0)


def test_semantic_gate_and_exact_passage_contract():
    world = [w for w in synthetic("development", 1) if w.regime == "single_fault"][0]
    episode = Episode(world, "test"); episode.epoch = 4
    view = episode.public_view(); proposal = actors.rule_proposal(view)
    assert proposal is not None
    outcome = episode.apply(dict(proposal=proposal, status="proposed", verified=False))
    assert not outcome["accepted"] and not episode.knowledge
    outcome = episode.apply(dict(proposal=proposal, status="proposed", verified=True))
    assert outcome["accepted"]
    item = next(iter(episode.knowledge.values()))
    report = next(r for r in world.reports if r["id"] == item["report_id"])
    a, b = item["passage_offsets"]
    assert report["text"][a:b] == item["quote"]


def test_dev_and_test_worlds_are_disjoint():
    # Do not generate held-out worlds merely to exercise the implementation.
    assert abs(SEED_BASE["development"] - SEED_BASE["evaluation"]) > 40000
    first = synthetic("development", 2); second = synthetic("development", 2)
    assert torch.equal(first[0].values, second[0].values)


def test_abstention_is_noop_and_nominal_verifier_has_no_sentinel_time():
    world = synthetic("development", 1)[0]
    episode = Episode(world, "test"); episode.epoch = 4; view = episode.public_view()
    record = dict(finish_reason="stop", text=json.dumps(dict(predicate="abstain", passage="r0:p0")))
    assert actors.parse(record, view) == (None, "abstained")
    proposal = actors.rule_proposal(view)
    encoded = json.dumps(actors.verification_messages(proposal, view))
    assert '99' not in encoded and 'candidate_claim' in encoded


def test_procedural_source_is_context_not_an_event_claim():
    world = synthetic("development", 1)[0]
    e = Episode(world, "test")
    assert e.public_view()["passages"] == []
    assert "C tests" in e.world.reports[0]["text"]


def test_operator_override_is_feasible_and_transactional():
    e = Episode(synthetic("development", 1)[0], "test")
    e.receive(); e.step(override=3); e.receive()
    previous = len(e.records)
    with pytest.raises(ValueError): e.step(override=0)
    assert len(e.records) == previous and e.epoch == 1
    assert e.step(override=-1)["human_override"] == -1


def test_same_collection_and_annotations_give_identical_inference_across_equations():
    world = [w for w in synthetic("development", 1) if w.regime == "single_fault" and w.condition == "useful"][0]
    episodes = [Episode(world, rule, rule=rule, coefficient=64.) for rule in ("eig", "ipv", "committee", "contraction", "brier")]
    forced = {0: 0, 2: 1, 4: 2, 6: 1, 8: 3}
    for epoch in range(12):
        for e in episodes: e.receive()
        proposal = actors.rule_proposal(episodes[0].public_view()) if epoch in (4, 8) else None
        annotation = dict(proposal=proposal, status="lexical", verified=True, review_epoch=epoch) if proposal else None
        for e in episodes: e.step(annotation, override=forced.get(epoch, -1))
        values = [e.records[-1]["numeric"]["target_probability"] for e in episodes]
        assert len(set(values)) == 1


def test_mechanism_onset_must_be_in_the_cited_passage():
    world = [w for w in synthetic("development", 1) if w.regime == "single_fault" and w.condition == "useful"][0]
    e = Episode(world, "test"); e.epoch = 4; view = e.public_view()
    proposal = actors.rule_proposal(view)
    wrong = {k: v for k, v in proposal.items() if k != "passage_record"}; wrong["onset"] = 8
    result, reason = actors.parse(dict(finish_reason="stop", text=json.dumps(wrong)), view)
    assert result is None and reason == "onset_not_cited"


def test_exact_semantic_control_reads_report_content_without_target():
    world = [w for w in synthetic("development", 1) if w.condition == "misleading"][0]
    e = Episode(world, "test"); e.epoch = 4
    view = e.public_view(); labels = {r["id"]: r["semantic_label"] for r in world.reports}
    proposal = actors.gold_proposal(view, labels)
    assert proposal["predicate"] == labels["r1"]["predicate"]
    assert proposal["passage_record"]["text"] == world.reports[1]["text"]
    assert "truth" not in json.dumps(view) and "semantic_label" not in json.dumps(view)


def test_nonapplicable_onset_is_fixed_by_the_typed_contract():
    assert actors.schema(dict(domain="real", passages=[]))["properties"]["onset"]["enum"] == [99]
    e = Episode(synthetic("development", 1)[0], "test"); e.epoch = 4; view = e.public_view()
    p = actors.rule_proposal(view); raw = {k: v for k, v in p.items() if k != "passage_record"}; raw["onset"] = 4
    record = dict(finish_reason="stop", text=json.dumps(raw))
    parsed, status = actors.parse(record, view)
    assert status == "proposed" and parsed["onset"] == 99 and parsed["onset_normalized_from"] == 4
    assert json.loads(record["text"])["onset"] == 4
