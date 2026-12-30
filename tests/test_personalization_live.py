"""Headless regressions for the preferences applied in the running dashboard."""
import unittest
from unittest.mock import Mock
from tempmonitor.ui.personalization import (
    ACCENTS, themed_palette, accent_replacements, card_positions,
    card_metrics, retint_widget_tree,
)
from tempmonitor.ui.layout import responsive_cards
from tempmonitor.ui.design_system import PALETTES
from tempmonitor.ui.widget import render
from tempmonitor.config.settings import default_config
from test_dashboard_visuals import contrast


def mix(a, b, t):
    av, bv = bytes.fromhex(a[1:]), bytes.fromhex(b[1:])
    return '#' + bytes(int(x*t+y*(1-t)) for x,y in zip(av,bv)).hex()


class PersonalizationLiveTests(unittest.TestCase):
    def test_all_presets_have_contrast_and_keep_semantic_colors(self):
        for dark in (True, False):
            base = PALETTES["dark" if dark else "light"]
            for name in ACCENTS:
                palette = themed_palette(dark, name)
                with self.subTest(dark=dark, name=name):
                    for role in ("accent", "accent_h"):
                        self.assertGreaterEqual(contrast(palette["on_accent"], palette[role]), 4.5)
                        self.assertGreaterEqual(contrast(palette[role], palette["card"]), 4.5)
                    for key in ("cpu", "gpu", "ram", "good", "warn", "bad", "network_up"):
                        self.assertEqual(palette[key], base[key])

    def test_accent_mapping_protects_hardware_colors_and_handles_back_to_default(self):
        for dark in (True, False):
            for source in ACCENTS:
                old = themed_palette(dark, source)
                new = themed_palette(dark, "cyan" if source != "cyan" else "amber")
                changes = accent_replacements(old, new, mix)
                self.assertEqual(changes[old["accent"].lower()], new["accent"])
                self.assertEqual(changes[old["accent_h"].lower()], new["accent_h"])
                for key in ("cpu", "gpu", "ram", "good", "warn", "bad", "network_up"):
                    self.assertNotIn(old[key].lower(), changes)

    def test_hidden_cards_reflow_without_holes(self):
        self.assertEqual(card_positions(["cpu", "ram"], 1050, 323, 3),
                         (2, {"cpu": (0,0,1), "ram": (0,1,1)}))
        self.assertEqual(card_positions(["gpu"], 1050, 323, 3), (1, {"gpu": (0,0,1)}))
        self.assertEqual(card_positions([], 1050, 323, 3), (1, {}))
        self.assertEqual(card_positions(["cpu","ram","gpu"], 800, 323, 3, True),
                         (2, {"cpu":(0,1,1), "ram":(0,0,1), "gpu":(1,0,2)}))

    def test_resizing_never_restores_hidden_card_and_binding_remains_single(self):
        parent = Mock()
        parent.winfo_width.return_value = 1100
        cards = [Mock(name=k) for k in ("CPU", "GPU", "RAM")]
        hidden = {cards[1]}
        reflow = responsive_cards(parent, cards, 3, lambda n:n, False,
                                  visible=lambda card: card not in hidden)
        reflow()
        self.assertEqual(cards[1].grid_remove.call_count, 1)
        cards[1].grid_configure.assert_not_called()
        callback = parent.bind.call_args.args[1]
        callback(Mock(width=490))
        self.assertEqual(cards[1].grid_remove.call_count, 2)
        cards[1].grid_configure.assert_not_called()
        hidden.clear()
        reflow()
        cards[1].grid_configure.assert_called_once()
        parent.bind.assert_called_once()

    def test_card_density_changes_actual_column_capacity(self):
        compact_pad, compact_width = card_metrics("compact")
        large_pad, large_width = card_metrics("large")
        self.assertLess(compact_pad, large_pad)
        self.assertLess(compact_width, large_width)
        self.assertEqual(card_positions(range(3), 1010, compact_width, 3)[0], 3)
        self.assertEqual(card_positions(range(3), 1010, large_width, 3)[0], 2)

    def test_existing_widget_tree_is_retinted_in_place(self):
        class FakeWidget:
            def __init__(self, colors, children=()):
                self.colors = dict(colors)
                self.children = list(children)
            def winfo_children(self):
                return self.children
            def keys(self):
                return self.colors.keys()
            def cget(self, key):
                return self.colors[key]
            def configure(self, **updates):
                self.colors.update(updates)
        old = themed_palette(True, "cyan")
        new = themed_palette(True, "violet")
        button = FakeWidget({"background":old["accent"], "foreground":old["on_accent"]})
        hardware = FakeWidget({"foreground":old["gpu"]})
        root = FakeWidget({"background":old["bg"]}, (button, hardware))
        changed = list(retint_widget_tree(root, accent_replacements(old,new,mix)))
        self.assertIn(button, changed)
        self.assertIs(root.children[0], button)
        self.assertEqual(button.colors["background"], new["accent"])
        self.assertEqual(hardware.colors["foreground"], old["gpu"])

    def test_floating_widget_changes_accent_without_changing_size(self):
        options = default_config()["widget"]
        values = {"cpu":(55,60), "gpu":(50,20), "ram":(None,30)}
        before = render(options, 320, values, [], True, "cyan")
        after = render(options, 320, values, [], True, "amber")
        self.assertEqual(before.size, after.size)
        self.assertNotEqual(before.tobytes(), after.tobytes())


if __name__ == "__main__":
    unittest.main()
