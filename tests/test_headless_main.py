"""
Runs the real main.py with a headless stand-in for ursina (no window needed).

This checks the whole program: scene construction, the simulation loop, the
keyboard handler and the 3D-vs-grid consistency of the furniture.
"""
import contextlib
import io
import os
import random
import runpy
import sys
import unittest

from tests import helpers  # noqa: F401  (adds project root to sys.path)

FAKE_DIR = os.path.join(helpers.TESTS_DIR, "fake_ursina")
sys.path.insert(0, FAKE_DIR)
import ursina as fake  # noqa: E402

ROBOT_HALF = 0.45


def run_main(seed):
    fake.reset_scene()
    fake.LAST_APP = None
    random.seed(seed)
    with contextlib.redirect_stdout(io.StringIO()):
        runpy.run_path(os.path.join(helpers.PROJECT_DIR, "main.py"), run_name="__main__")
    app = fake.LAST_APP
    if app.exception is not None:
        raise app.exception
    return app.caller_globals


def unsafe_cells(g):
    """Grid cells the AI thinks are free but 3D furniture physically covers."""
    env = g["environment"]
    boxes = [fake._world_box(e, e.collider) for e in fake.get_entities()
             if e is not g["robot"] and e.collider is not None]
    bad = []
    for r in range(1, env.rows - 1):
        for c in range(1, env.cols - 1):
            if (r, c) in env.obstacles:
                continue
            x = c - (env.cols - 1) / 2
            z = (env.rows - 1) / 2 - r
            for (x0, x1), _, (z0, z1) in boxes:
                if x0 - ROBOT_HALF < x < x1 + ROBOT_HALF and z0 - ROBOT_HALF < z < z1 + ROBOT_HALF:
                    bad.append((r, c))
                    break
    return bad


class HeadlessMainTests(unittest.TestCase):

    def test_full_run_completes_without_crashing(self):
        for seed in range(3):
            g = run_main(seed)
            s = g["simulation"].summary()
            self.assertEqual(s["status"], "completed", f"seed {seed}: {s}")
            self.assertEqual(s["cleaned"], s["total_dirt"])
            self.assertGreater(s["total_dirt"], 100)
            self.assertEqual(s["progress_percent"], 100.0)
            self.assertEqual(s["blocked_events"], 0)

    def test_3d_furniture_matches_the_ai_grid(self):
        for seed in range(3):
            g = run_main(seed)
            self.assertEqual(unsafe_cells(g), [], f"seed {seed}")

    def test_v_key_toggles_robot_view(self):
        g = run_main(0)
        g["input"]("v")
        self.assertTrue(g["robot_view_enabled"])
        self.assertFalse(g["editor_camera"].enabled)
        g["input"]("v")
        self.assertFalse(g["robot_view_enabled"])
        self.assertTrue(g["editor_camera"].enabled)

    def test_o_key_adds_an_obstacle_without_halting(self):
        fake.reset_scene()
        fake.LAST_APP = None
        random.seed(1)

        state = {"added": False}

        def hook(frame, globs):
            # Keep trying each frame until a suitable route cell exists
            if not state["added"] and frame > 50:
                with contextlib.redirect_stdout(io.StringIO()):
                    globs["input"]("o")
                state["added"] = globs["simulation"].summary()["dynamic_obstacles"] == 1

        fake.Ursina.on_frame = staticmethod(hook)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(os.path.join(helpers.PROJECT_DIR, "main.py"), run_name="__main__")
        finally:
            fake.Ursina.on_frame = None
        self.assertIsNone(fake.LAST_APP.exception)
        s = fake.LAST_APP.caller_globals["simulation"].summary()
        self.assertTrue(state["added"], "no obstacle could be placed on the route")
        self.assertNotEqual(s["status"], "halted")
        self.assertEqual(s["dynamic_obstacles"], 1)


    def test_speed_keys_set_the_time_scale(self):
        g = run_main(0)
        g["input"]("4")
        self.assertEqual(g["time_scale"], 4.0)
        g["input"]("1")
        self.assertEqual(g["time_scale"], 1.0)


if __name__ == "__main__":
    unittest.main()
