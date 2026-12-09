"""The tarot figures, drawn the way the oracle emblems are drawn.

Each card's picture used to be a 16x16 grid of letters -- a blob with a crown for the Emperor, two
floating cups for the Two of Cups. The oracle deck instead draws its emblems with shapes around
(0, 0) and lets the card renderer outline and light them, which is why those read as pictures and
these read as placeholders.

So the same here. Every figure is a function taking the shifted layer L, drawing in roughly the
space from -17 to 17 across and -20 to 22 down, and the composition follows the Rider-Waite-Smith
card it is: the Fool steps off his cliff with a rose in his left hand, the Hermit holds his lamp
high, the Tower is struck and the crown comes off.

Sixteen-bit, not eight. Nothing here is one flat fill: every solid gets a lit side, a shadow side
and a dithered seam between them, because the difference between a Super Nintendo sprite and an
NES sprite is intermediate tones, not resolution. Hard pixel edges throughout -- the shading is
drawn, never resampled.

A shared person() does the bodies and one light direction (upper left) governs the whole deck, so
twenty-two majors and sixteen courts stay one deck instead of thirty-eight separate drawings that
happen to be the same size.
"""
import math

from oracle_art import (AMBER, AQUA, BLUE, BLUE_D, BROWN, BROWN_D, CREAM, GOLD, GOLD_D, GOLD_L,
                        GREEN, GREEN_D, INK, LEAF, LILAC, ORANGE, RED, RED_D, ROSE, SILVER, SKY,
                        TAN, TEAL, VIOLET, VIOLET_D, WHITE, c)

SKIN = TAN
SKIN_D = BROWN
STONE = c(3, 3, 3)
BAY = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


# ---------------------------------------------------------------- the sixteen-bit toolkit

def _cube(col):
    v = col - 16
    return v // 36, (v // 6) % 6, v % 6


def _cl(v):
    return 0 if v < 0 else 5 if v > 5 else int(v)


def tone(col, k):
    """Step a colour along a light ramp. Blue moves at half the rate of the other two so a
    shadow cools and a highlight warms, but the shift is capped at the colour's own hue so
    that grey stays grey and blue stays blue: without that cap SILVER's shadow came out
    lilac and the Hermit went blue-haired. On GOLD this lands exactly on the deck's own
    GOLD_D and GOLD_L, which is the sign the ramp agrees with the rest of the art."""
    r, g, b = _cube(col)
    db = int(math.ceil(k * .55)) if k < 0 else int(k * .55)
    nr, ng, nb = _cl(r + k), _cl(g + k), _cl(b + db)
    if k < 0 and nb - max(nr, ng) > b - max(r, g):
        nb = _cl(max(nr, ng) + b - max(r, g))
    elif k > 0 and nb - min(nr, ng) < b - min(r, g):
        nb = _cl(min(nr, ng) + b - min(r, g))
    if (nr, ng, nb) == (r, g, b) or ((nr, ng, nb) == (0, 0, 0) and (r, g, b) != (0, 0, 0)):
        v = [r, g, b]                      # a colour already near the floor or the ceiling has
        for i in (2, 1, 0) if k < 0 else (0, 1, 2):     # no room for a whole step, so move one
            if (v[i] > 0) if k < 0 else (v[i] < 5):     # channel and keep the two tones apart
                v[i] += -1 if k < 0 else 1
                break
        nr, ng, nb = v
    return c(nr, ng, nb)


def mix(L, x, y, w, h, a, b, t=.5):
    """Two tones interleaved on an ordered-dither grid: depth without inventing a third
    colour, which is how a 16-bit sky or a satin robe was always done."""
    x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
    for j in range(h):
        for i in range(w):
            L.put(x + i, y + j, b if BAY[(y + j) % 4][(x + i) % 4] / 16. < t else a)


def blend(a, b, t):
    """A colour t of the way from a to b through the cube."""
    ra, ga, ba = _cube(a)
    rb, gb, bb = _cube(b)
    return c(_cl(round(ra + (rb - ra) * t)), _cl(round(ga + (gb - ga) * t)),
             _cl(round(ba + (bb - ba) * t)))


def ramp(L, x, y, w, h, top, bot, bands=0):
    """A vertical gradient in solid bands with the join between each pair dithered. A single
    50/50 dither run the whole height reads as a checkerboard at this size, which is an
    eight-bit look; banding with dithered joins is the sixteen-bit one."""
    x, y, w, h = int(round(x)), int(round(y)), int(round(w)), int(round(h))
    bands = bands or max(2, min(5, h // 4))
    for j in range(h):
        t = j / max(1, h - 1.)
        k = min(bands - 1, int(t * bands))
        f = t * bands - k
        a = blend(top, bot, k / max(1., bands - 1.))
        nxt = blend(top, bot, min(1., (k + 1) / max(1., bands - 1.)))
        for i in range(w):
            col = a
            if f > .66 and BAY[(y + j) % 4][(x + i) % 4] / 16. < (f - .66) / .34:
                col = nxt
            L.put(x + i, y + j, col)


def ball(L, x, y, r, col, k=1):
    """A sphere: shadow rim, body, lit crescent up-left, specular. Every round thing in the
    deck -- a head, a pommel, a fruit, a coin -- is built from this one gesture so they all
    catch the light from the same place."""
    L.disc(x, y, r, tone(col, -k))
    L.disc(x - r * .16, y - r * .16, r * .9, col)
    L.disc(x - r * .36, y - r * .36, r * .58, tone(col, k))
    if r >= 2.4:
        L.put(x - r * .45, y - r * .5, tone(col, k + 1))


def seam(L, x, y0, y1, a, b):
    """A one-pixel checkered join between two flats, down a column."""
    for j in range(int(round(y0)), int(round(y1)) + 1):
        L.put(x, j, b if (j + int(round(x))) % 2 else a)


def panel(L, x, ytop, ybot, wtop, wbot, col, k=1, folds=True):
    """A hanging cloth panel: shadow across the whole trapezoid, the base laid back over
    all but the right quarter, the lit fold down the left, and a dithered seam on each
    join. Flat-filling a robe is what made the old figures read as paper cut-outs."""
    def trap(l, r):
        return [(x - wtop + 2 * wtop * l, ytop), (x - wtop + 2 * wtop * r, ytop),
                (x - wbot + 2 * wbot * r, ybot), (x - wbot + 2 * wbot * l, ybot)]
    L.poly(trap(0, 1), tone(col, -k))
    L.poly(trap(0, .74), col)
    L.poly(trap(0, .3), tone(col, k))
    for j in range(int(round(ytop)), int(round(ybot)) + 1):
        t = (j - ytop) / max(1., ybot - ytop)
        w = wtop + (wbot - wtop) * t
        for frac, a, b in ((.3, tone(col, k), col), (.74, col, tone(col, -k))):
            seam(L, int(round(x - w + 2 * w * frac)), j, j, a, b)
    if folds and ybot - ytop > 7:                      # one crease, so the cloth has weight
        L.line(x + wtop * .1, ytop + 3, x + wbot * .1, ybot - 1, tone(col, -k))


def limb(L, x0, y0, x1, y1, col, w=2):
    """A limb with its underside stepped down, so an arm reads as a tube and not a stripe."""
    L.line(x0, y0, x1, y1, tone(col, -1), w + 1)
    L.line(x0, y0, x1, y1, col, w)


def _hair(L, x, hy, s, hair):
    """A cap that comes down past the ears, so the head has a silhouette rather than a hat.
    The mass is the base colour and only the crown is lifted -- dark hair stepped down any
    further just merges into the outline."""
    L.poly([(x - 3.4 * s, hy + 2.2 * s), (x - 3.6 * s, hy - 1.4 * s), (x - 2 * s, hy - 3.6 * s),
            (x + 2 * s, hy - 3.6 * s), (x + 3.6 * s, hy - 1.4 * s), (x + 3.4 * s, hy + 2.2 * s),
            (x + 2.6 * s, hy + 1.4 * s), (x + 2.7 * s, hy - .6 * s), (x - 2.7 * s, hy - .6 * s),
            (x - 2.6 * s, hy + 1.4 * s)], hair)
    L.poly([(x - 3.2 * s, hy - .8 * s), (x - 1.8 * s, hy - 3.4 * s), (x + .4 * s, hy - 3.4 * s),
            (x - .6 * s, hy - 2 * s), (x - 2.2 * s, hy - .6 * s)], tone(hair, 1))
    L.put(x + 3.1 * s, hy + .4 * s, tone(hair, -1))
    L.put(x + 3 * s, hy - 1.6 * s, tone(hair, -1))


def face(L, x, hy, s=1.0, skin=SKIN, eyes=INK, mouth=False):
    """Two dots and, when there is room, a line. A face this size says everything it is
    going to say in three pixels, so the shading around it has to do the rest."""
    L.ell(x, hy, 2.9 * s, 3.2 * s, tone(skin, -1))
    L.ell(x - .5 * s, hy - .4 * s, 2.5 * s, 2.8 * s, skin)
    L.ell(x - 1 * s, hy - 1.2 * s, 1.6 * s, 1.7 * s, tone(skin, 1))
    L.put(x - 1.2 * s, hy - .2 * s, eyes)
    L.put(x + 1.2 * s, hy - .2 * s, eyes)
    if mouth:
        L.put(x, hy + 1.7 * s, tone(skin, -2))


# ---------------------------------------------------------------- the shared body

ARMS = {                      # pose -> (elbow, hand) for the left arm, then for the right,
                              # as offsets from the shoulder line
    "stand":    ((-4.4, 4.4), (-5.2, 9.2),   (4.4, 4.4), (5.2, 9.2)),
    "hold":     ((-4.8, 4.2), (-2.2, 7.6),   (4.8, 4.2), (2.2, 7.6)),
    "out":      ((-5.4, 1.6), (-10.0, 1.0),  (5.4, 1.6), (10.0, 1.0)),
    "up":       ((-5.0, -.4), (-8.4, -5.6),  (5.0, -.4), (8.4, -5.6)),
    "one_up":   ((-4.6, -1.0), (-7.4, -6.6), (4.4, 4.4), (5.2, 9.2)),
    "right_up": ((-4.4, 4.4), (-5.2, 9.2),   (4.6, -1.0), (7.4, -6.6)),
    "bless":    ((-4.6, 4.4), (-3.0, 8.2),   (4.8, -.6), (6.2, -5.2)),
    "reach":    ((-5.2, 2.4), (-9.6, 4.6),   (4.4, 4.4), (5.2, 9.2)),
    "present":  ((-4.4, 4.4), (-5.2, 9.2),   (5.8, 2.0), (9.4, 2.6)),
    "sit":      ((-4.8, 3.4), (-7.6, 6.8),   (4.8, 3.4), (7.6, 6.8)),
    "throne":   ((-5.0, 3.2), (-8.2, 6.6),   (5.0, 3.2), (8.2, 6.6)),
}


def person(L, x=0, y=0, robe=VIOLET, trim=GOLD, hair=BROWN_D, pose="stand", s=1.0,
           skin=SKIN, head=True, feet=True, sleeve=None, hands=True):
    """A body standing (or sitting) on y, 26 pixels tall at s=1, head to body about one to
    four. Everything is shaded off a light from the upper left so the whole deck agrees
    about where the sun is; a figure lit from somewhere else is the fastest way to break a
    deck. Shoulders go down before the arms, or the arms disappear into the chest.

    Returns the head's centre y, which is what every card needs in order to put a crown, a
    halo, a hood or a helm on top of it."""
    sleeve = robe if sleeve is None else sleeve
    sit = pose in ("sit", "throne")
    hy = y - (18.5 if sit else 21.5) * s
    sy = hy + 5.0 * s                                   # the shoulder line
    wtop, wbot = 4.4 * s, (8.8 if sit else 6.8) * s
    if feet and not sit:                                # shoes first, so the hem laps them
        for fx in (-3.4, 1.0):
            L.rect(x + fx * s, y - .4 * s, 2.8 * s, 2.4 * s, tone(BROWN_D, 1))
            L.rect(x + fx * s, y + 1.2 * s, 2.8 * s, .9 * s, BROWN_D)
    panel(L, x, sy, y, wtop, wbot, robe)
    L.rect(x - wbot, y - 1.2 * s, 2 * wbot, 1.4 * s, tone(robe, -2))   # the hem, its own shade
    L.poly([(x - .9 * s, sy), (x + .9 * s, sy),                        # the robe's opening
            (x + 1.6 * s, y - 1.2 * s), (x - 1.6 * s, y - 1.2 * s)], tone(trim, -1))
    L.line(x - .9 * s, sy, x - 1.6 * s, y - 1.2 * s, trim)
    gw = wtop + (wbot - wtop) * .42                                    # the girdle, kept
    L.rect(x - gw, sy + 6.6 * s, 2 * gw, 1.6 * s, tone(trim, -1))      # inside the silhouette
    L.rect(x - gw, sy + 6.6 * s, 2 * gw, .8 * s, trim)
    L.ell(x, sy + 1 * s, 4.6 * s, 2.4 * s, robe)        # shoulders, rounded over the panel
    L.ell(x - 1.2 * s, sy, 2.8 * s, 1.5 * s, tone(robe, 1))
    L.ell(x + 3.2 * s, sy + 1.4 * s, 1.6 * s, 1.6 * s, tone(robe, -1))
    el, hl, er, hr = ARMS.get(pose, ARMS["stand"])
    for (ex, ey), (hx, hyy), side in ((el, hl, -1), (er, hr, 1)):
        limb(L, x + side * 3.6 * s, sy + 1 * s, x + ex * s, sy + ey * s, sleeve, 3)
        limb(L, x + ex * s, sy + ey * s, x + hx * s, sy + hyy * s, skin, 2)
        if hands:
            ball(L, x + hx * s, sy + hyy * s, 1.5 * s, skin)
    L.rect(x - 1.2 * s, hy + 2.2 * s, 2.4 * s, 2.6 * s, tone(skin, -1))          # the neck
    L.rect(x - 1.2 * s, hy + 2.2 * s, 1 * s, 2.6 * s, skin)
    if head:
        face(L, x, hy, s, skin)
        _hair(L, x, hy, s, hair)
    return hy


def crown(L, x, hy, col=GOLD, points=3, s=1.0, jewel=None):
    """A two-pixel band with single-pixel spikes standing clear of it. Anything thicker at
    this size stops being a crown and becomes a hat, which is what the old one was."""
    w = 3.8 * s
    for i in range(points):
        px = x - w + (2 * w) * (i + .5) / max(1, points - .0) + w / points
        px = x - w + (2 * w - 1) * i / max(1, points - 1)
        h = (4.4 if i == points // 2 and points % 2 else 3.4) * s
        L.line(px, hy - 3.6 * s, px, hy - 3.6 * s - h, tone(col, -1))
        L.put(px, hy - 3.6 * s - h, tone(col, 2))
    L.rect(x - w, hy - 4 * s, 2 * w, 2.2 * s, tone(col, -1))
    L.rect(x - w, hy - 4 * s, 2 * w, 1, col)
    L.put(x - w + 1, hy - 4 * s, tone(col, 2))
    L.put(x, hy - 2.8 * s, jewel or tone(col, 2))


def circle(L, x, y, r, col):
    """A thin circle that survives a small radius. ring() measures distance per pixel, which
    at r=3 fills a square; stepping round the angle instead keeps the curve."""
    n = max(8, int(r * 7))
    for k in range(n):
        a = 2 * math.pi * k / n
        L.put(x + r * math.cos(a), y + r * math.sin(a), col)


def tiara(L, x, hy, tiers=3, col=GOLD, s=1.0):
    """Stacked bands with a dark gap between each, which is the only way three tiers read on
    a six-pixel head. One solid dome is what the old triple crown came out as."""
    for k in range(tiers):
        w = (4.2 - k * .8) * s
        yy = hy - (4 + k * 3) * s
        L.rect(x - w, yy - 2 * s, 2 * w, 2 * s, tone(col, -1))
        L.rect(x - w, yy - 2 * s, 2 * w, 1, tone(col, 1))
        L.rect(x - w, yy, 2 * w, .9 * s, tone(col, -3))
    L.line(x, hy - (4 + tiers * 3) * s, x, hy - (6 + tiers * 3) * s, tone(col, 1))
    L.put(x, hy - (6.6 + tiers * 3) * s, CREAM)


def halo(L, x, y, r=7, col=GOLD):
    """A nimbus: a solid ring with a dithered bloom just inside it."""
    L.ring(x, y, r, 1, col)
    for a in range(0, 360, 12):
        rr = math.radians(a)
        if (a // 12) % 2 == 0:
            L.put(x + (r - 1.4) * math.cos(rr), y + (r - 1.4) * math.sin(rr), tone(col, 1))


def pillar(L, x, col=CREAM, top=-19, bot=18, w=3.4):
    """A column: lit down the left, shadowed down the right, with a capital and a base. The
    two pillars are the one piece of architecture the deck repeats, so they get real form."""
    L.rect(x - w, top, 2 * w, bot - top, tone(col, -1))
    L.rect(x - w, top, 1.5 * w, bot - top, col)
    L.rect(x - w, top, .8 * w, bot - top, tone(col, 1))
    seam(L, int(x + w * .5), top, bot, col, tone(col, -1))
    for (yy, hh) in ((top, 2.6), (bot - 2.6, 2.6)):
        L.rect(x - w - 1.2, yy, 2 * w + 2.4, hh, tone(GOLD_D, 1))
        L.rect(x - w - 1.2, yy, 2 * w + 2.4, 1, GOLD)
        L.rect(x - w - 1.2, yy + hh - 1, 2 * w + 2.4, 1, tone(GOLD_D, -1))


def throne(L, y=16, col=c(2, 1, 3), top=-20):
    """The seat back, drawn before the sitter. Panelled, studded and lit from the left."""
    ramp(L, -10, top, 20, y - top, tone(col, 1), tone(col, -1))
    L.rect(-10, top, 2, y - top, tone(col, 1))
    L.rect(8, top, 2, y - top, tone(col, -2))
    L.poly([(-10, top + 2), (0, top - 4), (10, top + 2)], tone(col, 1))
    L.poly([(-8, top + 2), (0, top - 2), (8, top + 2)], tone(col, -1))
    L.rect(-10, top + 2, 20, 1.4, GOLD_D)
    L.rect(-10, top + 2, 20, .8, GOLD)
    for yy in range(int(top) + 6, int(y) - 2, 6):       # studs down the frame
        for xx in (-9, 9):
            L.put(xx, yy, GOLD_L)
            L.put(xx, yy + 1, GOLD_D)


def throne_arms(L, y=16, col=c(2, 1, 3), finial=GOLD):
    """The arms of the seat, drawn after the sitter so they pass in front of the robe."""
    for sx in (-1, 1):
        L.rect(sx * 8.5 - 2, y - 7, 4, 7, tone(col, -1) if sx > 0 else col)
        L.rect(sx * 8.5 - 2, y - 7, 4, 1.4, tone(col, 1))
        ball(L, sx * 8.5, y - 8.4, 2, finial)


def rock(L, x, y, w, h, col=STONE):
    """A cut face of stone: banded strata, a lit top edge and chipped shadow. Flat grey is
    what made the Fool's clifftop look like a plinth."""
    ramp(L, x, y, w, h, tone(col, 1), tone(col, -2))
    L.rect(x, y, w, 1, tone(col, 2))
    for j in range(int(y) + 2, int(y + h), 3):
        for i in range(int(x), int(x + w), 2):
            L.put(i + (j % 3), j, tone(col, -2))
        L.put(x + ((j * 5) % max(1, int(w))), j - 1, tone(col, 1))


def mountains(L, y=10, col=c(2, 2, 3), snow=True):
    """A ridge in three tones with a lit western face and a snow cap. Two tones of the same
    lilac is not a mountain, it is a triangle."""
    L.poly([(-18, y + 8), (-9, y - 8), (-2, y + 2), (6, y - 11), (18, y + 8)], tone(col, -2))
    L.poly([(-18, y + 8), (-9, y - 8), (-6, y + 8)], col)
    L.poly([(-2, y + 2), (6, y - 11), (9, y + 8), (-1, y + 8)], col)
    L.line(-9, y - 8, -18, y + 8, tone(col, 1))
    L.line(6, y - 11, -2, y + 2, tone(col, 1))
    for i in range(-16, 17, 3):                                 # scree, caught in the dither
        L.put(i, y + 5 + (i % 3), tone(col, -3))
    if snow:
        L.poly([(-11.6, y - 4.6), (-9, y - 8), (-6.6, y - 4.6), (-9, y - 6)], CREAM)
        L.poly([(2.6, y - 7), (6, y - 11), (9.4, y - 6.6), (6, y - 8.6)], CREAM)


def water(L, y=8, col=TEAL, bot=22):
    """A still pool: a dithered fall-off into the distance and broken highlight lines."""
    ramp(L, -18, y, 36, bot - y, tone(col, 1), tone(col, -2))
    for k, yy in enumerate(range(int(y) + 1, int(bot), 3)):
        for i in range(-16 + (k % 2) * 3, 17, 7):
            L.line(i, yy, i + 2 + (k % 2), yy, tone(AQUA, 0 if k % 2 else 1))


def ground(L, y=16, col=GREEN_D, bot=23):
    """A band of earth under a figure that needs to be standing on something definite."""
    ramp(L, -18, y, 36, bot - y, tone(col, 1), tone(col, -1))
    for i in range(-16, 17, 4):
        L.put(i, y + 1, tone(col, 2))
        L.put(i + 2, y + 3, tone(col, -2))


# ---------------------------------------------------------------- the four suits

def suit_icon(L, suit, x, y, s=1.0):
    """The suit emblem as an object, not a glyph: the wand has bark and a leaf, the cup has
    a stem and a highlight, the sword has a fuller and a cross-guard, the pentacle is a
    struck coin with a pentagram cut into it."""
    if suit == "Wands":
        L.line(x + .8 * s, y + 8 * s, x + .8 * s, y - 6 * s, tone(BROWN, -2), max(2, int(2.4 * s)))
        L.line(x, y + 8 * s, x, y - 6.4 * s, BROWN, max(1, int(2 * s)))
        L.line(x - .7 * s, y + 8 * s, x - .7 * s, y - 6.4 * s, tone(BROWN, 1))
        for k in range(-4, 5, 2):                        # bark, cut across the grain
            L.put(x + .4 * s, y + k * 1.6 * s, tone(BROWN, -2))
        ball(L, x, y - 7.4 * s, 1.6 * s, tone(BROWN, 1))
        for dx, dy in ((-1, -1), (1, -1)):               # the two leaves it is still growing
            L.ell(x + dx * 2.6 * s, y + dy * 3.4 * s - 3 * s, 2.2 * s, 1.3 * s, GREEN)
            L.ell(x + dx * 2.8 * s, y + dy * 3.4 * s - 3.4 * s, 1.4 * s, .8 * s, LEAF)
    elif suit == "Cups":
        L.poly([(x - 4.4 * s, y - 4.6 * s), (x + 4.4 * s, y - 4.6 * s),
                (x + 2.6 * s, y + 1.6 * s), (x - 2.6 * s, y + 1.6 * s)], tone(GOLD, -1))
        L.poly([(x - 4.4 * s, y - 4.6 * s), (x + 1.4 * s, y - 4.6 * s),
                (x + .6 * s, y + 1.6 * s), (x - 2.6 * s, y + 1.6 * s)], GOLD)
        L.poly([(x - 3.8 * s, y - 4 * s), (x - 1.4 * s, y - 4 * s),
                (x - 1.8 * s, y - .4 * s), (x - 3 * s, y - .4 * s)], tone(GOLD, 2))
        L.rect(x - 4.6 * s, y - 5.2 * s, 9.2 * s, 1.4 * s, tone(GOLD, 1))    # the rim
        L.rect(x - 4.6 * s, y - 5.2 * s, 4.6 * s, .8 * s, CREAM)
        L.rect(x - .9 * s, y + 1.6 * s, 1.8 * s, 2.6 * s, tone(GOLD, -1))    # the stem
        L.rect(x - .9 * s, y + 1.6 * s, .8 * s, 2.6 * s, GOLD)
        L.ell(x, y + 4.6 * s, 3.2 * s, 1.3 * s, tone(GOLD, -1))              # the foot
        L.ell(x - .6 * s, y + 4.2 * s, 2.4 * s, .8 * s, GOLD)
    elif suit == "Swords":
        L.poly([(x - 1.8 * s, y - 7 * s), (x + 1.8 * s, y - 7 * s),
                (x + 1.8 * s, y + 4 * s), (x - 1.8 * s, y + 4 * s)], tone(SILVER, -1))
        L.poly([(x - 1.8 * s, y - 7 * s), (x + .2 * s, y - 7 * s),
                (x + .2 * s, y + 4 * s), (x - 1.8 * s, y + 4 * s)], SILVER)
        L.line(x - .6 * s, y - 6.6 * s, x - .6 * s, y + 3.6 * s, WHITE)      # the fuller
        L.poly([(x - 1.8 * s, y - 7 * s), (x + 1.8 * s, y - 7 * s), (x, y - 10.4 * s)], CREAM)
        L.poly([(x, y - 7 * s), (x + 1.8 * s, y - 7 * s), (x, y - 10.4 * s)], tone(SILVER, -1))
        L.rect(x - 4.6 * s, y + 4 * s, 9.2 * s, 2 * s, tone(GOLD, -1))       # the cross-guard
        L.rect(x - 4.6 * s, y + 4 * s, 9.2 * s, .9 * s, GOLD)
        L.rect(x - 1.2 * s, y + 6 * s, 2.4 * s, 3.4 * s, tone(BROWN, -1))    # the grip
        L.rect(x - 1.2 * s, y + 6 * s, 1 * s, 3.4 * s, BROWN)
        ball(L, x, y + 10 * s, 1.6 * s, GOLD)                                # the pommel
    else:
        ball(L, x, y, 6 * s, GOLD)                                           # a struck coin
        L.ring(x, y, 5.4 * s, 1, tone(GOLD, -2))
        pts = [(x + 4 * s * math.cos(math.radians(a)), y + 4 * s * math.sin(math.radians(a)))
               for a in range(-90, 270, 72)]
        for i in range(5):                                                   # the pentagram
            L.line(*pts[i], *pts[(i + 2) % 5], tone(GOLD, -2))
        for i in range(5):
            L.put(*pts[i], tone(GOLD, 2))


# ---------------------------------------------------------------- the majors

def sunburst(L, x, y, r, core=GOLD_L, ray=GOLD, step=30, reach=1.7):
    """A sun or a star: a shaded ball with rays stepped out from it. Used wherever a light
    source is the subject rather than the lighting."""
    for a in range(0, 360, step):
        rr = math.radians(a)
        L.line(x + r * .9 * math.cos(rr), y + r * .9 * math.sin(rr),
               x + r * reach * math.cos(rr), y + r * reach * math.sin(rr), ray)
    ball(L, x, y, r, core)


def rose(L, x, y, r=2.2, col=WHITE):
    """Five petals and a heart. The Fool's rose, the Death banner's, the Magician's bed."""
    for a in range(-90, 270, 72):
        rr = math.radians(a)
        L.disc(x + r * .62 * math.cos(rr), y + r * .62 * math.sin(rr), r * .55, col)
    L.disc(x, y, r * .5, tone(col, -1))
    L.put(x - r * .3, y - r * .4, tone(col, 1))


def orb(L, x, y, r, col=GOLD):
    """A globe with a band and a cross, for the hands that hold the world."""
    ball(L, x, y, r, col)
    L.ring(x, y, r * .95, 1, tone(col, -2))
    L.line(x - r, y, x + r, y, tone(col, -2))
    L.line(x, y - r * 1.9, x, y - r * .6, tone(col, 1))
    L.line(x - r * .6, y - r * 1.4, x + r * .6, y - r * 1.4, tone(col, 1))


# ---------------------------------------------------------------- the majors

def m_fool(L):
    """0. The white rose is in his left hand and the wand with its wallet is over his right
    shoulder -- the pair of details the old drawing had backwards. He looks up and away from
    the drop. The sun goes behind him on the left, where the deck's light already comes from."""
    sunburst(L, -12, -15, 4)
    rock(L, -18, 14, 21, 9, tone(BROWN, 1))                          # the clifftop he leaves
    L.poly([(3, 14), (7, 19), (7, 23), (3, 23)], tone(BROWN, -1))    # crumbling at the edge
    L.rect(-18, 13, 21, 2, GREEN_D)
    L.rect(-18, 13, 21, 1, tone(GREEN_D, 2))
    for x in range(-17, 4, 4):
        L.line(x, 13, x + 1, 10, LEAF)
    mix(L, 7, 17, 11, 6, c(1, 0, 1), INK, .75)                       # and nothing past it
    hy = person(L, -4, 13, robe=GOLD, trim=RED, hair=AMBER, pose="reach",
                sleeve=GREEN, s=.92, feet=False)
    L.line(0, hy + 4, 9, hy - 7, tone(BROWN, -1), 3)                 # the wand over his shoulder
    L.line(0, hy + 4, 9, hy - 7, BROWN, 2)
    L.poly([(7, hy - 13), (14, hy - 12), (15, hy - 6), (8, hy - 7)], tone(RED_D, 1))
    L.poly([(7, hy - 13), (11, hy - 12.4), (11, hy - 6.4), (8, hy - 7)], RED)   # the wallet
    L.rect(6, hy - 13.6, 9, 1.4, GOLD_D)
    rose(L, -14, hy + 6, 1.8, CREAM)                                 # the white rose
    L.ell(-12, 10.4, 2.8, 1.8, CREAM)                                # the little dog, bounding
    L.ell(-14.4, 8.8, 1.8, 1.6, tone(CREAM, 1))
    L.line(-9.6, 9.6, -8.4, 7.4, CREAM, 2)
    L.poly([(-15.8, 8), (-14.6, 6.6), (-14, 8.2)], tone(CREAM, -2))
    L.line(-13.6, 11.6, -13.6, 13, tone(CREAM, -2))
    L.line(-10.6, 11.6, -10.6, 13, tone(CREAM, -2))
    L.put(-15.2, 9, INK)


def m_magician(L):
    """I. One hand up with the double-ended wand and one pointing to the ground: the whole
    card is that gesture. He stands behind the table, so the table does his legs for him and
    all four suits get to be big enough to tell apart."""
    circle(L, -3.4, -16, 3, GOLD)                                    # the lemniscate
    circle(L, 3.4, -16, 3, GOLD)
    circle(L, -3.4, -16, 2, GOLD_L)
    circle(L, 3.4, -16, 2, GOLD_L)
    hy = person(L, 0, 14, robe=CREAM, trim=GOLD, hair=BROWN_D, pose="one_up",
                sleeve=CREAM, s=.95, feet=False)
    L.poly([(4, hy + 2), (9, hy + 1), (12, hy + 12), (5, hy + 13)], tone(RED, -1))  # red cloak
    L.poly([(4, hy + 2), (7, hy + 1.6), (9, hy + 12.4), (5, hy + 13)], RED)
    L.line(-8, hy - 7, -8, hy - 16, tone(GOLD, -1), 3)               # the double-ended wand
    L.line(-8, hy - 7, -8, hy - 16, GOLD_L, 2)
    ball(L, -8, hy - 16.4, 1.6, CREAM)
    ball(L, -8, hy - 6.6, 1.6, CREAM)
    L.rect(-15, 13, 30, 2.2, tone(BROWN, 2))                         # his table
    L.rect(-15, 13, 30, 1, CREAM)
    ramp(L, -14, 15.2, 28, 8, BROWN, tone(BROWN, -2))
    suit_icon(L, "Cups", -11, 8, .62)
    suit_icon(L, "Swords", -4, 7.5, .52)
    suit_icon(L, "Pentacles", 4, 8, .52)
    suit_icon(L, "Wands", 11, 7, .62)
    rose(L, -16, 20, 2.2, ROSE)                                      # roses below, lilies above
    rose(L, 16, 20, 2.2, ROSE)


def m_priestess(L):
    """II. The black pillar on the left and the white on the right with the pomegranate veil
    strung between them; the horned diadem; the TORA scroll held where it can be seen rather
    than hidden in her mantle, because at this size a hidden scroll is no scroll."""
    ramp(L, -11, -19, 22, 37, c(2, 0, 3), c(1, 0, 2))                # the veil between them
    for j in range(-17, 17, 6):                                      # pomegranates on the veil
        for i in range(-8, 9, 7):
            x = i + (3.5 if (j // 6) % 2 else 0)
            ball(L, x, j, 1.8, tone(ROSE, -1))
            L.put(x, j - 2.2, LEAF)
    pillar(L, -14, c(1, 1, 1), -20, 21, 2.6)
    pillar(L, 14, CREAM, -20, 21, 2.6)
    hy = person(L, 0, 18, robe=BLUE, trim=CREAM, hair=BROWN_D, pose="hold",
                sleeve=tone(BLUE, 1), s=.92, feet=False)
    L.ring(0, hy - 5, 3.6, 1.4, SILVER, 195, 345)                    # the horned diadem
    ball(L, 0, hy - 5, 1.4, CREAM)
    L.rect(-5, hy + 8, 10, 4.6, CREAM)                               # the TORA scroll
    L.rect(-5, hy + 8, 10, 1.2, WHITE)
    L.rect(-5, hy + 11.4, 10, 1.2, tone(CREAM, -2))
    ball(L, -5.6, hy + 10.2, 1.6, tone(CREAM, -1))
    ball(L, 5.6, hy + 10.2, 1.6, tone(CREAM, -1))
    for i in (-2, 0, 2):
        L.put(i, hy + 9.8, tone(BROWN, -1))
    L.ring(0, 21, 4.4, 1.6, SILVER, 200, 340)                        # the crescent at her feet


def m_empress(L):
    """III. The twelve-star diadem, the sceptre in her right hand (the viewer's left) and the
    heart shield with the sign of Venus on the other side. She is sitting in ripe wheat, which
    is the only background the card needs."""
    ramp(L, -18, 9, 36, 14, tone(AMBER, -1), tone(BROWN, -1))        # the field of wheat
    for x in range(-17, 18, 3):
        h = 6 + (x % 5)
        L.line(x, 20, x, 9 - h + 6, tone(AMBER, -1))
        L.line(x, 12 - (x % 3), x, 9 - h + 6, AMBER)
        L.put(x, 8 - h + 6, GOLD_L)
    hy = person(L, 0, 15, robe=ROSE, trim=CREAM, hair=AMBER, pose="sit",
                sleeve=tone(ROSE, 1), s=.95)
    for i in range(-2, 3):                                           # the diadem of twelve stars
        L.put(i * 2, hy - 4.6 - (0 if i % 2 else 1.2), GOLD_L)
        L.put(i * 2, hy - 3.6 - (0 if i % 2 else 1.2), GOLD_D)
    L.line(-11, hy + 8, -11, hy - 5, tone(GOLD, -1), 3)              # the sceptre, in her right
    L.line(-11, hy + 8, -11, hy - 5, GOLD, 2)
    orb(L, -11, hy - 7, 2.4, GOLD_L)
    L.poly([(8, hy + 5), (15, hy + 5), (15, hy + 11), (11.5, hy + 14), (8, hy + 11)],
           tone(CREAM, -2))                                          # the heart shield
    L.poly([(8, hy + 5), (11.5, hy + 5), (11.5, hy + 14), (8, hy + 11)], CREAM)
    circle(L, 11.5, hy + 8, 2, GREEN_D)
    L.line(11.5, hy + 10, 11.5, hy + 12.6, GREEN_D)
    L.line(10, hy + 11.4, 13, hy + 11.4, GREEN_D)


def m_emperor(L):
    """IV. The ankh sceptre in his right hand and the orb in his left, the way Waite has it.
    Rams' heads front the arms of the throne and his beard is white: at this size the beard
    does more than the armour would, so it gets the pixels."""
    throne(L, 20, tone(STONE, -1), -15)
    hy = person(L, 0, 17, robe=RED, trim=GOLD, hair=SILVER, pose="throne",
                sleeve=SILVER, s=.95)
    L.poly([(-2.8, hy + 2), (2.8, hy + 2), (2, hy + 6.4), (0, hy + 7.4), (-2, hy + 6.4)],
           tone(CREAM, -1))                                          # the long white beard
    L.poly([(-2.8, hy + 2), (0, hy + 2), (-.6, hy + 6.6), (-2, hy + 6.4)], CREAM)
    crown(L, 0, hy, GOLD, 3, jewel=RED)
    L.line(-10, hy + 9, -10, hy - 3, tone(GOLD, -1), 3)              # the ankh sceptre
    L.line(-10, hy + 9, -10, hy - 3, GOLD, 2)
    circle(L, -9.6, hy - 5, 2.2, GOLD_L)
    circle(L, -9.6, hy - 5, 2.2, GOLD_L)
    L.rect(-13, hy - 2.4, 7, 1.4, GOLD)
    L.rect(-13, hy - 2.4, 7, .8, GOLD_L)
    orb(L, 10, hy + 7, 2.6, GOLD)
    throne_arms(L, 20, tone(STONE, -1), tone(TAN, -1))
    for sx in (-1, 1):                                               # the rams at the arms
        L.poly([(sx * 8.5 - 2, 10.6), (sx * 8.5 + 2, 10.6), (sx * 8.5, 13.4)], tone(TAN, -2))
        L.put(sx * 8.5 - 1.4, 11.2, INK)
        L.put(sx * 8.5 + 1.4, 11.2, INK)
        L.put(sx * 8.5 - 2.4, 10, tone(TAN, 1))
        L.put(sx * 8.5 + 2.4, 10, tone(TAN, 1))


def m_hierophant(L):
    """V. Triple crown, two grey pillars, the right hand up in benediction and the triple-cross
    staff in the left. The two tonsured ministers kneel with the crossed keys between them;
    they are what tells you this is the Hierophant and not another king."""
    ramp(L, -11, -19, 22, 34, tone(STONE, -2), c(1, 1, 1))           # the hall behind him
    pillar(L, -14, STONE, -20, 15, 2.8)
    pillar(L, 14, STONE, -20, 15, 2.8)
    hy = person(L, 0, 14, robe=RED, trim=CREAM, hair=SILVER, pose="bless",
                sleeve=tone(RED, 1), s=.92)
    tiara(L, 0, hy, 3, GOLD, .8)
    L.line(-10, hy + 11, -10, hy - 10, tone(GOLD, -1), 3)            # the triple-cross staff
    L.line(-10, hy + 11, -10, hy - 10, GOLD, 2)
    for k, w in enumerate((1.6, 2.4, 3.2)):
        L.rect(-10 - w, hy - 9 + k * 3, 2 * w + 1, 1.2, GOLD_L)
    for sx in (-1, 1):                                               # the crossed keys
        L.line(-4 * sx, 21, 4 * sx, 15, tone(GOLD, -1), 2)
        L.line(-4 * sx, 21, 4 * sx, 15, GOLD)
        circle(L, -4.6 * sx, 21.4, 1.6, GOLD_L)
    for sx in (-1, 1):                                               # the two who kneel
        person(L, sx * 9.5, 24, robe=CREAM if sx < 0 else c(1, 1, 2), trim=GOLD_D,
               hair=tone(BROWN, -1), pose="hold", s=.56, feet=False)


def wings(L, x, y, span=9, drop=6, col=CREAM, up=False):
    """A pair of wings as three stepped feather banks each side. One flat triangle reads as
    a paper dart; the steps are what make it a wing."""
    for side in (-1, 1):
        for k, (dx, dy, t) in enumerate(((.42, .9, 0), (.74, .45, 1), (1.0, -.1, 2))):
            tip = y - drop * (1 - dy) if up else y + drop * dy
            L.poly([(x + side * 1.6, y - 1), (x + side * span * dx, tip),
                    (x + side * span * dx * .8, tip + 2.4), (x + side * 1.6, y + 2)],
                   tone(col, -1) if t == 1 else col if t == 0 else tone(col, -2))
        L.line(x + side * 1.6, y - 1, x + side * span, y - (drop if up else -drop) * .1, tone(col, 1))


def tree(L, x, ybase, h=12, trunk=BROWN, leaf=GREEN):
    """A trunk and three stepped canopy lobes, lit on the left like everything else."""
    L.line(x + .6, ybase, x + .6, ybase - h * .55, tone(trunk, -1), 3)
    L.line(x, ybase, x, ybase - h * .55, trunk, 2)
    for k, (dx, dy, r) in enumerate(((-2.2, .62, 3), (2.2, .68, 2.8), (0, .9, 3.4))):
        L.disc(x + dx, ybase - h * dy, r, tone(leaf, -1))
        L.disc(x + dx - .8, ybase - h * dy - .8, r * .74, leaf)
        L.disc(x + dx - 1.4, ybase - h * dy - 1.4, r * .4, tone(leaf, 1))


def cherub(L, x, y, kind, s=1.0):
    """One of the four living creatures, at the size a corner allows: a winged head with the
    one feature that names it. Four identical blobs told you nothing about which was which."""
    col = {"angel": CREAM, "eagle": tone(BROWN, 1), "lion": AMBER, "bull": TAN}[kind]
    for sx in (-1, 1):
        L.poly([(x + sx * s, y - s), (x + sx * 5 * s, y - 3 * s), (x + sx * 4.4 * s, y + 2.6 * s)],
               tone(col, -2) if sx > 0 else tone(col, -1))
        L.line(x + sx * s, y - s, x + sx * 5 * s, y - 3 * s, tone(col, 1))
    ball(L, x, y, 2.4 * s, col)
    if kind == "angel":
        L.poly([(x - 2.6 * s, y - 1.4 * s), (x - 1.6 * s, y - 3.4 * s),
                (x + 1.6 * s, y - 3.4 * s), (x + 2.6 * s, y - 1.4 * s)], AMBER)
    elif kind == "eagle":
        L.poly([(x - .6 * s, y + .4 * s), (x - 4 * s, y + 1.6 * s),
                (x - .6 * s, y + 2.4 * s)], GOLD)          # the hooked beak
    elif kind == "lion":
        for a in range(0, 360, 45):
            rr = math.radians(a)
            L.put(x + 3.2 * s * math.cos(rr), y + 3.2 * s * math.sin(rr), tone(ORANGE, -2))
    else:
        for sx in (-1, 1):
            L.line(x + sx * 1.8 * s, y - 2 * s, x + sx * 3.4 * s, y - 3.6 * s, CREAM)
    L.put(x - s, y - .4 * s, INK)
    L.put(x + s, y - .4 * s, INK)


def m_lovers(L):
    """VI. The angel above with the sun behind him, the woman on the left under the tree
    with the serpent in it, the man on the right under the tree that is on fire. She looks
    up at the angel and he looks at her, which is the only story the card tells."""
    sunburst(L, 0, -16, 3.6, GOLD_L, GOLD, 30, 2.0)
    wings(L, 0, -12, 11, 5, CREAM, up=True)
    ball(L, 0, -13.6, 2.4, SKIN)
    L.poly([(-2.4, -15), (2.4, -15), (1.8, -17), (-1.8, -17)], AMBER)
    L.put(-1, -13.8, INK)
    L.put(1, -13.8, INK)
    L.poly([(-6, 22), (0, 9), (6, 22)], tone(BROWN, -1))        # the peak between the two
    L.poly([(-6, 22), (0, 9), (1, 22)], tone(BROWN, 1))
    L.poly([(-2, 11), (0, 9), (2, 11), (0, 10)], CREAM)
    tree(L, -15, 23, 15, BROWN, GREEN_D)                        # her tree, with the serpent
    for k in range(5):
        L.put(-15 + (1.6 if k % 2 else -1.6), 21 - k * 2, LEAF)
    L.put(-13.6, 11.6, AMBER)
    tree(L, 15, 23, 15, BROWN, tone(GREEN_D, -1))               # his tree, in flames
    for k, col in enumerate((RED, ORANGE, GOLD_L)):
        L.poly([(12.4 + k * 1.2, 13 - k), (15, 7 - k * 1.6), (17.6 - k * 1.2, 13 - k)], col)
    person(L, -8, 23, robe=SKIN, trim=tone(SKIN, 1), hair=AMBER, pose="up", s=.74,
           skin=SKIN, feet=False)
    person(L, 8, 23, robe=SKIN, trim=tone(SKIN, 1), hair=BROWN_D, pose="reach", s=.78,
           skin=SKIN, feet=False)


def m_chariot(L):
    """VII. The canopy of stars over him, the city behind, and the two sphinxes -- one pale,
    one dark -- couchant in front of the car. He carries no reins; the wand is what steers.
    Everything is pushed up the card to leave the sphinxes room to be animals."""
    for x in range(-17, 18, 6):                                 # the city he is leaving
        ramp(L, x, 1 - (x % 4), 4, 8 + (x % 4), tone(TAN, -1), tone(TAN, -3))
        L.rect(x, 1 - (x % 4), 4, 1, TAN)
    ramp(L, -12, -20, 24, 11, c(1, 0, 3), c(2, 0, 4))           # the canopy of stars
    for i in range(-10, 11, 4):
        for j in (-17, -12):
            L.put(i + (2 if j == -12 else 0), j, GOLD_L)
    L.rect(-13, -20, 26, 1.6, GOLD)
    for sx in (-1, 1):                                          # its posts
        L.line(sx * 11.5, -18, sx * 11.5, 7, tone(GOLD, -1), 2)
        L.line(sx * 11.5, -18, sx * 11.5, 7, GOLD)
    hy = person(L, 0, 8, robe=SILVER, trim=GOLD, hair=BROWN_D, pose="hold",
                sleeve=tone(SILVER, -1), s=.82, feet=False)
    crown(L, 0, hy, GOLD, 3, s=.9, jewel=AQUA)
    for sx in (-1, 1):                                          # crescents at his shoulders
        L.ring(sx * 4.6, hy + 4.4, 1.8, 1, SILVER, 200, 340)
    L.line(7, hy + 8, 7, hy - 2, tone(GOLD, -1), 3)             # the wand that steers
    L.line(7, hy + 8, 7, hy - 2, GOLD_L, 2)
    ramp(L, -14, 8, 28, 7, tone(STONE, 1), tone(STONE, -2))     # the car
    L.rect(-14, 8, 28, 1.4, CREAM)
    circle(L, 0, 12, 2.6, GOLD)                                 # the winged disc on its front
    L.line(-6, 12, -3, 12, GOLD_L)
    L.line(3, 12, 6, 12, GOLD_L)
    for sx, col in ((-1, CREAM), (1, c(1, 1, 2))):              # the two sphinxes, couchant
        L.ell(sx * 8.5, 20.4, 6, 3, tone(col, -1))
        L.ell(sx * 8.5 - 1, 19.6, 5, 2.2, col)
        for fx in (3.4, 6.2):                                   # forepaws out in front
            L.rect(sx * 8.5 - sx * fx, 21.4, 2, 2.4, tone(col, -2))
        L.poly([(sx * 8.5 - 3.4, 18), (sx * 8.5 + 3.4, 18),
                (sx * 8.5 + 2.4, 14.4), (sx * 8.5 - 2.4, 14.4)], tone(col, -2))
        L.ell(sx * 8.5, 18.6, 3, 1.4, INK)                      # a gap, or head and body merge
        ball(L, sx * 8.5, 16.4, 2.4, col)
        L.poly([(sx * 8.5 - 2.6, 14.6), (sx * 8.5 - 1.2, 14.6), (sx * 8.5 - 1.9, 12.8)], col)
        L.poly([(sx * 8.5 + 2.6, 14.6), (sx * 8.5 + 1.2, 14.6), (sx * 8.5 + 1.9, 12.8)], col)
        L.put(sx * 8.5 - 1, 16.2, INK)
        L.put(sx * 8.5 + 1, 16.2, INK)
        L.put(sx * 8.5, 17.8, tone(col, -2))


def m_strength(L):
    """VIII. Her hands are on the lion's jaws, not near them, and the chain between them is
    roses. The lemniscate over her head is the same figure of eight the Magician has, which
    is the whole point of putting them in the same deck."""
    circle(L, -5.2, -15, 2.6, GOLD)                             # the lemniscate
    circle(L, .8, -15, 2.6, GOLD)
    L.ell(9, 18, 8.4, 4.4, tone(AMBER, -2))                     # the lion's body, behind
    L.ell(8, 17, 7, 3.2, tone(AMBER, -1))
    L.line(2, 16, 15, 14.6, tone(AMBER, 1))                     # a lit line along its back
    for fx in (2.5, 6):                                         # and two forelegs in front
        L.rect(fx, 18.6, 2.2, 4.4, tone(AMBER, -1))
        L.rect(fx, 18.6, 1, 4.4, AMBER)
        L.rect(fx - .4, 22.2, 3, 1.2, tone(BROWN, 1))
    L.line(16, 16, 17.4, 9, tone(AMBER, -2), 2)                 # its tail
    L.disc(17.4, 8, 1.8, tone(BROWN, 1))
    for a in range(0, 360, 30):                                 # the mane: darker than the face
        rr = math.radians(a)
        L.disc(9 + 5.6 * math.cos(rr), 7 + 5.6 * math.sin(rr), 2.2, tone(ORANGE, -2))
    for a in range(15, 375, 30):
        rr = math.radians(a)
        L.disc(9 + 4.8 * math.cos(rr) - .8, 7 + 4.8 * math.sin(rr) - .8, 1.6, ORANGE)
    for ex in (-3.4, 3.4):
        L.disc(9 + ex, 3.4, 1.5, tone(AMBER, -1))
        L.disc(9 + ex, 3.4, .8, tone(ROSE, -2))
    L.disc(9, 7, 4.4, tone(BROWN, -1))
    ball(L, 9, 7, 3.6, AMBER)
    L.put(7.4, 5.8, INK)
    L.put(10.6, 5.8, INK)
    L.poly([(7.8, 7.6), (10.2, 7.6), (9, 9.2)], tone(BROWN, -1))   # its mouth, being closed
    L.put(9, 7.6, tone(BROWN, -2))
    hy = person(L, -7, 21, robe=CREAM, trim=GOLD, hair=AMBER, pose="reach",
                sleeve=CREAM, s=.9, feet=False)
    for k in range(4):                                          # the chain of roses
        L.line(-6 + k * 3, hy + 8 - k * 1.4, -3 + k * 3, hy + 6.6 - k * 1.4, GREEN_D)
    for k in range(4):
        rose(L, -5.4 + k * 3, hy + 7.4 - k * 1.4, 1.2, tone(ROSE, -1))


def m_hermit(L):
    """IX. The lamp is up in his right hand with the six-pointed star inside it and the staff
    is in his left, and he is standing on the height rather than in front of it. The hood is
    what makes him the Hermit and not another grey robe, so it gets drawn deep."""
    mountains(L, 4, c(2, 2, 3))
    rock(L, -18, 18, 36, 5, tone(STONE, -1))
    hy = person(L, 2, 18, robe=c(2, 2, 2), trim=SILVER, hair=SILVER, pose="reach",
                sleeve=c(2, 2, 2), s=1.0, head=False, feet=False)
    L.poly([(-4.4, hy + 4), (-3.6, hy - 2.6), (0, hy - 5), (4, hy - 3.6), (5.4, hy + 3.4),
            (2, hy + 4.6)], tone(STONE, -1))                    # the deep hood
    L.poly([(-4.4, hy + 4), (-3.6, hy - 2.6), (-.4, hy - 4.6), (-1, hy + 4.4)], STONE)
    L.ell(1.4, hy + 1, 1.9, 2.2, c(1, 1, 1))                    # the shadow inside it
    L.put(.6, hy + .6, GOLD_L)
    L.put(2.2, hy + .6, GOLD_L)
    L.ell(1.4, hy + 4.4, 2.6, 2.4, tone(CREAM, -2))             # the beard below
    L.ell(1, hy + 4, 2.1, 1.9, CREAM)
    L.line(10, hy + 10, 10, hy - 6, tone(BROWN, -1), 3)         # the staff, in his left
    L.line(10, hy + 10, 10, hy - 6, BROWN, 2)
    L.poly([(-13, hy - 8), (-5, hy - 8), (-6, hy + 1), (-12, hy + 1)], tone(GOLD, -1))
    L.poly([(-12, hy - 7), (-6.4, hy - 7), (-7, hy), (-11.4, hy)], c(5, 5, 3))   # the lamp
    for up in (1, -1):                                          # the six-pointed star in it
        L.poly([(-9.2, hy - 3.6 - up * 2.6), (-11.4, hy - 3.6 + up * 1.4),
                (-7, hy - 3.6 + up * 1.4)], GOLD_L)
    L.put(-9.2, hy - 3.6, WHITE)
    L.rect(-13.4, hy - 9.4, 9, 1.6, GOLD)
    L.line(-9, hy - 9.4, -9, hy - 12.6, tone(GOLD, -1))
    L.rect(-13, hy + 1, 8, 1.6, tone(GOLD, -1))


def m_wheel(L):
    """X. The serpent goes down the left, the jackal-headed one comes up the right, the
    sphinx sits on top with its sword, and the four creatures read in the corners. The rim
    carries the letters; at this size they are marks, which is honest -- they are marks on
    the card too until you lean in."""
    L.ring(0, -1, 12, 2.4, tone(GOLD, -1))
    L.ring(0, -1, 11.4, 1.2, GOLD)
    L.ring(0, -1, 7, 1.4, tone(GOLD, -2))
    for a in range(0, 360, 45):
        rr = math.radians(a)
        L.line(2.4 * math.cos(rr), -1 + 2.4 * math.sin(rr),
               10 * math.cos(rr), -1 + 10 * math.sin(rr), tone(GOLD, -2))
    for k, a in enumerate(range(0, 360, 45)):                   # the letters on the rim
        rr = math.radians(a + 22)
        L.put(9.2 * math.cos(rr), -1 + 9.2 * math.sin(rr), CREAM if k % 2 else GOLD_L)
    ball(L, 0, -1, 2.4, GOLD_L)
    for k in range(7):                                          # Typhon, coming down the left
        L.put(-12.4 - (k % 2), -9 + k * 2.6, GREEN)
        L.put(-13 + (k % 2), -8 + k * 2.6, tone(GREEN, -1))
    L.poly([(-15, 8), (-11, 8), (-13, 11)], GREEN)
    L.put(-14, 8.6, AMBER)
    L.poly([(11, 9), (15, 9), (14.4, 2), (11.6, 2)], tone(BROWN, 1))   # and the jackal, rising
    L.poly([(11.6, 2), (14.4, 2), (15.4, -3), (10.6, -3)], tone(BROWN, 1))
    L.poly([(10.6, -3), (12, -7), (13, -2)], tone(BROWN, -1))
    L.poly([(15.4, -3), (14, -7), (13, -2)], tone(BROWN, -1))
    L.put(11.8, -1.6, AMBER)
    L.put(14.2, -1.6, AMBER)
    L.poly([(-6, -13), (6, -13), (4, -18), (-4, -18)], tone(TAN, -1))  # the sphinx on top
    ball(L, 0, -17, 2.6, TAN)
    L.put(-1.2, -17.4, INK)
    L.put(1.2, -17.4, INK)
    L.line(6, -14, 6, -20, SILVER, 2)
    for (x, y, kind) in ((-14, -16, "angel"), (14, -16, "eagle"),
                         (-14, 18, "bull"), (14, 18, "lion")):         # the four at the corners
        cherub(L, x, y, kind)


def m_justice(L):
    """XI. The sword is upright in her right hand and the scales hang from her left, and she
    sits between two pillars with the veil drawn behind her. The crown has a square jewel in
    it, which is the detail that separates her from the Empress at a glance."""
    pillar(L, -15, tone(STONE, 1), -20, 18, 2.4)
    pillar(L, 15, tone(STONE, 1), -20, 18, 2.4)
    ramp(L, -12, -18, 24, 32, c(2, 0, 3), c(1, 0, 2))           # the veil behind her
    hy = person(L, 0, 18, robe=RED, trim=GREEN_D, hair=AMBER, pose="hold",
                sleeve=tone(RED, 1), s=.92, feet=False)
    crown(L, 0, hy, GOLD, 3, jewel=AQUA)
    L.rect(-1.6, hy - 2.6, 3.2, 1.6, AQUA)
    L.line(-9, hy + 7, -9, hy - 10, tone(SILVER, -1), 3)        # the upright sword
    L.line(-9, hy + 7, -9, hy - 10, SILVER, 2)
    L.poly([(-10.4, hy - 10), (-7.6, hy - 10), (-9, hy - 13.4)], CREAM)
    L.rect(-12, hy + 6, 6.4, 1.8, GOLD)
    L.rect(-12, hy + 6, 6.4, .9, GOLD_L)
    L.line(6, hy + 6, 14, hy + 6, tone(GOLD, -1))               # and the scales
    L.line(10, hy + 2, 10, hy + 6, tone(GOLD, -1))
    ball(L, 10, hy + 1, 1.6, GOLD)
    for x in (6, 14):
        L.line(x, hy + 6, x, hy + 8, tone(GOLD, -2))
        L.ell(x, hy + 9, 2.4, 1.4, tone(GOLD, -1))
        L.ell(x - .4, hy + 8.6, 1.8, .9, GOLD_L)


def horse(L, x, y, s=1.0, col=CREAM, face=1, mane=None, rear=False):
    """A horse in profile, standing on y: barrel, chest, neck, wedge head, four legs, mane
    and tail. Death rides one, the Sun's child rides one and four knights ride one, so it is
    worth building once properly instead of four ellipses in a row."""
    mane = tone(col, -2) if mane is None else mane
    f = face
    for dx, dy, h in ((-5.2, 0, 8), (-3.0, .6, 8), (4.4, 0, 8), (6.4, .4, 7.6)):
        L.rect(x + f * dx - 1.1 * s, y - h * s + dy, 2.2 * s, h * s, tone(col, -2))
        L.rect(x + f * dx - 1.1 * s, y - h * s + dy, 1.1 * s, h * s, tone(col, -1))
        L.rect(x + f * dx - 1.3 * s, y - 1.2 * s + dy, 2.6 * s, 1.4 * s, tone(BROWN, -1))
    L.ell(x, y - 11 * s, 7.6 * s, 4.4 * s, tone(col, -1))                  # the barrel
    L.ell(x - f * .8 * s, y - 11.8 * s, 6.6 * s, 3.4 * s, col)
    L.ell(x - f * 2.6 * s, y - 13 * s, 3.6 * s, 1.8 * s, tone(col, 1))
    L.poly([(x + f * 4 * s, y - 14.4 * s), (x + f * 7.4 * s, y - 8.6 * s),   # chest and neck
            (x + f * 10.4 * s, y - 15.4 * s), (x + f * 9 * s, y - 19.4 * s),
            (x + f * 5.4 * s, y - 17.4 * s)], tone(col, -1))
    L.poly([(x + f * 4 * s, y - 14.4 * s), (x + f * 7.6 * s, y - 10.6 * s),
            (x + f * 9.6 * s, y - 16.6 * s), (x + f * 5.4 * s, y - 17.4 * s)], col)
    L.poly([(x + f * 8.4 * s, y - 19.6 * s), (x + f * 14.6 * s, y - 17.4 * s),  # the head
            (x + f * 14.8 * s, y - 14.6 * s), (x + f * 9.6 * s, y - 15.6 * s)], tone(col, -1))
    L.poly([(x + f * 8.4 * s, y - 19.6 * s), (x + f * 13.6 * s, y - 17.6 * s),
            (x + f * 13.4 * s, y - 16.4 * s), (x + f * 9.2 * s, y - 17 * s)], col)
    L.put(x + f * 10.6 * s, y - 17.8 * s, INK)
    L.poly([(x + f * 8 * s, y - 20 * s), (x + f * 9.4 * s, y - 23 * s),      # an ear
            (x + f * 9.8 * s, y - 19.6 * s)], tone(col, -1))
    for k in range(5):                                                       # the mane
        L.line(x + f * (5 + k * .9) * s, y - (17.6 + k * .6) * s,
               x + f * (3.6 + k * .9) * s, y - (20.4 + k * .7) * s, mane)
    for k in range(6):                                                       # and the tail
        L.line(x - f * 7.2 * s, y - (13 - k * .8) * s,
               x - f * (11 + k * .5) * s, y - (11 - k * 1.4) * s, mane)
    return y - 15 * s                       # where a rider's seat goes


def m_hanged(L):
    """XII. He hangs by one foot from a living tau cross, the free leg crossed behind the
    knee to make a four, hands out of sight behind his back, a nimbus round his head. Waite
    is firm that the face shows entrancement and not suffering, so he gets no grimace."""
    L.rect(-15, -20, 30, 3.4, tone(BROWN, 1))                   # the beam, still in leaf
    L.rect(-15, -20, 30, 1.2, tone(BROWN, 2))
    for sx in (-1, 1):
        L.rect(sx * 12 - 1.6, -16.6, 3.2, 8, tone(BROWN, -1))
        L.rect(sx * 12 - 1.6, -16.6, 1.4, 8, BROWN)
        for k in range(3):
            L.ell(sx * (14.6 - k * .6), -14 + k * 3.2, 2.2, 1.2, GREEN_D)
            L.ell(sx * (14.6 - k * .6), -14.4 + k * 3.2, 1.4, .8, LEAF)
    L.line(-1, -16.6, -1, -13, CREAM)                           # the rope
    L.rect(-3.4, -13.6, 5, 1.6, tone(CREAM, -2))                # round the bound ankle
    L.line(-2.2, -12, -2.2, -1, tone(c(2, 0, 2), -1), 3)        # the leg he hangs by
    L.line(-2.2, -12, -2.2, -1, c(3, 1, 3), 2)
    L.line(0, -2, 6.6, -7, tone(c(2, 0, 2), -1), 3)             # and the four, crossed behind
    L.line(0, -2, 6.6, -7, c(3, 1, 3), 2)
    L.line(6.6, -7, 3.4, -1.4, tone(c(2, 0, 2), -1), 3)
    L.line(6.6, -7, 3.4, -1.4, c(2, 0, 2), 2)
    panel(L, -1, -1, 10, 3.4, 5.4, BLUE)                        # the tunic, hanging down
    L.rect(-6.4, 9, 10.8, 1.4, tone(BLUE, -2))
    for sx in (-1, 1):                                          # arms behind his back
        L.line(-1 + sx * 3.4, 3, -1 + sx * 5.6, 8, tone(BLUE, -1), 2)
    L.rect(-2.2, 10, 2.6, 2.4, tone(SKIN, -1))
    halo(L, -1, 16, 6.6, GOLD_L)
    for a in range(0, 360, 20):
        rr = math.radians(a)
        L.put(-1 + 5.4 * math.cos(rr), 16 + 5.4 * math.sin(rr), GOLD)
    L.poly([(-4.6, 13.2), (2.6, 13.2), (3.4, 16.6), (-5.4, 16.6)], AMBER)     # hair, falling up
    face(L, -1, 16.4, 1.15, SKIN)


def m_death(L):
    """XIII. The skeleton rides in black armour under the black banner with the white Mystic
    Rose on it, and the sun comes up between two towers on the skyline behind. The king's
    crown in the dust is all there is room for of the four who fall."""
    for sx in (-1, 1):                                          # the two towers, and the sun
        ramp(L, sx * 13 - 2.6, -4, 5.2, 14, tone(STONE, -1), tone(STONE, -3))
        L.poly([(sx * 13 - 3.4, -4), (sx * 13 + 3.4, -4), (sx * 13, -8)], tone(STONE, -2))
    sunburst(L, 0, -2, 3.4, GOLD_L, GOLD, 45, 1.9)
    sy = horse(L, -1, 21, .82, CREAM)
    L.line(9, sy - 4, 9, -18, tone(BROWN, -1), 2)               # the staff of the black banner
    L.poly([(9, -18), (17, -16.4), (17, -7.4), (9, -9)], c(1, 0, 1))
    L.poly([(9, -18), (13, -17.2), (13, -8.2), (9, -9)], c(2, 0, 2))
    rose(L, 13, -13, 3, CREAM)                                  # the Mystic Rose, five petals
    hy = person(L, 1, sy + 3, robe=c(1, 0, 1), trim=tone(SILVER, -1), pose="hold",
                sleeve=tone(STONE, -1), s=.78, head=False, feet=False, hands=False)
    L.ell(1, hy, 3, 3.3, CREAM)                                 # the skull
    L.ell(.6, hy - .6, 2.6, 2.6, WHITE)
    L.disc(-.4, hy - .2, 1, INK)
    L.disc(2, hy - .2, 1, INK)
    L.rect(.2, hy + 1.8, 1.6, 1, INK)
    for i in range(-2, 3):
        L.put(1 + i * .9, hy + 3.2, INK if i % 2 else CREAM)
    L.poly([(-2.4, hy - 3.2), (4.4, hy - 3.2), (3.4, hy - 6.4), (-1.4, hy - 6.4)],
           tone(STONE, -1))                                      # the black helm
    L.rect(-2.6, hy - 3.6, 7.2, 1.2, STONE)
    for k, col in ((0, RED), (1, tone(RED, -1))):                # its plume
        L.line(1 + k, hy - 6.4, 1 + k, hy - 10.4, col)
    crown(L, -12, 22, GOLD, 3, .8)                               # the king's crown, in the dust


def m_temperance(L):
    """XIV. One foot on the land and one in the water, the sun disc on her forehead, the
    square and triangle on her breast, and the stream running from the upper cup to the
    lower. The path behind goes to the mountains with the crown of light over them."""
    water(L, 10, TEAL, 23)
    rock(L, -18, 9, 16, 14, tone(BROWN, 1))                     # the land, on her other side
    mountains(L, -3, c(2, 2, 3))
    sunburst(L, 2, -16, 2.4, GOLD_L, GOLD, 45, 2.2)
    for k in range(5):                                          # the path to the heights
        L.line(-2 + k * .6, 12 - k * 1.6, 2 - k * .6, 12 - k * 1.6, tone(AMBER, -1))
    hy = person(L, 0, 19, robe=CREAM, trim=GOLD, hair=AMBER, pose="hold",
                sleeve=CREAM, s=.95, feet=False)
    wings(L, 0, hy + 5, 13, 7, c(4, 2, 2))
    halo(L, 0, hy, 6, GOLD_L)
    L.put(0, hy - 3.6, GOLD_L)                                  # the sun disc on her forehead
    L.rect(-2.2, hy + 5.4, 4.4, 4, tone(CREAM, -2))             # the square and the triangle
    L.poly([(-1.8, hy + 8.6), (1.8, hy + 8.6), (0, hy + 5.8)], GOLD)
    for sx, yy in ((-1, 2), (1, 7)):                            # the two cups, and the stream
        L.poly([(sx * 8 - 3.4, hy + yy), (sx * 8 + 3.4, hy + yy),
                (sx * 8 + 2, hy + yy + 4.4), (sx * 8 - 2, hy + yy + 4.4)], tone(GOLD, -1))
        L.poly([(sx * 8 - 3.4, hy + yy), (sx * 8, hy + yy),
                (sx * 8 - .6, hy + yy + 4.4), (sx * 8 - 2, hy + yy + 4.4)], GOLD)
        L.rect(sx * 8 - 3.6, hy + yy - .8, 7.2, 1.2, GOLD_L)
    for k in range(9):
        L.put(-5.6 + k * 1.5, hy + 3.4 + k * .55, AQUA if k % 2 else WHITE)


def m_devil(L):
    """XV. The goat-headed one on his half cube with the reversed pentagram on his brow, the
    right hand up and the inverted torch down, and the two chained below him with horns of
    their own. The sky is shut: no stars get through on this card."""
    ramp(L, -18, -20, 36, 44, c(1, 0, 2), INK)
    ramp(L, -10, 13, 20, 10, tone(STONE, -1), c(1, 1, 1))       # the half cube
    L.rect(-10, 13, 20, 1.4, STONE)
    L.ring(0, 17, 2.2, 1.2, GOLD_D)
    for sx in (-1, 1):                                          # bat wings, behind him
        L.poly([(sx * 4, -6), (sx * 17, -12), (sx * 16, 0), (sx * 5, 1)], c(1, 0, 0))
        for k in range(3):
            L.line(sx * 5, -5, sx * (15 - k * 1.6), -9 + k * 4, tone(RED_D, 1))
        L.line(sx * 4, -6, sx * 17, -12, tone(RED, -1))
    hy = person(L, 0, 13, robe=c(2, 0, 1), trim=c(3, 1, 0), pose="bless",
                sleeve=c(2, 0, 1), s=.86, head=False, feet=False)
    L.ell(0, hy + .6, 4, 4.4, tone(TAN, -2))                    # the goat head
    L.ell(-.6, hy, 3.4, 3.8, tone(TAN, -1))
    L.poly([(-2.6, hy + 2.6), (2.6, hy + 2.6), (0, hy + 6)], tone(TAN, -2))  # its long muzzle
    L.poly([(-1.6, hy + 2.8), (1.6, hy + 2.8), (0, hy + 5)], tone(BROWN, -1))
    for sx in (-1, 1):                                          # the horns, and the long ears
        L.line(sx * 3.4, hy - 2.2, sx * 6.4, hy - 7, tone(CREAM, -2), 3)
        L.line(sx * 3.4, hy - 2.2, sx * 6.4, hy - 7, CREAM, 2)
        L.line(sx * 6.4, hy - 7, sx * 4, hy - 9.6, tone(CREAM, -1), 2)
        L.ell(sx * 3.4, hy + 1.8, 1.8, 1, tone(TAN, -2))
    L.put(-1.4, hy + .2, GOLD_L)
    L.put(1.4, hy + .2, GOLD_L)
    for k in range(5):                                          # the reversed pentagram
        aa = math.radians(90 + k * 72)
        bb = math.radians(90 + ((k + 2) % 5) * 72)
        L.line(1.7 * math.cos(aa), hy - 3.6 + 1.7 * math.sin(aa),
               1.7 * math.cos(bb), hy - 3.6 + 1.7 * math.sin(bb), WHITE)
    L.line(-8.4, hy + 4, -8.4, hy + 10, tone(BROWN, -1), 2)     # the inverted torch
    flame(L, -8.4, hy + 14, .7, (RED, ORANGE, AMBER))
    for sx in (-1, 1):                                          # the two who are chained
        person(L, sx * 14, 23, robe=tone(SKIN, -1), trim=SKIN, hair=tone(BROWN, -1),
               pose="stand", s=.6, skin=tone(SKIN, -1), feet=False, head=False)
        ball(L, sx * 14, 10.4, 2.2, tone(SKIN, -1))
        L.put(sx * 14 - 1, 10.2, INK)
        L.put(sx * 14 + 1, 10.2, INK)
        for hx in (-1.6, 1.6):                                  # with horns of their own
            L.line(sx * 14 + hx, 8.6, sx * 14 + hx * 1.5, 6.6, tone(CREAM, -2))
        for k in range(5):                                      # and the chain to the ring
            L.put(sx * (12.4 - k * 2.4), 13.4 + k * .9, GOLD_D)


def m_tower(L):
    """XVI. The bolt takes the crown off the top, which is the whole event of the card. Two
    figures go head first with the yods falling beside them. The crag under the tower is
    stepped two tones darker than the stone, or the tower has nothing to stand out from."""
    ramp(L, -18, -20, 36, 44, c(1, 0, 2), INK)
    L.poly([(-13, 23), (13, 23), (9, 11), (-9, 11)], c(1, 1, 1))             # the crag
    L.poly([(-13, 23), (-9, 11), (-4, 23)], tone(STONE, -3))
    ramp(L, -8, -7, 16, 19, tone(STONE, 1), tone(STONE, -2))                 # the tower
    L.rect(-8, -7, 3.4, 19, tone(STONE, 2))
    L.rect(4.6, -7, 3.4, 19, tone(STONE, -3))
    for j in range(-5, 12, 4):                                               # its courses
        L.line(-8, j, 8, j, tone(STONE, -2))
        L.put(-8 + ((j + 7) * 3) % 15, j + 2, tone(STONE, -2))
    for (wx, wy) in ((-4.4, 0), (1.4, 6)):                                   # its windows, alight
        L.rect(wx, wy, 3, 4, INK)
        L.poly([(wx, wy + 4), (wx + 3, wy + 4), (wx + 2.6, wy + 1), (wx + .4, wy + 1)], ORANGE)
        L.put(wx + 1, wy + 3, GOLD_L)
    L.rect(-9, -9, 18, 2, tone(STONE, -1))                                   # the parapet
    for i in range(-9, 9, 4):
        L.rect(i, -11, 2.4, 2, tone(STONE, -1))
    L.poly([(2, -16), (15, -13.4), (14.4, -10), (2.6, -12.6)], tone(GOLD, -1))   # the crown, off
    L.poly([(2, -16), (15, -13.4), (14.6, -14.8), (2.4, -17.2)], GOLD)
    for k in range(4):
        L.line(4 + k * 3.2, -16.4 - k * .6, 4.4 + k * 3.2, -19.4 - k * .6, GOLD_L)
    L.line(-17, -19, -9, -13, WHITE, 3)                                      # and the bolt
    L.line(-17, -19, -9, -13, GOLD_L, 2)
    L.line(-9, -13, -13, -8, WHITE, 3)
    L.line(-9, -13, -13, -8, GOLD_L, 2)
    for (x, y, f) in ((-13, 2, -1), (13, 7, 1)):                             # the two who fall
        L.poly([(x - 2.4, y - 4), (x + 2.4, y - 4), (x + 1.6 * f, y + 2.6),
                (x - 1.6 * f, y + 3.2)], tone(c(2, 0, 2), 1))                # tunic, above them
        L.line(x - 2.6, y - 3, x - 6 * f, y - 6, SKIN, 2)                    # arms, thrown up
        L.line(x + 2.6, y - 3, x + 5.4 * f, y - 7, SKIN, 2)
        ball(L, x, y + 5, 2.4, SKIN)                                         # head at the bottom
        L.put(x - 1, y + 4.6, INK)
        L.put(x + 1, y + 4.6, INK)
    for k in range(13):                                                      # the yods
        yx, yy = -16 + (k * 11) % 33, -12 + (k * 7) % 31
        L.put(yx, yy, GOLD_L)
        L.put(yx, yy + 1, GOLD)


def m_star(L):
    """XVII. Left knee on the land and right foot in the water, pouring from two ewers -- one
    into the pool and one onto the ground in five streams. The great eight-rayed star has
    seven smaller ones about it and the bird is in the tree on her right."""
    water(L, 12, BLUE_D, 23)
    rock(L, -18, 11, 13, 12, tone(GREEN_D, 1))
    sunburst(L, 0, -14, 3.6, WHITE, GOLD_L, 45, 2.4)
    for a in range(0, 360, 45):
        rr = math.radians(a + 22.5)
        L.line(0 + 4 * math.cos(rr), -14 + 4 * math.sin(rr),
               0 + 6.4 * math.cos(rr), -14 + 6.4 * math.sin(rr), GOLD)
    for (x, y) in ((-14, -17), (-8, -7), (8, -7), (14, -17), (-15, -6), (15, -5), (0, -22)):
        for a in range(0, 360, 90):                             # the seven lesser stars
            rr = math.radians(a)
            L.put(x + 2 * math.cos(rr), y + 2 * math.sin(rr), GOLD)
        ball(L, x, y, 1.4, GOLD_L)
    tree(L, 14, 14, 11, BROWN, GREEN_D)                         # the tree, with the bird in it
    L.ell(14.6, 4.6, 2, 1.2, CREAM)
    L.poly([(13, 4.2), (15.6, 3.4), (15.4, 5)], tone(CREAM, -1))
    L.put(12.4, 4, GOLD)
    L.ell(-9, 20, 5, 3, tone(SKIN, -1))                         # the knee she has on the land
    hy = person(L, -4, 20, robe=SKIN, trim=tone(SKIN, 1), hair=AMBER, pose="out",
                skin=SKIN, s=.8, feet=False)
    for cx, cy, d in ((-13, hy + 5, -1), (6, hy + 5, 1)):       # the two ewers, in her hands
        L.ell(cx, cy, 3, 2.6, tone(GOLD, -1))
        L.ell(cx - .8, cy - .8, 2.2, 1.8, GOLD)
        L.poly([(cx + d * 1.4, cy - 2.6), (cx + d * 3.6, cy - 1), (cx + d * 3.4, cy + .6),
                (cx + d * 1.4, cy - .6)], tone(GOLD, -2))       # the lip it pours from
    for k in range(7):                                          # one onto the land
        L.put(-16.4 + k * .4, hy + 6 + k * 1.3, AQUA if k % 2 else WHITE)
    for k in range(6):                                          # and one into the pool
        L.put(9.6 + k * .5, hy + 6 + k * 1.2, AQUA if k % 2 else WHITE)
    for k in range(5):
        L.line(-16 + k * 1.6, 20 - k * .6, -15 + k * 1.6, 18 - k * .6, AQUA)


def m_moon(L):
    """XVIII. The crescent sits inside the full disc with a face on it, the yods fall, the
    path runs between the two towers, the dog and the wolf give tongue and the crayfish is
    coming out of the pool. Everything on this card is on the way somewhere."""
    water(L, 15, BLUE_D, 23)
    for sx in (-1, 1):                                          # the two towers
        ramp(L, sx * 12 - 3, 0, 6, 16, tone(STONE, -1), tone(STONE, -3))
        L.poly([(sx * 12 - 3.8, 0), (sx * 12 + 3.8, 0), (sx * 12, -5)], tone(STONE, -2))
        L.rect(sx * 12 - 1.2, 5, 2.4, 3.4, INK)
        L.rect(sx * 12 - 1.2, 5.6, 2.4, 2.2, ORANGE)
    for k in range(6):                                          # the path between them
        w = 1 + k * .55
        L.rect(-w, 15 - k * 1.4, 2 * w, 1.4, tone(AMBER, -2) if k % 2 else tone(BROWN, 1))
    ball(L, 0, -12, 7.4, CREAM)                                 # the full disc
    for a2 in range(0, 360, 24):                                # its rays, long and short
        rr = math.radians(a2)
        L.line(0 + 8 * math.cos(rr), -12 + 8 * math.sin(rr),
               0 + (12.4 if a2 % 48 else 10.4) * math.cos(rr),
               -12 + (12.4 if a2 % 48 else 10.4) * math.sin(rr), GOLD_L)
    L.disc(3.2, -12.8, 5.6, c(2, 1, 4))                         # and the crescent, with a face
    L.put(-2.6, -13.4, INK)
    L.put(-2.6, -11, INK)
    L.poly([(-4.4, -10.2), (-3, -9.4), (-4.2, -9)], tone(BROWN, -1))
    for k in range(8):                                          # the yods coming down
        L.put(-11 + (k * 7) % 23, -4 + (k * 5) % 9, GOLD_L)
        L.put(-11 + (k * 7) % 23, -3 + (k * 5) % 9, GOLD)
    for sx, col in ((-1, tone(TAN, 1)), (1, tone(STONE, 1))):   # the dog and the wolf, baying
        L.ell(sx * 10, 20.4, 3.2, 2.6, tone(col, -1))           # haunches, sitting
        L.ell(sx * 10 - sx, 19.8, 2.4, 2, col)
        L.poly([(sx * 8.6, 21.6), (sx * 6.2, 14.6), (sx * 8.4, 13.8),       # chest and neck
                (sx * 11, 20.6)], col)
        L.poly([(sx * 8.6, 21.6), (sx * 6.2, 14.6), (sx * 7.4, 14.2), (sx * 9.6, 21)],
               tone(col, 1))
        L.poly([(sx * 7.6, 14.6), (sx * 8.8, 12), (sx * 5, 10.4), (sx * 4.4, 13)], col)
        L.poly([(sx * 8.8, 12), (sx * 9.8, 8.6), (sx * 6.6, 11)], tone(col, -1))   # the ear
        L.put(sx * 7, 12, INK)
        L.rect(sx * 7.6 - 1, 18.6, 2, 4, tone(col, -1))         # a foreleg
        L.line(sx * 12.8, 19.4, sx * 14.4, 15.6, tone(col, -2), 2)          # and the tail
    L.ell(0, 22, 3.4, 1.8, tone(RED, -1))                       # the crayfish, coming out
    L.ell(0, 21.4, 2.6, 1.2, RED)
    for sx in (-1, 1):
        L.line(sx * 2.4, 21.4, sx * 4.6, 19.6, tone(RED, -1))
        L.line(sx * 1.4, 20.4, sx * 2.2, 18.6, tone(RED, -1))
    L.put(-1, 20.6, INK)
    L.put(1, 20.6, INK)


def m_sun(L):
    """XIX. The child rides the white horse bareback under the great sun with the face, and
    carries the red banner. The wall of sunflowers is behind, which is what keeps the card
    from being a sun and a horse in an empty field."""
    ball(L, 0, -13, 7, GOLD_L)                                  # the sun, with a face
    for a2 in range(0, 360, 15):                                # straight rays and wavy
        rr = math.radians(a2)
        L.line(0 + 7.4 * math.cos(rr), -13 + 7.4 * math.sin(rr),
               0 + (12 if a2 % 30 else 10) * math.cos(rr),
               -13 + (12 if a2 % 30 else 10) * math.sin(rr), GOLD if a2 % 30 else AMBER)
    L.put(-2.4, -14, ORANGE)
    L.put(2.4, -14, ORANGE)
    L.poly([(-2.4, -10.6), (2.4, -10.6), (0, -9)], ORANGE)
    ramp(L, -18, 1, 36, 5, tone(STONE, -1), tone(STONE, -3))    # the grey wall
    L.rect(-18, 1, 36, 1, STONE)
    for x in range(-15, 16, 8):                                 # and the sunflowers over it
        L.line(x, 1, x, -3, GREEN_D)
        L.ell(x - 2, -1.6, 2, 1.2, LEAF)
        for a2 in range(0, 360, 45):
            rr = math.radians(a2)
            L.disc(x + 2.8 * math.cos(rr), -5 + 2.8 * math.sin(rr), 1.4, GOLD)
        ball(L, x, -5, 1.8, tone(BROWN, 1))
    sy = horse(L, 3, 23, .78, CREAM, face=-1)                   # facing left, to clear the flag
    hy = person(L, 1, sy + 2, robe=SKIN, trim=tone(SKIN, 1), hair=AMBER, pose="right_up",
                skin=SKIN, s=.56, feet=False)
    for a2 in range(190, 351, 32):                              # the wreath on his head
        rr = math.radians(a2)
        L.put(1 + 3.6 * math.cos(rr), hy + 3.6 * math.sin(rr), LEAF)
    L.line(8, sy + 2, 8, sy - 13, tone(BROWN, -1), 2)           # the red banner
    L.poly([(8, sy - 13), (16, sy - 11.6), (16, sy - 4.6), (8, sy - 6)], tone(RED, -1))
    L.poly([(8, sy - 13), (12, sy - 12.2), (12, sy - 5.2), (8, sy - 6)], RED)


def m_judgement(L):
    """XX. The angel leans out of the cloud with the trumpet and the cross banner, and the
    dead come up out of the grey coffins with their arms raised -- the man on the left, the
    woman on the right and the child between them with its back turned."""
    water(L, 12, c(1, 1, 3), 23)
    for k in range(3):                                          # the cloud he leans out of
        L.ell(-6 + k * 7, -16 + (k % 2) * 2, 6.4, 3.2, tone(SILVER, -3))
        L.ell(-7 + k * 7, -17 + (k % 2) * 2, 5, 2.2, tone(SILVER, -2))
    wings(L, -1, -13, 10, 5, CREAM, up=True)
    ball(L, -1, -15.4, 2.6, SKIN)
    L.poly([(-3.6, -16.6), (1.6, -16.6), (1, -19), (-3, -19)], AMBER)
    L.put(-2, -15.6, INK)
    L.put(0, -15.6, INK)
    L.poly([(2, -14), (14, -17.4), (14, -12.4), (2, -12)], tone(GOLD, -1))   # the trumpet
    L.poly([(2, -14), (9, -15.8), (9, -12.8), (2, -12)], GOLD)
    L.rect(13, -17.6, 2, 5.6, GOLD_L)
    L.line(7, -13.4, 7, -7.4, tone(CREAM, -2))                  # the banner on it
    L.poly([(7, -11.4), (14, -10.4), (14, -5.4), (7, -6.4)], CREAM)
    L.rect(9.4, -10.6, 1.8, 4.4, RED)
    L.rect(8, -9, 4.6, 1.6, RED)
    for sx, cx in ((-1, -12), (1, 12)):                         # the two grey coffins
        ramp(L, cx - 5, 15, 10, 8, tone(STONE, -1), tone(STONE, -3))
        L.rect(cx - 5, 15, 10, 1.2, STONE)
    ramp(L, -5, 18, 10, 5, tone(STONE, -1), tone(STONE, -3))
    person(L, -12, 17, robe=tone(SKIN, -1), trim=SKIN, hair=BROWN_D, pose="up",
           skin=SKIN, s=.62, feet=False)
    person(L, 12, 17, robe=tone(SKIN, -1), trim=SKIN, hair=AMBER, pose="up",
           skin=SKIN, s=.62, feet=False)
    hy = person(L, 0, 19, robe=tone(SKIN, -1), trim=SKIN, hair=BROWN_D, pose="up",
                skin=SKIN, s=.56, feet=False, head=False)
    ball(L, 0, hy, 2.2, tone(SKIN, -1))                         # the child, with its back turned
    L.poly([(-2.4, hy - 1), (2.4, hy - 1), (2, hy + 1.6), (-2, hy + 1.6)], BROWN_D)


def m_world(L):
    """XXI. She dances inside the laurel wreath with a wand in each hand and a scarf about
    her, and the four creatures hold the corners. The wreath is bound with red at the top and
    the bottom, which is the detail that stops it being a plain green ring."""
    for a2 in range(0, 360, 7):                                 # the wreath
        rr = math.radians(a2)
        x, y = 12.4 * math.cos(rr), -1 + 15.4 * math.sin(rr)
        L.disc(x, y, 2.2, tone(GREEN_D, -1))
        L.disc(x - .6, y - .6, 1.6, GREEN if (a2 // 7) % 3 else LEAF)
    for yy in (-16.8, 14.8):                                    # bound top and bottom with red
        L.rect(-3.4, yy, 6.8, 2.6, tone(RED, -1))
        L.rect(-3.4, yy, 6.8, 1, RED)
        L.poly([(-3.4, yy + .4), (-6.4, yy - 2), (-6, yy + 3)], RED)
        L.poly([(3.4, yy + .4), (6.4, yy - 2), (6, yy + 3)], tone(RED, -1))
    hy = person(L, 0, 14, robe=SKIN, trim=tone(SKIN, 1), hair=AMBER, pose="out",
                skin=SKIN, s=.86, feet=False)
    L.poly([(-5, hy + 3), (5, hy + 4), (7, hy + 13), (-3, hy + 12)], tone(VIOLET, -1))
    L.poly([(-5, hy + 3), (0, hy + 3.4), (1.4, hy + 12.6), (-3, hy + 12)], VIOLET)
    for sx in (-1, 1):                                          # a wand in each hand
        L.line(sx * 8.4, hy + 1, sx * 8.4, hy + 9, tone(BROWN, -2), 3)
        L.line(sx * 8.4, hy + 1, sx * 8.4, hy + 9, tone(BROWN, 1), 2)
        ball(L, sx * 8.4, hy - .4, 1.8, GOLD_L)
    for (x, y, kind) in ((-14, -17, "angel"), (14, -17, "eagle"),
                         (-14, 18, "lion"), (14, 18, "bull")):   # the four at the corners
        cherub(L, x, y, kind)


MAJORS = {
    "The Fool": m_fool, "The Magician": m_magician, "The High Priestess": m_priestess,
    "The Empress": m_empress, "The Emperor": m_emperor, "The Hierophant": m_hierophant,
    "The Lovers": m_lovers, "The Chariot": m_chariot, "Strength": m_strength,
    "The Hermit": m_hermit, "Wheel of Fortune": m_wheel, "Justice": m_justice,
    "The Hanged Man": m_hanged, "Death": m_death, "Temperance": m_temperance,
    "The Devil": m_devil, "The Tower": m_tower, "The Star": m_star, "The Moon": m_moon,
    "The Sun": m_sun, "Judgement": m_judgement, "The World": m_world,
}

# suit -> robe, mantle, seat, the horse under its knight, the crest on its throne
COURT = {
    "Wands":     (RED, ORANGE, c(2, 1, 0), tone(ORANGE, -1), "lion"),
    "Cups":      (BLUE, AQUA, c(0, 1, 3), CREAM, "fish"),
    "Swords":    (c(2, 2, 3), SKY, c(1, 1, 2), SILVER, "moth"),
    "Pentacles": (GREEN_D, LEAF, c(0, 2, 1), tone(BROWN, 1), "bull"),
}
ROBE = {k: v[0] for k, v in COURT.items()}       # art.py still asks for this by suit


def crest(L, x, y, kind, s=1.0):
    """The device on the back of a throne, or on a knight's shield. One per suit, so the four
    courts of a rank are told apart by something other than the colour of the cloth."""
    if kind == "lion":
        for a in range(0, 360, 45):
            rr = math.radians(a)
            L.disc(x + 3 * s * math.cos(rr), y + 3 * s * math.sin(rr), 1.4 * s, tone(ORANGE, -1))
        ball(L, x, y, 2.4 * s, AMBER)
        L.put(x - s, y - .4 * s, INK)
        L.put(x + s, y - .4 * s, INK)
    elif kind == "fish":
        L.ell(x, y, 4 * s, 2.2 * s, tone(AQUA, -1))
        L.ell(x - .8 * s, y - .6 * s, 3 * s, 1.4 * s, AQUA)
        L.poly([(x + 3.4 * s, y), (x + 6 * s, y - 2.4 * s), (x + 6 * s, y + 2.4 * s)],
               tone(AQUA, -2))
        L.put(x - 2.2 * s, y - .4 * s, INK)
    elif kind == "moth":
        for sx in (-1, 1):
            L.ell(x + sx * 3 * s, y - 1.4 * s, 2.8 * s, 2.4 * s, tone(LILAC, -1))
            L.ell(x + sx * 2.6 * s, y + 2 * s, 2 * s, 1.8 * s, tone(VIOLET, 1))
            L.put(x + sx * 3 * s, y - 1.4 * s, CREAM)
        L.rect(x - .6 * s, y - 3 * s, 1.2 * s, 6 * s, tone(BROWN, 1))
    else:
        L.poly([(x - 3.2 * s, y + 1 * s), (x + 3.2 * s, y + 1 * s), (x, y + 4.4 * s)],
               tone(TAN, -2))
        ball(L, x, y, 2.8 * s, TAN)
        for sx in (-1, 1):                                   # the horns of the bull
            L.line(x + sx * 2.4 * s, y - 1.8 * s, x + sx * 4.6 * s, y - 3.4 * s, CREAM, 2)
            L.line(x + sx * 4.6 * s, y - 3.4 * s, x + sx * 4.2 * s, y - 5 * s, CREAM)
        L.put(x - 1.2 * s, y - .4 * s, INK)
        L.put(x + 1.2 * s, y - .4 * s, INK)


def long_hair(L, x, hy, s, col):
    """Hair past the shoulders. The queens and the kings sit the same way and wear the same
    crown shape; the hair and the beard are what tell you which of the two you are holding."""
    L.poly([(x - 3.6 * s, hy - 1), (x - 5.4 * s, hy + 4 * s), (x - 4.6 * s, hy + 9 * s),
            (x - 2.8 * s, hy + 9 * s), (x - 2.8 * s, hy + 2 * s)], tone(col, -1))
    L.poly([(x + 3.6 * s, hy - 1), (x + 5.4 * s, hy + 4 * s), (x + 4.6 * s, hy + 9 * s),
            (x + 2.8 * s, hy + 9 * s), (x + 2.8 * s, hy + 2 * s)], tone(col, -2))
    L.line(x - 4.6 * s, hy + 1, x - 5.2 * s, hy + 7 * s, col)


def helm(L, x, hy, s, col=SILVER, plume=RED):
    """A closed helm with a slit and a plume swept back. The quickest way to say knight, as
    long as the plume lies back over the shoulder -- straight up it reads as a chimney."""
    L.poly([(x - 3.4 * s, hy + 3 * s), (x - 3.4 * s, hy - 1.8 * s), (x, hy - 4 * s),
            (x + 3.4 * s, hy - 1.8 * s), (x + 3.4 * s, hy + 3 * s)], tone(col, -1))
    L.poly([(x - 3.4 * s, hy + 3 * s), (x - 3.4 * s, hy - 1.8 * s), (x - .8, hy - 3.8 * s),
            (x - 1.2 * s, hy + 3 * s)], col)
    L.rect(x - 3.4 * s, hy - .4 * s, 6.8 * s, 1.4 * s, INK)
    L.rect(x - 3.4 * s, hy + 2 * s, 6.8 * s, 1, tone(col, -2))
    for k in range(3):                                       # the plume, swept back
        L.line(x - .6 * s + k * .8, hy - 4 * s, x - (5.4 + k) * s, hy - (7 - k) * s,
               plume if k < 2 else tone(plume, 1))
    L.line(x - 5.4 * s, hy - 7 * s, x - 8.4 * s, hy - 5.6 * s, tone(plume, -1))


def court(L, rank, suit):
    """A court card. One drawing with four ranks and four suits beats sixteen drawings that
    drift apart -- but the rank has to be legible before the suit is, so a page stands in the
    open, a knight is on a horse, and the two who sit are told apart by a beard and a braid
    rather than by the colour of their robes."""
    robe, cloak, seat, nag, device = COURT[suit]
    if rank == "Page":
        ground(L, 17, tone(seat, 1), 23)
        hy = person(L, -4, 20, robe=robe, trim=cloak, hair=AMBER, pose="present",
                    sleeve=cloak, s=.9)
        L.poly([(-8.4, hy - 2.6), (.4, hy - 2.6), (-1, hy - 6.4), (-6.6, hy - 6.4)],
               tone(cloak, -1))                              # a soft cap, not a crown
        L.poly([(-8.4, hy - 2.6), (-3, hy - 2.6), (-4.4, hy - 6.2), (-6.6, hy - 6.4)], cloak)
        L.rect(-8.8, hy - 3.4, 9.6, 1.4, tone(cloak, -2))
        L.put(1.4, hy - 4.4, tone(cloak, 1))
        suit_icon(L, suit, 10, hy + 6, .92)
    elif rank == "Knight":
        sy = horse(L, 0, 23, .94, nag, face=1)
        L.poly([(-6, sy - 6), (-1, sy - 7), (1, sy + 4), (-11, sy + 6)], tone(cloak, -2))
        L.poly([(-6, sy - 6), (-3.4, sy - 6.6), (-4.4, sy + 5), (-11, sy + 6)],
               tone(cloak, -1))                              # the cape, behind the saddle
        hy = person(L, -2, sy + 5, robe=tone(SILVER, -1), trim=cloak, pose="present",
                    sleeve=SILVER, s=.7, head=False, feet=False)
        helm(L, -2, hy, .88, SILVER, cloak)
        crest(L, -7, hy + 8.4, device, .54)                  # the device on his shield
        suit_icon(L, suit, 10, hy - 1, .74)                  # held clear of the horse's head
    else:
        throne(L, 23, tone(seat, -1), -18 if rank == "King" else -13)
        hy = person(L, 0, 20, robe=robe, trim=cloak, hair=SILVER if rank == "King" else AMBER,
                    pose="throne", sleeve=cloak, s=.95)
        crest(L, 0, -13 if rank == "King" else -8, device, .85)
        if rank == "King":
            L.poly([(-2.8, hy + 2), (2.8, hy + 2), (2, hy + 6.6), (0, hy + 7.6),
                    (-2, hy + 6.6)], tone(CREAM, -2))        # the beard
            L.poly([(-2.8, hy + 2), (0, hy + 2), (-.6, hy + 6.8), (-2, hy + 6.6)], CREAM)
            crown(L, 0, hy, GOLD, 3, jewel=cloak)
        else:
            long_hair(L, 0, hy, .95, AMBER)
            crown(L, 0, hy, GOLD_L, 5, s=.92, jewel=cloak)
        throne_arms(L, 23, tone(seat, -1), GOLD if rank == "King" else GOLD_L)
        suit_icon(L, suit, 10, hy + (4 if rank == "King" else 9), .8)


# A wand and a sword are twice as tall as they are wide and a cup and a coin are not, so the
# two shapes cannot share one arrangement. Tall suits go wide and shallow; squat suits keep
# the pattern a tarot reader expects to count.
TALL = {1: [1], 2: [2], 3: [3], 4: [4], 5: [5], 6: [3, 3], 7: [4, 3], 8: [4, 4],
        9: [5, 4], 10: [5, 5]}
WIDE = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [2, 1, 2], 6: [3, 3], 7: [3, 1, 3],
        8: [4, 4], 9: [3, 3, 3], 10: [3, 4, 3]}
NAT = {"Wands": (10, 17.5), "Cups": (9.5, 11.5), "Swords": (9.5, 22), "Pentacles": (12.5, 12.5)}


def _ace(L, suit):
    """The Ace is the emblem held out of a cloud, which is how Smith drew all four of them --
    and it is the one pip that gets to be big enough to show what the emblem is made of. The
    cloud is a cluster of lobes with a flat underside; one smooth blob reads as a glove."""
    for (cx, cy, r) in ((-15, 13, 4.4), (-11.4, 10.6, 4), (-7.6, 11.6, 3.4), (-12, 14.4, 3.6)):
        L.disc(cx, cy, r, tone(SILVER, -1))
        L.disc(cx - .8, cy - 1, r * .78, CREAM)
        L.put(cx - r * .5, cy - r * .6, WHITE)
    L.rect(-18, 15, 13, 2.4, tone(SILVER, -2))               # its flat underside
    limb(L, -9.4, 11.6, -4.2, 7.4, tone(CREAM, -2), 4)       # the sleeve out of it
    limb(L, -9.4, 11.6, -4.2, 7.4, CREAM, 3)
    limb(L, -5, 8.4, -1.6, 6.2, tone(SKIN, -1), 3)
    suit_icon(L, suit, 2, -2, 1.55)
    ball(L, -.6, 6, 2.6, SKIN)                               # the hand closed on it
    L.put(1.2, 4.8, tone(SKIN, -1))


def pips(L, n, suit):
    """The minor arcana: the suit counted out. The scale comes from the arrangement rather
    than a table of guesses, so a row of five swords and a row of three cups each end up
    filling their line with a gap left between them -- the old fixed scales had eights,
    nines and tens overlapping into one vertical smear."""
    if n == 1:
        return _ace(L, suit)
    rows = (TALL if suit in ("Wands", "Swords") else WIDE)[n]
    natw, nath = NAT[suit]
    gap = .82 if suit in ("Wands", "Swords") and max(rows) > 3 else .88
    s = min(31. / max(rows) / natw, 37. / len(rows) / nath) * gap
    s = min(s, 1.3)
    step_y = 37. / len(rows)
    y = -18 + step_y / 2
    for row in rows:
        step_x = 31. / row
        x = -15.5 + step_x / 2
        for _ in range(row):
            suit_icon(L, suit, x, y, s)
            x += step_x
        y += step_y


def draw(L, card):
    """Everything routes through here: a major by name, a court by rank, a pip by count."""
    import art
    if card in MAJORS:
        return MAJORS[card](L)
    rank, suit = art.split(card)
    if rank in ("Page", "Knight", "Queen", "King"):
        return court(L, rank, suit)
    n = {"Ace": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5, "Six": 6, "Seven": 7,
         "Eight": 8, "Nine": 9, "Ten": 10}.get(rank)
    if n and suit:
        return pips(L, n, suit)
    return None
