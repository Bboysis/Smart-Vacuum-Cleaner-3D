"""
The robot's sensors.

A range sensor reports what lies within `radius` cells (Manhattan distance) of
the robot: wall/furniture, dirt, or free floor. This is an idealised sensor:
it does not model line of sight, so it can see through walls within range.
"""

FREE = "FREE"
WALL = "WALL"
DIRT = "DIRT"


class Perception:

    DIRECTIONS = {
        "NORTH": (-1, 0),
        "SOUTH": (1, 0),
        "EAST": (0, 1),
        "WEST": (0, -1),
    }

    def __init__(self, world, radius=1):
        self.world = world
        self.radius = radius

    def classify(self, cell):
        if cell in self.world.obstacles:
            return WALL
        if cell in self.world.dirt_locations:
            return DIRT
        return FREE

    def scan(self, position):
        """Readings for every in-bounds cell within the sensor range.

        Returns a dict {cell: FREE | WALL | DIRT}.
        """
        row, col = position
        readings = {}

        for row_change in range(-self.radius, self.radius + 1):
            for col_change in range(-self.radius, self.radius + 1):
                if abs(row_change) + abs(col_change) > self.radius:
                    continue

                cell = (row + row_change, col + col_change)
                if not (0 <= cell[0] < self.world.rows and 0 <= cell[1] < self.world.cols):
                    continue

                readings[cell] = self.classify(cell)

        return readings

    def observe(self, position):
        """What the four neighbouring cells look like (used by the tests and demos)."""
        row, col = position
        surroundings = {}

        for direction, (dr, dc) in self.DIRECTIONS.items():
            cell = (row + dr, col + dc)
            if not (0 <= cell[0] < self.world.rows and 0 <= cell[1] < self.world.cols):
                surroundings[direction] = "BOUNDARY"
            elif cell in self.world.obstacles:
                surroundings[direction] = "WALL"
            elif cell in self.world.dirt_locations:
                surroundings[direction] = "DIRT"
            else:
                surroundings[direction] = "CLEAN"

        return surroundings
