import unittest

from tempmonitor.hardware.fan_curve import (
    curve_percent, is_safe_fan_control_target, safe_percent,
)


class FanCurveTests(unittest.TestCase):
    def setUp(self):
        self.points = [[35, 35], [50, 45], [65, 65], [80, 100]]

    def test_interpolates_between_points(self):
        self.assertAlmostEqual(curve_percent(57.5, self.points), 55.0)

    def test_clamps_below_and_above_curve(self):
        self.assertEqual(curve_percent(10, self.points), 35.0)
        self.assertEqual(curve_percent(110, self.points), 100.0)

    def test_rejects_non_finite_temperature(self):
        with self.assertRaises(ValueError):
            curve_percent(float("nan"), self.points)

    def test_only_motherboard_fan_controls_are_eligible(self):
        self.assertTrue(is_safe_fan_control_target("SuperIO", "Mainboard", "Fan Control 1"))
        self.assertTrue(is_safe_fan_control_target("Motherboard", "Board", "CPU Fan"))
        self.assertFalse(is_safe_fan_control_target("GpuNvidia", "GPU", "Fan Control"))
        self.assertFalse(is_safe_fan_control_target("SuperIO", "GPU Controller", "Fan 1"))
        self.assertFalse(is_safe_fan_control_target("Controller", "External Controller", "Fan 1"))
        self.assertFalse(is_safe_fan_control_target("SuperIO", "Mainboard", "Pump Control"))
        self.assertFalse(is_safe_fan_control_target("SuperIO", "Mainboard", "PWM for GPU Fan"))

    def test_safe_percent_never_requests_zero_speed(self):
        self.assertEqual(safe_percent(0), 30.0)
        self.assertEqual(safe_percent(150), 100.0)


if __name__ == "__main__":
    unittest.main()
