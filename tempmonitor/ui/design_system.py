"""Shared premium visual tokens and ttk styling for TempMonitor."""
from tkinter import ttk

PALETTES = {
    "dark": {
        "bg": "#0B111B", "card": "#141E2C", "card2": "#1D2A3B",
        "border": "#2D3C50", "text": "#F1F5FC", "muted": "#A1B1C6",
        "on_accent": "#102038", "accent": "#8DBAFF", "accent_h": "#B3D0FF", "hover": "#2A3A51",
        "track": "#2D3C50", "input": "#101825",
        "good": "#48DDB1", "warn": "#F7C476", "bad": "#FF8D99",
        "cpu": "#63D9FF", "gpu": "#48DDB1", "ram": "#C0A2FF",
        "network_down": "#8DBAFF", "network_up": "#C0A2FF",
        "grid": "#29384B", "gloss": "#657F9D", "shadow": "#060A12",
    },
    "light": {
        "bg": "#EDF2F9", "card": "#FFFFFF", "card2": "#F4F7FC",
        "border": "#D6E0EE", "text": "#17283E", "muted": "#566B85",
        "on_accent": "#FFFFFF", "accent": "#205DBB", "accent_h": "#17478F", "hover": "#E5EDFA",
        "track": "#DFE7F1", "input": "#F7F9FD",
        "good": "#08745E", "warn": "#91600B", "bad": "#B92D44",
        "cpu": "#08779E", "gpu": "#08745E", "ram": "#7147BA",
        "network_down": "#205DBB", "network_up": "#7147BA",
        "grid": "#E4EBF5", "gloss": "#FFFFFF", "shadow": "#C8D6E8",
    },
}


def configure_ttk_styles(style, colors, font, scale):
    """Apply consistent styling to tables, dropdowns and scrollbars."""
    try:
        style.theme_use("clam")
    except Exception:
        pass

    for name in ("Sensor", "Process"):
        style.configure(
            f"{name}.Treeview",
            background=colors["card"],
            foreground=colors["text"],
            fieldbackground=colors["card"],
            rowheight=scale(34),
            font=font(9),
            borderwidth=0,
            relief="flat",
            padding=(scale(5), scale(3)),
        )
        style.configure(
            f"{name}.Treeview.Heading",
            background=colors["card2"],
            foreground=colors["muted"],
            font=font(9, True),
            relief="flat",
            padding=(scale(10), scale(9)),
            borderwidth=0,
        )
        style.map(
            f"{name}.Treeview",
            background=[("selected", colors["accent"])],
            foreground=[("selected", colors["on_accent"])],
        )
        style.map(
            f"{name}.Treeview.Heading",
            background=[("active", colors["hover"])],
            foreground=[("active", colors["text"])],
        )

    style.configure(
        "TCombobox",
        fieldbackground=colors["input"],
        background=colors["card2"],
        foreground=colors["text"],
        arrowcolor=colors["accent"],
        bordercolor=colors["border"],
        lightcolor=colors["border"],
        darkcolor=colors["border"],
        padding=(scale(9), scale(7)),
        relief="flat",
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", colors["input"]), ("focus", colors["input"])],
        foreground=[("readonly", colors["text"])],
        selectbackground=[("readonly", colors["accent"])],
        selectforeground=[("readonly", colors["on_accent"])],
    )

    for orientation in ("Horizontal", "Vertical"):
        style.configure(
            orientation + ".TScrollbar",
            background=colors["track"],
            troughcolor=colors["bg"],
            bordercolor=colors["bg"],
            arrowcolor=colors["muted"],
            lightcolor=colors["track"],
            darkcolor=colors["track"],
            relief="flat",
        )
        style.map(
            orientation + ".TScrollbar",
            background=[("active", colors["accent"]), ("pressed", colors["accent"])],
        )


def page_heading(parent, title, subtitle, colors, font, scale, rtl=False):
    """Create a consistent, premium title block with a restrained accent."""
    import tkinter as tk

    frame = tk.Frame(parent, bg=colors["bg"])
    frame.pack(fill="x", pady=(scale(5), scale(12)))
    row = tk.Frame(frame, bg=colors["bg"])
    row.pack(fill="x")
    accent = tk.Frame(row, bg=colors["accent"], width=scale(3), height=scale(31))
    accent.pack(side="right" if rtl else "left", padx=(0, scale(10)) if not rtl else (scale(10), 0))
    copy = tk.Frame(row, bg=colors["bg"])
    copy.pack(side="right" if rtl else "left", fill="x", expand=True)
    tk.Label(
        copy, text=title, font=font(15, True), fg=colors["text"],
        bg=colors["bg"], anchor="e" if rtl else "w",
        justify="right" if rtl else "left",
    ).pack(fill="x")
    tk.Label(
        copy, text=subtitle, font=font(9), fg=colors["muted"],
        bg=colors["bg"], anchor="e" if rtl else "w",
        justify="right" if rtl else "left",
    ).pack(fill="x", pady=(scale(2), 0))
    return frame
