# Change log

## Version 3: dust everywhere, a new panel, a nicer house

- **Dust covers the floor from the start.** About a third of the free floor
  (`DUST_DENSITY`) is covered in small clusters of dust. Before, dust appeared one
  spot at a time as the robot found it. Dust no longer appears one by one.
- **The robot collects everything.** Each collected spot shrinks away on screen.
- **New on-screen panel (`hud.py`).** A header, a coloured status chip, progress
  bars for cleaning, mapping and battery (the battery colour changes with its
  level), four stat cards, a task line, a key legend, and banners for paused,
  all clean and stopped (with the reason). The panel only reads the simulation
  and never changes the AI.
- **Speed control.** Keys `1`, `2` and `4` set 1x, 2x or 4x.
- **The house looks more inviting.** Windows on the outer walls, rugs in the
  living room, middle room and bedroom, and potted plants in the corners. The
  plants are furniture: the robot drives around them and the AI sees them.
  Robot status lights change colour with the robot's state, and the cleaning brush spins.
- **Shared settings (`config.py`).** The game, the experiments and the preview use the same values.
- **Quieter console.** The robot's routine decisions are no longer printed unless
  `LOG_LEVEL = "INFO"`.
- **New tool (`tools/preview_layout.py`)** draws a top-down picture of the house.
- **Tests:** 64 tests, including the panel's numbers and banners, the dust, the
  decorations, and the speed keys.

## Version 2: the robot explores

- **New `knowledge.py`**: the robot's own model of the house.
- **Rewritten `perception.py`**: a range sensor.
- **Rewritten `decision_making.py`**: plans from the robot's knowledge, can clean,
  explore, recharge or finish, and checks every trip against the battery.
- **Rewritten `simulation.py`**: senses after every step and re-plans when the
  route is blocked.
- **New `experiments.py`**: compares the two conditions over many layouts.
- **Faster planning**: one search from the robot and one from the dock per decision.

## Version 1: bug fixes

1. **Crash when cleaning finished.** `total_dirt` was read before the dirt was
   placed, so it was 0 and the final division failed.
2. **Wrong progress percentage.** The dashboard divided by the *remaining* spots,
   so it could show 2400%.
3. **The 'v' key never worked.** `main.py` defined `input()` twice.
4. **Furniture did not match the AI's grid.** The bed, wardrobe and study desk were
   centred half a cell off their footprint. Footprints now match.
5. **One collision stopped the whole run.** The robot now re-plans instead.
6. **Possible `NameError`** for `kitchen_cabinet`.
7. **Broken evaluation module** that imported an unused library.
8. **Wrong charging count** (it counted ticks, not sessions).
9. **Runs could not be repeated.** Set `DUST_SEED` for a repeatable layout.
10. **Debug leftovers removed**, including a 6-unit red "test circle" under the charger.

## Not yet done

- **Rendering was not checked on screen.** The tests run headless with a stand-in for
  `ursina`. The panel's positions and text sizes are estimates. Please run
  `python main.py` and tell me if any text overlaps or is too small.
- **The furniture code is still in `main.py`** (about 2,500 lines). Its placement is
  correct and tested, but it should move into its own module.
