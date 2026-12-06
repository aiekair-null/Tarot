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


CACHES = ("~/.cache/huggingface", "~/.cache/pip", "~/.cache/uv", "~/.cache/ms-playwright",
          "~/.npm", "~/.cache/torch")


def deep(say=print):
    """Everything the normal sweep takes, plus every model and every download cache. For a Codespace
    that has run out of room: the brain comes over the Ollama bridge there, so a local .gguf and the
    Hugging Face cache that fetched it are both dead weight."""
    import subprocess
    freed = sweep(say=say, force=True)
    root = Path(__file__).resolve().parent
    gone = []
    for p in [root / "models", root / ".venv"] + [Path(c).expanduser() for c in CACHES]:
        n = _size(p)
        if n:
            try:
                shutil.rmtree(p)
                freed += n
                gone.append(f"{p.name or p}: {n / 1e9:.1f} GB" if n >= 1e9 else f"{p.name or p}: {n / 1e6:.0f} MB")
            except Exception:
                pass
    if gone:
        say("  Also cleared " + ", ".join(gone))
    try:                                        # git's own history can be most of a small checkout
        subprocess.run(["git", "gc", "--prune=now", "--aggressive", "-q"], cwd=root, timeout=300)
    except Exception:
        pass
    say(f"  Total freed: {freed / 1e9:.1f} GB" if freed >= 1e9 else f"  Total freed: {freed / 1e6:.0f} MB")
    return freed


def report(say=print):
    """Where the room actually went: the biggest things under home and the workspace, largest first."""
    import subprocess
    for where in ("~", str(Path(__file__).resolve().parent)):
        p = Path(where).expanduser()
        say(f"\n  {p}")
        try:
            out = subprocess.run(["du", "-sh"] + [str(c) for c in p.iterdir() if not c.name.startswith(".git")],
                                 capture_output=True, text=True, timeout=120).stdout
            rows = sorted((l.split("\t") for l in out.strip().splitlines() if "\t" in l),
                          key=lambda r: _units(r[0]), reverse=True)[:8]
            for size, name in rows:
                say(f"    {size:>7}  {name}")
        except Exception as e:
            say(f"    (could not measure: {e})")
    try:
        say("\n" + subprocess.run(["df", "-h", "/"], capture_output=True, text=True).stdout)
    except Exception:
        pass


def _units(s):
    mult = {"K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12}
    try:
        return float(s[:-1]) * mult.get(s[-1].upper(), 1)
    except Exception:
        return 0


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
    elif "--report" in sys.argv:
        report()
    elif "--deep" in sys.argv:
        deep()
    else:
        sweep(force="--force" in sys.argv)
