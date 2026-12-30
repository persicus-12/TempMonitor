"""Tray icon rendering and temperature color presentation."""
from .bootstrap import Image, ImageDraw, ImageFont
def make_icon(text, color, label, warn=False):
    S = 4
    N = 64 * S
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if label == "CPU":
        d.polygon([(13 * S, 0), (51 * S, 0), (N, 32 * S), (51 * S, N),
                   (13 * S, N), (0, 32 * S)], fill=color)
    else:
        d.rounded_rectangle((0, 0, N - 1, N - 1), radius=12 * S, fill=color)

    try:
        size = 42 if len(text) < 3 else (34 if len(text) == 3 else 28)
        big = ImageFont.truetype("arialbd.ttf", size * S)
        small = ImageFont.truetype("arialbd.ttf", 16 * S)
    except OSError:
        big = small = ImageFont.load_default()

    top = "THR!" if warn else label
    try:
        d.text((32 * S, 12 * S), top, font=small, anchor="mm", fill="black")
        d.text((32 * S, 40 * S), text, font=big, anchor="mm", fill="black")
    except Exception:
        d.text((8 * S, 4 * S), top, font=small, fill="black")
        d.text((8 * S, 24 * S), text, font=big, fill="black")
    resample = getattr(Image, "Resampling", Image).LANCZOS
    return img.resize((64, 64), resample)

pc = None
