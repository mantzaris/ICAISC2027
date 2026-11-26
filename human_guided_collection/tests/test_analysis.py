import torch
from study.common import tensor
from analysis.statistics import cluster_interval,holm,classify

def test_cluster_resampling_retains_episode_weighting():
    result=cluster_interval([0,0,0,0,1],["a","a","a","a","b"],draws=1000)
    assert abs(result["mean"]-.2)<1e-12
    assert result["n_clusters"]==2 and result["n_episodes"]==5
    assert result["lower"]<=result["mean"]<=result["upper"]

def test_constant_paired_difference_has_constant_interval():
    result=cluster_interval([-.03]*6,["a","a","b","b","c","c"],draws=1000)
    assert abs(result["lower"]+.03)<1e-12
    assert abs(result["upper"]+.03)<1e-12
    assert classify(result,-.02)=="supported"
    assert classify(result,-.04)=="target_ruled_out"

def test_holm_stepdown_correction():
    assert torch.allclose(tensor(holm([.2,.01,.03])),tensor([.2,.03,.06]))
