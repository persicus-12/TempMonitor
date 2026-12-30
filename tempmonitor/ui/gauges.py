
"""Small bounded animations on the Tk event loop."""

import time
import tkinter as tk


def meter(parent, C, F, sc, caption, visible, size_px=104):
    size = sc(size_px)
    ring = tk.Canvas(
        parent, width=size, height=size, bg=C["card"], highlightthickness=0
    )
    mid = size / 2
    ring.create_oval(
        sc(3), sc(3), size-sc(3), size-sc(3),
        outline=C.get("border", C["track"]), width=sc(1),
    )
    for inset, thickness in [(8, 7), (17, 3)]:
        pad = sc(inset)
        box = pad, pad, size - pad, size - pad
        if inset == 8:
            ring.create_oval(*box, outline=C["track"], width=sc(thickness))
            load = ring.create_arc(*box, start=90, style="arc", width=sc(thickness))
        else:
            thermal = ring.create_arc(*box, start=90, style="arc", width=sc(thickness))
    number = ring.create_text(mid, mid - sc(7), fill=C["text"], font=F(17, True))
    ring.create_text(mid, mid + sc(12), text=caption, fill=C["muted"], font=F(8))
    job = None
    current = (0, 0)
    previous = None

    def update(value, color=None, temperature=None, tint=None):
        nonlocal job, previous
        reading = (value, color, temperature, tint)
        if reading == previous:
            return
        previous = reading
        if job:
            ring.after_cancel(job)
            job = None
        start = time.monotonic()
        initial = current
        # The inner arc uses raw Celsius even when the displayed unit is Fahrenheit.
        target = tuple(
            min(359.99, max(0, (v or 0) * 3.6)) for v in (value, temperature)
        )
        ring.itemconfigure(number, text="—" if value is None else f"{value:.0f}%")
        ring.itemconfigure(load, outline=color or C["link"])
        ring.itemconfigure(thermal, outline=tint or C["muted"])

        def frame():
            nonlocal current, job
            t = (
                min(1, (time.monotonic() - start) / 0.22)
                if visible() and ring.winfo_ismapped()
                else 1
            )
            current = tuple(b + (a - b) * (1 - t) ** 3 for a, b in zip(initial, target))
            for item, extent in zip((load, thermal), current):
                ring.itemconfigure(item, extent=-extent)
            job = ring.after(25, frame) if t < 1 else None

        frame()

    def cancel(event):
        nonlocal job
        if event.widget is ring and job:
            ring.after_cancel(job)
            job = None

    ring.bind("<Destroy>", cancel, add="+")
    update(None)
    return ring, update
