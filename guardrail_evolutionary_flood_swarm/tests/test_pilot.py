import unittest
from gprme.pilot import distribution, summarize_pilot, project_workload, allocate_batch_cost
from gprme.statistics import representative_recovery, representative_failure


class PilotTests(unittest.TestCase):
    def test_known_percentiles_and_missing_metrics(self):
        self.assertAlmostEqual(distribution([1, 2, 3, 4])['p95'], 3.85)
        result = summarize_pilot([], [], {})
        self.assertEqual(result['status'], 'incomplete')
        self.assertIsNone(result['selected_pod_usd_per_hour'])
        self.assertIsNone(result['allocated_gpu_usd'])
        self.assertIsNone(result['completed_requests_per_second'])
        self.assertEqual(result['feasibility_conclusion'], 'not_established')

    def test_fixture_requests_cannot_pass_actual_model_pilot(self):
        records = [dict(request_id=str(i), kind='runtime', status='completed', origin='fixture') for i in range(1000)]
        result = summarize_pilot(records, [], {})
        self.assertEqual(result['requests_completed_actual_model'], 0)
        self.assertEqual(result['status'], 'incomplete')

    def test_complete_measurement_fixture_and_physics_overlap(self):
        # Explicit artificial fixture validates accounting logic, never real pilot evidence.
        records = [dict(request_id=str(i), kind=['runtime', 'reflection', 'mutation'][i % 3],
                        status='completed', origin='vllm', start_wall=0, end_wall=2,
                        queue_depth=2, prompt_tokens=100, completion_tokens=40,
                        malformed=False, rejected=False, truncated=False) for i in range(1000)]
        episodes = [dict(body_count=n, complete=True, real_model=True, requests=n * 4,
                         wall_seconds=5, sim_steps=1800, raw_bytes=4096, failure_burst=True) for n in (8, 16, 24)]
        rows = [dict(id='fixture', estimated_requests=40, factors={'episodes': 2, 'mean_calls': 20})]
        telemetry = dict(wall_start=0, wall_end=5, gpu_name='FIXTURE_GPU', peak_vram_bytes=1024,
                         physics_samples=[dict(wall_seconds=t, sim_steps=t * 10) for t in (0, 1, 2)],
                         simulator_steps=1000, installation_manifest_sha256='a' * 64,
                         allocated_gpu_seconds=5,
                         row_measurements={'fixture': dict(measured_requests=1000, measured_gpu_seconds=5,
                                                          measured_mean_calls=30, evidence_sha256='b' * 64)})
        result = summarize_pilot(records, episodes, telemetry, workload_rows=rows)
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['requests_with_measured_concurrent_physics'], 1000)
        self.assertEqual(result['completed_requests_per_second'], 200)
        self.assertEqual(result['workload_projection']['projected_requests'], 60)
        self.assertIsNone(result['allocated_gpu_usd'])
        telemetry['physics_samples'] = [dict(wall_seconds=t, sim_steps=0) for t in (0, 1, 2)]
        result = summarize_pilot(records, episodes, telemetry, workload_rows=rows)
        self.assertEqual(result['status'], 'incomplete')
        self.assertIn('no measured physics advancement during pending inference', result['incomplete_reasons'])

    def test_row_specific_projection_cannot_use_global_rate(self):
        rows = [dict(id=name, estimated_requests=10, factors={'requests': 10}) for name in ('runtime', 'mutation')]
        data = {'runtime': dict(measured_requests=5, measured_gpu_seconds=2, evidence_sha256='a' * 64)}
        result = project_workload(rows, data)
        self.assertFalse(result['complete'])
        self.assertIsNone(result['projected_llm_gpu_hours'])
        data['mutation'] = dict(measured_requests=2, measured_gpu_seconds=10, evidence_sha256='b' * 64)
        result = project_workload(rows, data)
        self.assertAlmostEqual(result['projected_llm_gpu_hours'], 54 / 3600)

    def test_cost_includes_every_failed_attempt_and_preserves_total(self):
        attempts = [dict(attempt_id=str(i), status=status, allocation_weight=i + 1)
                    for i, status in enumerate(('completed', 'policy_failure', 'infrastructure_failure'))]
        result = allocate_batch_cost(attempts, 3600, 2)
        self.assertEqual(sum(a['allocated_gpu_seconds'] for a in result['attempts']), 3600)
        self.assertEqual(sum(a['allocated_usd'] for a in result['attempts']), 2)
        self.assertEqual(result['attempts'][2]['allocated_usd'], 1)
        self.assertIsNone(allocate_batch_cost(attempts, 3600)['batch_usd'])
        with self.assertRaises(ValueError):
            allocate_batch_cost(attempts + attempts[:1], 3600)

    def test_representative_selection_is_stable_and_honest_when_empty(self):
        rows = [dict(scenario_hash=name, regime='partition_relay_loss', paired_effect=effect,
                     registered_failure=failure) for name, effect, failure in [('z', .1, True), ('a', .3, False), ('b', .5, True)]]
        self.assertEqual(representative_recovery(rows)['selected']['scenario_hash'], 'a')
        self.assertEqual(representative_failure(rows)['selected']['scenario_hash'], 'b')
        self.assertEqual(representative_recovery(list(reversed(rows))), representative_recovery(rows))
        self.assertIsNone(representative_failure([])['selected'])
        self.assertIsNone(representative_recovery([])['selected'])


if __name__ == '__main__':
    unittest.main()
