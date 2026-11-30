#!/usr/bin/env python3
"""
Turn the official type nameplates into round badges the menu can show.

  assets/custom/img/types/<type>.png   ->  assets/types/<type>.png

The nameplates (PokeAPI's Generation IX set) are a coloured pill with a white
glyph and the type's name in small caps: 200x40, five to one. On the menu a whole
pill is far too wide, and its text duplicates the label beside it. What is wanted
is the *sign* - the flame, the mountain, the drop - so each plate is cut down to
its glyph and set on a disc in the plate's own colour, which is how the games
present a type when there is no room for the word.

Nothing is redrawn: the glyph is the plate's own pixels, the colour is the
plate's own fill, and the ring is that fill darkened.

    python3 tools/build_type_badges.py
"""

import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/custom/img/types")
OUT = os.path.join(ROOT, "assets/types")

SIZE = 64          # badge canvas
DISC = 31          # radius of the coloured disc
GLYPH_BOX = 40     # the glyph is fitted inside this square
GLYPH_LIMIT_X = 48  # the name starts around here; keep the mask to the left of it


def glyph_and_colour(plate):
    """The white glyph (alpha mask) and the plate's fill colour."""
    a = np.asarray(plate.convert("RGBA")).astype(np.uint8)
    rgb, alpha = a[:, :, :3], a[:, :, 3]
    left = rgb[:, :GLYPH_LIMIT_X]
    white = (left.min(axis=2) > 195) & (alpha[:, :GLYPH_LIMIT_X] > 200)
    ys, xs = np.nonzero(white)
    if not len(xs):
        sys.exit("no glyph found in the left of the plate")
    mask = np.zeros(alpha.shape, np.uint8)
    mask[ys, xs] = 255

    inside = alpha > 200
    colour = tuple(int(c) for c in np.median(rgb[inside], axis=0))
    return mask, colour, (xs.min(), xs.max(), ys.min(), ys.max())


def build(plate):
    mask, colour, (x0, x1, y0, y1) = glyph_and_colour(plate)
    m = Image.fromarray(mask, "L").crop((x0, y0, x1 + 1, y1 + 1))
    w, h = m.size
    scale = min(GLYPH_BOX / w, GLYPH_BOX / h)
    m = m.resize((max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
                 Image.LANCZOS)

    dark = tuple(int(c * 0.62) for c in colour)
    ring = tuple(int(c * 0.95) for c in colour)

    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    px = canvas.load()

    # disc, then a darker rim inside it so the badge has an edge on pale paper
    cx = cy = SIZE / 2.0
    for y in range(SIZE):
        for x in range(SIZE):
            d = ((x - cx + 0.5) ** 2 + (y - cy + 0.5) ** 2) ** 0.5
            if d <= DISC:
                px[x, y] = (ring if d > DISC - 3 else colour) + (255,)

    glyph = Image.new("RGBA", m.size, (255, 255, 255, 0))
    glyph.putalpha(m)
    canvas.alpha_composite(glyph, (int((SIZE - m.size[0]) / 2), int((SIZE - m.size[1]) / 2)))
    return canvas, tuple(int(c) for c in colour)


def main():
    os.makedirs(OUT, exist_ok=True)
    names = sorted(f[:-4] for f in os.listdir(SRC) if f.endswith(".png"))
    if not names:
        sys.exit("no plates in " + SRC)
    for name in names:
        plate = Image.open(os.path.join(SRC, name + ".png"))
        badge, colour = build(plate)
        path = os.path.join(OUT, name + ".png")
        badge.save(path, optimize=True)
        print("  %-9s plate %s -> %dx%d badge, colour %s, %5.1f KB"
              % (name, plate.size, SIZE, SIZE, colour, os.path.getsize(path) / 1024))


if __name__ == "__main__":
    main()
