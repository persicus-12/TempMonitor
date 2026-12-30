import sys
import types
import unittest
from unittest.mock import patch
from types import SimpleNamespace

# The collector's runtime binding is Windows/.NET-specific; stub it for unit tests.
sys.modules.setdefault("tempmonitor.bootstrap", types.SimpleNamespace(Computer=object))
from tempmonitor.hardware import collector


class FakeHardware:
    def __init__(self, name, kind, sensors=None, fail_update=False, children=None):
        self.Name = name
        self.HardwareType = kind
        self.Sensors = sensors or []
        self.SubHardware = children or []
        self.fail_update = fail_update

    def Update(self):
        if self.fail_update:
            raise RuntimeError("simulated device failure")


class CollectorResilienceTests(unittest.TestCase):
    def sensor(self, name, sensor_type, value):
        return SimpleNamespace(
            Name=name, SensorType=sensor_type, Identifier=None,
            Value=value, Min=None, Max=None,
        )

    def test_one_failed_device_does_not_block_healthy_devices(self):
        bad = FakeHardware(
            "Broken CPU", "Cpu",
            [self.sensor("CPU Package", "Temperature", 80)],
            fail_update=True,
        )
        good = FakeHardware(
            "Working GPU", "GpuNvidia",
            [self.sensor("GPU Core", "Temperature", 52)],
        )
        collector.pc = SimpleNamespace(Hardware=[bad, good])
        with patch.object(collector, "read_ram", return_value=None), \
             patch.object(collector, "read_drives", return_value=[]), \
             patch.object(collector, "read_uptime", return_value=100), \
             patch.object(collector, "nvidia_smi_basic", return_value=(None, None)):
            result = collector.read_all()

        self.assertEqual(result["gpu"], 52.0)
        self.assertIsNone(result["cpu"])
        self.assertEqual(result["sensors"][0]["status"], "unavailable")
        self.assertEqual(result["sensors"][0]["error"], "hardware_update_failed")
        self.assertEqual(result["hardware_devices"][0]["status"], "degraded")
        self.assertEqual(result["hardware_devices"][1]["status"], "available")
        self.assertEqual(result["hardware_status"]["collection_error_count"], 1)

    def test_failed_parent_still_allows_child_collection(self):
        child = FakeHardware(
            "CPU CCD", "Cpu",
            [self.sensor("CPU Package", "Temperature", 61)],
        )
        parent = FakeHardware("CPU", "Cpu", fail_update=True, children=[child])
        collector.pc = SimpleNamespace(Hardware=[parent])
        with patch.object(collector, "read_ram", return_value=None), \
             patch.object(collector, "read_drives", return_value=[]), \
             patch.object(collector, "read_uptime", return_value=100), \
             patch.object(collector, "nvidia_smi_basic", return_value=(None, None)):
            result = collector.read_all()

        self.assertEqual(result["cpu"], 61.0)
        self.assertEqual(len(result["hardware_devices"]), 2)
        self.assertEqual(result["hardware_devices"][0]["status"], "degraded")
        self.assertEqual(result["hardware_devices"][1]["status"], "available")

    def test_network_preserves_missing_direction_and_real_zero(self):
        ethernet = FakeHardware("Ethernet", "Network", [
            self.sensor("Download Speed", "Throughput", 0),
        ])
        broken = FakeHardware("Offline", "Network", [
            self.sensor("Upload Speed", "Throughput", 500),
        ], fail_update=True)
        collector.pc = SimpleNamespace(Hardware=[ethernet, broken])
        with patch.object(collector, "read_ram", return_value=None), \
             patch.object(collector, "read_drives", return_value=[]), \
             patch.object(collector, "read_uptime", return_value=0), \
             patch.object(collector, "nvidia_smi_basic", return_value=(None, None)):
            result = collector.read_all()
        self.assertEqual(result["net"], [
            {"name": "Ethernet", "down": 0.0, "up": None},
            {"name": "Offline", "down": None, "up": None},
        ])

    def test_nvidia_throttle_does_not_treat_na_as_inactive(self):
        collector._thr_state["idx"] = None
        with patch.object(collector.subprocess, "check_output", return_value="N/A, Not Active"):
            self.assertIsNone(collector.nvidia_throttle())
        collector._thr_state["idx"] = None
        with patch.object(collector.subprocess, "check_output", return_value="Not Active, Not Active"):
            self.assertFalse(collector.nvidia_throttle())
        collector._thr_state["idx"] = None
        with patch.object(collector.subprocess, "check_output", return_value="Active, Not Active"):
            self.assertTrue(collector.nvidia_throttle())


    def test_nvidia_basic_result_is_cached(self):
        with patch.object(
            collector.subprocess, "check_output", return_value="55, 40\n"
        ) as run, patch.object(
            collector.time, "monotonic", side_effect=[10.0, 11.0]
        ):
            collector._nvidia_basic_cache.update(time=0.0, value=(None, None))
            first = collector.nvidia_smi_basic()
            second = collector.nvidia_smi_basic()
        self.assertEqual(first, (55.0, 40.0))
        self.assertEqual(second, first)
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
