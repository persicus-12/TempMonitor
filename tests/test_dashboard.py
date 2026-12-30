import unittest
from tempmonitor.ui.dashboard import (
    active_network, dashboard_status, sample_age, stale_limit, NetworkTrend,
)


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(interval=2, color_hot=80, color_warm=60,
                           alerts={"ram_limit": 90})
        self.data = dict(cpu=50, gpu=45, ram={"pct": 35},
                         cpu_thr=False, gpu_thr=False, gpu_thr_status="inactive")

    def status(self, data=None, timestamp=100, now=101):
        return dashboard_status(self.data if data is None else data,
                                timestamp, now, self.config)[:2]

    def test_waiting_delayed_and_live(self):
        self.assertEqual(self.status({}, None), ("waiting", "muted"))
        self.assertEqual(self.status(), ("live", "good"))
        self.assertEqual(self.status(now=109), ("stale", "warn"))
        self.assertEqual(self.status(now=108), ("live", "good"))

    def test_interval_changes_staleness_threshold(self):
        self.config["interval"] = 10
        self.assertEqual(self.status(now=125), ("live", "good"))
        self.assertEqual(self.status(now=131), ("stale", "warn"))
        self.assertEqual(stale_limit(None), 8)
        self.assertEqual(stale_limit(100), 30)
        self.assertEqual(sample_age(101, 100), 0)

    def test_temperature_and_memory_states(self):
        self.assertEqual(self.status(dict(self.data, cpu=60)), ("warm", "warn"))
        self.assertEqual(self.status(dict(self.data, gpu=80)), ("hot", "bad"))
        self.assertEqual(self.status(dict(self.data, ram={"pct": 90})), ("memory", "warn"))

    def test_throttle_precedes_warnings_and_stale_precedes_old_alerts(self):
        d = dict(self.data, cpu=95, gpu_thr=True)
        self.assertEqual(self.status(d), ("throttling", "bad"))
        self.assertEqual(self.status(d, now=120), ("stale", "warn"))

    def test_missing_and_unknown_are_not_normal(self):
        for d in (
            dict(self.data, cpu=None),
            dict(self.data, gpu=float("nan")),
            dict(self.data, ram=None),
            dict(self.data, collection_errors=[{"device": "GPU"}]),
            dict(self.data, gpu_thr_status="unknown"),
        ):
            self.assertEqual(self.status(d), ("partial", "warn"))
        self.assertEqual(self.status(dict(self.data, cpu=90, gpu=None)), ("hot", "bad"))

    def test_active_adapter_handles_missing_zero_and_invalid_rates(self):
        self.assertIsNone(active_network([dict(name="Broken", down=None, up=None)]))
        self.assertEqual(active_network([dict(name="WiFi", down=0, up=None)]),
                         ("WiFi", 0.0, None))
        self.assertEqual(active_network([
            dict(name="WiFi", down=10, up=9),
            dict(name="Ethernet", down=100, up=None),
            dict(name="Invalid", down=float("inf"), up=-2),
        ]), ("Ethernet", 100.0, None))

    def test_network_history_is_bounded_and_deduplicated(self):
        trend = NetworkTrend(maximum=3)
        for t in range(1, 8):
            self.assertTrue(trend.update(t, ("Ethernet", t, 0), 2))
        self.assertEqual(len(trend.samples), 3)
        self.assertFalse(trend.update(7, ("Ethernet", 999, 0), 2))
        self.assertEqual(trend.samples[-1], (7, 7, 0))

    def test_network_history_breaks_gaps_and_adapter_changes(self):
        trend = NetworkTrend()
        trend.update(1, ("Ethernet", 2, 0), 2)
        trend.update(2, None, 2)
        trend.update(20, ("Ethernet", 3, 0), 2)
        self.assertEqual(trend.samples[-2], (20, None, None))
        trend.update(21, ("WiFi", 4, None), 2)
        self.assertEqual(list(trend.samples), [(21, 4, None)])
        trend.update(4, ("WiFi", 3, 1), 2)
        self.assertEqual(list(trend.samples), [(4, 3, 1)])


if __name__ == "__main__":
    unittest.main()
