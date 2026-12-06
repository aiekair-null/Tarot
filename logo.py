"""The VEYRA wordmark, drawn as pixels rather than set in a font.

Five letters on an 8x10 grid with two-pixel strokes, so they stay chunky and legible when the whole
logo is 120 pixels across and a platform shrinks it further. Every size is an integer multiple of the
grid and every resize is nearest-neighbour: a pixel logo that has been smoothed is just a blurry logo.

  python3 logo.py                 -> assets/logo/veyra_120.png and the other sizes
  python3 logo.py 512 out.png     -> one square at any size

Avatars are shown as circles on YouTube and Facebook, so nothing that matters goes in the corners and
the frame is a ring, not a box."""
import os, sys
from pathlib import Path

W, H = 8, 10                                   # one letter's grid
GOLD = (255, 211, 107)
BRIGHT = (255, 240, 190)                       # the lit top edge
DEEP = (176, 122, 32)                          # the shaded underside
SHADOW = (26, 12, 48)
BACK = (18, 10, 34)
BACK2 = (44, 24, 78)                           # the glow behind the word
LILAC = (185, 166, 232)

# A narrower cut of the same letters. Five letters across 120 pixels is a tight fit, and the narrow
# grid buys a whole step of scale: the strokes come out half again as thick, which is what decides
# whether the word still reads at the 48 pixels a comment avatar gets.
NARROW = {
    "V": ["##..##", "##..##", "##..##", "##..##", "##..##", ".####.", ".####.", "..##.."],
    "E": ["######", "######", "##....", "#####.", "#####.", "##....", "######", "######"],
    "Y": ["##..##", "##..##", ".####.", ".####.", "..##..", "..##..", "..##..", "..##.."],
    "R": ["#####.", "######", "##..##", "######", "#####.", "##.##.", "##..##", "##..##"],
    "A": [".####.", "######", "##..##", "##..##", "######", "######", "##..##", "##..##"],
    " ": ["." * 6] * 8,
}

GLYPHS = {
    "V": ["##....##", "##....##", "##....##", "##....##", "##....##",
          ".##..##.", ".##..##.", "..####..", "..####..", "...##..."],
    "E": ["########", "########", "##......", "##......", "######..",
          "######..", "##......", "##......", "########", "########"],
    "Y": ["##....##", "##....##", ".##..##.", ".##..##.", "..####..",
          "..####..", "...##...", "...##...", "...##...", "...##..."],
    "R": ["#######.", "########", "##....##", "##....##", "########",
          "#######.", "##..##..", "##..##..", "##...###", "##....##"],
    "A": ["..####..", ".######.", "##....##", "##....##", "########",
          "########", "##....##", "##....##", "##....##", "##....##"],
    " ": ["." * W] * H,
}


def grid(word="VEYRA", gap=1, narrow=False):
    """The word as rows of True/False, one entry per logo pixel."""
    font = NARROW if narrow else GLYPHS
    rows = []
    for r in range(len(font[" "])):
        row = []
        for i, ch in enumerate(word.upper()):
            g = font.get(ch, font[" "])
            row += [c == "#" for c in g[r]]
            if i < len(word) - 1:
                row += [False] * gap
        rows.append(row)
    return rows


def _stars(img, size, n=22):
    """A few dim stars, placed the same way every time so the logo never changes between runs."""
    px, seed = img.load(), 0x5EED
    for _ in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % size
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = seed % size
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        v = 40 + seed % 70
        if (x - size / 2) ** 2 + (y - size / 2) ** 2 < (size / 2 - 1) ** 2:
            px[x, y] = (v + 30, v + 20, v + 60, 255)


def icon(size=120, word="VEYRA", ring=True, back=True, narrow=True):
    """A square logo. The word is drawn at the largest whole-pixel scale that still leaves a margin,
    so it is as big as it can be without touching the ring."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (size, size), BACK + (255,) if back else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if back:
        for i in range(size // 2, 0, -1):      # a soft glow out of the middle, drawn in rings
            k = i / (size / 2)
            c = tuple(int(BACK2[j] * (1 - k) + BACK[j] * k) for j in range(3))
            d.ellipse([size / 2 - i, size / 2 - i, size / 2 + i, size / 2 + i], fill=c + (255,))
        _stars(img, size)

    rows = grid(word, narrow=narrow)
    gw, gh = len(rows[0]), len(rows)
    pad = max(2, size // 10)                   # the ring and its breathing room
    scale = max(1, min((size - pad * 2) // gw, (size - pad * 2) // gh))
    x0, y0 = (size - gw * scale) // 2, (size - gh * scale) // 2

    def block(x, y, colour, dx=0, dy=0):
        d.rectangle([x0 + x * scale + dx, y0 + y * scale + dy,
                     x0 + (x + 1) * scale - 1 + dx, y0 + (y + 1) * scale - 1 + dy], fill=colour)

    off = max(1, scale // 3)
    for y, row in enumerate(rows):             # the shadow first, as one offset copy
        for x, on in enumerate(row):
            if on:
                block(x, y, SHADOW + (255,), off, off)
    for y, row in enumerate(rows):
        for x, on in enumerate(row):
            if not on:
                continue
            above = y > 0 and rows[y - 1][x]
            below = y < gh - 1 and rows[y + 1][x]
            block(x, y, (BRIGHT if not above else DEEP if not below else GOLD) + (255,))
    if ring:
        for i in range(max(1, size // 60)):
            d.ellipse([i, i, size - 1 - i, size - 1 - i], outline=GOLD + (255,))
    return img


def save(out="assets/logo", sizes=(120, 256, 512, 800)):
    Path(out).mkdir(parents=True, exist_ok=True)
    made = []
    for s in sizes:
        p = Path(out) / f"veyra_{s}.png"
        icon(s).save(p)
        made.append(p)
    p = Path(out) / "veyra_wordmark.png"       # no background, for putting on top of something else
    icon(512, ring=False, back=False).save(p)
    made.append(p)
    return made


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        size = int(sys.argv[1])
        out = sys.argv[2] if len(sys.argv) > 2 else f"veyra_{size}.png"
        icon(size).save(out)
        print(out)
    else:
        for p in save():
            print(p)
