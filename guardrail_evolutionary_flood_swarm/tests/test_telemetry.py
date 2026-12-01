"""Synthetic calculations only: these tests provide no measured GPU evidence."""
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from gprme.evidence import recover
from gprme.telemetry import GPUTelemetry, NVMLReader, summarize_samples


def sample(t, power=None, counter=None, memory=None):
    return {'wall_seconds': t, 'gpu_uuid': 'GPU-test-only',
            'gpu_name': 'SYNTHETIC RTX 5000 Ada TEST FIXTURE', 'origin': 'synthetic_test_fixture',
            'memory_used_bytes': memory, 'memory_total_bytes': 1000,
            'power_mw': power, 'total_energy_mj': counter}


class TelemetryTests(unittest.TestCase):
    def test_counter_units_span_and_sampled_peak(self):
        result = summarize_samples([sample(1, 100000, 1200, 100), sample(2, 150000, 2200, 900),
                                    sample(3, 200000, 4200, 200)], 0, 4)
        self.assertEqual(result['gpu_energy_joules'], 3)
        self.assertEqual(result['energy_method'], 'nvml_counter_delta')
        self.assertEqual(result['energy_wall_interval'], [1, 3])
        self.assertEqual(result['allocated_gpu_seconds'], 4)
        self.assertEqual(result['peak_vram_bytes'], 900)
        self.assertEqual(result['measurement_origins'], ['synthetic_test_fixture'])
        self.assertEqual(result['power_estimate_joules_observed_intervals'], 300)

    def test_unsupported_counter_falls_back_to_labeled_power_estimate(self):
        result = summarize_samples([sample(2, 100000), sample(4, 200000)], 1, 5)
        self.assertEqual(result['gpu_energy_joules'], 300)
        self.assertEqual(result['energy_method'], 'trapezoidal_power_estimate')
        self.assertIsNone(result['counter_energy_joules'])
        self.assertEqual(result['energy_wall_interval'], [2, 4])

    def test_missing_power_never_fills_gaps_or_becomes_zero(self):
        result = summarize_samples([sample(0, 1000), sample(1), sample(2, 2000), sample(3, 4000)], 0, 3)
        self.assertIsNone(result['gpu_energy_joules'])
        self.assertEqual(result['energy_method'], 'unavailable')
        self.assertEqual(result['power_estimate_joules_observed_intervals'], 3)
        self.assertEqual(result['power_estimate_covered_seconds'], 1)
        self.assertFalse(result['power_estimate_complete_sample_span'])
        self.assertIsNone(result['peak_vram_bytes'])
        empty = summarize_samples([], 0, 1)
        self.assertIsNone(empty['gpu_energy_joules'])
        self.assertIsNone(empty['power_estimate_joules_observed_intervals'])

    def test_counter_reset_is_not_a_negative_consumption_measurement(self):
        result = summarize_samples([sample(0, 1000, 900), sample(1, 1000, 100),
                                    sample(2, 1000, 200)], 0, 2)
        self.assertTrue(result['counter_reset_detected'])
        self.assertIsNone(result['counter_energy_joules'])
        self.assertEqual(result['energy_method'], 'trapezoidal_power_estimate')
        self.assertEqual(result['gpu_energy_joules'], 2)

    def test_invalid_clocks_metrics_and_mixed_gpu_identity_fail(self):
        for samples in ([sample(1), sample(1)], [sample(2), sample(1)],
                        [sample(0, -1)], [sample(0, float('nan'))],
                        [sample(0), dict(sample(1), gpu_uuid='GPU-other')]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                summarize_samples(samples, 0, 3)

    def test_threaded_durable_samples_and_shared_clock_physics_callback(self):
        calls = []
        sampled_twice = threading.Event()
        class Reader:
            origin = 'synthetic_test_fixture'
            gpu_name = 'SYNTHETIC RTX 5000 Ada TEST FIXTURE'
            def __init__(self, uuid): self.uuid = uuid; self.closed = False
            def read(self):
                calls.append(len(calls))
                if len(calls) >= 2: sampled_twice.set()
                return {k: v for k, v in sample(0, 1000, len(calls)*10, 100).items() if k != 'wall_seconds'}
            def close(self): self.closed = True
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'synthetic.jsonl'
            with GPUTelemetry('GPU-test-only', path, interval=.001,
                              extra_sample=lambda: {'sim_steps': len(calls)}, reader_factory=Reader) as telemetry:
                self.assertTrue(sampled_twice.wait(1))
            result = telemetry.summary()
            self.assertGreaterEqual(result['samples'], 3)
            self.assertTrue(telemetry.reader.closed)
            self.assertTrue(all('sim_steps' in s for s in telemetry.samples))
            self.assertEqual(recover(path)['records'], list(telemetry.samples))
            self.assertEqual(result['measurement_origins'], ['synthetic_test_fixture'])
            with self.assertRaises(RuntimeError): telemetry.start()

    def test_missing_nvml_remains_unavailable_and_callback_cannot_overwrite(self):
        def missing(uuid): raise ModuleNotFoundError('synthetic missing dependency')
        with GPUTelemetry('GPU-test-only', reader_factory=missing,
                          extra_sample=lambda: {'power_mw': 0}) as telemetry:
            pass
        result = telemetry.summary()
        self.assertEqual(result['measurement_origins'], ['nvml_unavailable'])
        self.assertIsNone(result['gpu_energy_joules'])
        self.assertIsNone(result['peak_vram_bytes'])
        self.assertGreater(result['callback_error_samples'], 0)

    def test_nvml_adapter_verifies_uuid_and_excludes_other_gpu(self):
        class Module:
            shutdown = False
            def nvmlInit(self): pass
            def nvmlShutdown(self): self.shutdown = True
            def nvmlDeviceGetHandleByUUID(self, uuid): self.requested = uuid; return 'handle'
            def nvmlDeviceGetUUID(self, handle): return b'GPU-test-only'
            def nvmlDeviceGetName(self, handle): return b'Quadro T2000'
        module = Module()
        with patch('gprme.telemetry.importlib.import_module', return_value=module):
            with self.assertRaises(ValueError): NVMLReader('GPU-test-only')
        self.assertEqual(module.requested, 'GPU-test-only')
        self.assertTrue(module.shutdown)


if __name__ == '__main__':
    unittest.main()
