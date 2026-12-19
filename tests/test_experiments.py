import unittest
from tests import helpers  # noqa: F401
import experiments


class ExperimentTests(unittest.TestCase):

    def test_both_conditions_complete_a_layout(self):
        for mode in experiments.MODES:
            row = experiments.run_once(mode, seed=0)
            self.assertEqual(row["status"], "completed", mode)
            self.assertEqual(row["cleaned"], row["total_dirt"], mode)

    def test_exploring_costs_more_movement_than_a_known_map(self):
        full = experiments.run_once("full", seed=1)["movements"]
        explore = experiments.run_once("explore", seed=1)["movements"]
        self.assertGreater(explore, full)


if __name__ == "__main__":
    unittest.main()
