"""
Chooses the robot's next high-level action, using only what it knows.

Actions returned by choose_next_action():
    ("CLEAN",    dirt_cell,        path)  drive to a known dirt spot and clean it
    ("EXPLORE",  frontier_cell,    path)  drive to the edge of the known map
    ("RETURN",   charging_station, path)  drive back to the charger
    ("CHARGE",   charging_station, [])    charge at the dock
    ("COMPLETE", None,             [])    nothing left to clean or explore

Priorities: clean affordable known dirt first (cheapest round trip), then
explore the nearest affordable frontier, otherwise go and recharge.
Every trip is checked against the battery, including the way back to the dock.
"""

from pathfinding import shortest_paths, reconstruct_path


class DecisionMaker:

    SAFETY_RESERVE = 5  # battery units kept in reserve for emergencies

    def __init__(self, knowledge):
        self.knowledge = knowledge
        self.unreachable_dirt = 0   # known dirt the robot cannot currently reach
        self.frontier_cells = 0     # reachable unexplored edges

    def get_path(self, start, goal):
        _, parent = shortest_paths(start, self.knowledge.passable())
        return reconstruct_path(parent, goal)

    def choose_next_action(self, robot):
        k = self.knowledge
        position = robot.get_position()
        dock = k.dock
        reserve = self.SAFETY_RESERVE
        battery = robot.battery

        passable = k.passable()
        dist_from_robot, parent = shortest_paths(position, passable)
        dist_from_dock, _ = shortest_paths(dock, passable)

        reachable_dirt = [
            d for d in k.dirt if d in dist_from_robot and d in dist_from_dock
        ]
        frontier = [
            f for f in k.frontier() if f in dist_from_robot and f in dist_from_dock
        ]
        self.unreachable_dirt = len(k.dirt) - len(reachable_dirt)
        self.frontier_cells = len(frontier)

        # Nothing left that is reachable: the job is over (the simulation
        # checks the real world to see whether anything was missed).
        if not reachable_dirt and not frontier:
            return "COMPLETE", None, []

        # 1) Clean the cheapest affordable known dirt (out and back to the dock)
        best_dirt, best_cost = None, float("inf")
        for dirt in reachable_dirt:
            cost = dist_from_robot[dirt] + dist_from_dock[dirt]
            if battery >= cost + reserve and cost < best_cost:
                best_dirt, best_cost = dirt, cost

        if best_dirt is not None:
            return "CLEAN", best_dirt, reconstruct_path(parent, best_dirt)

        # 2) Explore: go to the nearest frontier we can afford to reach and return from
        best_frontier, best_key = None, None
        for cell in frontier:
            cost = dist_from_robot[cell] + dist_from_dock[cell]
            if battery >= cost + reserve:
                key = (dist_from_robot[cell], cost)
                if best_key is None or key < best_key:
                    best_frontier, best_key = cell, key

        if best_frontier is not None:
            return "EXPLORE", best_frontier, reconstruct_path(parent, best_frontier)

        # 3) Nothing affordable: recharge (drive back first if necessary)
        if position == dock:
            return "CHARGE", dock, []

        return "RETURN", dock, reconstruct_path(parent, dock)
