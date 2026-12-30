"""System-tray menu construction and menu refresh."""
import pystray
from .config.settings import cfg, save_config
from .localization.text import tt
from .shared import icons, ui_q
from .ui import windows as ui
def build_menu():
    def on_open(icon, item):
        ui_q.put("monitor")

    def on_settings(icon, item):
        ui_q.put("settings")

    def on_quit(icon, item):
        ui_q.put("quit")

    def set_unit(u):
        def _f(icon, item):
            cfg["unit"] = u
            save_config()
        return _f

    def set_lang(lg):
        def _f(icon, item):
            cfg["lang"] = lg
            save_config()
            ui_q.put("menus")
        return _f

    def set_theme(th):
        def _f(icon, item):
            cfg["theme"] = th
            save_config()
            ui_q.put("theme")
        return _f

    def unit_checked(u):
        return lambda item: cfg["unit"] == u

    def lang_checked(lg):
        return lambda item: cfg["lang"] == lg

    def theme_checked(th):
        return lambda item: cfg["theme"] == th

    return pystray.Menu(
        pystray.MenuItem(tt("open"), on_open, default=True),
        pystray.MenuItem(tt("widget"), lambda icon, item: ui_q.put("widget"),
                         checked=lambda item: cfg["widget"]["visible"]),
        pystray.MenuItem(tt("settings"), on_settings),
        pystray.MenuItem(tt("unit_menu"), pystray.Menu(
            pystray.MenuItem("°C", set_unit("C"), checked=unit_checked("C"), radio=True),
            pystray.MenuItem("°F", set_unit("F"), checked=unit_checked("F"), radio=True))),
        pystray.MenuItem(tt("theme_menu"), pystray.Menu(
            pystray.MenuItem(tt("theme_dark"), set_theme("dark"),
                             checked=theme_checked("dark"), radio=True),
            pystray.MenuItem(tt("theme_light"), set_theme("light"),
                             checked=theme_checked("light"), radio=True),
            pystray.MenuItem(tt("theme_auto"), set_theme("auto"),
                             checked=theme_checked("auto"), radio=True))),
        pystray.MenuItem(tt("lang_menu"), pystray.Menu(
            pystray.MenuItem("English", set_lang("en"), checked=lang_checked("en"), radio=True),
            pystray.MenuItem("فارسی", set_lang("fa"), checked=lang_checked("fa"), radio=True))),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(tt("quit"), on_quit),
    )

def refresh_menus():
    for ic in icons:
        try:
            ic.menu = build_menu()
            ic.update_menu()
        except Exception:
            pass
