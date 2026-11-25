import pytest
import torch
from analysis.statistics import tensor, paired_effect, holm

def test_constant_paired_shift_and_relative_interval():
    reference=[.1,.2,.3,.4,.5,.6]
    effect=paired_effect([x-.05 for x in reference],reference)
    assert effect['difference']==pytest.approx(-.05)
    assert effect['low']==pytest.approx(-.05)
    assert effect['high']==pytest.approx(-.05)
    assert effect['relative_reduction']==pytest.approx(.05/.35)
    assert effect['relative_low']>0

def test_holm_restores_order_and_caps_probability():
    assert holm([.04,.001,.02,.9])==pytest.approx([.08,.004,.06,.9])

def test_identical_paired_methods_are_not_significant():
    effect=paired_effect([.1,.7,.3,.4],[.1,.7,.3,.4])
    assert effect['difference']==0
    assert effect['p_two_sided']==1
    assert effect['relative_low']==effect['relative_high']==0
