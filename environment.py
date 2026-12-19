"""
Grid model of the house used by the AI.

The 3D scene (main.py) is built from the same layout, so every cell that the
AI treats as blocked must correspond to real furniture or walls in 3D.
"""
import random

# Grid dimensions
ROWS = 20
COLS = 30

# Cell types
EMPTY = 0
WALL = 1
DIRT = 2


class Environment:

    def __init__(self, rows=ROWS, cols=COLS):
        self.rows = rows
        self.cols = cols

        self.grid = [[EMPTY] * cols for _ in range(rows)]

        self.obstacles = set()        # blocked cells (walls and furniture)
        self.dirt_locations = set()   # cells that still contain dirt

        self.robot_start = (2, 2)
        self.charging_station = (2, 2)

        self.create_house()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def create_house(self):
        # Outer walls
        for row in range(self.rows):
            for col in range(self.cols):
                if row in (0, self.rows - 1) or col in (0, self.cols - 1):
                    self.add_wall(row, col)

        # Vertical walls separating the three rooms, with a 2-cell doorway
        # at rows 9 and 10.
        door_rows = (9, 10)
        for row in range(1, self.rows - 1):
            if row not in door_rows:
                self.add_wall(row, 10)
                self.add_wall(row, 20)

    def add_wall(self, row, col):
        """Block a cell (wall or furniture). Used by the AI planner."""
        self.grid[row][col] = WALL
        self.obstacles.add((row, col))

    def is_free(self, cell):
        row, col = cell
        return (
            0 <= row < self.rows
            and 0 <= col < self.cols
            and cell not in self.obstacles
            and cell not in self.dirt_locations
        )

    # ------------------------------------------------------------------
    # Dirt
    # ------------------------------------------------------------------

    def free_floor_cells(self):
        """Floor cells that can hold dust: not walls, not furniture, not the dock."""
        return [
            (row, col)
            for row in range(1, self.rows - 1)
            for col in range(1, self.cols - 1)
            if self.grid[row][col] == EMPTY
            and (row, col) != self.charging_station
        ]

    def place_dust(self, density, rng=None):
        """Cover `density` (0..1) of the free floor with dust. Returns the cells."""
        if not 0.0 <= density <= 1.0:
            raise ValueError("density must be between 0 and 1")

        cells = self.free_floor_cells()
        amount = round(density * len(cells))
        rng = rng if rng is not None else random
        return self._add_dirt(rng.sample(cells, amount))

    def place_random_dirt(self, amount, rng=None):
        """Scatter exactly `amount` dirt spots on free floor cells."""
        cells = self.free_floor_cells()

        if amount > len(cells):
            raise ValueError(
                f"Cannot place {amount} dirt spots; only {len(cells)} free cells exist."
            )

        rng = rng if rng is not None else random
        return self._add_dirt(rng.sample(cells, amount))

    def _add_dirt(self, cells):
        for row, col in cells:
            self.grid[row][col] = DIRT
            self.dirt_locations.add((row, col))
        return list(cells)
