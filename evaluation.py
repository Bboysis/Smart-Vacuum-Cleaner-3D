"""Performance reporting for a finished or running simulation."""


class PerformanceEvaluator:

    def __init__(self, simulation):
        self.simulation = simulation

    def get_report(self):
        s = self.simulation.summary()
        return {
            "Status": s["status"],
            "Cleaning progress": f"{s['progress_percent']:.1f}%",
            "Cleaned / total dirt": f"{s['cleaned']} / {s['total_dirt']}",
            "Dirt found by sensors": s["dirt_found"],
            "Map known": f"{s['known_percent']:.1f}%",
            "Unreachable dirt": s["unreachable_dirt"],
            "Movement count": s["movements"],
            "Battery consumed": s["battery_used"],
            "Charging sessions": s["charging_sessions"],
            "Replans": s["replans"],
            "Collisions": s["blocked_events"],
            "Dynamic obstacles": s["dynamic_obstacles"],
            "Elapsed time": f"{s['elapsed_seconds']:.1f} seconds",
        }

    def format_report(self):
        lines = ["=" * 44, "PERFORMANCE REPORT", "=" * 44]
        for key, value in self.get_report().items():
            lines.append(f"{key:<22}: {value}")
        return "\n".join(lines)
