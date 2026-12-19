import unittest
from tests import helpers  # noqa: F401
from environment import Environment
from knowledge import KnowledgeMap


class KnowledgeTests(unittest.TestCase):

    def test_integrate_records_free_wall_and_dirt(self):
        k = KnowledgeMap(5, 5, (2, 2))
        new_walls, new_dirt = k.integrate({(2, 2): "FREE", (2, 3): "DIRT", (1, 2): "WALL"})
        self.assertIn((2, 2), k.free)
        self.assertIn((2, 3), k.dirt)
        self.assertIn((1, 2), k.walls)
        self.assertEqual(new_dirt, [(2, 3)])
        self.assertEqual(new_walls, [(1, 2)])

    def test_repeated_readings_do_not_report_new_discoveries(self):
        k = KnowledgeMap(5, 5, (2, 2))
        k.integrate({(2, 3): "DIRT"})
        _, new_dirt = k.integrate({(2, 3): "DIRT"})
        self.assertEqual(new_dirt, [])

    def test_cleaned_dirt_is_forgotten_but_still_counted_as_found(self):
        k = KnowledgeMap(5, 5, (2, 2))
        k.integrate({(2, 3): "DIRT"})
        k.clear_dirt((2, 3))
        self.assertNotIn((2, 3), k.dirt)
        self.assertIn((2, 3), k.found_dirt)

    def test_frontier_is_known_floor_next_to_unseen_cells(self):
        k = KnowledgeMap(5, 5, (2, 2))
        k.integrate({(2, 2): "FREE"})
        self.assertEqual(k.frontier(), {(2, 2)})

    def test_full_map_has_no_frontier(self):
        env = Environment()
        k = KnowledgeMap.from_world(env, env.charging_station)
        self.assertEqual(k.frontier(), set())
        self.assertEqual(k.known_fraction, 1.0)

    def test_bumping_a_wall_is_remembered(self):
        k = KnowledgeMap(5, 5, (2, 2))
        k.integrate({(2, 3): "FREE"})
        k.learn_wall((2, 3))
        self.assertNotIn((2, 3), k.free)
        self.assertIn((2, 3), k.walls)


if __name__ == "__main__":
    unittest.main()
