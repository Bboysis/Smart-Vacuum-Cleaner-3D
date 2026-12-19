"""
Heads-up display: the control panel drawn over the 3D scene.

Everything lives in ursina's screen-space UI (camera.ui). The Dashboard only
reads a summary from the simulation and never changes the AI.

Screen coordinates: x runs from about -0.89 to +0.89 (16:9 window), y from
-0.5 (bottom) to +0.5 (top). The panel sits on the right, the key legend on
the bottom left.
"""

from ursina import Entity, Text, color


def rgba(r, g, b, a=255):
    return color.rgba32(r, g, b, a)


PANEL = rgba(14, 20, 34, 236)
HEADER = rgba(0, 150, 136, 255)
TRACK = rgba(44, 56, 78, 255)
CARD = rgba(28, 39, 60, 255)
WHITE = rgba(255, 255, 255, 255)
MUTED = rgba(150, 168, 190, 255)
GREEN = rgba(46, 204, 113, 255)
BLUE = rgba(52, 152, 219, 255)
AMBER = rgba(241, 196, 15, 255)
ORANGE = rgba(230, 126, 34, 255)
RED = rgba(231, 76, 60, 255)
GREY = rgba(127, 140, 141, 255)

STATE_CHIPS = {
    "cleaning": ("CLEANING", GREEN),
    "exploring": ("EXPLORING", BLUE),
    "charging": ("CHARGING", AMBER),
    "returning": ("RETURNING", ORANGE),
    "completed": ("ALL CLEAN", GREEN),
}

TASK_TEXT = {
    "CLEAN": "cleaning a dust spot",
    "EXPLORE": "mapping the house",
    "RETURN": "heading to the charger",
    "CHARGE": "recharging",
    "COMPLETE": "finished",
}


def battery_color(percent):
    if percent > 50:
        return GREEN
    if percent > 25:
        return AMBER
    return RED


def format_time(seconds):
    seconds = int(seconds)
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


class Dashboard:

    PANEL_X = 0.66
    LEFT = 0.46            # left edge of the content column
    BAR_WIDTH = 0.40
    BAR_HEIGHT = 0.022
    CARD_WIDTH = 0.19
    CARD_HEIGHT = 0.10

    def __init__(self, parent):
        self.parent = parent
        self._build_legend()
        self._build_panel()
        self._build_bars()
        self._build_cards()
        self._build_footer()
        self._build_banner()

    # ------------------------------------------------------------------
    # Building blocks
    # ------------------------------------------------------------------

    def _quad(self, x, y, w, h, c, origin=(0, 0)):
        return Entity(parent=self.parent, model='quad', color=c,
                      origin=origin, position=(x, y), scale=(w, h))

    def _text(self, x, y, value, size, c, origin=(0, 0)):
        return Text(parent=self.parent, text=value, position=(x, y),
                    scale=size, color=c, origin=origin)

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build_legend(self):
        self._quad(-0.66, -0.22, 0.44, 0.30, PANEL, origin=(0, 0))
        self._text(-0.86, -0.07, "CONTROLS", 0.55, MUTED, origin=(-0.5, 0))
        rows = [
            ("V", "first-person view"),
            ("O", "drop an obstacle"),
            ("P", "pause / resume"),
            ("G", "show planned route"),
            ("1  2  4", "simulation speed"),
        ]
        y = -0.12
        for key, label in rows:
            self._text(-0.86, y, key, 0.55, WHITE, origin=(-0.5, 0))
            self._text(-0.66, y, label, 0.5, MUTED, origin=(-0.5, 0))
            y -= 0.05

        self.title = self._text(-0.86, 0.42, "SMART VACUUM", 1.1, WHITE, origin=(-0.5, 0))
        self.subtitle = self._text(-0.86, 0.36, "autonomous cleaning robot", 0.5, MUTED, origin=(-0.5, 0))
        self.speed_label = self._text(-0.86, 0.30, "SPEED 1x", 0.6, AMBER, origin=(-0.5, 0))

    def _build_panel(self):
        self._quad(self.PANEL_X, 0.04, 0.44, 0.76, PANEL)
        self._quad(self.PANEL_X, 0.35, 0.44, 0.14, HEADER)
        self._text(self.LEFT, 0.37, "AI CONTROL CENTER", 0.9, WHITE, origin=(-0.5, 0))
        self._text(self.LEFT, 0.32, "live status", 0.45, rgba(220, 245, 240, 255), origin=(-0.5, 0))

        self.chip_bg = self._quad(self.PANEL_X, 0.235, self.BAR_WIDTH, 0.052, GREY)
        self.chip_text = self._text(self.PANEL_X, 0.235, "STARTING", 0.6, WHITE)

    def _build_bars(self):
        self.bars = {}
        rows = [
            ("cleaned", "CLEANED", 0.17),
            ("mapped", "MAPPED", 0.115),
            ("battery", "BATTERY", 0.06),
        ]
        for key, label, y in rows:
            self._text(self.LEFT, y, label, 0.5, MUTED, origin=(-0.5, 0))
            value = self._text(self.LEFT + self.BAR_WIDTH, y, "0%", 0.5, WHITE, origin=(0.5, 0))
            bar_y = y - 0.028
            self._quad(self.LEFT, bar_y, self.BAR_WIDTH, self.BAR_HEIGHT, TRACK, origin=(-0.5, 0))
            fill = self._quad(self.LEFT, bar_y, 0.0, self.BAR_HEIGHT, GREEN, origin=(-0.5, 0))
            self.bars[key] = (fill, value)

    def _card_centres(self):
        left = self.LEFT + self.CARD_WIDTH / 2
        right = self.LEFT + self.BAR_WIDTH - self.CARD_WIDTH / 2
        return [(left, -0.03), (right, -0.03), (left, -0.15), (right, -0.15)]

    def _build_cards(self):
        self.cards = []
        labels = ["DIRT LEFT", "MOVES", "CHARGES", "TIME"]
        for (x, y), label in zip(self._card_centres(), labels):
            self._quad(x, y, self.CARD_WIDTH, self.CARD_HEIGHT, CARD)
            self._text(x, y + 0.028, label, 0.42, MUTED)
            value = self._text(x, y - 0.018, "0", 0.95, WHITE)
            self.cards.append(value)

    def _build_footer(self):
        self.task_text = self._text(self.LEFT, -0.245, "", 0.5, MUTED, origin=(-0.5, 0))
        self.detail_text = self._text(self.LEFT, -0.285, "", 0.5, MUTED, origin=(-0.5, 0))

    def _build_banner(self):
        self.banner_title = self._text(0, 0.22, "", 2.0, WHITE)
        self.banner_detail = self._text(0, 0.15, "", 0.6, WHITE)

    # ------------------------------------------------------------------
    # Updating
    # ------------------------------------------------------------------

    def _set_bar(self, key, fraction, label, bar_color):
        fraction = max(0.0, min(1.0, fraction))
        fill, value = self.bars[key]
        fill.scale = (self.BAR_WIDTH * fraction, self.BAR_HEIGHT)
        fill.color = bar_color
        value.text = label

    def update(self, s, paused=False, speed=1.0):
        """Show the simulation summary `s` (see Simulation.summary())."""
        self.speed_label.text = f"SPEED {speed:g}x"

        chip, chip_color = self._chip(s, paused)
        self.chip_bg.color = chip_color
        self.chip_text.text = chip

        progress = s["progress_percent"]
        self._set_bar("cleaned", progress / 100.0, f"{progress:.0f}%", GREEN)

        mapped = s["known_percent"]
        self._set_bar("mapped", mapped / 100.0, f"{mapped:.0f}%", BLUE)

        battery = s["battery"]
        self._set_bar("battery", battery / 100.0, f"{battery}%", battery_color(battery))

        values = [
            f"{s['remaining_dirt']}",
            f"{s['movements']}",
            f"{s['charging_sessions']}",
            format_time(s["elapsed_seconds"]),
        ]
        for text, value in zip(self.cards, values):
            text.text = value

        task = TASK_TEXT.get(s.get("action"), "")
        self.task_text.text = f"Task: {task}" if task else ""
        self.detail_text.text = (
            f"Dirt found {s['dirt_found']} / {s['total_dirt']}   "
            f"Re-plans {s['replans']}   New obstacles {s['dynamic_obstacles']}"
        )

        self._update_banner(s, paused)

    def _chip(self, s, paused):
        if s["status"] in ("stopped", "halted"):
            return "STOPPED", RED
        if paused:
            return "PAUSED", GREY
        if s["status"] == "completed":
            return STATE_CHIPS["completed"]
        return STATE_CHIPS.get(s["state"], (s["state"].upper(), GREY))

    def _update_banner(self, s, paused):
        if s["status"] == "completed":
            self.banner_title.text = "ALL CLEAN!"
            self.banner_detail.text = f"{s['cleaned']} dust spots collected in {format_time(s['elapsed_seconds'])}"
        elif s["status"] in ("stopped", "halted"):
            self.banner_title.text = "STOPPED"
            self.banner_detail.text = s.get("stop_reason", "")[:90]
        elif paused:
            self.banner_title.text = "PAUSED"
            self.banner_detail.text = "press P to resume"
        else:
            self.banner_title.text = ""
            self.banner_detail.text = ""
