"""Held-out inventory and denominator checks use tiny artificial fixtures only."""
from collections import Counter
from dataclasses import replace
import numpy as np

from operator_models.audit import numerical_issues, trace_packet
from operator_models.design import profile_registry
from operator_models.evaluation import closed_profiles, episode_tasks, execute_episode, synthetic_test_pairs
from operator_models.models import rule_probabilities
from operator_models.simulator import Request, World


def test_test_inventory_balanced_and_physically_aligned():
    request=Request("r000",1,"drainage","BRONX",.5,40,(6,))
    worlds=[World(f"fixture:{i}",7,"S",f"fixture:{i}",(request,)) for i in range(50)]
    pairs=synthetic_test_pairs(worlds,profile_registry(7),7,"B")
    assert len(pairs)==150
    assert Counter(p["axis"] for p in pairs)==dict(proficiency=30,distraction=30,latency=30,priority=30,information=15,policy=15)
    assert len({p["cluster_id"] for p in pairs if p["primary"]})==50
    for p in pairs:
        first,second=p["observations"]
        assert first["candidates"]==second["candidates"]
        if p["axis"]=="policy":
            assert first["profile"]["policy"]=="standard"
            assert second["profile"]["policy"]=="verify_stale"
    historical=[World(f"H:{i}",7,"H",f"day:{i}",(request,)) for i in range(20)]
    tasks=episode_tasks(worlds,historical,7)
    assert len(tasks)==640
    assert Counter(t["stratum"] for t in tasks)==dict(S_A=240,S_B=240,H_A=160)
    assert Counter(t["block"] for t in tasks if t["mode"]=="batch1")=={i:3 for i in range(5)}
    assert closed_profiles()[2].proficiency==0 and closed_profiles()[2].latency==1
    assert closed_profiles()[3].information_loss==.3 and closed_profiles()[3].priority==1


def test_complete_episode_restart_and_replay(tmp_path,monkeypatch):
    monkeypatch.setenv("OPERATOR_EVIDENCE",str(tmp_path))
    world=World("fixture",7,"S","fixture",(Request("r000",0,"drainage","BRONX",.5,20,(2,)),),horizon=24)
    task=dict(stratum="S_A",adapter="A",world=world,profile=closed_profiles()[0],replicate=0,block=0,mode="batch1")
    predict=lambda obs: np.asarray([rule_probabilities(o) for o in obs])
    first=execute_episode(task,"P",1301,predict,{"checkpoint_sha256":"fixture"})
    second=execute_episode(task,"P",1301,predict,{"checkpoint_sha256":"fixture"})
    assert first==second and first["replay_ok"]
    assert first["decisions"]>=3 and first["ledger_seconds"]>0
    assert first["due_parents"]==1


def test_missing_explanation_cannot_pass_numerical_support():
    packet=dict(decision_time=5,evidence=[],ledger=[],assignment=None,explanation=dict(abstain=True,claims=[]))
    assert numerical_issues(packet)=={"missing_explanation"}
