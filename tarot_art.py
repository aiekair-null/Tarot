"""The 78 tarot cards drawn the way the oracle cards are drawn.

The oracle deck has a gold frame with corner jewels, a painted sky behind the figure, a glow around
it and a name plate along the bottom. The tarot cards had none of that: a plain navy rectangle, a
small picture and a tiny rule, at 24x34. Side by side they looked like two different products.

Nothing here redraws the figures. Every card's own artwork already exists in art.py, one picture per
card; this puts that picture inside the oracle deck's frame and scene, so the two decks match
without losing what makes each tarot card itself.

The suit decides the weather, which is the one liberty taken: wands burn, cups are water, swords are
weather, pentacles are wood and earth, and the majors get the night sky.
"""
import random

import oracle_art as OA

W, H = OA.W, OA.H

# suit -> (scene theme, horizon, how many stars)
WEATHER = {
    "Wands": ("ember", "hills", 10),
    "Cups": ("sea", "sea", 20),
    "Swords": ("storm", "peaks", 12),
    "Pentacles": ("wood", "hills", 14),
    None: ("night", "hills", 44),            # the majors
}
_CACHE = {}


def _theme(card):
    import art
    _rank, suit = art.split(card)
    return WEATHER.get(suit, WEATHER[None]), suit


def _jewel(card):
    import art
    try:
        return art.tags(card)[1]
    except Exception:
        return OA.GOLD


def _picture(card, w, h):
    """The card's own artwork, as a grid of xterm colours or None."""
    import art
    try:
        return art.card_pixels(card, w, h)
    except Exception:
        return None


def card(name, idx=0):
    """One tarot card as a W x H grid of xterm colours, in the oracle deck's clothes."""
    if name in _CACHE:
        return _CACHE[name]
    (theme, horizon, stars), suit = _theme(name)
    rng = random.Random(abs(hash(name)) % 99991)
    cv = OA.Cv(W, H, OA.INK)
    OA.frame(cv, _jewel(name))
    OA.paint_scene(cv, theme, rng, "none", horizon, stars)

    cx, cy = 24, 26
    OA.glow_behind(cv, cx, cy, 11, theme)   # smaller: at 16 it showed as a diamond
                                            # behind any figure that left the middle open
    lay = OA.Cv(W, H)                                # drawn around (0,0), the way an emblem is
    try:
        import tarot_figs
        drew = tarot_figs.draw(OA._Shift(lay, cx, cy), name) is not None or True
    except Exception:
        drew = False
    if not drew or all(v is None for row in lay.px for v in row):
        px = _picture(name, 30, 32)                  # the old sprite, if the figure is missing
        if px:
            y0, x0 = cy - len(px) // 2, cx - len(px[0]) // 2
            for y, row in enumerate(px):
                for x, col in enumerate(row):
                    if col is not None:
                        lay.put(x0 + x, y0 + y, col)
    cv.stamp(OA.outline(lay))

    cv.rect(OA.SX0, 51, OA.SX1 - OA.SX0, 7, OA.INK)  # the name plate, same as the oracle deck
    cv.rect(OA.SX0, 51, OA.SX1 - OA.SX0, 1, OA.GOLD)
    cv.rect(OA.SX0, 57, OA.SX1 - OA.SX0, 1, OA.GOLD)
    label = short_name(name)
    wide = len(label) * 4 - 1
    OA.text(cv, label, 24 - wide // 2, 52, OA.GOLD_L)
    _CACHE[name] = cv.px
    return cv.px


def short_name(name):
    """A name that fits the plate. 'Seven of Pentacles' is too wide at four pixels a letter, so the
    minors go to rank and suit initial, which is how anyone reads them at a glance anyway."""
    import art
    rank, suit = art.split(name)
    if rank is None:
        n = name.upper()
        for long, short in (("THE ", ""), ("WHEEL OF FORTUNE", "FORTUNE"), ("HIGH PRIESTESS", "PRIESTES"),
                            ("HANGED MAN", "HANGED"), ("JUDGEMENT", "JUDGE"), ("HIEROPHANT", "HIEROPH"),
                            ("TEMPERANCE", "TEMPER"), ("THE WORLD", "WORLD")):
            n = n.replace(long, short)
        return n[:8]
    ranks = {"Ace": "A", "Two": "2", "Three": "3", "Four": "4", "Five": "5", "Six": "6", "Seven": "7",
             "Eight": "8", "Nine": "9", "Ten": "10", "Page": "PAGE", "Knight": "KNT",
             "Queen": "QUEEN", "King": "KING"}
    suits = {"Wands": "WANDS", "Cups": "CUPS", "Swords": "SWORDS", "Pentacles": "PENT"}
    r = ranks.get(rank, rank)
    long = f"{r} {suits.get(suit, suit)}"
    return long if len(long) <= 8 else f"{r} {suit[0].upper()}"


def image(name, rev=False, scale=1):
    """The card as a PIL image, for the video renderer."""
    from PIL import Image
    import pixelstyle
    px = card(name)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y, row in enumerate(px):
        for x, col in enumerate(row):
            if col is not None:
                im.putpixel((x, y), pixelstyle._xterm(col) + (255,))
    if rev:
        im = im.rotate(180)
    if scale > 1:
        im = im.resize((W * scale, H * scale), Image.NEAREST)
    return im


_BACK = None


def back():
    """The back of the deck, in the same frame as the faces. The old one was a sprite drawn for a
    24x34 card; at 48x64 it was a thin outline round an empty field, which is what a face-down card
    looked like for the whole of a pick-a-pile."""
    global _BACK
    if _BACK is not None:
        return _BACK
    import random
    rng = random.Random(7)
    cv = OA.Cv(W, H, OA.INK)
    OA.frame(cv, OA.GOLD)
    for y in range(OA.SY0, OA.SY1):                  # a deep field with a woven texture
        for x in range(OA.SX0, OA.SX1):
            cv.put(x, y, OA.c(1, 0, 2) if (x + y) % 4 else OA.c(2, 0, 3))
    cx, cy = 24, 28
    OA.glow_behind(cv, cx, cy, 13, "night")
    for i in range(12):                              # a star of long and short rays
        import math
        ang = i * math.pi / 6
        length = 11 if i % 3 == 0 else 6
        for r in range(2, length):
            cv.put(int(cx + math.cos(ang) * r), int(cy + math.sin(ang) * r),
                   OA.GOLD if r < length - 2 else OA.GOLD_D)
    cv.disc(cx, cy, 3, OA.GOLD_L)
    cv.disc(cx, cy, 1, OA.WHITE)
    for (x, y) in ((OA.SX0 + 2, OA.SY0 + 2), (OA.SX1 - 3, OA.SY0 + 2),
                   (OA.SX0 + 2, OA.SY1 - 3), (OA.SX1 - 3, OA.SY1 - 3)):
        cv.put(x, y, OA.GOLD)
    cv.rect(OA.SX0, 51, OA.SX1 - OA.SX0, 7, OA.INK)
    cv.rect(OA.SX0, 51, OA.SX1 - OA.SX0, 1, OA.GOLD)
    cv.rect(OA.SX0, 57, OA.SX1 - OA.SX0, 1, OA.GOLD)
    OA.text(cv, "VEYRA", 24 - (5 * 4 - 1) // 2, 52, OA.GOLD_L)
    _BACK = cv.px
    return _BACK


def back_image():
    from PIL import Image
    import pixelstyle
    px = back()
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y, row in enumerate(px):
        for x, col in enumerate(row):
            if col is not None:
                im.putpixel((x, y), pixelstyle._xterm(col) + (255,))
    return im
