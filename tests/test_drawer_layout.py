"""Headless regression checks for keyboard scrolling in the navigation drawer."""
import unittest
from unittest.mock import Mock
from tempmonitor.ui.layout import reveal_fraction, ensure_visible


class DrawerLayoutTests(unittest.TestCase):
    def test_visible_action_does_not_scroll(self):
        self.assertIsNone(reveal_fraction(100, 140, 50, 200, 500))
        self.assertIsNone(reveal_fraction(0, 40, 0, 600, 500))

    def test_action_below_view_reveals_bottom(self):
        self.assertAlmostEqual(reveal_fraction(400, 440, 0, 200, 500), 240/500)
        self.assertAlmostEqual(reveal_fraction(470, 500, 0, 200, 500), 300/500)

    def test_action_above_view_reveals_top(self):
        self.assertAlmostEqual(reveal_fraction(20, 60, 200, 200, 500), 20/500)
        self.assertEqual(reveal_fraction(-10, 30, 200, 200, 500), 0)

    def test_focus_scrolls_only_mapped_drawer(self):
        canvas, content, action = Mock(), Mock(), Mock()
        canvas.winfo_ismapped.return_value = False
        ensure_visible(canvas, content, action)
        canvas.yview_moveto.assert_not_called()
        canvas.winfo_ismapped.return_value = True
        canvas.canvasy.return_value = 0
        canvas.winfo_height.return_value = 200
        content.winfo_height.return_value = 500
        content.winfo_rooty.return_value = 50
        action.winfo_rooty.return_value = 450
        action.winfo_height.return_value = 40
        ensure_visible(canvas, content, action)
        canvas.yview_moveto.assert_called_once_with(240/500)


if __name__ == "__main__":
    unittest.main()
