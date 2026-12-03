"""Vivid colour: pushes Veyra's pastel colours toward stronger, deeper shades of the same hue, so the terminal
doesn't look washed out (a laptop panel at an angle drains pale colours first). Whites, greys and black stay as
they are. TAROT_VIVID sets the strength: 0 = off, 1 = the default, 1.5 = stronger. Videos are not touched."""
import colorsys, os
from functools import lru_cache

try:
    STRENGTH = max(0.0, float(os.environ.get("TAROT_VIVID", "1")))
except ValueError:
    STRENGTH = 1.0
_CUBE = (0, 95, 135, 175, 215, 255)


def rgb(i):
    if i < 16:
        return [(0, 0, 0), (128, 0, 0), (0, 128, 0), (128, 128, 0), (0, 0, 128), (128, 0, 128), (0, 128, 128),
                (192, 192, 192), (128, 128, 128), (255, 0, 0), (0, 255, 0), (255, 255, 0), (0, 0, 255),
                (255, 0, 255), (0, 255, 255), (255, 255, 255)][i]
    if i < 232:
        i -= 16
        return _CUBE[i // 36], _CUBE[(i // 6) % 6], _CUBE[i % 6]
    g = 8 + (i - 232) * 10
    return g, g, g


_ALL = [(i, rgb(i)) for i in range(16, 256)]


def _nearest(c):
    return min(_ALL, key=lambda e: (e[1][0] - c[0]) ** 2 * 3 + (e[1][1] - c[1]) ** 2 * 4 + (e[1][2] - c[2]) ** 2 * 2)[0]


@lru_cache(maxsize=None)
def vivid(i):
    """The xterm-256 colour i, made more vivid: in the 6x6x6 colour cube, its weakest channel is lowered, so the hue
    stays and only the paleness goes (very pale colours drop two steps). Greys, black, white, already-strong colours
    and dim colours (kept for quiet text) come back unchanged."""
    if STRENGTH <= 0 or not isinstance(i, int) or not 16 <= i <= 231:
        return i
    k = i - 16
    lv = [k // 36, (k // 6) % 6, k % 6]
    hi, lo = max(lv), min(lv)
    if hi == lo or hi <= 2 or lo == 0:
        return i
    drop = (2 if lo >= 4 else 1) if STRENGTH < 1.5 else (3 if lo >= 4 else 2)
    new = [max(0, c - drop) if c == lo else c for c in lv]
    return 16 + new[0] * 36 + new[1] * 6 + new[2]
