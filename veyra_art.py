"""Veyra herself: the drawn character, and the small movements that make her look alive.

The art is five keyed poses in assets/veyra/. Nothing here redraws her -- it moves pieces of her own
artwork, which is the only way an animation stays in her style instead of drifting into mine.

Three motions, in order of how much they matter:

  the mouth   her lower lip and jaw slide down and a dark interior opens behind them. Driven by the
              speech envelope, so she is open on vowels and shut between words.
  the blink   the band across her eyes squashes to a line and springs back, every few seconds,
              never on a beat you could count.
  the breath  a slow rise and fall of a pixel or two, with a touch of sway. Alone it is the thing
              that stops a still image from reading as a still image.

Everything is nearest-neighbour and integer: a pixel character that has been smoothed or moved half
a pixel stops being pixel art."""
import math, os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = Path(os.environ.get("VEYRA_ART", HERE / "assets" / "veyra"))
POSES = ("neutral", "present", "point", "wink", "chest")
TALKING = ("neutral", "present", "point", "chest")   # the wink already has her mouth open
_cache = {}


def available():
    return ART.is_dir() and any((ART / f"{p}.png").exists() for p in POSES)


def load(pose="neutral"):
    """Her artwork, with the face landmarks worked out once and kept."""
    if pose in _cache:
        return _cache[pose]
    from PIL import Image
    import numpy as np
    p = ART / f"{pose}.png"
    if not p.exists():
        p = next((ART / f"{q}.png" for q in POSES if (ART / f"{q}.png").exists()), None)
        if p is None:
            return None
    im = Image.open(p).convert("RGBA")
    a = np.array(im)
    h, w = a.shape[:2]
    r, g, b, al = [a[:, :, i].astype(int) for i in range(4)]
    iris = (al > 200) & (r > 190) & (90 < g) & (g < 190) & (b < 90)
    m = np.zeros_like(iris)
    m[int(h * 0.20):int(h * 0.45), int(w * 0.25):int(w * 0.75)] = True
    ys, xs = np.where(iris & m)
    if len(ys) > 50:
        ex0, ex1 = int(xs.min()), int(xs.max())
        cy = int(np.median(ys))                      # the middle of her eyes, not the top of her hair:
    else:                                            # the bounding box catches stray hair, the median does not
        ex0, ex1, cy = int(w * .32), int(w * .68), int(h * .33)
    cx = (ex0 + ex1) // 2
    eyes = (ex0, int(cy - h * .028), ex1, int(cy + h * .028))
    # her mouth sits a fixed fraction below her eyes in every pose, which is steadier than hunting
    # for lip colour -- her blush is the same pink and keeps winning.
    mouth = (int(cx - w * .055), int(cy + h * .120), int(cx + w * .055), int(cy + h * .170))
    out = dict(img=im, size=(w, h), eyes=eyes, mouth=mouth, cx=int(cx))
    _cache[pose] = out
    return out


def _open_mouth(im, box, amount):
    """Slide her lower lip and chin down and paint the dark of her mouth in the gap they leave. Her
    own pixels do the moving, so the shape stays hers however far it opens."""
    from PIL import Image, ImageDraw
    if amount <= 0.03:
        return im
    x0, y0, x1, y1 = box
    w, hh = x1 - x0, y1 - y0
    drop = max(1, int(hh * 0.5 * min(1.0, amount)))
    out = im.copy()
    lip_y = y0 + hh // 2                             # the parting, between her lips
    lower = im.crop((x0 - w // 4, lip_y, x1 + w // 4, y1 + drop * 2))
    gap = Image.new("RGBA", (w, drop + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(gap)
    d.rounded_rectangle([2, 0, w - 3, drop + 1], radius=max(2, drop // 2), fill=(96, 34, 46, 255))
    d.rounded_rectangle([2, 0, w - 3, max(1, drop // 3)], radius=max(1, drop // 3), fill=(236, 226, 224, 255))
    out.paste(gap, (x0, lip_y), gap)                 # dark inside, a hint of teeth along the top
    out.paste(lower, (x0 - w // 4, lip_y + drop), lower)
    return out


def _blink(im, box, amount):
    """Squash the band across her eyes. A lid drawn by hand would be a different artist's lid, so
    the gap is filled by stretching the band's own top and bottom rows -- her brow and her cheek."""
    from PIL import Image
    if amount <= 0.05:
        return im
    x0, y0, x1, y1 = box
    w, hh = x1 - x0, y1 - y0
    band = im.crop((x0, y0, x1, y1))
    keep = max(2, int(hh * (1 - 0.88 * min(1.0, amount))))
    top = (hh - keep) // 2
    out = im.copy()
    if top > 0:
        out.paste(band.crop((0, 0, w, 1)).resize((w, top), Image.NEAREST), (x0, y0))
        bot = hh - keep - top
        if bot > 0:
            out.paste(band.crop((0, hh - 1, w, hh)).resize((w, bot), Image.NEAREST), (x0, y1 - bot))
    out.paste(band.resize((w, keep), Image.NEAREST), (x0, y0 + top))
    return out


def blink_at(t, seed=0.0):
    """0..1. Blinks land on an uneven rhythm; a metronome blink is worse than none."""
    period = 3.4 + 1.9 * math.sin(t * 0.21 + seed) + 1.1 * math.sin(t * 0.07 + 2.0)
    phase = (t % max(2.0, period)) / max(2.0, period)
    return max(0.0, 1 - abs(phase - 0.02) / 0.045) if phase < 0.08 else 0.0


def frame(pose="neutral", t=0.0, mouth=0.0, height=None, breathe=True):
    """One frame of her: mouth open by `mouth` (0..1), blinking and breathing on their own clocks."""
    d = load(pose)
    if not d:
        return None
    im = d["img"]
    if pose != "wink":
        im = _open_mouth(im, d["mouth"], mouth)
    im = _blink(im, d["eyes"], blink_at(t))
    if height:
        im = im.resize((max(1, round(im.width * height / im.height)), height),
                       __import__("PIL.Image", fromlist=["Image"]).NEAREST)
    return im


def drift(t):
    """Where to put her this frame: a slow breath, a slower sway. Whole pixels only."""
    return round(1.6 * math.sin(t * 0.85 + 0.4)), round(-2.2 * math.sin(t * 1.15))
