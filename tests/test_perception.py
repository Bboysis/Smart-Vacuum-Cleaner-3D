import unittest
from tests import helpers  # noqa: F401
from environment import Environment
from perception import Perception, FREE, WALL, DIRT


class PerceptionTests(unittest.TestCase):

    def test_scan_classifies_walls_dirt_and_floor(self):
        env = Environment()
        env.dirt_locations.add((5, 6))
        readings = Perception(env, radius=2).scan((5, 5))
        self.assertEqual(readings[(5, 6)], DIRT)
        self.assertEqual(readings[(5, 5)], FREE)
        self.assertNotIn((5, 0), readings)         # distance 5 is outside the range
        edge = Perception(env, radius=2).scan((1, 1))
        self.assertEqual(edge[(0, 1)], WALL)       # outer wall, one step away

    def test_scan_respects_manhattan_range_and_bounds(self):
        env = Environment()
        readings = Perception(env, radius=2).scan((5, 5))
        self.assertEqual(len(readings), 13)        # diamond of radius 2
        self.assertNotIn((7, 7), readings)         # distance 4
        corner = Perception(env, radius=2).scan((1, 1))
        self.assertTrue(all(0 <= r < env.rows and 0 <= c < env.cols for r, c in corner))

    def test_observe_still_describes_neighbours(self):
        env = Environment()
        neighbours = Perception(env).observe((1, 1))
        self.assertEqual(neighbours["NORTH"], "WALL")
        self.assertEqual(neighbours["EAST"], "CLEAN")


if __name__ == "__main__":
    unittest.main()
