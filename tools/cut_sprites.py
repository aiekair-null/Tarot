#!/usr/bin/env python3
"""Cut a green-screen character sheet into one transparent PNG per figure.

    python3 tools/cut_sprites.py SHEET.jpg OUT_DIR [name1 name2 ...]
    python3 tools/cut_sprites.py --grid 5x2 SHEET.jpg OUT_DIR [names ...]   (a regular grid whose figures touch)

Keys out the green (with soft edges and the green spill taken off hair and coat edges), then finds the
figures by tracing each one's outline (so poses that overlap side to side still come apart). Each figure is
trimmed to its own outline and saved as OUT_DIR/<name>.png, in reading order (left to right, top to
bottom). Unnamed figures are numbered 01, 02, ... Tiny bits (stray marks along the edge of the sheet) are
skipped. Prints what it cut, so you can see when a sheet's layout fooled it."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LO, HI = 28, 85           # greenness (g - max(r, b)) at which a pixel starts / finishes being background
GAP = 6                   # empty columns or rows that separate two figures
MIN_SIDE = 0.06           # a figure must be at least this share of the sheet's height (and 2% of its width)


def key(img):
    """RGBA with the green screen removed: soft alpha at the edges, green spill pulled out of the figure."""
    a = np.asarray(img.convert("RGB")).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = g - np.maximum(r, b)
    alpha = np.clip((HI - green) / (HI - LO), 0, 1)
    g2 = np.where(green > 0, np.minimum(g, np.maximum(r, b) + 4), g)      # despill
    out = np.dstack([r, g2, b, (alpha * 255).round()]).clip(0, 255).astype(np.uint8)
    return out


def _bands(profile, gap):
    """(start, end) runs where profile is non-empty, merging runs separated by fewer than `gap` empties."""
    on = np.flatnonzero(profile)
    if not on.size:
        return []
    runs, s, p = [], on[0], on[0]
    for i in on[1:]:
        if i - p > gap:
            runs.append((s, p + 1))
            s = i
        p = i
    runs.append((s, p + 1))
    return runs


def _components(mask, step=4, grow=2):
    """Bounding boxes (x0, y0, x1, y1) of the connected shapes in `mask`, found on a grid `step` pixels to a cell
    and grown by `grow` cells, so a cigarette's smoke or a pen stays with its figure."""
    h, w = mask.shape
    gh, gw = -(-h // step), -(-w // step)
    pad = np.zeros((gh * step, gw * step), bool)
    pad[:h, :w] = mask
    grid = pad.reshape(gh, step, gw, step).any((1, 3))
    for _ in range(grow):                                   # dilate by one cell, `grow` times
        g = grid.copy()
        g[1:] |= grid[:-1]; g[:-1] |= grid[1:]; g[:, 1:] |= grid[:, :-1]; g[:, :-1] |= grid[:, 1:]
        grid = g
    seen = np.zeros_like(grid)
    boxes = []
    for sy, sx in zip(*np.nonzero(grid)):
        if seen[sy, sx]:
            continue
        stack, seen[sy, sx] = [(sy, sx)], True
        y0, y1, x0, x1 = sy, sy, sx, sx
        while stack:
            y, x = stack.pop()
            y0, y1, x0, x1 = min(y0, y), max(y1, y), min(x0, x), max(x1, x)
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < gh and 0 <= nx < gw and grid[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        boxes.append((x0 * step, y0 * step, min(w, (x1 + 1) * step), min(h, (y1 + 1) * step)))
    return boxes


def figures(rgba):
    """Crops of each figure, in reading order (rows top to bottom, then left to right)."""
    solid = rgba[..., 3] > 200
    h, w = solid.shape
    boxes = [b for b in _components(solid)
             if b[3] - b[1] >= h * MIN_SIDE and b[2] - b[0] >= w * 0.02]
    boxes.sort(key=lambda b: b[1])
    rows = []
    for b in boxes:                                         # same row when it overlaps the row's band
        for r in rows:
            if b[1] < r["y1"] and b[3] > r["y0"]:
                r["b"].append(b); r["y0"] = min(r["y0"], b[1]); r["y1"] = max(r["y1"], b[3])
                break
        else:
            rows.append({"y0": b[1], "y1": b[3], "b": [b]})
    out = []
    for r in sorted(rows, key=lambda r: r["y0"]):
        for b in sorted(r["b"], key=lambda b: b[0]):
            crop = rgba[b[1]:b[3], b[0]:b[2]].copy()
            out.append((b, crop))
    return out


def grid_figures(rgba, cols, rows):
    """For sheets laid out on a regular grid whose figures nearly touch: each cell, trimmed to its figure."""
    h, w = rgba.shape[:2]
    out = []
    for r in range(rows):
        for c in range(cols):
            x0, x1, y0, y1 = c * w // cols, (c + 1) * w // cols, r * h // rows, (r + 1) * h // rows
            solid = rgba[y0:y1, x0:x1, 3] > 200
            ys, xs = np.flatnonzero(solid.sum(1) > 2), np.flatnonzero(solid.sum(0) > 2)
            if not ys.size:
                continue
            b = (x0 + xs[0], y0 + ys[0], x0 + xs[-1] + 1, y0 + ys[-1] + 1)
            out.append((b, rgba[b[1]:b[3], b[0]:b[2]].copy()))
    return out


def cut(sheet, out_dir, names=(), grid=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rgba = key(Image.open(sheet))
    figs = grid_figures(rgba, *grid) if grid else figures(rgba)
    saved = []
    for i, (box, crop) in enumerate(figs):
        name = names[i] if i < len(names) else f"{i + 1:02d}"
        p = out_dir / f"{name}.png"
        Image.fromarray(crop, "RGBA").save(p, optimize=True)
        saved.append((name, box))
    if names and len(names) != len(figs):
        print(f"  note: {len(names)} names given, {len(figs)} figures found in {Path(sheet).name}")
    return saved


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    args, grid = sys.argv[1:], None
    if args[0] == "--grid":
        grid = tuple(int(v) for v in args[1].lower().split("x"))
        args = args[2:]
    for name, box in cut(args[0], args[1], args[2:], grid):
        print(f"  {name:<20} {box[2] - box[0]}x{box[3] - box[1]} at {box[0]},{box[1]}")
