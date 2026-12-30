"""Pure dashboard layout and live accent helpers."""
from .design_system import PALETTES

# Distinct from CPU/GPU/RAM and warning colors, so live retinting never
# overwrites the semantic hardware colors. Each preset has a real hover tone.
ACCENTS = {
    "cyan": (("#8DBAFF", "#B3D0FF"), ("#205DBB", "#17478F")),
    "violet": (("#B69CFF", "#D0BFFF"), ("#6C42B5", "#543296")),
    "emerald": (("#63D9AE", "#8FE8C7"), ("#126B57", "#0B5141")),
    "blue": (("#70A9FF", "#9FC6FF"), ("#245FC2", "#174B9C")),
    "amber": (("#F2C36B", "#FFE0A0"), ("#91580A", "#714206")),
}
CARD_SIZES = {
    "compact": (9, 290),
    "standard": (16, 323),
    "large": (22, 380),
}


def themed_palette(dark, accent):
    result = dict(PALETTES["dark" if dark else "light"])
    result["dark"] = dark
    result["accent"], result["accent_h"] = ACCENTS.get(accent, ACCENTS["cyan"])[0 if dark else 1]
    result["link"] = result["accent"]
    # Download is the UI accent; upload and hardware retain their own colors.
    result["network_down"] = result["accent"]
    return result


def card_metrics(size):
    return CARD_SIZES.get(size, CARD_SIZES["standard"])


def card_positions(keys, width, minimum, maximum, rtl=False):
    """Return column count and placements of visible cards, in reading order."""
    keys = list(keys)
    columns = max(1, min(maximum, len(keys) or 1, max(1, width // max(1, minimum))))
    placements = {}
    for i, key in enumerate(keys):
        row, col = divmod(i, columns)
        span = columns - col if i == len(keys)-1 else 1
        if rtl:
            col = columns-col-span
        placements[key] = (row, col, span)
    return columns, placements


def accent_replacements(old, new, blend):
    """Exact known accent shades only; never change arbitrary text or images."""
    before, after = old["accent"], new["accent"]
    pairs = [(before, after), (old["accent_h"], new["accent_h"])]
    for weight in (.10, .16, .18, .20, .82):
        pairs.append((blend(before, old["card"], weight),
                      blend(after, new["card"], weight)))
    pairs.append((blend(old["on_accent"], before, .18),
                  blend(new["on_accent"], after, .18)))
    pairs.append((blend(old["gloss"], before, .18),
                  blend(new["gloss"], after, .18)))
    return {a.lower(): b for a, b in pairs if a != b}


def retint_widget_tree(root, replacements):
    """Update existing classic Tk widgets/canvas colors without destroying them.

    ttk styles and custom widget caches are refreshed by the caller.
    """
    import tkinter as tk

    options = ("background", "foreground", "activebackground", "activeforeground",
               "selectbackground", "selectforeground", "highlightbackground",
               "highlightcolor", "insertbackground", "disabledforeground")
    stack = [root]
    while stack:
        widget = stack.pop()
        stack.extend(widget.winfo_children())
        try:
            keys_method = getattr(widget, "keys", None)
            available = keys_method() if callable(keys_method) else ()
            updates = {}
            for option in options:
                if option in available:
                    color = str(widget.cget(option)).lower()
                    if color in replacements:
                        updates[option] = replacements[color]
            if updates:
                widget.configure(**updates)
            if isinstance(widget, tk.Canvas):
                for item in widget.find_all():
                    item_options = widget.itemconfigure(item)
                    changes = {}
                    for option in ("fill", "outline", "activefill", "activeoutline"):
                        if option in item_options:
                            color = str(widget.itemcget(item, option)).lower()
                            if color in replacements:
                                changes[option] = replacements[color]
                    if changes:
                        widget.itemconfigure(item, **changes)
        except tk.TclError:
            # A transient widget may already be closing.
            continue
        yield widget
