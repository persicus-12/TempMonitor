

"""Small geometry helpers shared by the monitor and its secondary windows."""

import tkinter as tk
from tkinter import ttk


def viewport(win, color, sc, width, height):
    host = tk.Frame(win, bg=color)
    host.pack(fill="both", expand=True)
    view = tk.Canvas(
        host, bg=color, highlightthickness=0, width=sc(width), height=sc(height)
    )
    content = tk.Frame(view, bg=color)
    item = view.create_window(0, 0, window=content, anchor="nw")
    host.columnconfigure(0, weight=1)
    host.rowconfigure(0, weight=1)
    view.grid(row=0, column=0, sticky="nsew")
    for axis, row, column, orientation in [
        ("x", 1, 0, "horizontal"),
        ("y", 0, 1, "vertical"),
    ]:
        bar = ttk.Scrollbar(
            host, orient=orientation, command=getattr(view, axis + "view")
        )
        bar.grid(row=row, column=column, sticky="nsew")

        def report(first, last, scrollbar=bar):
            scrollbar.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                scrollbar.grid_remove()
            elif not scrollbar.winfo_manager():
                scrollbar.grid()

        view[axis + "scrollcommand"] = report

    def fit(event):
        w = max(view.winfo_width(), content.winfo_reqwidth())
        h = max(view.winfo_height(), content.winfo_reqheight())
        view.itemconfigure(item, width=w, height=h)
        view.configure(scrollregion=(0, 0, w, h))

    view.bind("<Configure>", fit)
    content.bind("<Configure>", fit)
    win.bind(
        "<MouseWheel>", lambda e: view.yview_scroll(-1 if e.delta > 0 else 1, "units")
    )
    return content


def responsive_cards(parent, cards, maximum, sc, rtl, visible=None, minimum=None):
    """Reflow visible cards only, with one binding and an explicit refresh."""
    from .personalization import card_positions
    previous = None
    cards = list(cards)

    def reflow(event=None, force=False):
        nonlocal previous
        shown = [card for card in cards if visible is None or visible(card)]
        width = event.width if event is not None else parent.winfo_width()
        min_width = minimum() if minimum is not None else sc(323)
        columns, placements = card_positions(shown, width, min_width, maximum, rtl)
        signature = (columns, tuple(shown))
        if not force and signature == previous:
            return
        previous = signature
        for i in range(maximum):
            parent.columnconfigure(
                i, weight=int(i < columns), uniform="tiles" if i < columns else ""
            )
        for card in cards:
            if card not in placements:
                card.grid_remove()
                continue
            row, col, span = placements[card]
            card.grid_configure(
                row=row, column=col, columnspan=span,
                padx=(sc(5) if col else 0, sc(5) if col + span < columns else 0),
                pady=(sc(10) if row or maximum == 2 else 0, 0),
            )

    parent.bind("<Configure>", reflow, add="+")
    return lambda: reflow(force=True)


def pair(key, value, rtl):
    row = key.master
    for index, widget in enumerate((key, value)):
        col = 1 - index if rtl else index
        row.columnconfigure(col, weight=4 if index == 0 else 6, uniform="pair")
        widget.grid(row=0, column=col, sticky="e" if col else "w")

    def wrap(event):
        key.configure(wraplength=max(1, int(event.width * 0.4) - 6))
        value.configure(wraplength=max(1, int(event.width * 0.6) - 3))

    row.bind("<Configure>", wrap)


def align_rtl_table(tree):
    """Keep the leading columns visible as the viewport narrows."""
    last_width = 0

    def align(event):
        nonlocal last_width
        if event.width != last_width:
            last_width = event.width
            tree.after_idle(lambda: tree.xview_moveto(1))

    tree.bind("<Configure>", align, add="+")


def reveal_fraction(top, bottom, view_top, viewport_height, content_height):
    """Return a clamped scroll position to reveal an item, or None if visible."""
    if viewport_height <= 0 or content_height <= viewport_height:
        return None
    if top < view_top:
        target = top
    elif bottom > view_top + viewport_height:
        target = bottom - viewport_height
    else:
        return None
    return max(0.0, min(content_height - viewport_height, target)) / content_height


def ensure_visible(canvas, content, widget):
    """Scroll an embedded item into view when it receives keyboard focus."""
    if not canvas.winfo_ismapped():
        return
    top = widget.winfo_rooty() - content.winfo_rooty()
    position = reveal_fraction(
        top, top + widget.winfo_height(), canvas.canvasy(0),
        canvas.winfo_height(), content.winfo_height(),
    )
    if position is not None:
        canvas.yview_moveto(position)
