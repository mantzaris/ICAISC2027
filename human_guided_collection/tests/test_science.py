import json
import pytest
import torch
from study.common import tensor
from study.numerics import acquisition, beliefs, entropy, js, pareto
from study.engine import Episode
from study.synthetic import catalog, make_worlds, nominal_table
from study.graph import graph_from_history, variation, augment_graph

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

def test_report_annotation_action_graph_has_explicit_provenance_links():
    graph=augment_graph({"nodes":[],"edges":[],"window":0},
        [{"id":"r1","group":"provider","expires":10}],
        {"provider":{"predicate":"shared_AB","quote":"shared relay","confidence":.8,"report_id":"r1"}},
        [{"id":0,"source":"A","score":.1,"feasible":True}],
        ["A","B","C","D"])
    links={(e["source"],e["target"],e["type"]) for e in graph["edges"]}
    assert ("report:r1","claim:provider","cites") in links
    assert ("claim:provider","source:0","proposed_effect") in links
    assert ("claim:provider","source:1","proposed_effect") in links
    assert ("action:0","source:0","collects") in links

def test_human_override_cannot_spend_unavailable_resources():
    from study.engine import Options
    e=Episode(make_worlds(per_regime=1)[0],"full",nominal_table(catalog()),Options(budget=(0,0,0)))
    with pytest.raises(ValueError,match="violates"):
        e.step(override=3)
    assert e.epoch==0 and not e.records and not e.pending
    assert e.step(override=-1)["action"]==-1

def test_duplicate_provenance_does_not_reset_reliability():
    e=Episode(make_worlds(per_regime=1)[0],"full",nominal_table(catalog()))
    e.epoch=3
    def record(rid):
        report=next(r for r in e.world.reports if r["id"]==rid)
        return {"finish_reason":"stop","text":json.dumps({"report_id":rid,"predicate":"nominal",
            "quote":report["text"][:120],"confidence":.9,"select":-1,"reason":"test"})}
    assert e.apply_generation(record("r1"))["accepted"]
    e.knowledge["operations"]["logodds"]=-.4
    e.epoch=9
    assert e.apply_generation(record("r2"))["accepted"]
    assert len(e.knowledge)==1
    assert e.knowledge["operations"]["logodds"]==-.4
    e.epoch=10;e.receive()
    assert not e.knowledge

def test_oracle_never_changes_other_methods_world():
    world=make_worlds(per_regime=1)[0]
    oracle=Episode(world,"oracle",nominal_table(catalog()))
    normal=Episode(world,"full",nominal_table(catalog()))
    assert any(r["id"]=="r3" for r in oracle.world.reports)
    assert all(r["id"]!="r3" for r in world.reports)
    normal.epoch=3
    view,_=normal.public_view(normal.state())
    assert "oracle_predicate" not in json.dumps(view)

def test_native_excerpt_selects_the_named_river_section():
    from study.real import scoped_report
    body={"text":"header","full_text":"* WHERE...Mississippi River at X. * WHAT...flooding $$ * WHERE...Cedar River at Y. * WHAT...rising $$"}
    excerpt=scoped_report(body,"Cedar")
    assert "Cedar River" in excerpt["text"] and "Mississippi" not in excerpt["text"]

def test_all_stale_observations_leave_a_valid_empty_graph():
    graph=graph_from_history([{"id":"A:0","source":0,"acquired":0,"arrival":1,"value":1}],16)
    assert graph["nodes"]==[] and graph["edges"]==[]
    augmented=augment_graph(graph,[],{},[],["A","B","C","D"])
    assert len(augmented["nodes"])==4

def test_missingness_cannot_mediate_two_step_links():
    history=[{"id":"A:0","source":0,"acquired":0,"arrival":0,"value":1},
             {"id":"B:3","source":1,"acquired":3,"arrival":3,"value":1}]
    graph=graph_from_history(history,3)
    # A and B have no jointly valid row. Missing C/D cannot create a path.
    assert graph["edges"]==[]

def test_single_fault_identity_and_onset_are_crossed():
    worlds=[w for w in make_worlds(per_regime=4,conditions=("useful",)) if w.regime=="single_fault"]
    cells={(w.oracle_predicate,4 if "epoch 4" in w.reports[1]["text"] else 8) for w in worlds}
    assert cells=={("fault_A",4),("fault_A",8),("fault_B",4),("fault_B",8)}
