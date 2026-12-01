import unittest
import json
from dataclasses import replace
from gprme.search import EpisodeScore, ProbeScore, Evaluation, Search, quantile, pilot_edges, cell, canonical_hash, select_validation

PANEL = {role: role + '-world' for role in ('healthy', 'partition', 'fault', 'mixed')}
EDGES = {axis: tuple(i / 6 for i in range(1, 6)) for axis in ('rho', 'recovery', 'switch')}


def evaluation(quality=.5, recovery=.6, switch=0, cost=1):
    episodes = tuple(EpisodeScore(world, quality, 180 * 8, 16, 180, switch, 1600, cost) for world in PANEL.values())
    probes = tuple(ProbeScore(PANEL[role], time, cut, recovery, 3, canonical_hash([role, time]), cost)
                   for role, time in (('partition', 60), ('mixed', 120)) for cut in (0, 1))
    return Evaluation(episodes, probes)


class SearchTests(unittest.TestCase):
    def test_type7_and_edges(self):
        self.assertAlmostEqual(quantile([0, 1, 2, 3], .1), .3)
        self.assertEqual(cell(.5, (1 / 6, 2 / 6, .5, 4 / 6, 5 / 6)), 3)
        with self.assertRaisesRegex(ValueError, 'collapsed'):
            pilot_edges([.5] * 100)

    def test_fixed_panel_and_probe_state_are_enforced(self):
        good = evaluation()
        self.assertEqual(good.descriptors(PANEL)['rho'], .5)
        with self.assertRaisesRegex(ValueError, 'identical four-world'):
            Evaluation((replace(good.episodes[0], world='other'),) + good.episodes[1:], good.probes).descriptors(PANEL)
        with self.assertRaisesRegex(ValueError, 'identical pre-cut'):
            Evaluation(good.episodes, (replace(good.probes[0], snapshot_hash='0' * 64),) + good.probes[1:]).descriptors(PANEL)
        with self.assertRaisesRegex(ValueError, 'exactly two cuts'):
            Evaluation(good.episodes, good.probes[:3]).descriptors(PANEL)

    def test_invalid_proposal_costs_budget(self):
        search = Search('FULL', PANEL, EDGES, 1)
        def propose(parent, index, rng):
            return {'raw': {'bad': index == 0}, 'gpu_seconds': 2, 'request_id': str(index)}
        def compile_genome(raw):
            if raw['bad']:
                raise ValueError('fixture invalid')
            return raw
        search.run(propose, compile_genome, lambda g, p: evaluation(), 3)
        self.assertEqual(len(search.history), 3)
        self.assertEqual(search.history[0]['status'], 'invalid_genome')
        self.assertEqual(search.total_gpu_seconds, 22)
        self.assertEqual(len(search.finalists()), 1)

    def test_full_and_ordinary_use_different_archive_axes(self):
        def propose(parent, index, rng):
            return {'raw': {'index': index}, 'gpu_seconds': 0, 'request_id': str(index)}
        evaluate = lambda g, p: evaluation(recovery=.1 + g['index'] * .6)
        full = Search('FULL', PANEL, EDGES, 7)
        ordinary = Search('ORDINARY_QD', PANEL, EDGES, 7)
        full.run(propose, dict, evaluate, 2)
        ordinary.run(propose, dict, evaluate, 2)
        self.assertEqual(len(full.archive), 2)
        self.assertEqual(len(ordinary.archive), 1)
        self.assertEqual(len(ordinary.history), 2)

    def test_ties_and_scalar(self):
        def propose(parent, index, rng):
            return {'raw': {'index': index}, 'gpu_seconds': 0, 'request_id': str(index)}
        search = Search('FULL', PANEL, EDGES, 1)
        search.run(propose, dict, lambda g, p: evaluation(cost=2 - g['index']), 2)
        self.assertEqual(search.finalists()[0].genome['index'], 1)
        scalar = Search('SCALAR_EVOLUTION', PANEL, EDGES, 1, scalar_lambda=1, population_size=1)
        scalar.run(propose, dict, lambda g, p: evaluation(quality=.8 - .1 * g['index'], recovery=.2 + .4 * g['index']), 2)
        self.assertEqual(scalar.finalists()[0].genome['index'], 1)

    def test_live_time_normalization_and_hold_bound(self):
        good = evaluation()
        with self.assertRaisesRegex(ValueError, 'role hold'):
            replace(good.episodes[0], role_changes=161).validate()
        self.assertEqual(Evaluation(tuple(replace(e, live_agent_seconds=0) for e in good.episodes), good.probes).descriptors(PANEL)['switch'], 0)

    def test_checkpoint_resume_preserves_parent_rng_and_accounting(self):
        def propose(parent, index, rng):
            return {'raw': {'index': index, 'parent': parent, 'random': rng.random()},
                    'gpu_seconds': 1, 'request_id': str(index)}
        evaluate = lambda g, p: evaluation(quality=.3 + g['index'] / 100, recovery=(g['index'] % 5) / 5)
        uninterrupted = Search('FULL', PANEL, EDGES, 31)
        uninterrupted.run(propose, dict, evaluate, 12)
        first = Search('FULL', PANEL, EDGES, 31)
        first.run(propose, dict, evaluate, 5)
        resumed = Search.from_state(json.loads(json.dumps(first.state_dict())))
        resumed.run(propose, dict, evaluate, 7)
        self.assertEqual([c.genome_hash for c in resumed.finalists()], [c.genome_hash for c in uninterrupted.finalists()])
        self.assertEqual(resumed.total_gpu_seconds, uninterrupted.total_gpu_seconds)
        self.assertEqual(canonical_hash(resumed.history), canonical_hash(uninterrupted.history))

    def test_unresolved_evaluation_cannot_silently_skip_proposal(self):
        search = Search('FULL', PANEL, EDGES, 31)
        propose = lambda p, i, r: {'raw': {'index': i}, 'gpu_seconds': 2, 'request_id': str(i)}
        def fail(g, p):
            raise ConnectionError('fixture interruption')
        with self.assertRaises(ConnectionError):
            search.run(propose, dict, fail, 1)
        resumed = Search.from_state(json.loads(json.dumps(search.state_dict())))
        with self.assertRaisesRegex(RuntimeError, 'unresolved'):
            resumed.run(propose, dict, lambda g, p: evaluation(), 1)
        resumed.retry_pending(lambda g, p: evaluation())
        self.assertEqual(len(resumed.history), 1)
        self.assertEqual(resumed.total_gpu_seconds, 10)
        self.assertEqual(resumed.history[0]['previous_evaluation_failure'], 'fixture interruption')

    def test_mutation_infrastructure_retry_preserves_parent_and_rng(self):
        search = Search('FULL', PANEL, EDGES, 31)
        captures = []
        def propose(parent, index, rng):
            captures.append((parent, index, rng.random()))
            if len(captures) == 1:
                raise ConnectionError('fixture transport interruption')
            return {'raw': {'index': index}, 'gpu_seconds': 2, 'request_id': str(index)}
        with self.assertRaises(ConnectionError):
            search.run(propose, dict, lambda g, p: evaluation(), 1, seed_genome={'seed': 0})
        search.run(propose, dict, lambda g, p: evaluation(), 1, seed_genome={'seed': 0})
        self.assertEqual(captures[0], captures[1])
        self.assertEqual(len(search.history), 1)
        self.assertEqual(search.total_gpu_seconds, 10)

    def test_validation_rejects_test_data(self):
        search = Search('FULL', PANEL, EDGES, 1)
        search.run(lambda p, i, r: {'raw': {'id': i}, 'gpu_seconds': 0, 'request_id': str(i)}, dict, lambda g, p: evaluation(), 1)
        with self.assertRaisesRegex(ValueError, 'validation-only'):
            select_validation(search.finalists(), lambda g: {'suite': 'STRESS_TEST', 'rows': []}, ['v'])


if __name__ == '__main__':
    unittest.main()
