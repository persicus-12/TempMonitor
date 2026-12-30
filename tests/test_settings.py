import json
import os
import tempfile
import unittest
from unittest.mock import patch
from tempmonitor.config import settings
from tempmonitor.config.settings import default_config, merge_config, validate_config

class SettingsTests(unittest.TestCase):
    def test_default_config_contains_nested_sections(self):
        config = default_config()
        self.assertIn("alerts", config)
        self.assertIn("health", config)
        self.assertIn("tip", config)

    def test_merge_preserves_new_defaults_and_user_values(self):
        merged = merge_config(default_config(), {"theme": "light", "alerts": {"cpu_limit": 95}})
        self.assertEqual(merged["theme"], "light")
        self.assertEqual(merged["alerts"]["cpu_limit"], 95)
        self.assertEqual(merged["alerts"]["gpu_limit"], 85)

    def test_validation_clamps_and_rejects_invalid_values(self):
        validated = validate_config({
            "interval": "not-a-number",
            "unit": "kelvin",
            "theme": "neon",
            "alerts": {"cpu_limit": 999, "seconds": -1},
            "widget": {"opacity": 500, "visible": "yes"},
        })
        self.assertEqual(validated["interval"], 2)
        self.assertEqual(validated["unit"], "C")
        self.assertEqual(validated["theme"], "dark")
        self.assertEqual(validated["alerts"]["cpu_limit"], 120)
        self.assertEqual(validated["alerts"]["seconds"], 5)
        self.assertEqual(validated["widget"]["opacity"], 100)
        self.assertFalse(validated["widget"]["visible"])

    def test_validation_preserves_supported_settings(self):
        validated = validate_config({
            "lang": "fa", "theme": "light", "unit": "F",
            "interval": 5, "alerts": {"cpu_limit": 95},
        })
        self.assertEqual(validated["lang"], "fa")
        self.assertEqual(validated["theme"], "light")
        self.assertEqual(validated["unit"], "F")
        self.assertEqual(validated["interval"], 5)
        self.assertEqual(validated["alerts"]["cpu_limit"], 95)
        self.assertEqual(validated["alerts"]["gpu_limit"], 85)

    def test_load_config_normalizes_corrupt_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"interval": None, "alerts": {"gpu_limit": "high"}}, handle)
            with patch.object(settings, "CONFIG_FILE", path):
                loaded = settings.load_config()
            self.assertEqual(loaded["interval"], 2)
            self.assertEqual(loaded["alerts"]["gpu_limit"], 85)

    def test_save_config_writes_validated_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "config.json")
            with patch.object(settings, "CONFIG_FILE", path):
                settings.cfg.clear()
                settings.cfg.update(default_config())
                widget_reference = settings.cfg["widget"]
                settings.cfg["interval"] = "broken"
                self.assertTrue(settings.save_config())
                with open(path, encoding="utf-8") as handle:
                    saved = json.load(handle)
            self.assertEqual(saved["interval"], 2)
            self.assertEqual(settings.cfg["interval"], 2)
            self.assertIs(settings.cfg["widget"], widget_reference)


    def test_dashboard_preferences_are_defaulted_and_validated(self):
        validated = validate_config({"dashboard": {
            "panels": {"cpu": False, "network": "yes", "unknown": True},
            "card_size": "giant", "mode": "tiny", "accent": "neon",
        }})
        dashboard = validated["dashboard"]
        self.assertFalse(dashboard["panels"]["cpu"])
        self.assertTrue(dashboard["panels"]["network"])
        self.assertTrue(dashboard["panels"]["gpu"])
        self.assertEqual(dashboard["card_size"], "standard")
        self.assertEqual(dashboard["mode"], "expanded")
        self.assertEqual(dashboard["accent"], "cyan")

    def test_dashboard_preferences_survive_config_merge(self):
        merged = merge_config(default_config(), {"dashboard": {
            "panels": {"gpu": False}, "card_size": "large",
            "mode": "compact", "accent": "violet",
        }})
        validated = validate_config(merged)
        self.assertFalse(validated["dashboard"]["panels"]["gpu"])
        self.assertEqual(validated["dashboard"]["card_size"], "large")
        self.assertEqual(validated["dashboard"]["mode"], "compact")
        self.assertEqual(validated["dashboard"]["accent"], "violet")


    def test_fan_curve_defaults_off_and_validates_points(self):
        validated = validate_config({"fan_curve": {
            "enabled": True,
            "source": "max_cpu_gpu",
            "targets": ["SuperIO|Board|Control|Fan 1", "", 4],
            "points": [[30, 30], [45, 40], [65, 70], [85, 100]],
        }})
        curve = validated["fan_curve"]
        self.assertTrue(curve["enabled"])
        self.assertEqual(curve["source"], "max_cpu_gpu")
        self.assertEqual(curve["targets"], ["SuperIO|Board|Control|Fan 1"])
        self.assertEqual(curve["points"], [[30, 30], [45, 40], [65, 70], [85, 100]])

    def test_invalid_fan_curve_falls_back_to_safe_defaults(self):
        validated = validate_config({"fan_curve": {
            "enabled": "yes", "source": "gpu_fan", "targets": "all",
            "points": [[80, 80], [60, 70], [65, 60], [90, 100]],
        }})
        curve = validated["fan_curve"]
        self.assertFalse(curve["enabled"])
        self.assertEqual(curve["source"], "max_cpu_gpu")
        self.assertEqual(curve["targets"], [])
        self.assertEqual(curve["points"], [[35, 35], [50, 45], [65, 65], [80, 100]])

if __name__ == "__main__":
    unittest.main()
