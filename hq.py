"""The high-quality look: the night scene, the header plate, and the archetype cards.

The palette is lifted from the reference reel rather than invented, so anything drawn here sits
beside Veyra's own artwork instead of fighting it. Every shape is drawn at the video's own
resolution with hard edges and no anti-aliasing -- a pixel scene with soft edges is just a soft
scene.

Any mode that makes a video can use this: scene(), header() and card() know nothing about tarot."""
import math, random
from PIL import Image, ImageDraw

NIGHT = (8, 14, 25)          # the sky at the top
NIGHT2 = (31, 27, 40)        # and at the horizon
PLUM = (76, 51, 98)
MAGENTA = (142, 54, 100)
WINE = (114, 24, 53)
STEEL = (64, 91, 119)
CREAM = (214, 195, 173)
GOLD = (255, 211, 107)
MINT = (120, 230, 200)
ICE = (176, 224, 255)
SNOW = (236, 240, 248)
LAMPS = ((255, 90, 120), (255, 200, 90), (120, 230, 160), (130, 180, 255), (220, 130, 255))


def _grad(d, w, h, top, bot, to=0.68):
    for y in range(int(h * to)):
        k = y / max(1, h * to)
        d.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - k) + bot[i] * k) for i in range(3)))


def scene(w, h, t, seed=11):
    """The snowy night she stands in: sky, stars, rigging, lights, ground, tree and presents."""
    img = Image.new("RGBA", (w, h), NIGHT + (255,))
    d = ImageDraw.Draw(img)
    _grad(d, w, h, NIGHT, NIGHT2)
    rng = random.Random(seed)
    for _ in range(70):                                     # stars, fixed so they never crawl
        x, y = rng.randrange(w), rng.randrange(int(h * 0.55))
        v = rng.randrange(70, 150)
        d.point((x, y), fill=(v, v, min(255, v + 60)))
    d.rectangle([0, int(h * 0.62), w, h], fill=(26, 30, 48))         # the ground
    d.rectangle([0, int(h * 0.62), w, int(h * 0.64)], fill=(44, 52, 76))
    for i in range(7):                                      # stage rigging, far back and dim
        x = int(w * (0.02 + i * 0.16))
        d.rectangle([x, int(h * 0.30), x + 3, int(h * 0.62)], fill=(38, 44, 62))
    d.rectangle([0, int(h * 0.295), w, int(h * 0.305)], fill=(38, 44, 62))
    tx, ty = int(w * 0.84), int(h * 0.62)                   # a tree in the corner
    for k in range(4):
        rad = int(w * (0.16 - k * 0.032))
        top = ty - int(h * (0.07 + k * 0.055))
        d.polygon([(tx - rad, top + int(h * 0.055)), (tx + rad, top + int(h * 0.055)), (tx, top)],
                  fill=(26, 74, 58))
    for i in range(10):
        rng2 = random.Random(seed * 7 + i)
        bx = tx - int(w * .11) + rng2.randrange(int(w * .22))
        by = ty - int(h * .21) + rng2.randrange(int(h * .18))
        c = LAMPS[i % len(LAMPS)]
        d.rectangle([bx, by, bx + 3, by + 3], fill=c)
    for i, (px, pw) in enumerate(((0.06, 0.09), (0.17, 0.07), (0.74, 0.08))):   # presents
        x0, pw = int(w * px), int(w * pw)
        y1 = int(h * 0.645)
        d.rectangle([x0, y1 - pw, x0 + pw, y1], fill=(96, 36, 62) if i % 2 else (40, 72, 96))
        d.rectangle([x0 + pw // 2 - 2, y1 - pw, x0 + pw // 2 + 1, y1], fill=GOLD)
        d.rectangle([x0, y1 - pw // 2 - 2, x0 + pw, y1 - pw // 2 + 1], fill=GOLD)
    swag = int(h * 0.035)                                   # a string of lights across the top
    for x in range(0, w, 3):
        y = int(swag + math.sin(x / w * math.pi * 2.2) * swag * 0.9)
        d.point((x, y), fill=(60, 70, 90))
    for i in range(14):
        x = int(w * (0.03 + i * 0.072))
        y = int(swag + math.sin(x / w * math.pi * 2.2) * swag * 0.9) + 4
        c = LAMPS[i % len(LAMPS)]
        k = 0.55 + 0.45 * math.sin(t * 2.4 + i * 0.9)       # they breathe, slightly out of step
        c = tuple(int(v * k) for v in c)
        d.rectangle([x - 2, y, x + 2, y + 5], fill=c)
    return img


def snow(img, t, n=90, seed=5):
    """Falling snow, drawn over whatever is already there."""
    d = ImageDraw.Draw(img)
    w, h = img.size
    rng = random.Random(seed)
    for i in range(n):
        sx, sp, sz = rng.randrange(w), rng.uniform(16, 52), rng.choice((1, 1, 2))
        y = int((rng.randrange(h) + t * sp) % h)
        x = int((sx + math.sin((y + i) / 40.0) * 9) % w)
        v = 200 if sz == 1 else 245
        d.rectangle([x, y, x + sz - 1, y + sz - 1], fill=(v, v, min(255, v + 10)))
    return img


def plate(d, box, fill, edge, radius=6, glow=None):
    x0, y0, x1, y1 = box
    if glow:
        for i in range(4, 0, -1):
            d.rounded_rectangle([x0 - i, y0 - i, x1 + i, y1 + i], radius=radius + i,
                                outline=tuple(int(c * (0.10 * i)) for c in glow))
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=edge, width=2)


def header(img, lines=("VEYRA'S", "HOLIDAY", "TIER REVIEW")):
    """The sign she presents under. A santa hat on the corner, because the reference has one and it
    is the detail that makes the plate read as festive rather than as a UI element."""
    w, h = img.size
    d = ImageDraw.Draw(img)
    bw, bh = int(w * 0.72), int(h * 0.125)
    x0, y0 = (w - bw) // 2, int(h * 0.045)
    plate(d, (x0, y0, x0 + bw, y0 + bh), (14, 20, 36), (96, 214, 230), 7, glow=(60, 180, 220))
    import veyra_promo as VP
    sizes = (max(1, bw // 150), max(2, bw // 62), max(1, bw // 150))
    cols = (ICE, (255, 150, 220), MINT)
    yy = y0 + 7
    for line, sc, col in zip(lines, sizes, cols):
        m = VP.text_mask(line, sc)
        VP.put_text(img, x0 + (bw - m.width) // 2, yy, line, col, sc, shadow=(6, 10, 22))
        yy += m.height + 4
    hx, hy = x0 - 6, y0 - 10                                 # the hat
    d.polygon([(hx, hy + 16), (hx + 30, hy + 16), (hx + 8, hy - 2)], fill=(198, 42, 60))
    d.rectangle([hx - 2, hy + 14, hx + 32, hy + 21], fill=SNOW)
    d.ellipse([hx + 2, hy - 8, hx + 14, hy + 2], fill=SNOW)
    return img


ICONS = {
    "cart": (["................", ".XX.............", ".XX.............", ".XX.............",
              ".XXXXXXXXXXXXX..", "..XXyyyyyyyyyX..", "..XXyyyyyyyyyX..", "...XXyyyyyyyX...",
              "...XXyyyyyyyX...", "....XXXXXXXXX...", "................", "....XX.....XX...",
              "...XXXX...XXXX..", "...XXXX...XXXX..", "....XX.....XX...", "................"],
             {"X": (255, 214, 92), "y": (255, 128, 64)}),
    "disc": ([".....XXXXXX.....", "...XXXXXXXXXX...", "..XXXXXXXXXXXX..", ".XXXXXXXXXXXXXX.",
              ".XXXXX.pp.XXXXX.", "XXXXX.pppp.XXXXX", "XXXX..pppp..XXXX", "XXXX...pp...XXXX",
              "XXXX........XXXX", "XXXXX......XXXXX", ".XXXXXXXXXXXXXX.", ".XXXXXXXXXXXXXX.",
              "..XXXXXXXXXXXX..", "...XXXXXXXXXX...", ".....XXXXXX.....", "................"],
             {"X": (46, 38, 70), "p": (236, 120, 220)}),
    "gift": ([".......XX.......", "..ww...XX...ww..", "...ww..XX..ww...", "....wwwXXwww....",
              "..GGGGGGGGGGGG..", "..GGGGGXXGGGGG..", "..GGGGGXXGGGGG..", "................",
              ".GGGGGGGGGGGGGG.", ".GGGGGGXXGGGGGG.", ".GGGGGGXXGGGGGG.", ".GGGGGGXXGGGGGG.",
              ".GGGGGGXXGGGGGG.", ".GGGGGGXXGGGGGG.", ".GGGGGGGGGGGGGG.", "................"],
             {"G": (74, 196, 142), "X": (255, 214, 92), "w": (120, 240, 200)}),
    "chef": ("....wwwwwwww....,..wwwwwwwwwwww..,.wwwwwwwwwwwwww.,wwwwwwwwwwwwwwww,"
             "wwwwwwwwwwwwwwww,.wwwwwwwwwwwwww.,..wwwwwwwwwwww..,...wwwwwwwwww...,"
             "...wwwwwwwwww...,................,...rrrrrrrrrr...,..rrrrrrrrrrrr..,"
             ".rrrrrrrrrrrrrr.,.rrrrrrrrrrrrrr.,..rrrrrrrrrrrr..,....rrrrrrrr....").split(","),
    "mug": ("................,...bbbbbbbbb....,..bbbbbbbbbbb...,..bbbbbbbbbbb.ww,"
            "..bbbbbbbbbbb.ww,..bbbbbbbbbbbww.,..bbbbbbbbbbbww.,..bbbbbbbbbbbww.,"
            "..bbbbbbbbbbb.ww,..bbbbbbbbbbb.ww,...bbbbbbbbb.ww.,....bbbbbbb.....,"
            "................,.....ssssss.....,....ssssssss....,................").split(","),
}
ICON_COLS = {"w": (240, 244, 250), "r": (220, 80, 70), "b": (150, 196, 236),
             "s": (120, 150, 190), "G": (74, 196, 142), "X": (255, 214, 92), "p": (236, 120, 220)}


def icon(d, name, x, y, s=4):
    art = ICONS.get(name)
    if art is None:
        return
    rows, cols = (art, ICON_COLS) if isinstance(art, list) else (art[0], {**ICON_COLS, **art[1]})
    if isinstance(art, tuple):
        rows, cols = art[0], {**ICON_COLS, **art[1]}
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != "." and ch in cols:
                d.rectangle([x + rx * s, y + ry * s, x + (rx + 1) * s - 1, y + (ry + 1) * s - 1], fill=cols[ch])


def card(w, h, title, icon_name, tint, stars=3, grow=1.0):
    """One archetype card: icon, title plate, star rating, and a glow in its own colour."""
    cw, ch = int(w * 0.42), int(h * 0.30)
    img = Image.new("RGBA", (cw + 16, ch + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    body = (int(tint[0] * .28) + 14, int(tint[1] * .28) + 10, int(tint[2] * .28) + 22)
    plate(d, (8, 8, cw + 7, ch + 7), body, tint, 8, glow=tint)
    d.rounded_rectangle([14, 14, cw + 1, int(ch * 0.58)], radius=5, fill=(10, 14, 26), outline=tint)
    s = max(2, cw // 26)
    icon(d, icon_name, 8 + (cw - 16 * s) // 2, 16 + (int(ch * 0.58) - 14 - 16 * s) // 2, s)
    ty = int(ch * 0.62)
    d.rounded_rectangle([14, ty, cw + 1, ty + int(ch * 0.20)], radius=4, fill=(10, 14, 26), outline=tint)
    import veyra_promo as VP
    parts = title.split("\n")
    sc = max(1, min(3, (cw - 20) // max(8, max(len(p) for p in parts) * 6)))
    py = ty + 4
    for part in parts:
        m = VP.text_mask(part, sc)
        VP.put_text(img, 8 + (cw - m.width) // 2, py, part, SNOW, sc, shadow=(6, 10, 22))
        py += m.height + 2
    sy = ch - int(ch * 0.10)
    for i in range(5):
        sx = 8 + (cw - 5 * 18) // 2 + i * 18
        col = GOLD if i < stars else (60, 60, 76)
        d.polygon([(sx + 6, sy), (sx + 8, sy + 5), (sx + 13, sy + 5), (sx + 9, sy + 8),
                   (sx + 11, sy + 13), (sx + 6, sy + 10), (sx + 1, sy + 13), (sx + 3, sy + 8),
                   (sx - 1, sy + 5), (sx + 4, sy + 5)], fill=col)
    if grow < 1.0:
        k = max(0.05, grow)
        img = img.resize((max(1, int(img.width * k)), max(1, int(img.height * k))), Image.NEAREST)
    return img


# ------------------------------------------------------------------ rendering a whole video

def envelope(wav_path, fps, frames):
    """How loud she is in each frame, 0..1. The mouth is driven by the finished audio rather than by
    a guess at the timing, so she is open on the vowels she is actually saying."""
    import wave
    import numpy as np
    try:
        with wave.open(str(wav_path), "rb") as w:
            rate, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
            raw = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32)
    except Exception:
        return [0.0] * frames
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(1)
    step = max(1, rate // fps)
    out = []
    for i in range(frames):
        chunk = raw[i * step:(i + 1) * step]
        out.append(float(np.sqrt((chunk ** 2).mean())) if len(chunk) else 0.0)
    peak = max(out) or 1.0
    # a soft knee: quiet consonants should not slam her mouth wide open
    return [min(1.0, (v / peak) ** 0.65) for v in out]


class Look:
    """Draws one frame of the holiday review at a time."""

    def __init__(self, scenes, total, sess, fps, mouth):
        self.scenes, self.total, self.sess, self.fps, self.mouth = scenes, total, sess, fps, mouth
        self.arch = sess.get("archetypes") or []

    def at(self, t):
        cur = None
        for sc in self.scenes:
            if sc.get("start", 0) <= t:
                cur = sc
        return cur or (self.scenes[0] if self.scenes else {"name": "open", "start": 0})

    def frame(self, n, w, h):
        import veyra_art as V
        t = n / self.fps
        sc = self.at(t)
        name = sc.get("name", "open")
        img = scene(w, h, t)
        snow(img, t)
        header(img)
        pose, idx = "neutral", None
        if name.startswith("card"):
            idx = int(name[4:]) if name[4:].isdigit() else 0
            if 0 <= idx < len(self.arch):
                title, ic, tint, stars, pose, _ = self.arch[idx]
                age = t - sc.get("start", t)
                grow = min(1.0, 0.25 + age * 3.2)            # it snaps in rather than fading
                c = card(w, h, title, ic, tint, stars, grow)
                x = int(w * 0.50) + int((1 - min(1.0, age * 2.6)) * w * 0.55)
                img.paste(c, (x, int(h * 0.30)), c)
        elif name == "close":
            pose = "present"
        fr = V.frame(pose, t, self.mouth[min(n, len(self.mouth) - 1)], height=int(h * 0.54))
        dx, dy = V.drift(t)
        if fr:
            img.paste(fr, (int(w * 0.03) + dx, h - fr.height - 4 + dy), fr)
        return img.convert("RGB").tobytes()


def encode(scenes, events, total, wav, out_path, sess=None, fps=15, progress=None):
    """Same shape as the 8-bit encoder, so a mode can route here instead with one line."""
    import os, subprocess
    from pathlib import Path
    import deps
    w = int(os.environ.get("TAROT_VIDEO_RES", 540))
    h = int(w * 16 / 9)
    out_path = Path(out_path)
    frames = max(1, int(total * fps))
    look = Look(scenes, total, sess or {}, fps, envelope(wav, fps, frames))
    tmp = out_path.with_name(out_path.stem + ".part.mp4")
    cmd = [deps.ffmpeg(), "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
           "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
           "-tune", "animation", "-pix_fmt", "yuv420p", "-r", "30",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(tmp)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for n in range(frames):
        try:
            proc.stdin.write(look.frame(n, w, h))
        except BrokenPipeError:
            break
        if progress and n % fps == 0:
            progress(n / frames)
    proc.stdin.close()
    err = proc.stderr.read().decode(errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg could not encode the video: " + err[-300:])
    tmp.replace(out_path)
    if progress:
        progress(1.0)
    return out_path
