import unittest
from gprme.statistics import crossed_effect, margin_decision, conjunction, select_comparators, practical_metrics


def fixture(seeds_a=(0, 1, 2, 3, 4), seeds_b=(0,), blocks=range(12), offset=.1, stochastic_a=False):
    rows = []
    for method, seeds in [('FULL', seeds_a), ('CLASSICAL', seeds_b)]:
        for block in blocks:
            for seed in seeds:
                for realization in (0, 1):
                    value = .2 + .01 * block
                    if method == 'FULL':
                        value += offset + (seed * .05 if stochastic_a else 0)
                    rows.append(dict(method=method, suite='FIXTURE', block=block, seed=seed,
                                     realization=realization, completion=value))
    return rows


class StatisticsTests(unittest.TestCase):
    def effect(self, rows, **kwargs):
        return crossed_effect(rows, 'FULL', 'CLASSICAL', 'FIXTURE', range(12),
                              {'FULL': range(5), 'CLASSICAL': [0]}, resamples=500, **kwargs)

    def test_known_paired_effect_and_scenario_dependence(self):
        result = self.effect(fixture())
        self.assertAlmostEqual(result['effect'], .1)
        self.assertAlmostEqual(result['ci95'][0], .1)
        self.assertAlmostEqual(result['ci95'][1], .1)
        self.assertEqual(result['policy_seeds']['CLASSICAL'], 1)

    def test_between_search_variation_preserved(self):
        result = self.effect(fixture(stochastic_a=True))
        self.assertLess(result['ci95'][0], result['effect'])
        self.assertGreater(result['ci95'][1], result['effect'])

    def test_independent_seed_resampling_not_numeric_seed_pairing(self):
        rows = fixture()
        for row in rows:
            if row['method'] == 'FULL':
                row['completion'] += row['seed'] * .04
        other = [dict(r, method='ORDINARY_QD') for r in rows if r['method'] == 'FULL']
        result = crossed_effect(rows + other, 'FULL', 'ORDINARY_QD', 'FIXTURE', range(12),
                                {'FULL': range(5), 'ORDINARY_QD': range(5)}, resamples=1000)
        self.assertAlmostEqual(result['effect'], 0)
        self.assertLess(result['ci95'][0], 0)
        self.assertGreater(result['ci95'][1], 0)

    def test_missing_duplicate_invalid_rows_rejected(self):
        rows = fixture()
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            self.effect(rows[:-1])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.effect(rows + rows[:1])
        rows[0]['completion'] = None
        with self.assertRaisesRegex(ValueError, 'finite fraction'):
            self.effect(rows)

    def test_conjunction_and_margins(self):
        effect = {'ci95': [.04, .06]}
        self.assertEqual(margin_decision(effect, .05), 'inconclusive')
        self.assertEqual(margin_decision(effect, .07), 'target_ruled_out')
        self.assertEqual(margin_decision(effect, .03), 'supported')
        result = conjunction({name: {'ci95': [.1, .2]} for name in ('H1', 'H2', 'H3', 'G1')}, 1, 10, 10)
        self.assertFalse(result['conjunction_supported'])
        with self.assertRaises(ValueError):
            conjunction({}, 0, 5, 10)

    def test_margin_binary_representation_ties_are_inconclusive(self):
        from gprme.statistics import MARGIN_TIE_ATOL
        import math
        self.assertEqual(MARGIN_TIE_ATOL,8*math.ulp(1.0))
        for margin in (.05,.02,.03,-.02):
            represented=(.5+margin)-.5
            self.assertEqual(margin_decision({'ci95':[represented,represented]},margin),'inconclusive')
            for shift in (-MARGIN_TIE_ATOL/2,MARGIN_TIE_ATOL/2):
                endpoint=margin+shift
                self.assertEqual(margin_decision({'ci95':[endpoint,endpoint]},margin),'inconclusive')

    def test_margin_meaningful_offsets_keep_registered_direction(self):
        for margin in (.05,.02,.03,-.02):
            self.assertEqual(margin_decision({'ci95':[margin+1e-12,margin+.01]},margin),'supported')
            self.assertEqual(margin_decision({'ci95':[margin-.01,margin-1e-12]},margin),'target_ruled_out')
            self.assertEqual(margin_decision({'ci95':[margin-1e-12,margin+1e-12]},margin),'inconclusive')

    def test_margin_tie_cannot_support_conjunction(self):
        effects={name:{'ci95':[(.5+value)-.5,(.5+value)-.5]} for name,value in
                 {'H1':.05,'H2':.02,'H3':.03,'G1':-.02}.items()}
        result=conjunction(effects,0,1,1)
        self.assertFalse(result['conjunction_supported'])
        self.assertTrue(all(result['decisions'][name]=='inconclusive' for name in effects))

    def test_registered_panel_pairing_cancels_shared_policy_factor(self):
        rows=[]
        for method,seeds in [('FULL',range(5)),('ORDINARY_QD',range(10,15))]:
            for block in range(6):
                for index,seed in enumerate(seeds):
                    for realization in (0,1):
                        rows.append(dict(method=method,suite='FIXTURE',block=block,seed=seed,realization=realization,
                            completion=.2+.02*block+.04*index+.001*realization+(.1 if method=='FULL' else 0)))
        args=(rows,'FULL','ORDINARY_QD','FIXTURE',range(6),{'FULL':range(5),'ORDINARY_QD':range(10,15)})
        independent=crossed_effect(*args,resamples=1000)
        matched=crossed_effect(*args,resamples=1000,matched_policy_seeds=list(zip(range(5),range(10,15))))
        self.assertLess(independent['ci95'][0],.1);self.assertGreater(independent['ci95'][1],.1)
        for value in matched['ci95']:self.assertAlmostEqual(value,.1,places=14)
        self.assertEqual(matched['seed_resampling'],'matched_registered_search_panel')
        self.assertEqual(independent['seed_resampling'],'independent_between_methods')
        for pairs in ([(0,10)],[(i,10) for i in range(5)],[0,1,2,3,4]):
            with self.assertRaisesRegex(ValueError,'matched-policy pairs'):crossed_effect(*args,resamples=2,matched_policy_seeds=pairs)

    def test_classical_never_receives_matched_policy_replicates(self):
        with self.assertRaisesRegex(ValueError,'two stochastic cohorts'):
            self.effect(fixture(),matched_policy_seeds=[(0,0)])

    def test_undefined_latency_is_not_zero(self):
        row = dict(issued_tasks=12, valid_tasks=0, issued_weight=24, valid_weight=0,
                   valid_latencies=[], radio_bytes=100, runtime_gpu_seconds=3, structural_violations=0)
        metrics = practical_metrics([row])
        self.assertIsNone(metrics['p95_valid_report_latency'])
        self.assertIsNone(metrics['radio_kib_per_valid_report'])
        self.assertEqual(metrics['raw_valid_per_100'], 0)
        self.assertEqual(metrics['runtime_gpu_seconds_per_episode'], 3)

    def test_duplicate_or_empty_nested_realizations_are_rejected(self):
        for realizations in ((0,0,1),()):
            with self.assertRaisesRegex(ValueError,'distinct nonempty registered realizations'):
                crossed_effect(fixture(),'FULL','CLASSICAL','FIXTURE',range(12),{'FULL':range(5),'CLASSICAL':[0]},realizations=realizations,resamples=2)

    def test_invalid_endpoint_values_and_reversed_intervals_fail(self):
        base=dict(issued_tasks=1,valid_tasks=1,issued_weight=1,valid_weight=1,valid_latencies=[1.],radio_bytes=100,runtime_gpu_seconds=2.,structural_violations=0)
        for key,value in [('valid_latencies',[-1.]),('valid_latencies',[float('nan')]),('radio_bytes',-1),('runtime_gpu_seconds',-1.),('structural_violations',-1),('issued_tasks',True)]:
            row=dict(base);row[key]=value
            with self.assertRaises(ValueError):practical_metrics([row])
        with self.assertRaises(ValueError):margin_decision({'ci95':[.2,.1]},.05)
        with self.assertRaises(ValueError):margin_decision({'ci95':[0.,float('nan')]},.05)

    def test_prospective_aggregate_quantile_is_type7(self):
        row=dict(issued_tasks=2,valid_tasks=2,issued_weight=2,valid_weight=2,valid_latencies=[1.,9.],radio_bytes=100,runtime_gpu_seconds=2.,structural_violations=0)
        self.assertAlmostEqual(practical_metrics([row])['p95_valid_report_latency'],8.6)


if __name__ == '__main__':
    unittest.main()
