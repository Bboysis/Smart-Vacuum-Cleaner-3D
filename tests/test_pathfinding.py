import unittest
from tests import helpers  # noqa: F401
from pathfinding import bfs


class BfsTests(unittest.TestCase):

    def test_shortest_path_on_open_grid(self):
        path = bfs((0, 0), (2, 3), 5, 5, set())
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (2, 3))
        self.assertEqual(len(path) - 1, 5)  # Manhattan distance

    def test_path_goes_around_an_obstacle(self):
        walls = {(0, 1), (1, 1)}
        path = bfs((0, 0), (0, 2), 3, 3, walls)
        self.assertTrue(path)
        self.assertFalse(set(path) & walls)

    def test_no_path_returns_empty_list(self):
        walls = {(0, 1), (1, 1), (2, 1)}
        self.assertEqual(bfs((0, 0), (0, 2), 3, 3, walls), [])

    def test_start_equals_goal(self):
        self.assertEqual(bfs((1, 1), (1, 1), 3, 3, set()), [(1, 1)])


if __name__ == "__main__":
    unittest.main()
