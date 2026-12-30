import unittest
from types import SimpleNamespace

from tempmonitor.hardware.sensor_catalog import normalize_sensor


class SensorCatalogTests(unittest.TestCase):
    def make_sensor(self, **overrides):
        values = {
            "Name": "CPU Package",
            "SensorType": "Temperature",
            "Identifier": "/intelcpu/0/temperature/0",
            "Value": 54.5,
            "Min": 32.0,
            "Max": 81.0,
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def test_normalizes_active_cpu_temperature(self):
        hardware = SimpleNamespace(Name="Intel Core i5", HardwareType="Cpu")
        result = normalize_sensor(hardware, self.make_sensor())

        self.assertEqual(result["category"], "cpu")
        self.assertEqual(result["name"], "CPU Package")
        self.assertEqual(result["value"], 54.5)
        self.assertEqual(result["unit"], "°C")
        self.assertEqual(result["status"], "active")
        self.assertEqual(result["minimum"], 32.0)
        self.assertEqual(result["maximum"], 81.0)
        self.assertIsNone(result["average"])

    def test_keeps_missing_values_unavailable_not_zero(self):
        hardware = SimpleNamespace(Name="AMD Radeon", HardwareType="GpuAmd")
        result = normalize_sensor(
            hardware,
            self.make_sensor(Value=None, Min=None, Max=None),
        )

        self.assertEqual(result["category"], "gpu")
        self.assertIsNone(result["value"])
        self.assertIsNone(result["minimum"])
        self.assertIsNone(result["maximum"])
        self.assertEqual(result["status"], "unavailable")

    def test_fan_sensors_use_fan_category_and_rpm_unit(self):
        hardware = SimpleNamespace(Name="ASUS SuperIO", HardwareType="SuperIO")
        result = normalize_sensor(
            hardware,
            self.make_sensor(Name="CPU Fan", SensorType="Fan", Value=1200),
        )

        self.assertEqual(result["category"], "fans")
        self.assertEqual(result["unit"], "RPM")
        self.assertEqual(result["value"], 1200.0)

    def test_generates_identifier_when_backend_identifier_is_missing(self):
        hardware = SimpleNamespace(Name="NVMe Drive", HardwareType="Storage")
        sensor = self.make_sensor(Identifier=None, Name="Drive Temperature")
        result = normalize_sensor(hardware, sensor)

        self.assertEqual(result["category"], "storage")
        self.assertEqual(
            result["id"],
            "Storage|NVMe Drive|Temperature|Drive Temperature",
        )


if __name__ == "__main__":
    unittest.main()
