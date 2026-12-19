"""
Experiments: what does it cost the robot to explore a house it does not know?

Runs the cleaning task headlessly (no 3D window) for many random dust layouts
and compares two conditions:
    full     the robot starts with the complete map
    explore  the robot starts knowing nothing and maps the house with its sensor

Usage:
    python experiments.py                 # 30 layouts per condition
    python experiments.py --seeds 100     # more layouts, tighter averages
"""

import argparse
import csv
import logging
import os
import random
import statistics

from agent import VacuumAgent
from config import DUST_DENSITY, ROBOT_SPEED, SENSOR_RANGE
from environment import Environment
from knowledge import KnowledgeMap
from perception import Perception
from simulation import Simulation

MAX_SECONDS = 4000
MODES = ("full", "explore")

RESULT_FIELDS = [
    "mode", "seed", "status", "cleaned", "total_dirt", "known_percent",
    "movements", "battery_used", "charging_sessions", "replans",
    "elapsed_seconds", "stop_reason",
]


def run_once(mode, seed, dt=1 / 60):
    world = Environment()
    world.place_dust(DUST_DENSITY, random.Random(seed))
    dock = world.charging_station

    if mode == "full":
        knowledge = KnowledgeMap.from_world(world, dock)
    else:
        knowledge = KnowledgeMap(world.rows, world.cols, dock)

    sim = Simulation(
        world,
        VacuumAgent(world.robot_start),
        knowledge,
        perception=Perception(world, radius=SENSOR_RANGE),
        speed=ROBOT_SPEED,
    )
    sim.start()
    while sim.status == "running" and sim.elapsed < MAX_SECONDS:
        sim.update(dt)

    s = sim.summary()
    return {
        "mode": mode,
        "seed": seed,
        "status": s["status"],
        "cleaned": s["cleaned"],
        "total_dirt": s["total_dirt"],
        "known_percent": round(s["known_percent"], 1),
        "movements": s["movements"],
        "battery_used": s["battery_used"],
        "charging_sessions": s["charging_sessions"],
        "replans": s["replans"],
        "elapsed_seconds": round(s["elapsed_seconds"], 1),
        "stop_reason": s["stop_reason"],
    }


def summarise(rows, mode):
    subset = [r for r in rows if r["mode"] == mode]
    completed = [r for r in subset if r["status"] == "completed"]

    def stat(key):
        values = [r[key] for r in completed]
        if not values:
            return (float("nan"), float("nan"))
        spread = statistics.stdev(values) if len(values) > 1 else 0.0
        return (statistics.mean(values), spread)

    return {
        "runs": len(subset),
        "completed": len(completed),
        "movements": stat("movements"),
        "battery_used": stat("battery_used"),
        "charging_sessions": stat("charging_sessions"),
        "elapsed_seconds": stat("elapsed_seconds"),
        "known_percent": stat("known_percent"),
    }


def print_table(summaries):
    header = f"{'condition':<10}{'completed':>12}{'moves':>16}{'battery used':>16}{'charges':>14}{'time (s)':>18}{'mapped %':>14}"
    print(header)
    print("-" * len(header))
    for mode in MODES:
        s = summaries[mode]

        def fmt(pair, digits=1):
            mean, spread = pair
            if mean != mean:  # NaN
                return "n/a"
            return f"{mean:.{digits}f}±{spread:.{digits}f}"

        print(
            f"{mode:<10}"
            f"{str(s['completed']) + '/' + str(s['runs']):>12}"
            f"{fmt(s['movements']):>16}"
            f"{fmt(s['battery_used']):>16}"
            f"{fmt(s['charging_sessions']):>14}"
            f"{fmt(s['elapsed_seconds']):>18}"
            f"{fmt(s['known_percent']):>14}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", type=int, default=30, help="layouts per condition")
    parser.add_argument("--out", default="results/experiments.csv", help="CSV output path")
    args = parser.parse_args()

    logging.disable(logging.CRITICAL)

    rows = []
    for mode in MODES:
        for seed in range(args.seeds):
            rows.append(run_once(mode, seed))
        print(f"finished condition '{mode}' ({args.seeds} layouts)")

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print()
    print_table({mode: summarise(rows, mode) for mode in MODES})
    print()
    print(f"Per-layout results written to {args.out}")


if __name__ == "__main__":
    main()
