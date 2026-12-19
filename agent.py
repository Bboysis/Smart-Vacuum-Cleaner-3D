"""The vacuum robot's internal state: position, battery and cleaning record."""

from environment import EMPTY


class VacuumAgent:

    CLEANING = "cleaning"
    EXPLORING = "exploring"
    RETURNING = "returning"
    CHARGING = "charging"
    COMPLETED = "completed"

    FULL_BATTERY = 100
    LOW_BATTERY = 30

    def __init__(self, start_position):
        self.row, self.col = start_position

        self.battery = float(self.FULL_BATTERY)
        self.state = self.CLEANING

        self.cleaned_cells = set()
        self.movement_count = 0
        self.total_battery_used = 0

    # ------------------------------------------------------------------

    @property
    def battery_percent(self):
        return int(round(self.battery))

    def get_position(self):
        return self.row, self.col

    def move_to(self, position):
        """Move one cell and spend one unit of battery."""
        self.row, self.col = position
        self.battery -= 1
        self.movement_count += 1
        self.total_battery_used += 1

    def clean(self, environment):
        """Clean the dirt under the robot. Returns True if dirt was removed."""
        position = self.get_position()

        if position in environment.dirt_locations:
            environment.dirt_locations.remove(position)
            environment.grid[self.row][self.col] = EMPTY
            self.cleaned_cells.add(position)
            return True

        return False

    def charge(self, amount):
        """Add `amount` units of charge, capped at a full battery."""
        self.battery = min(self.FULL_BATTERY, self.battery + amount)

    def is_battery_low(self):
        return self.battery <= self.LOW_BATTERY
