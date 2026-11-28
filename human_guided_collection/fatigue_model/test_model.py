import unittest
import torch
from study.common import tensor
from .model import load, accumulation_factor, linear_boundary, bootstrap_means


class ModelChecks(unittest.TestCase):
    def test_effort_units_and_exponent(self):
        x=[[3,25,2,1]]
        self.assertEqual(float(load(x)),7.)
        self.assertEqual(float(load(x,q=2)),49.)
        self.assertEqual(float(load(x,a=0,b=0,c=0)),3.)

    def test_convexity_can_reverse_a_mean_advantage(self):
        a=load([[1,0,0,0],[4,25,0,0]]) # effort 1,5
        b=load([[3,0,1,0]]*2,b=.5) # constant effort 3.5
        self.assertLess(float(a.mean()),float(b.mean()))
        self.assertGreater(float(a.square().mean()),float(b.square().mean()))

    def test_accumulation_limits_and_shared_ranking(self):
        self.assertEqual(accumulation_factor(3,rho=0,eta=0).tolist(),[0,1,1,1])
        self.assertEqual(accumulation_factor(3,rho=1,eta=0).tolist(),[0,1,2,3])
        self.assertTrue(torch.allclose(accumulation_factor(3,rho=.5,eta=.1),tensor([0,1.1,1.7,2.05]),atol=1e-14,rtol=0))
        factor=accumulation_factor(32)
        self.assertTrue(torch.allclose(1-3*factor[1:]/(4*factor[1:]),tensor(.25).expand(32),atol=1e-14,rtol=0))

    def test_linear_rejection_boundary(self):
        delta=[-1,-25,-1,1]
        self.assertEqual(float(linear_boundary(delta)),3.)
        self.assertEqual(float(linear_boundary(delta,a=0,b=0)),1.)
        self.assertEqual(float((tensor(delta)*tensor([1.,1/25,1.,3.])).sum()),0.)

    def test_bootstrap_episode_weighting_and_constant_difference(self):
        mean,draws=bootstrap_means([[1,2],[1,2],[4,5]],["a","a","b"],draws=2000)
        self.assertEqual(mean.tolist(),[2.,3.])
        self.assertTrue(torch.allclose(draws[:,1]-draws[:,0],torch.ones(2000,device="cuda",dtype=torch.float64)))
        bounds=torch.quantile(draws[:,0],tensor([.025,.975]))
        self.assertEqual(bounds.tolist(),[1.,4.])


if __name__=="__main__":unittest.main()
