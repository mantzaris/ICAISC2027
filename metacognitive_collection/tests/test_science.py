import json
import math

import pytest
import torch

from src.acquisition import information, monitor, choose
from src.config import Scenario
from src.memory import parse_belief, prompt_messages
from src.simulator import Episode, Observation, World


@pytest.fixture(scope="session", autouse=True)
def gpu_required():
    assert torch.cuda.is_available(), "Scientific checks must run on CUDA"


def test_information_chain_rule_and_aleatoric_noise():
    b = torch.full((2, 7), 1 / 14, device="cuda")
    likelihood = torch.full((4, 2, 7, 2), 0.5, device="cuda")
    info = information(b, likelihood)
    assert torch.allclose(info["joint"], torch.zeros(4, device="cuda"), atol=1e-6)
    likelihood[:, 0, :, 0] = 1
    likelihood[:, 0, :, 1] = 0
    likelihood[:, 1, :, 0] = 0
    likelihood[:, 1, :, 1] = 1
    info = information(b, likelihood)
    assert torch.allclose(info["world"], torch.full((4,), math.log(2), device="cuda"), atol=1e-6)
    assert torch.allclose(info["diagnostic"], torch.zeros(4, device="cuda"), atol=1e-6)
    assert torch.allclose(info["joint"], info["world"] + info["diagnostic"], atol=1e-6)


def test_conditional_diagnostic_information():
    b = torch.zeros((2, 7), device="cuda")
    b[0, :2] = 0.5
    likelihood = torch.full((4, 2, 7, 2), 0.5, device="cuda")
    likelihood[:, 0, 0] = torch.tensor([1.0, 0.0], device="cuda")
    likelihood[:, 0, 1] = torch.tensor([0.0, 1.0], device="cuda")
    info = information(b, likelihood)
    assert torch.allclose(info["world"], torch.zeros(4, device="cuda"), atol=1e-6)
    assert torch.allclose(info["diagnostic"], torch.full((4,), math.log(2), device="cuda"), atol=1e-6)


def test_potential_worlds_are_paired_and_immutable():
    a, b = World(101, "drift", Scenario()), World(101, "drift", Scenario())
    assert torch.equal(a.values, b.values)
    before = a.values.clone()
    ea, eb = Episode(a, "raw"), Episode(b, "proposed")
    ea.request(0, 0.5, "forecast-a")
    eb.request(3, 0.5, "forecast-b")
    assert torch.equal(a.values, before)
    assert torch.equal(a.values, b.values)


def test_future_intervention_is_not_visible():
    a = Episode(World(102, "stable", Scenario()), "attributed")
    b = Episode(World(102, "false_reports", Scenario()), "attributed")
    assert a.policy_view() == b.policy_view()
    assert prompt_messages(a) == prompt_messages(b)
    forbidden = {"true_state", "event_epoch", "fault_source", "regime", "seed"}
    assert not forbidden.intersection(a.policy_view())


def test_observation_arrival_and_forecast_commitment():
    e = Episode(World(103, "world_change", Scenario()), "raw")
    e.request(3, 0.23, "forecast-before-reading")
    assert not e.observations
    assert "value" not in e.pending[0]
    e.epoch = 1
    e.receive()
    assert not e.observations
    e.epoch = 2
    e.receive()
    assert len(e.observations) == 1
    assert e.observations[0].forecast == 0.23
    assert e.observations[0].forecast_id == "forecast-before-reading"


def test_duplicate_samples_and_separate_resource_caps():
    e = Episode(World(104, "stable", Scenario()), "raw")
    e.request(2, 0.5, "f")
    assert not bool(e.feasible()[2].item())
    e.epoch = 9
    assert not bool(e.feasible()[2].item())
    e.epoch = 10
    assert bool(e.feasible()[2].item())
    e.resources[2] = 0
    assert not bool(e.feasible()[3].item())
    assert bool(e.feasible()[0].item())


def test_monitor_noise_centering_and_age_decay():
    e = Episode(World(105, "stable", Scenario()), "proposed")
    e.observations = [Observation("A:0", 0, 0, 0, 1, 1, 0.5, "f")]
    e.epoch = 1
    residual, gate = monitor(e)
    assert float(residual.max().item()) == 0
    assert float(gate.item()) == pytest.approx(0.1)
    e.observations[0].forecast = 0.1
    residual1, _ = monitor(e)
    e.epoch = 17
    residual2, _ = monitor(e)
    assert float(residual1[0].item()) > float(residual2[0].item()) > 0


def test_exhausted_budget_waits():
    e = Episode(World(106, "stable", Scenario(energy=0, bandwidth=0, active=0)), "proposed")
    likelihood = torch.full((4, 2, 7, 2), 0.5, device="cuda")
    action, trace = choose(e, e.previous_belief, likelihood)
    assert action == -1
    assert not any(trace["feasible"])


def test_generated_evidence_must_exist():
    e = Episode(World(107, "stable", Scenario()), "raw")
    valid = {"state_one_percent": 50, "weights": [1] * 14, "revision": "No observations; uncertain.", "evidence": []}
    belief, _, _ = parse_belief(json.dumps(valid), e)
    assert float(belief[1].sum().item()) == pytest.approx(0.5)
    valid["evidence"] = ["invented-reading"]
    with pytest.raises(ValueError, match="received data"):
        parse_belief(json.dumps(valid), e)


def test_every_summary_observation_is_in_raw_window():
    e = Episode(World(108, "stable", Scenario(history_limit=2, per_source_memory=2)), "attributed")
    e.observations = [Observation(f"{s}:{t}", s, t, t, t+1, t % 2, 0.5, f"f{t}")
                      for t, s in enumerate([2, 2, 0, 0, 0, 1, 1, 3, 3])]
    exposed = {o["id"] for o in e.policy_view()["observations"]}
    for s in range(4):
        assert {o.observation_id for o in [x for x in e.observations if x.source == s][-2:]} <= exposed


def test_dependence_reuses_the_fault_disturbance():
    a=World(111, "drift", Scenario(diagnostic_dependence=0))
    b=World(111, "drift", Scenario(diagnostic_dependence=1))
    nominal=World(111, "stable", Scenario())
    routine_flip=a.values[:,a.fault_source] ^ nominal.values[:,a.fault_source]
    diagnostic_flip=a.values[:,3] ^ b.values[:,3]
    assert torch.equal(routine_flip,diagnostic_flip)


def test_missing_samples_do_not_hide_summary_evidence():
    e=Episode(World(112,"stable",Scenario(history_limit=1,per_source_memory=2)),"attributed")
    e.observations=[Observation(f"A:{i}",0,i,i,i+1,1 if i<2 else None,.5,str(i)) for i in range(5)]
    assert {"A:0","A:1"} <= {o["id"] for o in e.policy_view()["observations"]}


def test_unrealized_jitter_cannot_change_action_scores():
    from src.acquisition import cost_denominator
    e=Episode(World(113,"stable",Scenario(jitter=3)),"proposed")
    before=e.feasible().clone(),cost_denominator(e).clone()
    e.world.jitter_draw.fill_(.99)
    assert torch.equal(e.feasible(),before[0])
    assert torch.equal(cost_denominator(e),before[1])


def test_factored_generation_preserves_state_probability():
    e=Episode(World(114,"stable",Scenario()),"raw")
    raw={'state_one_percent':80,'weights':[100]*7+[1]*7,'revision':'Uncertain cause.','evidence':[]}
    b,_,_=parse_belief(json.dumps(raw),e)
    assert float(b[1].sum().item())==pytest.approx(.8)
    assert float(b.sum().item())==pytest.approx(1)


def test_shared_support_floor_avoids_exact_acquisition_blindness():
    b=torch.zeros((2,7),device='cuda');b[0,0]=1
    p=torch.zeros((4,2,7),device='cuda');p[:,1,:]=1
    likelihood=torch.stack((1-p,p),dim=-1)
    assert float(information(b,likelihood)['joint'].max().item())==pytest.approx(0)
    mixed=.98*b+.02/14
    assert float(information(mixed,likelihood)['joint'].min().item())>0


def test_quiet_reserve_and_error_reopening():
    from src.acquisition import cost_denominator,decision_belief
    e=Episode(World(115,'stable',Scenario()),'proposed')
    control=Episode(World(115,'stable',Scenario()),'attributed')
    base=torch.zeros((2,7),device='cuda');base[0,0]=1
    quiet,rho0=decision_belief(e,base)
    assert rho0==pytest.approx(.02)
    assert float(cost_denominator(e)[3].item())>float(cost_denominator(control)[3].item())
    e.observations=[Observation(f'A:{i}',0,i,0,1,1,.01,'f') for i in range(4)]
    e.epoch=1
    surprised,rho1=decision_belief(e,base)
    assert rho1>rho0
    assert float(surprised[1].sum().item())>float(quiet[1].sum().item())
    assert torch.allclose(surprised.sum(),torch.tensor(1.,device='cuda'))


def test_fixed_alarm_does_not_follow_received_error():
    from src.acquisition import decision_belief
    e=Episode(World(116,'stable',Scenario(fixed_gate=.25)),'fixed_alarm')
    base=torch.zeros((2,7),device='cuda');base[0,0]=1
    before,rho=decision_belief(e,base)
    e.observations=[Observation('A:0',0,0,0,1,1,.01,'f')]
    e.epoch=1
    after,rho_after=decision_belief(e,base)
    assert torch.equal(before,after)
    assert rho==rho_after


def test_recovery_counts_relapse_and_censoring():
    from src.metrics import sustained_recovery
    good=torch.zeros(36,device='cuda')
    assert sustained_recovery(good,0)==(0,35)
    bad=good.clone();bad[-5:]=1
    assert sustained_recovery(bad,0)==(None,35)
    transient=good.clone();transient[:5]=1
    assert sustained_recovery(transient,0)==(11,35)
    late=good.clone();late[20]=1
    assert sustained_recovery(late,0)[0]>20


def test_tempered_filter_reduces_stale_evidence_weight():
    from src.baseline_recent import tempered_belief
    from src.model import AGE_BINS
    e=Episode(World(117,'world_change',Scenario()),'bed_recent')
    e.epoch=20
    e.observations=[Observation('A:0',0,0,0,1,0,.5,'old'),Observation('A:190',0,190,19,20,1,.5,'new')]
    p=torch.empty((len(AGE_BINS),4,2,7),device='cuda');p[:,:,0,:]=.1;p[:,:,1,:]=.9
    class Model: pass
    model=Model();model.table=torch.stack((1-p,p),dim=-1)
    b=torch.full((2,7),1/14,device='cuda')
    short,_=tempered_belief(b,e,model,half_life=4)
    long,_=tempered_belief(b,e,model,half_life=100)
    assert float(short[1].sum().item())>float(long[1].sum().item())
