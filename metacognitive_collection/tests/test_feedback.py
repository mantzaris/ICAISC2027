from dataclasses import replace
from types import SimpleNamespace
import torch
from src.config import Scenario
from src.baseline_recent import feedback_weights

def test_zero_feedback_recovers_temporal_reference(monkeypatch):
    monkeypatch.setattr('src.baseline_recent.monitor',lambda e:(torch.tensor([.4,.3,.2,.1],device='cuda'),torch.tensor(.1,device='cuda')))
    e=SimpleNamespace(method='feedback',config=Scenario(feedback_beta=0,feedback_gamma=0))
    ages=torch.tensor([0.,1.,4.,8.],device='cuda');sources=torch.arange(4,device='cuda')
    weights,_=feedback_weights(e,ages,sources,4)
    assert torch.allclose(weights,torch.exp2(-ages/4))

def test_isolated_error_only_discounts_its_source(monkeypatch):
    monkeypatch.setattr('src.baseline_recent.monitor',lambda e:(torch.tensor([.4,0.,0.,0.],device='cuda'),torch.tensor(.1,device='cuda')))
    e=SimpleNamespace(method='feedback',config=Scenario())
    weights,record=feedback_weights(e,torch.ones(4,device='cuda'),torch.arange(4,device='cuda'),4)
    assert weights[0]<weights[1]
    assert torch.allclose(weights[1:],weights[1].expand(3))
    assert record['effective_half_life']==4

def test_common_error_shortens_memory_without_source_penalty(monkeypatch):
    monkeypatch.setattr('src.baseline_recent.monitor',lambda e:(torch.full((4,),.4,device='cuda'),torch.tensor(.1,device='cuda')))
    e=SimpleNamespace(method='feedback',config=Scenario())
    weights,record=feedback_weights(e,torch.ones(4,device='cuda'),torch.arange(4,device='cuda'),4)
    assert torch.allclose(weights,weights[0].expand(4))
    assert record['effective_half_life']<4
    assert record['isolated_error']==[0,0,0,0]

def test_common_centering_protects_shared_errors_when_shortening_is_off(monkeypatch):
    monkeypatch.setattr('src.baseline_recent.monitor',lambda e:(torch.full((4,),.3,device='cuda'),torch.tensor(.1,device='cuda')))
    cfg=Scenario(feedback_gamma=0)
    age=torch.ones(4,device='cuda');source=torch.arange(4,device='cuda')
    full,_=feedback_weights(SimpleNamespace(method='feedback',config=cfg),age,source,4)
    ablated,_=feedback_weights(SimpleNamespace(method='fb_no_common',config=cfg),age,source,4)
    assert torch.all(full>ablated)
    assert torch.allclose(full,torch.exp2(-age/4))
