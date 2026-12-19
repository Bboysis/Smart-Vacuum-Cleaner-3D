"""
Headless simulation controller.

Two views of the house live here:
  * `world`     the true layout (walls, furniture, dirt). Physics and cleaning
                use it, and the robot can only learn from it through sensing.
  * `knowledge` what the robot has sensed so far. All planning uses it.

The robot moves along its planned route, senses its surroundings after every
step, cleans dirt it stands on, charges when needed and re-plans when its
sensors reveal something on the route.

The 3D front end (main.py) plugs in through two hooks:
  * `listener`  receives events (dirt sensed or cleaned, obstacles, ...)
  * `can_move`  asks the renderer whether the robot may occupy a position
"""

import logging

from agent import VacuumAgent
from decision_making import DecisionMaker
from perception import Perception

log = logging.getLogger("vacuum")


class SimulationListener:
    """Base class with no-op hooks. Subclass and override what you need."""

    def on_decision(self, action, target, path):
        pass

    def on_dirt_sensed(self, cell):
        pass

    def on_dirt_cleaned(self, cell):
        pass

    def on_obstacle_added(self, cell):
        pass

    def on_charge_started(self):
        pass

    def on_charged(self):
        pass

    def on_stopped(self, status, reason):
        pass

    def on_completed(self, summary):
        pass


class Simulation:

    CHARGE_RATE = 20.0          # battery units per second while docked
    MAX_BLOCKED_IN_A_ROW = 25   # physical collisions tolerated before halting

    def __init__(self, world, agent, knowledge, decision_maker=None, perception=None,
                 speed=2.5, listener=None, can_move=None):
        self.world = world
        self.agent = agent
        self.knowledge = knowledge
        self.decision_maker = decision_maker or DecisionMaker(knowledge)
        self.perception = perception or Perception(world)
        self.speed = speed                      # grid cells per second
        self.listener = listener or SimulationListener()
        self.can_move = can_move                # optional physical check

        # Fixed at the start so that progress percentages stay meaningful.
        self.total_dirt = len(world.dirt_locations)

        self.status = "running"                 # running | completed | stopped | halted
        self.stop_reason = ""
        self.paused = False
        self.elapsed = 0.0                      # simulated seconds

        self.pos = tuple(float(v) for v in agent.get_position())
        self.action = None
        self.target = None
        self.path = []
        self.index = 1                          # next waypoint in self.path

        self.is_charging = False
        self.charging_sessions = 0
        self.dynamic_obstacles = []
        self.blocked_events = 0
        self.sensor_readings = 0
        self.replans = 0
        self._blocked_in_a_row = 0
        self._started = False

    # ------------------------------------------------------------------
    # Public control
    # ------------------------------------------------------------------

    @property
    def running(self):
        return self.status == "running" and not self.paused

    def start(self):
        """Take the first sensor reading and choose the first action.

        Call once, after the listener is ready to receive events.
        """
        if self._started:
            return
        self._started = True

        self._scan(self.agent.get_position())
        for cell in sorted(self.knowledge.dirt):
            self.listener.on_dirt_sensed(cell)
        self._decide()

    def toggle_pause(self):
        if self.status == "running":
            self.paused = not self.paused
            log.info("Simulation %s", "paused" if self.paused else "resumed")

    def update(self, dt):
        """Advance the simulation by `dt` seconds."""
        if not self.running:
            return

        self.elapsed += dt

        if self.is_charging:
            self._update_charging(dt)
            return

        self._move(self.speed * dt)

    def add_obstacle_on_route(self):
        """Drop a new obstacle on a cell the robot is about to use.

        The robot does not know about it until its sensors pick it up, so it
        should re-plan in time. Returns the blocked cell, or None.
        """
        if not self.running or self.is_charging:
            log.info("Cannot add an obstacle right now.")
            return None

        robot_cell = self.agent.get_position()
        for cell in self.path[self.index + 2:]:
            if (
                self.world.is_free(cell)
                and cell != self.world.charging_station
                and cell != robot_cell
            ):
                self.world.add_wall(*cell)
                self.dynamic_obstacles.append(cell)
                self.listener.on_obstacle_added(cell)
                log.info("Dynamic obstacle added at %s.", cell)
                self._sense(robot_cell)
                return cell

        log.info("No suitable future route cell for an obstacle.")
        return None

    def summary(self):
        cleaned = len(self.agent.cleaned_cells)
        if self.total_dirt == 0:
            progress = 100.0
        else:
            progress = 100.0 * cleaned / self.total_dirt
        return {
            "status": self.status,
            "stop_reason": self.stop_reason,
            "cleaned": cleaned,
            "total_dirt": self.total_dirt,
            "remaining_dirt": len(self.world.dirt_locations),
            "dirt_found": len(self.knowledge.found_dirt),
            "unreachable_dirt": self.decision_maker.unreachable_dirt,
            "progress_percent": progress,
            "known_percent": 100.0 * self.knowledge.known_fraction,
            "movements": self.agent.movement_count,
            "battery": self.agent.battery_percent,
            "battery_used": self.agent.total_battery_used,
            "charging_sessions": self.charging_sessions,
            "blocked_events": self.blocked_events,
            "dynamic_obstacles": len(self.dynamic_obstacles),
            "sensor_readings": self.sensor_readings,
            "replans": self.replans,
            "elapsed_seconds": self.elapsed,
            "state": self.agent.state,
            "action": self.action,
            "target": self.target,
        }

    # ------------------------------------------------------------------
    # Sensing
    # ------------------------------------------------------------------

    def _scan(self, cell):
        """Read the sensors at `cell` and update the knowledge. No events."""
        readings = self.perception.scan(cell)
        self.sensor_readings += len(readings)
        return self.knowledge.integrate(readings)

    def _sense(self, cell):
        """Scan at `cell`, announce new dirt, and re-plan if the route is now blocked."""
        _, new_dirt = self._scan(cell)
        for dirt_cell in new_dirt:
            self.listener.on_dirt_sensed(dirt_cell)

        if self._route_is_blocked():
            log.debug("Sensors revealed an obstacle on the route; re-planning.")
            self._decide()

    def _route_is_blocked(self):
        remaining = self.path[self.index:]
        return any(cell not in self.knowledge.free for cell in remaining)

    # ------------------------------------------------------------------
    # Movement and decisions
    # ------------------------------------------------------------------

    def _decide(self):
        self.replans += 1
        action, target, path = self.decision_maker.choose_next_action(self.agent)
        self.action = action
        self.target = target
        self.path = list(path)
        self.listener.on_decision(action, target, self.path)
        log.debug("Decision: %s target=%s path_len=%d", action, target, len(self.path))

        if action == "COMPLETE":
            self._finish()
            return

        if action == "CHARGE":
            if self.agent.battery >= VacuumAgent.FULL_BATTERY:
                self._stop(
                    "stopped",
                    f"{self.decision_maker.unreachable_dirt} dirt spot(s) cannot be reached "
                    "safely on a single charge.",
                )
                return
            self._start_charging()
            return

        if action == "RETURN" and not self.path:
            self._stop("stopped", "No known path back to the charging station.")
            return

        self.is_charging = False
        self.agent.state = {
            "CLEAN": VacuumAgent.CLEANING,
            "EXPLORE": VacuumAgent.EXPLORING,
        }.get(action, VacuumAgent.RETURNING)

        # If the robot is standing exactly on the path start, skip it.
        # Otherwise (it is between two cells) it first returns to that cell.
        on_start_cell = self.pos == tuple(float(v) for v in self.path[0])
        self.index = 1 if on_start_cell else 0

        if self.index >= len(self.path):
            self._complete_action()

    def _move(self, budget):
        while budget > 1e-12 and self.running and not self.is_charging:
            if self.index >= len(self.path):
                self._complete_action()
                return

            goal = self.path[self.index]
            dr = goal[0] - self.pos[0]
            dc = goal[1] - self.pos[1]
            distance = abs(dr) + abs(dc)        # 4-connected grid: one axis only

            if distance <= budget:
                new_pos = (float(goal[0]), float(goal[1]))
                step = distance
                reached = True
            else:
                fraction = budget / distance
                new_pos = (self.pos[0] + dr * fraction, self.pos[1] + dc * fraction)
                step = budget
                reached = False

            if not self._try_move(new_pos):
                self._on_blocked(goal)
                return

            self.pos = new_pos
            budget -= step
            self._blocked_in_a_row = 0

            if reached:
                self._arrive(goal)
                if self.index >= len(self.path):
                    self._complete_action()
                    return

    def _try_move(self, new_pos):
        if self.can_move is None:
            return True
        return self.can_move(new_pos)

    def _arrive(self, cell):
        if cell != self.agent.get_position():
            self.agent.move_to(cell)
        self.index += 1
        self._sense(cell)

    def _on_blocked(self, goal):
        """The robot's body touched something its knowledge did not show."""
        self.blocked_events += 1
        self._blocked_in_a_row += 1
        log.warning("Physical collision while moving toward %s", goal)

        if self._blocked_in_a_row >= self.MAX_BLOCKED_IN_A_ROW:
            self._stop("halted", "Robot is repeatedly blocked by an obstacle.")
            return

        if goal not in self.knowledge.dirt and goal != self.world.charging_station:
            self.knowledge.learn_wall(goal)
        self._decide()

    def _complete_action(self):
        if self.action == "CLEAN":
            cell = self.agent.get_position()
            if self.agent.clean(self.world):
                self.knowledge.clear_dirt(cell)
                self.listener.on_dirt_cleaned(cell)
                log.debug("Cleaned %s (%d/%d)", cell,
                         len(self.agent.cleaned_cells), self.total_dirt)
        elif self.action == "RETURN":
            log.debug("Robot docked at the charging station.")
        self._decide()

    def _start_charging(self):
        self.is_charging = True
        self.agent.state = VacuumAgent.CHARGING
        self.charging_sessions += 1
        self.listener.on_charge_started()
        log.debug("Charging (session %d)...", self.charging_sessions)

    def _update_charging(self, dt):
        self.agent.charge(self.CHARGE_RATE * dt)
        if self.agent.battery >= VacuumAgent.FULL_BATTERY:
            self.is_charging = False
            self.listener.on_charged()
            log.debug("Battery fully charged.")
            self._decide()

    def _finish(self):
        self.action = "COMPLETE"
        missed = len(self.world.dirt_locations)
        if missed:
            self._stop(
                "stopped",
                f"{missed} dirt spot(s) were never reached (blocked off or not sensed in time).",
            )
            return

        self.status = "completed"
        self.agent.state = VacuumAgent.COMPLETED
        log.info("Cleaning completed in %.1f simulated seconds.", self.elapsed)
        self.listener.on_completed(self.summary())

    def _stop(self, status, reason):
        self.status = status
        self.stop_reason = reason
        log.warning("Simulation stopped (%s): %s", status, reason)
        self.listener.on_stopped(status, reason)
