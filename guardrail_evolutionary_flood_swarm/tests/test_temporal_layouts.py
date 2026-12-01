"""Check the independent time-expanded oracle against established small cases."""
import importlib.util
from pathlib import Path
import unittest
from gprme.temporal import exhaustive_reachable_sensors, reachable_sensors, tiny_cases

location = Path(__file__).resolve().parents[1]/'analysis'/'temporal_layout_checks.py'
spec = importlib.util.spec_from_file_location('temporal_layout_checks', location)
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


class ExpandedOracleTests(unittest.TestCase):
    def test_time_expanded_oracle_matches_exhaustive_paths(self):
        for name, task, opportunities, contacts in tiny_cases():
            with self.subTest(case=name):
                self.assertEqual(analysis.time_expanded_oracle(task, opportunities, contacts),
                                 exhaustive_reachable_sensors(task, opportunities, contacts))

    def test_large_prescribed_graph_and_deterministic_generation(self):
        tasks, opportunities, contacts, metadata = analysis.fixed_trace_case(11, 1)
        self.assertEqual(metadata, analysis.fixed_trace_case(11, 1)[3])
        self.assertEqual(metadata['physical_sensors'], 24)
        self.assertGreater(metadata['contact_count'], 1000)
        for task in tasks:
            self.assertEqual(analysis.time_expanded_oracle(task, opportunities, contacts),
                             reachable_sensors(task, opportunities, contacts))


if __name__ == '__main__':
    unittest.main()
