"""
The robot's own model of the house: what it has sensed so far.

The planner only ever uses this model. It never reads the true layout, which
is what makes the robot an explorer rather than an omniscient planner.
"""

from pathfinding import DIRECTIONS
from perception import FREE, WALL, DIRT


class KnowledgeMap:

    def __init__(self, rows, cols, dock):
        self.rows = rows
        self.cols = cols
        self.dock = tuple(dock)

        self.seen = set()         # cells the robot has sensed at least once
        self.free = set()         # sensed cells the robot can drive over
        self.walls = set()        # sensed (or bumped) blocked cells
        self.dirt = set()         # dirt the robot knows is still there
        self.found_dirt = set()   # every dirt spot ever sensed (cleaned or not)

    @classmethod
    def from_world(cls, world, dock):
        """A complete, already-known map (used as the full-knowledge benchmark)."""
        knowledge = cls(world.rows, world.cols, dock)
        for row in range(world.rows):
            for col in range(world.cols):
                cell = (row, col)
                knowledge.seen.add(cell)
                if cell in world.obstacles:
                    knowledge.walls.add(cell)
                else:
                    knowledge.free.add(cell)
                if cell in world.dirt_locations:
                    knowledge.dirt.add(cell)
                    knowledge.found_dirt.add(cell)
        return knowledge

    # ------------------------------------------------------------------
    # Updating the model
    # ------------------------------------------------------------------

    def integrate(self, readings):
        """Fold sensor readings into the model.

        Returns (new_walls, new_dirt): cells that were not known to be
        walls / dirt before this call.
        """
        new_walls = []
        new_dirt = []

        for cell, state in readings.items():
            self.seen.add(cell)

            if state == WALL:
                if cell not in self.walls:
                    new_walls.append(cell)
                self.walls.add(cell)
                self.free.discard(cell)
                self.dirt.discard(cell)
                continue

            self.walls.discard(cell)
            self.free.add(cell)

            if state == DIRT:
                if cell not in self.dirt:
                    new_dirt.append(cell)
                self.dirt.add(cell)
                self.found_dirt.add(cell)
            else:
                self.dirt.discard(cell)

        return new_walls, new_dirt

    def learn_wall(self, cell):
        """Record a blocked cell discovered by bumping into it."""
        self.seen.add(cell)
        self.walls.add(cell)
        self.free.discard(cell)
        self.dirt.discard(cell)

    def clear_dirt(self, cell):
        self.dirt.discard(cell)

    # ------------------------------------------------------------------
    # Queries used by the planner
    # ------------------------------------------------------------------

    def passable(self):
        return set(self.free)

    def frontier(self):
        """Known floor cells that touch at least one cell not yet sensed."""
        result = set()
        for row, col in self.free:
            for row_change, col_change in DIRECTIONS:
                nr, nc = row + row_change, col + col_change
                if 0 <= nr < self.rows and 0 <= nc < self.cols and (nr, nc) not in self.seen:
                    result.add((row, col))
                    break
        return result

    @property
    def known_fraction(self):
        return len(self.seen) / (self.rows * self.cols)
