import random
import unittest
from tests import helpers  # noqa: F401
import ursina as fake
from visuals import DustField, create_plant, create_rug, create_window


class VisualTests(unittest.TestCase):

    def setUp(self):
        fake.reset_scene()

    def test_dust_field_tracks_spots(self):
        dust = DustField(random.Random(1))
        dust.add((3, 4), fake.Vec3(1, 0, 2))
        dust.add((3, 5), fake.Vec3(2, 0, 2))
        self.assertEqual(len(dust), 2)
        dust.remove((3, 4))
        self.assertEqual(len(dust), 1)
        self.assertNotIn((3, 4), dust.spots)

    def test_collected_dust_shrinks_and_is_removed(self):
        dust = DustField(random.Random(2))
        root = dust.add((3, 4), fake.Vec3(0, 0, 0))
        dust.remove((3, 4))
        for _ in range(120):                 # two seconds at 60 frames per second
            dust.update(1 / 60)
        self.assertTrue(root.destroyed)
        self.assertEqual(dust._fading, [])

    def test_each_spot_has_several_specks(self):
        dust = DustField(random.Random(3))
        root = dust.add((1, 1), fake.Vec3(0, 0, 0))
        specks = [e for e in fake.get_entities() if e.parent is root]
        self.assertGreaterEqual(len(specks), DustField.SPECKS_MIN)

    def test_plant_blocks_the_robot(self):
        plant = create_plant(fake.Vec3(0, 0, 0))
        self.assertIsNotNone(plant.collider)

    def test_window_and_rug_are_built(self):
        self.assertIsNotNone(create_window((0, 1.7, 9.85)))
        self.assertIsNotNone(create_rug((0, 0), (3, 3), (100, 110, 120)))


if __name__ == "__main__":
    unittest.main()
