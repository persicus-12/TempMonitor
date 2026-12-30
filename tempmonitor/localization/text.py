

"""Translation lookup and Persian RTL text shaping."""
import textwrap
from ..config.settings import cfg, STR
try:
    import arabic_reshaper
    try:
        from bidi import get_display
    except ImportError:
        from bidi.algorithm import get_display
except Exception:
    arabic_reshaper = None
    get_display = None
def tt(key, **kw):
    """Plain translated text (for tray menu, tooltips, notifications)."""
    s = STR.get(cfg.get("lang"), STR["en"]).get(key)
    if s is None:
        s = STR["en"].get(key, key)
    return s.format(**kw) if kw else s

def is_rtl():
    return cfg.get("lang") == "fa"

def _shape(line):
    """Reshape Arabic letters and reorder for display. For Persian the base
    direction is forced to RTL so mixed lines like 'CPU: 45°C' lay out correctly."""
    try:
        r = arabic_reshaper.reshape(line)
        try:
            return get_display(r, base_dir="R" if is_rtl() else None)
        except TypeError:
            return get_display(r)
    except Exception:
        return line

def rtl(text, wrap=None):
    """Persian text for Tk widgets.
    Long text is wrapped in *logical* order first and each line is reordered
    separately, otherwise wrapped paragraphs would be read in the wrong order."""
    if is_rtl() and get_display and arabic_reshaper:
        out = []
        for line in text.split("\n"):
            parts = textwrap.wrap(line, wrap) if (wrap and line.strip()) else [line]
            out.extend(_shape(x) for x in (parts or [""]))
        return "\n".join(out)
    return text

def fa_text(s):
    return _shape(s) if (get_display and arabic_reshaper) else s

def conv(v):
    return v * 9 / 5 + 32 if cfg["unit"] == "F" else v

def fmt_t(v):
    return "--" if v is None else f"{conv(v):.0f}°{cfg['unit']}"

def icon_num(v):
    return "--" if v is None else str(int(round(conv(v))))

def temp_color(t):
    if t is None:
        return (90, 90, 90)
    if t < cfg["color_warm"]:
        return (30, 150, 70)
    if t < cfg["color_hot"]:
        return (230, 140, 20)
    return (210, 40, 40)
