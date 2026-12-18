"""The stage for the animation redo: an environment, the redrawn Veyra (assets/veyra2), and the cards.

First scene, the shuffle: Veyra stands in one of her places with her palms up and the deck springs from
one hand to the other in an arc. Partway through, one card jumps the arc and lands face down on the table in
front of her; she slides it to the middle and stands it up facing you, face up, and its name comes up.

    python3 stage.py shuffle [environment] [outfit] [card]     -> stage_shuffle.mp4 (8 s, 1080x1920)
    python3 stage.py still   [environment] [outfit]            -> stage_still.png  (one frame, to look at)

environment: reading_room, cemetery, cemetery_photo, forest_clearing, stone_cavern, gothic_ruins
outfit: vest, coat, pinstripe, suit_tie

The fallen card is drawn by the caller in a real reading (it is the card that fell); here it defaults to
a random one. Nothing here touches the existing videos yet: this is the stage the redo is built on."""
import math
import random
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ENVS = HERE / "assets" / "environments"
ART = HERE / "assets" / "veyra2"
W, H, FPS = 1080, 1920, 30
FLOOR = 1830                    # where her feet stand
TALL = 1180                     # her height on screen
# palms in each outfit's shrug pose (sprite pixels), and the pointing hand in its point pose
PALMS = {"vest": ((52, 176), (408, 176)), "coat": ((52, 176), (408, 176)),
         "pinstripe": ((40, 176), (396, 176)), "suit_tie": ((50, 170), (430, 170))}


@lru_cache(None)
def environment(name):
    """The backdrop scaled to fill the frame's height (wide, so the camera can pan across it)."""
    im = Image.open(ENVS / f"{name}.jpg").convert("RGB")
    s = H / im.height
    return im.resize((max(W, round(im.width * s)), H), Image.LANCZOS)


def backdrop(name, t, dur):
    """The frame of the backdrop at time t: a slow drift across it, darkened toward the edges."""
    im = environment(name)
    span = im.width - W
    x = int(span * (0.5 + 0.06 * math.sin(t / max(dur, 1) * math.pi - math.pi / 2)))
    return im.crop((x, 0, x + W, H))


@lru_cache(None)
def _vignette():
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x - W / 2) / (W * 0.75)) ** 2 + ((y - H * 0.55) / (H * 0.62)) ** 2)
    return Image.fromarray((np.clip(1 - (d - 0.55) * 0.9, 0.45, 1) * 255).astype(np.uint8), "L")


@lru_cache(None)
def sprite(outfit, pose):
    """Her figure, scaled to her height on screen, plus the scale used (to place props on her hands)."""
    im = Image.open(ART / outfit / f"{pose}.png").convert("RGBA")
    s = TALL / im.height
    return im.resize((round(im.width * s), TALL), Image.LANCZOS), s


@lru_cache(None)
def card_back(scale=2):
    import tarot_art
    b = tarot_art.back_image()
    return b.resize((b.width * scale, b.height * scale), Image.NEAREST)


@lru_cache(None)
def card_face(name, scale=2):
    import tarot_art
    f = tarot_art.image(name)
    return f.resize((f.width * scale, f.height * scale), Image.NEAREST)


def _font(size):
    for f in ("DejaVuSans-Bold.ttf",):
        p = HERE / "assets" / f
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


@lru_cache(None)
def _legs_x(outfit, pose):
    """Where her legs are across the sprite (0..width), so poses line up by her body, not the canvas."""
    im, _ = sprite(outfit, pose)
    a = np.asarray(im)[int(im.height * 0.72):, :, 3] > 128
    cols = np.flatnonzero(a.any(0))
    return (cols[0] + cols[-1]) / 2 if cols.size else im.width / 2


@lru_cache(None)
def fingertip(outfit):
    """The tip of her pointing finger in the point pose (sprite pixels at screen scale): its leftmost point."""
    im, _ = sprite(outfit, "point")
    a = np.asarray(im)[: int(im.height * 0.45), :, 3] > 128
    cols = np.flatnonzero(a.any(0))
    x = cols[0]
    y = np.flatnonzero(a[:, x])[0]
    return x, y


def place(frame, im, cx, bottom, breath=0.0):
    """Paste her (or anything) centred on cx with its bottom on `bottom`; breath stretches her a touch."""
    if breath:
        im = im.resize((im.width, round(im.height * (1 + breath))), Image.LANCZOS)
    x, y = round(cx - im.width / 2), round(bottom - im.height)
    frame.paste(im, (x, y), im)
    return x, y


def shadow(frame, cx, w):
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).ellipse((cx - w / 2, FLOOR - 26, cx + w / 2, FLOOR + 22), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    frame.paste(Image.new("RGB", (W, H), (6, 4, 12)), (0, 0), sh)


def flipped(card, angle, flip):
    """A card turned `angle` degrees and squashed to |cos(flip)| across, for the turn-over."""
    w = max(2, round(card.width * abs(math.cos(flip))))
    c = card.resize((w, card.height), Image.NEAREST)
    return c.rotate(angle, expand=True, resample=Image.BICUBIC)


# ------------------------------------------------------------------------------------------------ the table
TOP_BACK, TOP_FRONT = 1300, 1415          # the tabletop's back and front edges (y)
BACK_X, FRONT_X = (150, 930), (36, 1044)  # its width at the back and at the front edge
CARD_STAND = 3                            # cards standing on the table, facing you, at 3x their pixel size


@lru_cache(None)
def table():
    """A reader's table in front of her: a purple velvet top with a gold edge, the cloth falling to the
    floor in folds, a gold trim band and a sigil. One RGBA layer, drawn once."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    top = [(BACK_X[0], TOP_BACK), (BACK_X[1], TOP_BACK), (FRONT_X[1], TOP_FRONT), (FRONT_X[0], TOP_FRONT)]
    d.polygon(top, fill=(74, 34, 92, 255))
    # light falls on the top from above: lighter at the back
    g = np.zeros((H, W), np.uint8)
    for y in range(TOP_BACK, TOP_FRONT):
        g[y] = int(60 * (TOP_FRONT - y) / (TOP_FRONT - TOP_BACK))
    shine = Image.new("RGBA", (W, H), (150, 110, 170, 0))
    shine.putalpha(Image.fromarray(g))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(top, fill=255)
    lay.paste(shine, (0, 0), Image.fromarray(np.minimum(np.asarray(mask), g)))
    # the cloth hanging from the front edge, in folds
    x = np.arange(W)
    fold = 0.5 + 0.5 * np.sin(x / 38.0) * np.sin(x / 151.0 + 1.3)
    rows = np.arange(TOP_FRONT, H)
    depth = ((rows - TOP_FRONT) / (H - TOP_FRONT))[:, None]
    shade = (0.55 + 0.35 * fold[None, :]) * (1 - 0.45 * depth)
    base = np.array([82, 36, 100])
    cloth = (base[None, None, :] * shade[..., None]).clip(0, 255).astype(np.uint8)
    alpha = np.zeros(cloth.shape[:2], np.uint8)
    alpha[:, FRONT_X[0]:FRONT_X[1]] = 255
    lay.paste(Image.fromarray(np.dstack([cloth, alpha]), "RGBA"), (0, TOP_FRONT))
    # gold: the edge of the top, a trim band on the cloth, and a sigil
    d.line([(FRONT_X[0], TOP_FRONT), (FRONT_X[1], TOP_FRONT)], fill=(214, 172, 86, 255), width=6)
    d.line([(BACK_X[0], TOP_BACK), (BACK_X[1], TOP_BACK)], fill=(150, 112, 60, 255), width=3)
    for y, w in ((TOP_FRONT + 26, 3), (TOP_FRONT + 40, 8), (TOP_FRONT + 54, 3)):
        d.line([(FRONT_X[0], y), (FRONT_X[1], y)], fill=(196, 152, 70, 255), width=w)
    sx, sy, r = W // 2, TOP_FRONT + 250, 120
    d.ellipse((sx - r, sy - r, sx + r, sy + r), outline=(196, 152, 70, 255), width=5)
    d.ellipse((sx - r + 18, sy - r + 18, sx + r - 18, sy + r - 18), outline=(196, 152, 70, 200), width=2)
    star = [(sx + (r - 24) * math.cos(math.pi / 2 + k * 4 * math.pi / 5),
             sy - (r - 24) * math.sin(math.pi / 2 + k * 4 * math.pi / 5)) for k in range(6)]
    d.line(star, fill=(214, 172, 86, 255), width=4)
    # a little texture so it reads as cloth, not a flat shape
    noise = (np.random.default_rng(7).normal(0, 7, (H, W, 1))).astype(np.int16)
    arr = np.asarray(lay).astype(np.int16)
    arr[..., :3] = (arr[..., :3] + noise).clip(0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def slots(n):
    """Where n cards stand along the table, facing you (x centres, evenly spaced, centred)."""
    w = 48 * CARD_STAND
    gap = min(40, (FRONT_X[1] - FRONT_X[0] - 60 - n * w) / max(1, n - 1)) if n > 1 else 0
    total = n * w + (n - 1) * gap
    return [W / 2 - total / 2 + w / 2 + i * (w + gap) for i in range(n)]


def stand_card(frame, card, cx, bottom, up=1.0, glow=0.0):
    """A card standing on the table facing you; up=0 is lying flat (a sliver), 1 is fully stood up."""
    h = max(4, round(card.height * (0.18 + 0.82 * up)))
    c = card.resize((card.width, h), Image.NEAREST)
    if glow:
        g = Image.new("RGBA", (c.width + 90, c.height + 90), (0, 0, 0, 0))
        ImageDraw.Draw(g).rounded_rectangle((22, 22, c.width + 68, c.height + 68), 30,
                                            fill=(255, 220, 140, int(110 * glow)))
        g = g.filter(ImageFilter.GaussianBlur(18))
        frame.paste(g, (round(cx - g.width / 2), round(bottom - c.height - 45)), g)
    sh = Image.new("RGBA", (c.width + 30, 24), (0, 0, 0, 0))   # its shadow on the cloth
    ImageDraw.Draw(sh).ellipse((0, 0, c.width + 30, 24), fill=(10, 4, 16, 120))
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    frame.paste(sh, (round(cx - sh.width / 2), round(bottom - 12)), sh)
    frame.paste(c, (round(cx - c.width / 2), round(bottom - c.height)), c)


def _ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def shuffle_frames(env="gothic_ruins", outfit="vest", fallen=None, dur=8.0, seed=None):
    """The shuffle: the deck springs palm to palm above the table, one card jumps out, tumbles and lands
    face down on the table; she reaches out, slides it to the middle and stands it up facing you, face up."""
    rng = random.Random(seed)
    if fallen is None:
        import cards
        fallen = rng.choice(list(getattr(cards, "DECK", [])) or ["The Moon"])
    shrug, s1 = sprite(outfit, "shrug")
    reach, _ = sprite(outfit, "gesture" if (ART / outfit / "gesture.png").exists() else "point")
    cx = W // 2
    left, right = PALMS.get(outfit, PALMS["vest"])
    sx0 = cx - _legs_x(outfit, "shrug")
    rpose = "gesture" if (ART / outfit / "gesture.png").exists() else "point"
    rx0 = cx - _legs_x(outfit, rpose)
    top = FLOOR - shrug.height
    L = (sx0 + left[0] * s1, top + left[1] * s1)
    R = (sx0 + right[0] * s1, top + right[1] * s1)
    back = card_back()
    face_big = card_face(fallen, CARD_STAND)
    back_big = card_back(CARD_STAND)
    n, flight, gap = 26, 0.55, 0.085
    start, jump = 0.6, 13
    t_jump = start + jump * gap
    t_land = t_jump + 1.25
    land = (cx - 270, TOP_BACK + 70)                 # face down on the table, off to one side
    spot = (slots(1)[0], TOP_FRONT - 8)              # where she stands it up: the middle, at the front
    t_slide, t_up = t_land + 0.45, t_land + 1.3      # she slides it over, then stands it up and turns it
    name_font = _font(64)
    tbl = table()
    for i in range(int(dur * FPS)):
        t = i / FPS
        frame = Image.composite(backdrop(env, t, dur), Image.new("RGB", (W, H), (4, 2, 10)), _vignette())
        reaching = t > t_land + 0.25
        breath = 0.006 * math.sin(t * 2 * math.pi / 3.6)
        im = reach if reaching else shrug
        place(frame, im, (rx0 if reaching else sx0) + im.width / 2, FLOOR, breath)
        frame.paste(tbl, (0, 0), tbl)
        # the deck springing palm to palm, sagging between her hands, above the table
        if not reaching:
            for k in range(n * 2):
                u = (t - (start + k * gap)) / flight
                if not 0 <= u <= 1 or k == jump:
                    continue
                a, b = (L, R) if (k // n) % 2 == 0 else (R, L)
                x = a[0] + (b[0] - a[0]) * u
                y = a[1] + (b[1] - a[1]) * u + math.sin(u * math.pi) * 150 - 20
                c = flipped(back, (0.5 - u) * 40 * (1 if a is L else -1), 0)
                frame.paste(c, (round(x - c.width / 2), round(y - c.height)), c)
            hold = L if ((t - start) / (n * gap)) % 2 < 1 else R
            frame.paste(back, (round(hold[0] - back.width / 2), round(hold[1] - back.height + 8)), back)
        else:                                         # the rest of the deck, squared, at her end of the table
            stand_card(frame, back_big, cx + 300, TOP_BACK + 60, up=0.0)
        # the card that jumps out
        if t_jump <= t < t_land:
            u = (t - t_jump) / (t_land - t_jump)
            sx, sy = (L[0] + R[0]) / 2, L[1] + 110
            x = sx + (land[0] - sx) * u
            y = sy - math.sin(u * math.pi) * 260 + (land[1] - sy) * u
            c = flipped(back, (1 - u) * 620, 0)
            c = c.resize((c.width, max(4, round(c.height * (1 - 0.7 * u * u)))), Image.NEAREST)  # flattening as it lands
            frame.paste(c, (round(x - c.width / 2), round(y - c.height / 2)), c)
        elif t >= t_land:
            v = _ease((t - t_slide) / 0.8)            # slide to the middle
            x = land[0] + (spot[0] - land[0]) * v
            y = land[1] + (spot[1] - land[1]) * v
            w = _ease((t - t_up) / 0.7)               # stand up and turn over: back, edge, face
            card = back_big if w < 0.5 else face_big
            turn = abs(math.cos(w * math.pi))
            card = card.resize((max(2, round(card.width * turn)), card.height), Image.NEAREST)
            scale = 0.66 + 0.34 * v
            card = card.resize((max(2, round(card.width * scale)), round(card.height * scale)), Image.NEAREST)
            stand_card(frame, card, x, y, up=w, glow=0.6 + 0.4 * math.sin(t * 4) if w >= 1 else 0)
        if t > t_up + 0.8:                            # its name
            al = min(1.0, (t - t_up - 0.8) / 0.4)
            d = ImageDraw.Draw(frame)
            tw = d.textlength(fallen.upper(), font=name_font)
            col = tuple(int(v * al + 10 * (1 - al)) for v in (255, 226, 160))
            d.text(((W - tw) / 2, 210), fallen.upper(), font=name_font, fill=col, stroke_width=4,
                   stroke_fill=(10, 6, 20))
        yield frame


def render(frames, out):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                          "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    for f in frames:
        p.stdin.write(f.convert("RGB").tobytes())
    p.stdin.close()
    p.wait()
    return out


if __name__ == "__main__":
    a = sys.argv[1:] or ["shuffle"]
    env = a[1] if len(a) > 1 else "gothic_ruins"
    outfit = a[2] if len(a) > 2 else "vest"
    card = a[3] if len(a) > 3 else None
    if a[0] == "still":
        f = list(shuffle_frames(env, outfit, card, dur=1.4))[-1]
        f.save("stage_still.png")
        print("stage_still.png")
    else:
        print(render(shuffle_frames(env, outfit, card), "stage_shuffle.mp4"))
