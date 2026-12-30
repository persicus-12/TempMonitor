"""Compact, responsive two-series network history drawn using native Tk."""
import tkinter as tk


class NetworkChart(tk.Canvas):
    def __init__(self, parent, colors, font, scale, rate_formatter, empty_text):
        super().__init__(parent, height=scale(82), width=scale(100),
                         bg=colors["card"], bd=0, highlightthickness=0)
        self.colors, self.font, self.scale = colors, font, scale
        self.rate_formatter, self.empty_text = rate_formatter, empty_text
        self.samples = ()
        self.bind("<Configure>", lambda _e: self.draw())

    def set_samples(self, samples):
        samples = tuple(samples)
        if samples != self.samples:
            self.samples = samples
            self.draw()

    def draw(self):
        self.delete("all")
        c, s = self.colors, self.scale
        width, height = self.winfo_width(), self.winfo_height()
        if width < s(80) or height < s(42):
            return
        values = [v for _, *rates in self.samples for v in rates if v is not None]
        if not values:
            self.create_text(width / 2, height / 2, text=self.empty_text,
                             fill=c["muted"], width=width-s(12), font=self.font(8))
            return
        maximum = max(1, max(values))
        first, last = self.samples[0][0], self.samples[-1][0]
        start, end = s(5), width-s(5)
        top, bottom = s(22), height-s(5)
        self.create_text(start, s(3), anchor="nw", text=self.rate_formatter(maximum),
                         fill=c["muted"], font=self.font(8))
        for fraction in (0, .5, 1):
            y = bottom - (bottom-top) * fraction
            self.create_line(start, y, end, y, fill=c["grid"], dash=(2, 4))
        for index, tone in ((1, c["network_down"]), (2, c["network_up"])):
            segment = []

            def flush():
                if len(segment) > 2:
                    self.create_line(*segment, fill=tone, width=max(1, s(2)),
                                     capstyle="round", joinstyle="round")
                elif segment:
                    x, y = segment
                    r = s(2)
                    self.create_oval(x-r, y-r, x+r, y+r, fill=tone, outline="")

            for sample in self.samples:
                value = sample[index]
                if value is None:
                    flush()
                    segment.clear()
                    continue
                x = end if last == first else start + (sample[0]-first)/(last-first)*(end-start)
                y = bottom - value/maximum*(bottom-top)
                segment.extend((x, y))
            flush()
