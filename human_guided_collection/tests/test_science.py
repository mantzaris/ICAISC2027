import json
import pytest
import torch
from study.common import tensor
from study.numerics import acquisition, beliefs, entropy, js, pareto
from study.engine import Episode
from study.synthetic import catalog, make_worlds, nominal_table
from study.graph import graph_from_history, variation

def test_gain_is_binary_channel_information():
    prior=tensor([[.5,.5]])
    result=acquisition(prior,tensor([[.1,.9],[.5,.5]]),tensor([0,1]),tensor([]),.5)
    expected=1-entropy(tensor([.1,.9]))
    assert torch.allclose(result["gain"],torch.stack((expected,tensor(0.))),atol=1e-12)
    assert torch.equal(result["gain"],result["score"])
    assert result["gain"].is_cuda

def test_counterfactual_verification_can_distinguish_actions():
    post=tensor([[.9,.1],[.1,.9]])
    result=acquisition(post,tensor([[0.,1.],[.5,.5]]),tensor([0,1]),tensor([1.]),1.)
    assert result["verification"][0]>.5
    assert abs(float(result["verification"][1]))<1e-12
    assert torch.allclose(result["group_contraction"][0,0],js(post[0],post[1]))

def test_no_annotation_and_zero_lambda_reductions():
    p=beliefs(tensor([.5,.5]),tensor([0.,0.]),tensor([[1.,-1.]]))
    result=acquisition(p,tensor([[.2,.8]]),tensor([0,1]),tensor([.6]),0.)
    assert torch.equal(result["gain"],result["score"])
    assert torch.allclose(p[1],tensor([.5,.5]))

def test_pareto_respects_hard_infeasibility():
    result=pareto(tensor([10.,2.,1.]),tensor([[1.,1.],[1.,1.],[2.,2.]]),
                  tensor([1.,1.,1.]),tensor([False,True,True],dtype=torch.bool))
    assert result.tolist()==[False,True,False]

def test_actor_visibility_and_budget():
    world=make_worlds(per_regime=1,conditions=("useful",))[0]
    episode=Episode(world,"autonomous",nominal_table(catalog()))
    for t in range(12):
        episode.receive()
        view,graph=episode.public_view(episode.state())
        encoded=json.dumps(view)
        assert world.key not in encoded
        assert '"truth"' not in encoded
        assert all(o["arrival"]<=t for o in view["observations"])
        assert all(r["arrival"]<=t for r in view["reports"])
        record=episode.step()
        assert min(record["budget_after"])>=0
    assert len(episode.requested)==len([r for r in episode.records if r["action"]>=0])
    assert 0<=episode.result()["brier"]<=1

def test_unavailable_report_rejected():
    world=make_worlds(per_regime=1)[0]
    episode=Episode(world,"full",nominal_table(catalog()))
    proposal={"report_id":"r1","predicate":"fault_A","quote":world.reports[1]["text"][:100],
              "confidence":.8,"select":-1,"reason":"test"}
    outcome=episode.apply_generation({"text":json.dumps(proposal),"finish_reason":"stop"})
    assert not outcome["accepted"]
    assert not episode.knowledge

def test_permutation_invariant_partition_distance():
    assert abs(float(variation(tensor([0,0,1,1],dtype=torch.long),
                               tensor([1,1,0,0],dtype=torch.long))))<1e-12

def test_graph_keeps_edge_types_separate():
    history=[{"id":f"{s}:{t}","source":s,"acquired":t,"arrival":t,"value":(s+t)%2}
             for t in range(6) for s in range(4)]
    graph=graph_from_history(history,5)
    assert graph["layout_device"]=="cuda"
    assert graph["window"] in (4,)
    assert {"observed","two_step"}=={e["type"] for e in graph["edges"]}
    assert all(e["source"]!=e["target"] for e in graph["edges"])
