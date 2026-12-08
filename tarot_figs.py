"""The tarot figures, drawn the way the oracle emblems are drawn.

Each card's picture used to be a 16x16 grid of letters -- a blob with a crown for the Emperor, two
floating cups for the Two of Cups. The oracle deck instead draws its emblems with shapes around
(0, 0) and lets the card renderer outline and light them, which is why those read as pictures and
these read as placeholders.

So the same here. Every figure is a function taking the shifted layer L, drawing in roughly the
space from -17 to 17 across and -20 to 20 down, and the composition follows the card it is: the
Fool steps off his cliff, the Hermit holds his lamp, the Tower is struck. Fake 8-bit rather than
real 8-bit -- nothing here is limited to a hardware palette, it just keeps hard pixel edges.

A shared person() does the bodies, so twenty-two majors and sixteen courts stay one deck instead of
twenty-two separate drawings that happen to be the same size.
"""
import math

from oracle_art import (AMBER, AQUA, BLUE, BLUE_D, BROWN, BROWN_D, CREAM, GOLD, GOLD_D, GOLD_L,
                        GREEN, GREEN_D, INK, LEAF, LILAC, ORANGE, RED, RED_D, ROSE, SILVER, SKY,
                        TAN, TEAL, VIOLET, VIOLET_D, WHITE, c)

SKIN = TAN
SKIN_D = BROWN


# ---------------------------------------------------------------- the shared body

def person(L, x=0, y=0, robe=VIOLET, trim=GOLD, hair=BROWN_D, pose="stand", s=1.0,
           skin=SKIN, head=True):
    """A body, 20 pixels tall at s=1, standing on y. Poses change the arms and the hem, which is as
    much as a figure this size can say; the rest is told by what is around it."""
    def sc(v):
        return v * s
    hy = y - sc(16)
    if pose in ("sit", "throne"):
        hy = y - sc(14)
    # robe
    if pose in ("sit", "throne"):
        L.poly([(x - sc(4), hy + sc(4)), (x + sc(4), hy + sc(4)),
                (x + sc(9), y + sc(2)), (x - sc(9), y + sc(2))], robe)
    else:
        L.poly([(x - sc(4), hy + sc(4)), (x + sc(4), hy + sc(4)),
                (x + sc(7), y + sc(2)), (x - sc(7), y + sc(2))], robe)
    L.poly([(x - sc(1.5), hy + sc(4)), (x + sc(1.5), hy + sc(4)),
            (x + sc(2.5), y + sc(1)), (x - sc(2.5), y + sc(1))], trim)
    # arms
    if pose == "up":
        L.line(x - sc(3), hy + sc(6), x - sc(9), hy - sc(3), skin, 2)
        L.line(x + sc(3), hy + sc(6), x + sc(9), hy - sc(3), skin, 2)
    elif pose == "one_up":
        L.line(x - sc(3), hy + sc(6), x - sc(7), hy - sc(4), skin, 2)
        L.line(x + sc(3), hy + sc(6), x + sc(7), hy + sc(10), skin, 2)
    elif pose == "out":
        L.line(x - sc(3), hy + sc(6), x - sc(10), hy + sc(7), skin, 2)
        L.line(x + sc(3), hy + sc(6), x + sc(10), hy + sc(7), skin, 2)
    elif pose == "hold":
        L.line(x - sc(3), hy + sc(6), x - sc(8), hy + sc(2), skin, 2)
        L.line(x + sc(3), hy + sc(6), x + sc(8), hy + sc(2), skin, 2)
    elif pose in ("sit", "throne"):
        L.line(x - sc(4), hy + sc(6), x - sc(8), hy + sc(9), skin, 2)
        L.line(x + sc(4), hy + sc(6), x + sc(8), hy + sc(9), skin, 2)
    else:
        L.line(x - sc(3), hy + sc(6), x - sc(6), hy + sc(11), skin, 2)
        L.line(x + sc(3), hy + sc(6), x + sc(6), hy + sc(11), skin, 2)
    if head:
        L.disc(x, hy, sc(3.4), skin)
        L.poly([(x - sc(4), hy - sc(1)), (x - sc(3), hy - sc(4)), (x + sc(3), hy - sc(4)),
                (x + sc(4), hy - sc(1)), (x + sc(3), hy - sc(2)), (x - sc(3), hy - sc(2))], hair)
        L.put(x - sc(1.4), hy, INK)
        L.put(x + sc(1.4), hy, INK)
    return hy


def crown(L, x, hy, col=GOLD, points=3, s=1.0):
    pts = [(x - 4 * s, hy - 3 * s), (x + 4 * s, hy - 3 * s)]
    for i in range(points):
        px = x - 4 * s + (8 * s) * (i + .5) / points
        pts.append((px, hy - (7 if i == points // 2 else 6) * s))
    L.poly([pts[0], pts[1]] + sorted(pts[2:], key=lambda p: -p[0]), col)
    L.rect(x - 4 * s, hy - 4 * s, 8 * s, 2 * s, col)


def halo(L, x, y, r=7, col=GOLD):
    L.ring(x, y, r, 1, col)


def pillar(L, x, col=CREAM, top=-18, bot=16):
    L.rect(x - 3, top, 6, bot - top, col)
    L.rect(x - 4, top, 8, 2, GOLD_D)
    L.rect(x - 4, bot - 2, 8, 3, GOLD_D)


def throne(L, y=14, col=c(2, 1, 3)):
    L.rect(-9, y - 17, 18, 19, col)
    L.rect(-9, y - 17, 18, 2, GOLD_D)
    L.rect(-9, y - 17, 2, 19, GOLD_D)
    L.rect(7, y - 17, 2, 19, GOLD_D)
    L.poly([(-9, y - 17), (0, y - 22), (9, y - 17)], col)


def mountains(L, y=12, col=c(2, 2, 3)):
    L.poly([(-18, y), (-8, y - 9), (0, y), (8, y - 11), (18, y)], col)


def water(L, y=8, col=TEAL):
    L.rect(-17, y, 34, 12, col)
    for i in range(-16, 17, 5):
        L.line(i, y + 3, i + 3, y + 3, AQUA)
        L.line(i + 2, y + 7, i + 5, y + 7, AQUA)


def suit_icon(L, suit, x, y, s=1.0):
    if suit == "Wands":
        L.line(x, y + 7 * s, x, y - 7 * s, BROWN, max(1, int(2 * s)))
        L.disc(x, y - 7 * s, 2 * s, LEAF)
    elif suit == "Cups":
        L.poly([(x - 4 * s, y - 4 * s), (x + 4 * s, y - 4 * s), (x + 2 * s, y + 2 * s),
                (x - 2 * s, y + 2 * s)], GOLD)
        L.rect(x - 3 * s, y + 2 * s, 6 * s, 2 * s, GOLD_D)
        L.rect(x - 3 * s, y - 4 * s, 6 * s, 1 * s, GOLD_L)
    elif suit == "Swords":
        L.rect(x - 1 * s, y - 8 * s, 2 * s, 13 * s, SILVER)
        L.rect(x - 4 * s, y + 4 * s, 8 * s, 2 * s, GOLD)
        L.poly([(x - 1 * s, y - 8 * s), (x + 1 * s, y - 8 * s), (x, y - 11 * s)], WHITE)
    else:
        L.ring(x, y, 6 * s, max(1, int(1.6 * s)), GOLD)
        L.line(x - 4 * s, y, x + 4 * s, y, GOLD_D)
        L.line(x, y - 4 * s, x, y + 4 * s, GOLD_D)


# ---------------------------------------------------------------- the majors

def m_fool(L):
    L.poly([(-18, 20), (4, 20), (4, 12), (-18, 12)], c(2, 3, 1))     # the clifftop he is leaving
    L.poly([(4, 12), (8, 20), (4, 20)], c(1, 2, 0))
    hy = person(L, -2, 12, robe=GOLD, trim=RED, hair=AMBER, pose="one_up")
    L.line(5, hy - 1, 11, hy - 12, BROWN, 2)                         # the stick over his shoulder
    L.disc(12, hy - 14, 3, RED_D)                                    # and the bundle on the end
    L.line(10, hy - 13, 14, hy - 15, GOLD_D)
    L.disc(-11, 9, 2.4, WHITE)                                       # the little dog at his heel
    L.ell(-13, 11, 3, 2, WHITE)
    L.put(-10, 8, INK)
    L.disc(-12, -14, 5, GOLD_L)                                      # the sun he is not looking at


def m_magician(L):
    L.rect(-12, 6, 24, 3, BROWN)                                     # his table
    L.rect(-12, 9, 24, 7, BROWN_D)
    hy = person(L, 0, 6, robe=RED, trim=WHITE, pose="one_up")
    L.line(-8, hy - 12, -6, hy - 3, GOLD_L, 2)                       # one hand up, one down
    L.disc(-8, hy - 13, 2, WHITE)
    L.ring(0, hy - 11, 5, 1, GOLD, 200, 340)                         # the lemniscate over his head
    L.ring(0, hy - 11, 2, 1, GOLD_L)
    suit_icon(L, "Cups", -8, 3, .5)
    suit_icon(L, "Swords", -2, 2, .4)
    suit_icon(L, "Pentacles", 4, 3, .4)
    suit_icon(L, "Wands", 10, 3, .5)


def m_priestess(L):
    pillar(L, -12, CREAM)
    pillar(L, 12, c(1, 1, 2))
    L.rect(-9, -16, 18, 30, c(1, 0, 2))                              # the veil between them
    for y in range(-14, 13, 4):
        L.line(-8, y, 8, y, c(2, 1, 3))
    hy = person(L, 0, 12, robe=BLUE, trim=WHITE, hair=BROWN_D, pose="hold")
    L.ring(0, hy - 7, 4, 1, SILVER, 180, 360)                        # the crescent crown
    L.rect(-3, hy + 6, 6, 7, CREAM)                                  # the scroll on her lap
    L.ring(0, hy + 2, 2, 1, GOLD)


def m_empress(L):
    L.rect(-17, 10, 34, 8, GREEN_D)
    for x in range(-15, 16, 5):
        L.line(x, 10, x, 5, LEAF)
        L.disc(x, 4, 1.4, ROSE)
    hy = person(L, 0, 10, robe=ROSE, trim=GOLD, hair=AMBER, pose="sit")
    crown(L, 0, hy, GOLD, 5)
    L.ring(0, hy + 5, 3, 1, GOLD)
    L.disc(13, -12, 3, GOLD_L)


def m_emperor(L):
    throne(L, 14, c(3, 0, 0))
    hy = person(L, 0, 12, robe=RED_D, trim=GOLD, hair=SILVER, pose="throne")
    crown(L, 0, hy, GOLD, 3)
    for x in (-9, 9):                                                # the rams at the corners
        L.ring(x, -8, 2, 1, GOLD_D)
    L.rect(-1, hy + 2, 2, 9, GOLD)                                   # the sceptre
    L.ring(0, hy + 1, 2, 1, GOLD_L)


def m_hierophant(L):
    pillar(L, -13, c(2, 2, 2))
    pillar(L, 13, c(2, 2, 2))
    hy = person(L, 0, 10, robe=RED, trim=WHITE, pose="one_up")
    L.poly([(-4, hy - 3), (4, hy - 3), (3, hy - 10), (-3, hy - 10)], GOLD)   # the triple crown
    L.rect(-4, hy - 6, 8, 1, GOLD_L)
    L.rect(-4, hy - 9, 8, 1, GOLD_L)
    L.rect(-1, hy + 3, 2, 12, GOLD_D)                                # the staff
    L.line(-3, hy + 5, 3, hy + 5, GOLD)
    for x in (-6, 6):                                                # the two before him
        L.disc(x, 14, 2.2, CREAM)


def m_lovers(L):
    L.disc(0, -15, 4, GOLD_L)
    L.ring(0, -15, 7, 1, GOLD, 200, 340)
    person(L, -8, 14, robe=CREAM, hair=AMBER, pose="out", s=.85)
    person(L, 8, 14, robe=BLUE, hair=BROWN_D, pose="out", s=.85)
    L.line(-4, 2, 4, 2, ROSE, 2)
    L.disc(0, 1, 2, ROSE)


def m_chariot(L):
    L.rect(-12, 4, 24, 10, c(2, 2, 3))                               # the car
    L.rect(-12, 4, 24, 2, GOLD)
    L.ring(-9, 15, 4, 2, GOLD_D)
    L.ring(9, 15, 4, 2, GOLD_D)
    hy = person(L, 0, 4, robe=SILVER, trim=GOLD, pose="hold")
    crown(L, 0, hy, GOLD, 3)
    for x, col in ((-7, WHITE), (7, c(1, 1, 1))):                    # the two sphinxes
        L.ell(x, 10, 3, 2, col)
    for i in range(-10, 11, 4):
        L.put(i, -2, GOLD_L)


def m_strength(L):
    hy = person(L, -3, 14, robe=WHITE, trim=GOLD, hair=AMBER, pose="hold")
    L.ring(-3, hy - 10, 4, 1, GOLD, 200, 340)
    L.ell(7, 11, 8, 5, AMBER)                                        # the lion's body
    L.line(13, 13, 15, 7, AMBER)                                     # its tail
    for a in range(0, 360, 40):                                      # the mane, before the face
        L.disc(10 + 5.2 * math.cos(math.radians(a)), 4 + 5.2 * math.sin(math.radians(a)), 1.8, ORANGE)
    L.disc(10, 4, 4, AMBER)
    L.put(8.4, 3, INK)
    L.put(11.6, 3, INK)
    L.rect(9.4, 5.4, 2, 1, BROWN_D)                                  # and its open mouth
    L.rect(8.4, 6.4, 4, 1, c(2, 0, 0))
    L.line(2, 1, 7, 2, SKIN, 2)                                      # her hand on it


def m_hermit(L):
    mountains(L, 16, c(1, 1, 2))
    hy = person(L, 2, 14, robe=c(2, 2, 2), trim=SILVER, hair=SILVER, pose="hold")
    L.poly([(-2, hy - 4), (6, hy - 4), (4, hy - 9), (0, hy - 9)], c(2, 2, 2))   # the deep hood
    L.disc(2, hy - 1, 2.6, c(1, 1, 1))
    L.rect(9, hy + 1, 2, 14, BROWN)                                  # the staff
    L.rect(-11, hy - 2, 7, 7, GOLD_D)                                # the lamp
    L.disc(-7.5, hy + 1.5, 2.2, GOLD_L)
    L.disc(-7.5, hy + 1.5, 1, WHITE)
    L.line(-7.5, hy - 2, -7.5, hy - 6, GOLD_D)


def m_wheel(L):
    L.ring(0, -2, 13, 2, GOLD)
    L.ring(0, -2, 8, 1, GOLD_D)
    L.disc(0, -2, 3, GOLD_L)
    for a in range(0, 360, 45):
        r = math.radians(a)
        L.line(3 * math.cos(r), -2 + 3 * math.sin(r), 12 * math.cos(r), -2 + 12 * math.sin(r), GOLD_D)
    for (x, y) in ((-13, -15), (13, -15), (-13, 11), (13, 11)):
        L.disc(x, y, 2.4, CREAM)


def m_justice(L):
    throne(L, 14, c(2, 1, 2))
    hy = person(L, 0, 12, robe=RED, trim=GOLD, pose="throne")
    crown(L, 0, hy, GOLD, 3)
    L.rect(7, hy - 10, 2, 16, SILVER)                                # the sword, held upright
    L.poly([(7, hy - 10), (9, hy - 10), (8, hy - 15)], WHITE)
    L.rect(5, hy + 4, 6, 2, GOLD)
    L.line(-12, hy + 1, -4, hy + 1, GOLD_D)                          # and the scales, on the other
    L.line(-8, hy - 3, -8, hy + 1, GOLD_D)
    L.disc(-8, hy - 4, 1.4, GOLD)
    L.ell(-12, hy + 4, 2.4, 1.6, GOLD_L)
    L.ell(-4, hy + 4, 2.4, 1.6, GOLD_L)


def m_hanged(L):
    L.rect(-14, -18, 28, 3, BROWN)                                   # the gallows
    L.rect(-12, -15, 2, 6, BROWN_D)
    L.rect(10, -15, 2, 6, BROWN_D)
    L.line(0, -15, 0, -9, CREAM)
    hy = person(L, 0, 2, robe=BLUE, trim=RED, hair=AMBER, pose="hold", head=False)
    L.disc(0, 6, 3.4, SKIN)                                          # upside down: head at the foot
    L.poly([(-4, 5), (4, 5), (3, 8), (-3, 8)], AMBER)
    for a in range(0, 360, 45):
        L.put(5 * math.cos(math.radians(a)), 6 + 5 * math.sin(math.radians(a)), GOLD_L)
    L.line(-4, -6, 4, -2, SKIN, 2)


def m_death(L):
    mountains(L, 16, c(1, 1, 1))
    hy = person(L, 0, 14, robe=c(1, 1, 1), trim=SILVER, pose="hold", head=False)
    L.disc(0, hy, 3.4, CREAM)                                        # the skull
    L.put(-1.4, hy - .5, INK)
    L.put(1.4, hy - .5, INK)
    L.rect(-1, hy + 2, 2, 1, INK)
    L.line(9, hy - 8, 9, hy + 10, BROWN)                             # the scythe
    L.ring(9, hy - 8, 6, 1, SILVER, 180, 290)
    L.disc(-11, -12, 2.4, GOLD_L)                                    # the sun still rising


def m_temperance(L):
    water(L, 12, TEAL)
    hy = person(L, 0, 12, robe=WHITE, trim=GOLD, hair=AMBER, pose="hold")
    halo(L, 0, hy - 1, 6, GOLD_L)
    for x, d in ((-8, -1), (8, 1)):                                  # the two cups, pouring
        L.poly([(x - 3, hy + 1), (x + 3, hy + 1), (x + 2, hy + 5), (x - 2, hy + 5)], GOLD)
    for i in range(6):
        L.put(-5 + i * 2, hy + 3 + abs(i - 2.5), AQUA)
    L.poly([(-7, hy - 6), (-2, hy - 9), (-2, hy - 3)], WHITE)        # a wing
    L.poly([(7, hy - 6), (2, hy - 9), (2, hy - 3)], WHITE)


def m_devil(L):
    L.rect(-17, -20, 34, 40, c(1, 0, 1))
    hy = person(L, 0, 8, robe=c(2, 0, 1), trim=RED_D, hair=c(2, 0, 0), pose="one_up")
    L.poly([(-5, hy - 3), (-7, hy - 9), (-2, hy - 5)], CREAM)        # horns
    L.poly([(5, hy - 3), (7, hy - 9), (2, hy - 5)], CREAM)
    L.put(-1.4, hy, RED)
    L.put(1.4, hy, RED)
    for x in (-10, 10):                                              # the two chained below
        L.disc(x, 13, 2.4, SKIN_D)
        L.line(x, 15, 0, 12, GOLD_D)
    L.poly([(-13, hy + 2), (-6, hy - 2), (-6, hy + 6)], c(1, 0, 0))  # bat wings
    L.poly([(13, hy + 2), (6, hy - 2), (6, hy + 6)], c(1, 0, 0))


def m_tower(L):
    L.poly([(-8, 18), (8, 18), (6, -10), (-6, -10)], c(2, 2, 2))     # the tower
    L.poly([(-8, -10), (8, -10), (0, -16)], c(3, 1, 0))              # its crown, knocked off
    L.rect(-3, 0, 3, 5, INK)
    L.rect(1, 8, 3, 5, INK)
    L.line(-14, -20, -4, -12, GOLD_L, 2)                             # the lightning
    L.line(-4, -12, -8, -6, WHITE, 2)
    for (x, y) in ((-12, 6), (12, 2)):                               # the two falling
        L.disc(x, y, 2.2, CREAM)
        L.line(x, y + 2, x + 2, y + 6, CREAM, 2)
    for i in range(10):
        L.put(-14 + i * 3, -2 + (i % 3) * 5, GOLD)


def m_star(L):
    water(L, 12, BLUE_D)
    L.disc(0, -12, 3, WHITE)                                         # the great star
    for a in range(0, 360, 45):
        r = math.radians(a)
        L.line(0, -12, 7 * math.cos(r), -12 + 7 * math.sin(r), GOLD_L)
    for (x, y) in ((-13, -16), (13, -16), (-9, -5), (9, -5), (0, -20)):
        L.disc(x, y, 1.4, GOLD)
    hy = person(L, 0, 13, robe=AQUA, trim=WHITE, hair=AMBER, pose="hold")
    for x in (-7, 7):
        L.poly([(x - 2, hy + 2), (x + 2, hy + 2), (x + 1, hy + 6), (x - 1, hy + 6)], SILVER)
    for i in range(5):
        L.put(-6 + i, hy + 7 + i, AQUA)


def m_moon(L):
    water(L, 13, BLUE_D)
    L.disc(0, -11, 7, CREAM)                                         # the moon with a face
    L.disc(3, -12, 5.5, c(1, 1, 2))
    for a in range(0, 360, 30):
        L.put(10 * math.cos(math.radians(a)), -11 + 10 * math.sin(math.radians(a)), GOLD_L)
    for x in (-11, 11):                                              # the two towers
        L.rect(x - 3, -2, 6, 14, c(2, 2, 2))
        L.poly([(x - 3, -2), (x + 3, -2), (x, -7)], c(2, 2, 2))
    for x in (-5, 5):                                                # and the two dogs
        L.ell(x, 9, 3, 2, SILVER if x < 0 else c(2, 2, 1))
        L.disc(x + (2 if x > 0 else -2), 7, 1.6, SILVER if x < 0 else c(2, 2, 1))
    for i in range(6):
        L.put(-8 + i * 3, 15 + (i % 2), AQUA)


def m_sun(L):
    L.disc(0, -9, 8, GOLD_L)                                         # the sun
    for a in range(0, 360, 30):
        r = math.radians(a)
        L.line(9 * math.cos(r), -9 + 9 * math.sin(r), 14 * math.cos(r), -9 + 14 * math.sin(r), GOLD)
    L.disc(0, -9, 5, AMBER)
    L.put(-2, -10, ORANGE)
    L.put(2, -10, ORANGE)
    L.rect(-17, 10, 34, 8, GREEN_D)                                  # the wall of sunflowers
    for x in range(-14, 15, 7):
        L.disc(x, 8, 2.4, GOLD)
        L.line(x, 10, x, 14, LEAF)
    person(L, 0, 12, robe=CREAM, trim=GOLD, hair=AMBER, pose="up", s=.8)


def m_judgement(L):
    for a in range(-60, 61, 20):                                     # the trumpet's blast
        L.line(0, -16, 12 * math.sin(math.radians(a)), -16 + 12 * math.cos(math.radians(a)), GOLD_L)
    L.poly([(-12, -18), (-4, -16), (-4, -13), (-12, -14)], GOLD)
    L.disc(-13, -16, 2, GOLD_D)
    for x, col in ((-9, CREAM), (0, SKIN), (9, CREAM)):              # the risen, arms up
        person(L, x, 17, robe=col, trim=SILVER, pose="up", s=.7)
    L.rect(-17, 15, 34, 5, c(2, 2, 3))


def m_world(L):
    for a in range(0, 360, 6):                                       # the wreath
        r = math.radians(a)
        L.disc(13 * math.cos(r), -1 + 15 * math.sin(r), 1.6, GREEN if a % 24 else LEAF)
    L.ring(0, -1, 14, 1, GOLD_D)
    person(L, 0, 10, robe=VIOLET, trim=GOLD, hair=AMBER, pose="out", s=.8)
    for (x, y) in ((-13, -17), (13, -17), (-13, 15), (13, 15)):
        L.disc(x, y, 2.4, GOLD)


MAJORS = {
    "The Fool": m_fool, "The Magician": m_magician, "The High Priestess": m_priestess,
    "The Empress": m_empress, "The Emperor": m_emperor, "The Hierophant": m_hierophant,
    "The Lovers": m_lovers, "The Chariot": m_chariot, "Strength": m_strength,
    "The Hermit": m_hermit, "Wheel of Fortune": m_wheel, "Justice": m_justice,
    "The Hanged Man": m_hanged, "Death": m_death, "Temperance": m_temperance,
    "The Devil": m_devil, "The Tower": m_tower, "The Star": m_star, "The Moon": m_moon,
    "The Sun": m_sun, "Judgement": m_judgement, "The World": m_world,
}

ROBE = {"Wands": RED, "Cups": BLUE, "Swords": c(2, 2, 3), "Pentacles": GREEN_D}


def court(L, rank, suit):
    """A court card: the figure on or before a throne, holding the suit. One drawing with four
    costumes and four seats beats sixteen separate drawings that drift apart."""
    if rank in ("Queen", "King"):
        throne(L, 15, c(1, 1, 2) if suit != "Wands" else c(2, 1, 1))
    hy = person(L, -1, 13, robe=ROBE[suit], trim=GOLD,
                hair=AMBER if rank in ("Page", "Queen") else SILVER if rank == "King" else BROWN_D,
                pose="throne" if rank in ("Queen", "King") else "hold",
                s=.85 if rank == "Page" else 1.0)
    if rank == "King":
        crown(L, -1, hy, GOLD, 3)
    elif rank == "Queen":
        crown(L, -1, hy, GOLD_L, 5, s=.8)
    elif rank == "Knight":
        L.poly([(-5, hy - 3), (5, hy - 3), (4, hy - 7), (-4, hy - 7)], SILVER)
        L.poly([(-4, hy - 7), (4, hy - 7), (0, hy - 10)], RED_D)
        L.ell(0, 17, 9, 4, BROWN_D)
    else:
        L.poly([(-5, hy - 3), (5, hy - 3), (0, hy - 8)], ROBE[suit])
    suit_icon(L, suit, 10, hy + 2, .9)


def pips(L, n, suit):
    """The minor arcana: the suit, counted out, in the arrangement the deck uses."""
    rows = {1: [1], 2: [2], 3: [3], 4: [2, 2], 5: [2, 1, 2], 6: [3, 3], 7: [3, 1, 3],
            8: [2, 2, 2, 2], 9: [3, 3, 3], 10: [2, 3, 3, 2]}[n]
    s = .95 if n <= 3 else .72 if n <= 6 else .56
    step_y = 30 / max(1, len(rows))
    y = -14 + step_y / 2
    for row in rows:
        step_x = 26 / max(1, row)
        x = -13 + step_x / 2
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
