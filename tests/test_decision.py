import unittest
from tests import helpers  # noqa: F401
from agent import VacuumAgent
from decision_making import DecisionMaker
from environment import Environment
from knowledge import KnowledgeMap


def make(dirt=(), walls=(), full=True):
    """A world with the given dirt/walls and the robot's knowledge of it."""
    env = Environment()
    env.dirt_locations.update(dirt)
    for cell in walls:
        env.add_wall(*cell)
    if full:
        knowledge = KnowledgeMap.from_world(env, env.charging_station)
    else:
        knowledge = KnowledgeMap(env.rows, env.cols, env.charging_station)
        knowledge.integrate({env.charging_station: "FREE"})
    return env, VacuumAgent(env.robot_start), DecisionMaker(knowledge)


class DecisionTests(unittest.TestCase):

    def test_complete_when_nothing_is_left(self):
        _, agent, dm = make(dirt=[], full=True)
        self.assertEqual(dm.choose_next_action(agent)[0], "COMPLETE")

    def test_cleans_known_dirt_when_battery_allows(self):
        _, agent, dm = make(dirt=[(2, 5)])
        action, target, path = dm.choose_next_action(agent)
        self.assertEqual((action, target), ("CLEAN", (2, 5)))
        self.assertEqual(path[0], (2, 2))
        self.assertEqual(path[-1], (2, 5))

    def test_charges_at_dock_when_nothing_is_affordable(self):
        _, agent, dm = make(dirt=[(2, 5)])
        agent.battery = 3
        self.assertEqual(dm.choose_next_action(agent)[0], "CHARGE")

    def test_returns_when_away_from_dock_and_battery_is_low(self):
        env, agent, dm = make(dirt=[(2, 5)])
        agent.row, agent.col = 2, 8
        agent.battery = 2
        action, _, path = dm.choose_next_action(agent)
        self.assertEqual(action, "RETURN")
        self.assertEqual(path[-1], env.charging_station)

    def test_unreachable_dirt_is_counted(self):
        env = Environment()
        env.dirt_locations.add((2, 5))
        for row in range(env.rows):          # seal the whole column off
            env.add_wall(row, 4)
        knowledge = KnowledgeMap.from_world(env, env.charging_station)
        dm = DecisionMaker(knowledge)
        dm.choose_next_action(VacuumAgent(env.robot_start))
        self.assertEqual(dm.unreachable_dirt, 1)

    def test_explores_when_the_map_is_unknown(self):
        _, agent, dm = make(full=False)
        action, target, path = dm.choose_next_action(agent)
        self.assertEqual(action, "EXPLORE")
        self.assertEqual(path[-1], target)

    def test_never_plans_through_unknown_cells(self):
        _, agent, dm = make(full=False)
        dm.choose_next_action(agent)
        for cell in dm.knowledge.passable():
            self.assertIn(cell, dm.knowledge.free)


if __name__ == "__main__":
    unittest.main()
