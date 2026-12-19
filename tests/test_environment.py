import random
import unittest
from tests import helpers  # noqa: F401
from environment import Environment, EMPTY, WALL, DIRT


class EnvironmentTests(unittest.TestCase):

    def test_outer_walls_and_doorway(self):
        env = Environment()
        self.assertIn((0, 0), env.obstacles)
        self.assertIn((env.rows - 1, env.cols - 1), env.obstacles)
        # The doorway in the first divider is open
        self.assertNotIn((9, 10), env.obstacles)
        self.assertNotIn((10, 10), env.obstacles)
        self.assertIn((8, 10), env.obstacles)

    def test_seeded_dirt_is_reproducible(self):
        a = Environment()
        b = Environment()
        a.place_random_dirt(25, random.Random(7))
        b.place_random_dirt(25, random.Random(7))
        self.assertEqual(a.dirt_locations, b.dirt_locations)
        self.assertEqual(len(a.dirt_locations), 25)

    def test_dirt_never_lands_on_walls_or_dock(self):
        env = Environment()
        env.place_random_dirt(25, random.Random(3))
        for cell in env.dirt_locations:
            self.assertNotIn(cell, env.obstacles)
            self.assertNotEqual(cell, env.charging_station)
            self.assertEqual(env.grid[cell[0]][cell[1]], DIRT)

    def test_too_much_dirt_raises(self):
        env = Environment()
        with self.assertRaises(ValueError):
            env.place_random_dirt(10_000)

    def test_is_free(self):
        env = Environment()
        self.assertFalse(env.is_free((0, 0)))          # wall
        self.assertFalse(env.is_free((-1, 3)))         # out of bounds
        self.assertTrue(env.is_free((5, 5)))


if __name__ == "__main__":
    unittest.main()
