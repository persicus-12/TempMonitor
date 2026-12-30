import unittest

from tempmonitor.hardware.diagnostics import gpu_vendor, build_hardware_diagnostics


class HardwareDiagnosticsTests(unittest.TestCase):
    def test_vendor_identification_is_conservative(self):
        self.assertEqual(gpu_vendor("GpuNvidia", "GeForce RTX"), "NVIDIA")
        self.assertEqual(gpu_vendor("GpuAmd", "Radeon"), "AMD")
        self.assertEqual(gpu_vendor("GpuIntel", "Arc"), "Intel")
        self.assertEqual(gpu_vendor("Gpu", "Unknown Adapter"), "Unknown")
        self.assertIsNone(gpu_vendor("Cpu", "Intel Core"))

    def test_capability_report_counts_metrics_and_failures(self):
        devices = [
            {"name": "Radeon", "type": "GpuAmd", "status": "available"},
            {"name": "GeForce", "type": "GpuNvidia", "status": "degraded"},
        ]
        sensors = [
            {"category": "gpu", "sensor_type": "Temperature", "value": 55},
            {"category": "gpu", "sensor_type": "Fan", "value": None},
        ]
        errors = [{"device": "GeForce", "stage": "update", "error": "RuntimeError"}]
        report = build_hardware_diagnostics(devices, sensors, errors)
        self.assertEqual([x["vendor"] for x in report["gpu_devices"]], ["AMD", "NVIDIA"])
        self.assertEqual(report["devices_degraded"], 1)
        self.assertEqual(report["gpu_metrics"]["Temperature"]["available"], 1)
        self.assertEqual(report["gpu_metrics"]["Fan"]["unavailable"], 1)
        self.assertEqual(len(report["collection_errors"]), 1)
        self.assertEqual(report["gpu_throttling"]["status"], "nvidia_smi_only")


if __name__ == "__main__":
    unittest.main()
