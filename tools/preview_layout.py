"""
Draw a top-down picture of the house, with no window needed.

    python tools/preview_layout.py house.png

The script runs main.py headlessly (the stand-in for ursina in tests/fake_ursina)
and draws the layout it builds: walls, furniture, plants, rugs, windows, dust,
the charging dock and the robot's start.
"""

import contextlib
import io
import logging
import os
import random
import runpy
import sys

from PIL import Image, ImageDraw

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "tests", "fake_ursina"))
sys.path.insert(0, PROJECT)

import ursina as fake  # noqa: E402

CELL = 30
MARGIN = 20


def run_layout(seed):
    logging.disable(logging.CRITICAL)
    fake.reset_scene()
    fake.LAST_APP = None
    random.seed(seed)
    cwd = os.getcwd()
    os.chdir(PROJECT)
    # Stop before the first frame: we want the house as it looks at the start.
    previous_frames = fake.Ursina.max_frames
    fake.Ursina.max_frames = 0
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(os.path.join(PROJECT, "main.py"), run_name="__main__")
    finally:
        fake.Ursina.max_frames = previous_frames
        os.chdir(cwd)
    return fake.LAST_APP.caller_globals


def world_to_cell(x, z, cols=30, rows=20):
    return 9.5 - z, x + (cols - 1) / 2


def draw(g, out_path):
    env = g["environment"]
    rows, cols = env.rows, env.cols
    width = cols * CELL + 2 * MARGIN
    height = rows * CELL + 2 * MARGIN + 30
    img = Image.new("RGB", (width, height), (236, 226, 208))
    draw_ = ImageDraw.Draw(img)

    def box(row, col, fill, inset=0):
        x0 = MARGIN + col * CELL + inset
        y0 = MARGIN + row * CELL + inset
        draw_.rectangle([x0, y0, x0 + CELL - 1 - 2 * inset, y0 + CELL - 1 - 2 * inset], fill=fill)

    # Rugs (drawn as rectangles in grid coordinates)
    for (cx, cz), (sx, sz), base in g["RUG_LAYOUT"]:
        r_center, c_center = world_to_cell(cx, cz, cols, rows)
        half_r, half_c = sz / 2, sx / 2
        x0 = MARGIN + (c_center - half_c + 0.5) * CELL
        top = MARGIN + (r_center - half_r + 0.5) * CELL
        draw_.rectangle([x0, top, x0 + sx * CELL, top + sz * CELL], fill=tuple(base))

    # Floor cells, then walls and furniture
    for r in range(rows):
        for c in range(cols):
            if (r, c) in env.obstacles:
                fill = (70, 70, 78)
                if (r, c) in g["static_obstacle_entities"]:
                    fill = (150, 100, 60)
                box(r, c, fill)

    # Plants
    for r, c in g["plant_cells"]:
        draw_.ellipse([MARGIN + c * CELL + 5, MARGIN + r * CELL + 5,
                       MARGIN + (c + 1) * CELL - 5, MARGIN + (r + 1) * CELL - 5],
                      fill=(60, 150, 70))

    # Dust
    for r, c in g["dust"].spots:
        cx = MARGIN + c * CELL + CELL / 2
        cy = MARGIN + r * CELL + CELL / 2
        draw_.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(170, 135, 90))

    # Dock and start
    dr, dc = env.charging_station
    box(dr, dc, (46, 204, 113), inset=3)
    draw_.text((MARGIN + dc * CELL + 9, MARGIN + dr * CELL + 7), "D", fill=(0, 0, 0))

    # Title and legend
    draw_.text((MARGIN, height - 26),
               f"dust spots: {len(g['dust'].spots)}   "
               f"plants: {len(g['plant_cells'])}   furniture cells: "
               f"{len(g['static_obstacle_entities'])}   dock: green",
               fill=(40, 40, 40))

    img.save(out_path)
    return img.size


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "house.png"
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    globals_ = run_layout(seed)
    size = draw(globals_, out)
    print(f"wrote {out} ({size[0]}x{size[1]})")
