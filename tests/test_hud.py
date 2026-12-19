import unittest
from tests import helpers  # noqa: F401
import ursina as fake
from hud import AMBER, GREEN, RED, Dashboard, battery_color, format_time


def summary(**changes):
    base = {
        "status": "running", "stop_reason": "", "state": "cleaning", "action": "CLEAN",
        "target": (3, 4), "cleaned": 10, "total_dirt": 40, "remaining_dirt": 30,
        "dirt_found": 12, "unreachable_dirt": 0, "progress_percent": 25.0,
        "known_percent": 60.0, "movements": 120, "battery": 72, "battery_used": 120,
        "charging_sessions": 1, "blocked_events": 0, "dynamic_obstacles": 0,
        "sensor_readings": 0, "replans": 3, "elapsed_seconds": 95.0,
    }
    base.update(changes)
    return base


class DashboardTests(unittest.TestCase):

    def setUp(self):
        fake.reset_scene()
        self.dash = Dashboard(fake.camera.ui)

    def test_progress_bar_width_and_label(self):
        self.dash.update(summary(progress_percent=25.0))
        fill, value = self.dash.bars["cleaned"]
        self.assertAlmostEqual(fill.scale[0], Dashboard.BAR_WIDTH * 0.25)
        self.assertEqual(value.text, "25%")

    def test_bars_never_overflow(self):
        self.dash.update(summary(progress_percent=180.0, battery=-5))
        self.assertAlmostEqual(self.dash.bars["cleaned"][0].scale[0], Dashboard.BAR_WIDTH)
        self.assertAlmostEqual(self.dash.bars["battery"][0].scale[0], 0.0)

    def test_status_chip_follows_the_robot(self):
        self.dash.update(summary(state="charging"))
        self.assertEqual(self.dash.chip_text.text, "CHARGING")
        self.dash.update(summary(state="exploring"))
        self.assertEqual(self.dash.chip_text.text, "EXPLORING")

    def test_pause_overrides_the_state(self):
        self.dash.update(summary(state="cleaning"), paused=True)
        self.assertEqual(self.dash.chip_text.text, "PAUSED")
        self.assertEqual(self.dash.banner_title.text, "PAUSED")

    def test_stopped_shows_the_reason(self):
        self.dash.update(summary(status="stopped", stop_reason="3 dust spots unreachable."))
        self.assertEqual(self.dash.chip_text.text, "STOPPED")
        self.assertEqual(self.dash.banner_title.text, "STOPPED")
        self.assertIn("unreachable", self.dash.banner_detail.text)

    def test_completed_shows_all_clean(self):
        self.dash.update(summary(status="completed", state="completed", cleaned=40,
                                 elapsed_seconds=125.0))
        self.assertEqual(self.dash.banner_title.text, "ALL CLEAN!")
        self.assertIn("02:05", self.dash.banner_detail.text)

    def test_cards_show_dirt_moves_charges_and_time(self):
        self.dash.update(summary(remaining_dirt=30, movements=120, charging_sessions=2,
                                 elapsed_seconds=95.0))
        values = [card.text for card in self.dash.cards]
        self.assertEqual(values, ["30", "120", "2", "01:35"])

    def test_battery_colour_thresholds(self):
        self.assertEqual(battery_color(80), GREEN)
        self.assertEqual(battery_color(40), AMBER)
        self.assertEqual(battery_color(10), RED)

    def test_format_time(self):
        self.assertEqual(format_time(0), "00:00")
        self.assertEqual(format_time(95.9), "01:35")
        self.assertEqual(format_time(3725), "62:05")


if __name__ == "__main__":
    unittest.main()
