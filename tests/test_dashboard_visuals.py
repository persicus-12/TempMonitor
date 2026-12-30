"""Headless checks for palette contrast and network chart rendering commands."""
import unittest
from unittest.mock import Mock
from tempmonitor.ui.design_system import PALETTES
from tempmonitor.ui.network_chart import NetworkChart
from tempmonitor.ui.widget import dimensions, render, KEY
from tempmonitor.config.settings import default_config


def luminance(color):
    channels = [int(color[i:i+2], 16)/255 for i in (1, 3, 5)]
    linear = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return sum(v*w for v,w in zip(linear, (.2126, .7152, .0722)))


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high+.05)/(low+.05)


class VisualModelTests(unittest.TestCase):
    def test_palette_contrast_for_text_and_active_controls(self):
        for theme, colors in PALETTES.items():
            for role in ("text", "muted", "cpu", "gpu", "ram", "good", "warn", "bad",
                         "network_down", "network_up"):
                self.assertGreaterEqual(contrast(colors[role], colors["card"]), 4.5,
                                        (theme, role))
            for role in ("accent", "accent_h"):
                self.assertGreaterEqual(contrast(colors["on_accent"], colors[role]), 4.5,
                                        (theme, role))

    def fake_chart(self, samples):
        chart = Mock()
        chart.colors = PALETTES["dark"]
        chart.scale = lambda x: int(x)
        chart.font = lambda size: ("Segoe UI",size)
        chart.rate_formatter = lambda v: f"{v} B/s"
        chart.empty_text = "No data"
        chart.winfo_width.return_value = 240
        chart.winfo_height.return_value = 82
        chart.samples = tuple(samples)
        return chart

    def test_chart_does_not_connect_unknown_samples(self):
        chart = self.fake_chart([(1, 2, 0), (2, None, 1), (3, 5, 2)])
        NetworkChart.draw(chart)
        download_lines = [c for c in chart.create_line.call_args_list
                          if c.kwargs.get("fill") == chart.colors["network_down"]]
        self.assertFalse(download_lines)
        self.assertEqual(chart.create_oval.call_count, 2)
        upload_lines = [c for c in chart.create_line.call_args_list
                        if c.kwargs.get("fill") == chart.colors["network_up"]]
        self.assertEqual(len(upload_lines), 1)
        self.assertEqual(len(upload_lines[0].args), 6)

    def test_floating_widget_renders_both_themes_with_missing_readings(self):
        options = default_config()["widget"]
        values = {"cpu": (55, 60), "gpu": (None, 0), "ram": (None, 38)}
        images = [render(options, 320, values, [(1, 55, None)], dark)
                  for dark in (True, False)]
        for img in images:
            self.assertEqual(img.size, (320, dimensions(options)[2]))
            self.assertEqual(img.getpixel((0, 0)), tuple(bytes.fromhex(KEY[1:])))
        self.assertNotEqual(images[0].getpixel((150, 25)), images[1].getpixel((150, 25)))

    def test_chart_empty_and_zero_are_distinct(self):
        chart = self.fake_chart([(1, None, None)])
        NetworkChart.draw(chart)
        self.assertEqual(chart.create_text.call_args.kwargs["text"], "No data")
        chart = self.fake_chart([(1, 0, None)])
        NetworkChart.draw(chart)
        self.assertEqual(chart.create_oval.call_count, 1)
        self.assertNotEqual(chart.create_text.call_args.kwargs["text"], "No data")


if __name__ == "__main__":
    unittest.main()
