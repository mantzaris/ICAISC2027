import unittest
from gprme.temporal import (Contact, Opportunity, TaskWindow, evidence_bound,
    exhaustive_reachable_sensors, reachable_sensors, tiny_cases)


class TemporalTests(unittest.TestCase):
    def test_twelve_graphs_against_exhaustive_oracle(self):
        expected = [False, True, False, False, True, True, False, False, False, False, True, True]
        cases = tiny_cases()
        self.assertEqual(len(cases), 12)
        for (name, task, observations, contacts), possible in zip(cases, expected):
            with self.subTest(case=name):
                sources = reachable_sensors(task, observations, contacts)
                self.assertEqual(sources, exhaustive_reachable_sensors(task, observations, contacts))
                self.assertEqual(len(sources) >= task.required_sources, possible)

    def test_weighted_bound_and_nonempty_denominator(self):
        tasks = [TaskWindow("one", 0, 5, "G", 1, 3), TaskWindow("two", 0, 5, "G", 2, 1)]
        opportunities = [Opportunity("one", "s0", "A", 0), Opportunity("two", "s0", "A", 0)]
        bound = evidence_bound(tasks, opportunities, [Contact("A", "G", 1, 2)])
        self.assertEqual(bound["upper_bound"], 0.75)
        with self.assertRaises(ValueError):
            evidence_bound([], [], [])
        with self.assertRaises(ValueError):
            evidence_bound(tasks + tasks, [], [])

    def test_invalid_time_graph_fails_instead_of_rounding(self):
        task = TaskWindow("t", 0, 5, "G")
        with self.assertRaises(ValueError):
            reachable_sensors(task, [], [Contact("A", "G", 1, 1)])
        with self.assertRaises(ValueError):
            reachable_sensors(task, [], [Contact("A", "G", 2, 1)])

    def test_float_times_and_early_delivery_are_retained(self):
        task = TaskWindow("t", 0.1, 100, "G")
        sources = reachable_sensors(task, [Opportunity("t", "sensor", "A", 0.1)],
                                    [Contact("A", "G", 0.10001, 0.10002)])
        self.assertEqual(sources, {"sensor"})

    def test_duplicate_software_reports_do_not_increase_source_count(self):
        task = TaskWindow("t", 0, 5, "G", 2)
        observations = [Opportunity("t", "physical-sensor", node, 0) for node in ["A", "B", "C"]]
        contacts = [Contact(node, "G", 1, 2) for node in ["A", "B", "C"]]
        self.assertEqual(evidence_bound([task], observations, contacts)["upper_bound"], 0)


if __name__ == "__main__":
    unittest.main()
