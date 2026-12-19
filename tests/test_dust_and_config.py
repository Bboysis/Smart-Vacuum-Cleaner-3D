import random
import unittest
from tests import helpers  # noqa: F401
import config
from environment import DIRT, Environment


class DustPlacementTests(unittest.TestCase):

    def test_density_sets_the_number_of_spots(self):
        env = Environment()
        free = len(env.free_floor_cells())
        cells = env.place_dust(0.35, random.Random(0))
        self.assertEqual(len(cells), round(0.35 * free))
        self.assertEqual(len(env.dirt_locations), len(cells))

    def test_zero_and_full_density(self):
        self.assertEqual(Environment().place_dust(0.0, random.Random(0)), [])
        env = Environment()
        env.place_dust(1.0, random.Random(0))
        self.assertEqual(env.dirt_locations, set(env.free_floor_cells()) | env.dirt_locations)
        self.assertFalse(env.free_floor_cells())

    def test_bad_density_is_rejected(self):
        with self.assertRaises(ValueError):
            Environment().place_dust(1.5)

    def test_dust_is_placed_on_dust_cells_only(self):
        env = Environment()
        for cell in env.place_dust(0.3, random.Random(5)):
            self.assertEqual(env.grid[cell[0]][cell[1]], DIRT)


class ConfigTests(unittest.TestCase):

    def test_settings_are_sensible(self):
        self.assertIn(config.KNOWLEDGE_MODE, ("full", "explore"))
        self.assertTrue(0.0 < config.DUST_DENSITY <= 1.0)
        self.assertGreater(config.ROBOT_SPEED, 0)
        self.assertGreaterEqual(config.SENSOR_RANGE, 1)


if __name__ == "__main__":
    unittest.main()
