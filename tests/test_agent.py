import unittest
from tests import helpers  # noqa: F401
from agent import VacuumAgent
from environment import Environment


class AgentTests(unittest.TestCase):

    def test_moving_spends_battery_and_counts_moves(self):
        agent = VacuumAgent((2, 2))
        agent.move_to((2, 3))
        self.assertEqual(agent.get_position(), (2, 3))
        self.assertEqual(agent.battery, 99.0)
        self.assertEqual(agent.movement_count, 1)
        self.assertEqual(agent.total_battery_used, 1)

    def test_clean_reports_whether_dirt_was_removed(self):
        env = Environment()
        env.dirt_locations.add((2, 3))
        agent = VacuumAgent((2, 3))
        self.assertTrue(agent.clean(env))
        self.assertFalse(agent.clean(env))   # nothing left to clean
        self.assertIn((2, 3), agent.cleaned_cells)

    def test_charge_is_capped_at_full(self):
        agent = VacuumAgent((2, 2))
        agent.battery = 95
        agent.charge(20)
        self.assertEqual(agent.battery, 100)


if __name__ == "__main__":
    unittest.main()
