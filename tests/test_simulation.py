import random
import unittest
from tests import helpers  # noqa: F401
from agent import VacuumAgent
from environment import Environment
from knowledge import KnowledgeMap
from perception import Perception
from simulation import Simulation, SimulationListener


def make_sim(dirt_count=5, seed=0, mode="full", physical=False, listener=None,
             can_move=None):
    """Build a headless simulation. physical=True adds a furniture collision check."""
    world = Environment()
    world.place_random_dirt(dirt_count, random.Random(seed))
    dock = world.charging_station
    if mode == "full":
        knowledge = KnowledgeMap.from_world(world, dock)
    else:
        knowledge = KnowledgeMap(world.rows, world.cols, dock)
    if physical:
        can_move = no_walking_into_furniture(world)
    sim = Simulation(world, VacuumAgent(world.robot_start), knowledge,
                     perception=Perception(world, radius=2), speed=2.5,
                     listener=listener, can_move=can_move)
    sim.start()
    return sim


def no_walking_into_furniture(world):
    """Physical check: the robot's cell must not be a wall or furniture."""
    def can_move(pos):
        cell = (round(pos[0]), round(pos[1]))
        return cell not in world.obstacles
    return can_move


def run_until_done(sim, dt=1 / 60, max_seconds=4000):
    while sim.status == "running" and sim.elapsed < max_seconds:
        sim.update(dt)
    return sim


class SimulationTests(unittest.TestCase):

    def test_full_knowledge_cleans_every_spot(self):
        sim = run_until_done(make_sim(dirt_count=25, seed=11, mode="full"))
        s = sim.summary()
        self.assertEqual(s["status"], "completed")
        self.assertEqual(s["cleaned"], 25)
        self.assertEqual(s["progress_percent"], 100.0)

    def test_explorer_maps_the_house_and_cleans_every_spot(self):
        for seed in range(3):
            sim = run_until_done(make_sim(dirt_count=25, seed=seed, mode="explore"))
            s = sim.summary()
            self.assertEqual(s["status"], "completed", f"seed {seed}: {s['stop_reason']}")
            self.assertEqual(s["cleaned"], 25, f"seed {seed}")
            self.assertEqual(s["dirt_found"], 25, f"seed {seed}")
            self.assertGreaterEqual(s["known_percent"], 99.0, f"seed {seed}")

    def test_explorer_never_routes_through_furniture(self):
        for seed in range(3):
            sim = run_until_done(make_sim(dirt_count=25, seed=seed, mode="explore", physical=True))
            self.assertEqual(sim.blocked_events, 0, f"seed {seed}")
            self.assertEqual(sim.status, "completed", f"seed {seed}")

    def test_dirt_is_announced_only_when_sensed(self):
        announced = []

        class Recorder(SimulationListener):
            def on_dirt_sensed(self, cell):
                announced.append(cell)

        sim = make_sim(dirt_count=25, seed=3, mode="explore", listener=Recorder())
        self.assertLess(len(announced), 25)        # not everything is visible at the start
        run_until_done(sim)
        self.assertEqual(sorted(announced), sorted(set(announced)))  # each spot once
        self.assertEqual(len(announced), 25)

    def test_battery_never_goes_negative(self):
        for seed in range(3):
            for mode in ("full", "explore"):
                sim = make_sim(dirt_count=25, seed=seed, mode=mode)
                lowest = 100.0
                while sim.status == "running" and sim.elapsed < 4000:
                    sim.update(1 / 60)
                    lowest = min(lowest, sim.agent.battery)
                self.assertGreater(lowest, 0, f"battery ran out ({mode}, seed {seed})")

    def test_progress_uses_total_dirt_not_remaining(self):
        sim = make_sim(dirt_count=4, seed=2)
        cell = next(iter(sim.world.dirt_locations))
        sim.agent.row, sim.agent.col = cell
        sim.agent.clean(sim.world)
        self.assertAlmostEqual(sim.summary()["progress_percent"], 25.0)

    def test_pause_stops_the_clock(self):
        sim = make_sim(dirt_count=5, seed=4)
        sim.update(1.0)
        sim.toggle_pause()
        sim.update(10.0)
        self.assertAlmostEqual(sim.elapsed, 1.0)
        sim.toggle_pause()
        sim.update(1.0)
        self.assertAlmostEqual(sim.elapsed, 2.0)

    def test_obstacle_on_route_is_sensed_and_avoided(self):
        for mode in ("full", "explore"):
            sim = make_sim(dirt_count=25, seed=5, mode=mode, physical=True)
            placed = None
            for _ in range(5000):
                sim.update(1 / 60)
                placed = sim.add_obstacle_on_route()
                if placed is not None:
                    break
            self.assertIsNotNone(placed, f"{mode}: no route cell was ever suitable")
            run_until_done(sim)
            self.assertIn(placed, sim.world.obstacles)
            self.assertEqual(sim.status, "completed", f"{mode}: {sim.stop_reason}")
            self.assertEqual(sim.blocked_events, 0, f"{mode}: robot walked into the obstacle")

    def test_physical_collision_replans_and_marks_cell(self):
        blocked_once = {"done": False}

        def can_move(pos):
            if not blocked_once["done"]:
                blocked_once["done"] = True
                return False
            return True

        sim = run_until_done(make_sim(dirt_count=5, seed=6, can_move=can_move))
        self.assertEqual(sim.blocked_events, 1)
        self.assertEqual(sim.status, "completed")

    def test_repeated_collisions_stop_the_run_with_a_reason(self):
        sim = run_until_done(make_sim(dirt_count=5, seed=7, can_move=lambda pos: False), max_seconds=2000)
        self.assertNotEqual(sim.status, "running")
        self.assertGreaterEqual(sim.blocked_events, 1)
        self.assertTrue(sim.stop_reason)


if __name__ == "__main__":
    unittest.main()
