"""Which voice Veyra speaks in, and how much colour is laid over it.

The high-quality Piper voices are a different model size rather than a setting -- 114 MB against
63 MB -- and swapping to one is the single biggest change available to how she sounds. The choice
is kept in models/brain.json beside the others that belong to the machine rather than the project.
"""
import json
import os
from pathlib import Path

CONFIG = Path("models") / "brain.json"
PINNED = os.environ.get("TAROT_VOICE_FX")   # set by you before launch; the menu must not mistake
                                            # its own write for yours and then refuse to budge
FX_STEPS = (0.0, 0.3, 0.6, 1.0)
FX_WORDS = {0.0: "none, dry speech", 0.3: "light", 0.6: "more", 1.0: "heavy, the old amount"}


def _save(**kw):
    try:
        d = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    except Exception:
        d = {}
    d.update(kw)
    try:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(d, indent=1))
    except Exception:
        return False
    return True


def saved_fx():
    try:
        return float(json.loads(CONFIG.read_text()).get("voice_fx", 0.3))
    except Exception:
        return 0.3


def here(deps):
    """The voices already downloaded. One of these is what she uses today."""
    return {k for k, rel in deps.VOICES.items()
            if (deps.VOICES_DIR / (rel.rsplit("/", 1)[1] + ".onnx")).exists()}


def menu(ask=input, say=print):
    """List the voices, download the chosen one, and set how much effect goes over it."""
    import deps
    while True:
        have = here(deps)
        now = deps.voice_model().stem
        keys = list(deps.VOICES)
        fx = float(PINNED) if PINNED else saved_fx()
        say("")
        say(f"  She speaks with: {now}")
        for i, k in enumerate(keys, 1):
            mark = "*" if deps.VOICES[k].rsplit("/", 1)[1] == now else " "
            state = "downloaded" if k in have else "not here yet"
            say(f"  {mark}{i}) {k:9} {deps.VOICE_NOTES.get(k, '')}  [{state}]")
        n = len(keys)
        word = next((w for v, w in FX_WORDS.items() if abs(v - fx) < 0.05), f"{fx:g}")
        pinned = "   fixed by TAROT_VOICE_FX" if PINNED else ""
        say(f"   {n + 1}) Voice colour: {word}{pinned}")
        say(f"   {n + 2}) Done")
        try:
            a = ask("  Which? ").strip()
        except (EOFError, KeyboardInterrupt):
            say("")
            return
        if a.isdigit() and 1 <= int(a) <= n:
            pick = keys[int(a) - 1]
            if pick not in have:
                say(f"  Fetching {pick}. This is a one-time download.")
                try:
                    deps.download_voice(pick, say)
                except Exception as e:
                    say(f"  That did not download: {str(e)[:140]}")
                    continue
                if pick not in here(deps):
                    say("  It still is not here, so she keeps the voice she had.")
                    continue
            _save(voice=pick)
            say(f"  She will speak with {pick}.")
        elif a.isdigit() and int(a) == n + 1:
            if PINNED:
                say("  TAROT_VOICE_FX is set in the environment, which wins over this menu.")
                continue
            nxt = FX_STEPS[(FX_STEPS.index(fx) + 1) % len(FX_STEPS)] if fx in FX_STEPS else 0.3
            _save(voice_fx=nxt)
            os.environ["TAROT_VOICE_FX"] = str(nxt)      # so the next render hears it immediately
            say(f"  Voice colour: {FX_WORDS[nxt]}.")
        else:
            return
