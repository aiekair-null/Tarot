"""Clear out what a session made -- but only in a Codespace, never on your own machine.

A Codespace is rented space with a quota: the models, the rendered videos and the caches add up to
gigabytes and none of it is in git, so when Veyra closes there she sweeps them. On your own machine
nothing here runs: the videos are the point of the work and they stay where you can find them.

Set VEYRA_KEEP_FILES=1 to turn the sweep off for a session."""
import os, shutil
from pathlib import Path

KEEP_MODEL = os.environ.get("VEYRA_KEEP_MODEL", "qwen2.5-3b")  # the only .gguf a Codespace keeps
                                                              # (matches her 3B and the 3B helper)


def in_codespace():
    return bool(os.environ.get("CODESPACE_NAME"))


def _size(p):
    try:
        if p.is_dir():
            return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())
        return p.stat().st_size
    except Exception:
        return 0


def targets(root=None):
    """Everything the sweep would remove, newest work included. Nothing in git is ever listed."""
    root = Path(root or Path(__file__).resolve().parent)
    out = []
    try:
        import video
        vids = video.VIDEOS
    except Exception:
        vids = root / "videos"
    if vids.exists():
        out += sorted(p for p in vids.iterdir() if p.suffix.lower() in (".mp4", ".png", ".txt"))
    for d in ("promo_out", "sky", ".cache"):
        if (root / d).exists():
            out.append(root / d)
    out += sorted(root.rglob("__pycache__"))
    models = root / "models"
    if models.exists():                       # every other model: a Codespace keeps one brain
        out += sorted(p for p in models.glob("*.gguf") if KEEP_MODEL.lower() not in p.name.lower())
    return [(p, _size(p)) for p in out if p.exists()]    # a 0-byte leftover is still a leftover


def sweep(say=print, force=False):
    """Remove them and say what was freed. Returns the bytes recovered."""
    if not (force or in_codespace()) or os.environ.get("VEYRA_KEEP_FILES") == "1":
        return 0
    found = targets()
    if not found:
        return 0
    freed = 0
    for p, n in found:
        try:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
            freed += n
        except Exception:
            pass
    mb = f"{freed / 1e9:.1f} GB" if freed >= 1e9 else f"{freed / 1e6:.1f} MB"
    vids = [p for p, _ in found if p.suffix.lower() == ".mp4"]
    if vids:
        say(f"  Cleared {len(vids)} video{'s' if len(vids) > 1 else ''} and the rest of the workspace: {mb} back.")
    else:
        say(f"  Workspace cleared: {mb} back.")
    return freed


if __name__ == "__main__":
    import sys
    if "--list" in sys.argv:
        for p, n in targets():
            print(f"  {n / 1e6:9.1f} MB  {p}")
    else:
        sweep(force="--force" in sys.argv)
