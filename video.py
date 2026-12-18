"""Turn a reading into a vertical Facebook reel (540x960 by default, TAROT_VIDEO_RES=1080 for 1080x1920), drawn from Veyra's own pixel art.

Reel format: a pixel tapestry backdrop with a pinned hook headline at the top (icon + title +
one-line hook, white boxes), the reading table on a navy cloth below it, and each card held up
to the camera as she reads it.

The scenes are the real ritual screens rendered on a virtual terminal: her intro, what you told
her, the questions held for the spirits, the washing and cutting, then each card turning while
she reads it, captions for muted autoplay, a prepared-piano music bed and an end title.
Everything optional (ffmpeg, numpy, Pillow, a voice engine) is checked and requested first."""
import json, math, os, random, re, subprocess, tempfile, time, wave
from pathlib import Path

def _videos_dir():
    """Videos stay on the machine making them, outside the git repo: ~/Videos/Veyra
    (on Windows, your Videos folder). In a Codespace they stay in ./videos for download."""
    if os.environ.get("TAROT_VIDEOS"):
        return Path(os.environ["TAROT_VIDEOS"]).expanduser()
    if os.environ.get("CODESPACE_NAME"):
        return Path("videos")
    base = Path.home() / "Videos"
    if os.name != "nt":
        try:                                           # honor a localized XDG videos folder
            import subprocess
            x = subprocess.run(["xdg-user-dir", "VIDEOS"], capture_output=True, text=True, timeout=3).stdout.strip()
            if x and x != str(Path.home()):
                base = Path(x)
        except Exception:
            pass
    return base / "Veyra"


VIDEOS = _videos_dir()
SESSIONS = Path(os.environ.get("TAROT_SESSIONS", "sessions"))
OW, OH = 1080, 1920                               # 9:16 reel
OUT_W = int(os.environ.get("TAROT_VIDEO_RES", "540"))   # output width: 540x960 for now (1080 = full HD);
OUT_SCALE = ["-vf", f"scale={OUT_W}:{OUT_W * 16 // 9}:flags=area"] if OUT_W != OW else []   # frames are drawn at 1080
BAND = 640                                        # tapestry backdrop + pinned hook
BOX_TOP, BOX = 650, 930                           # the terminal table on the cloth
CAP_TOP, CAP_H = 1590, 190                        # spoken captions (kept above Facebook's bottom overlay)
CLOTH = (10, 14, 40)
FPS = 15
TITLE_WRITE = 1.4                                    # seconds for the title's letters to write on
ICON_POP = 0.09                                      # seconds between zodiac emoji popping in
TITLE_DONE = TITLE_WRITE + 0.15 + ICON_POP * 14 + 0.2   # then the white boxes, then up to 14 emoji
SR = 44100
SMALL = (30, 72, 15, 30)                          # rows, cols, cell w, cell h  (fills 1080 px wide)
WIDE = (30, 80, 13, 26)                           # the Celtic Cross table and the intro need 80 columns
LARGE = (23, 54, 20, 40)                          # big, phone-readable text for the interview

_SPEAK = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": " - ",
                        "\u2026": "...", "\u00a0": " "})


def speakable(text):
    """Her lines as plain ASCII for the voice programs (flite and espeak choke on curly quotes on a
    non-UTF-8 system): smart punctuation becomes plain, anything else unspeakable is dropped."""
    return text.translate(_SPEAK).encode("ascii", "ignore").decode()


# ================================================================ sessions
def save_session(sess):
    """Write the session out, surviving anything in it that JSON cannot take.

    A session is assembled by several modules and picks up whatever they put there. pick-a-pile
    was carrying a live object under "mind", and json.dumps raised on it at the end of a reading
    that had already been generated and spoken -- minutes of work thrown away on the last line,
    every run, on every machine. Nothing in here is worth losing a reading over, so values that
    will not serialise are stored as their repr and the file still gets written.
    """
    SESSIONS.mkdir(parents=True, exist_ok=True)
    p = SESSIONS / f"reading_{time.strftime('%Y%m%d_%H%M%S')}.json"
    p.write_text(json.dumps(sess, indent=1, default=lambda o: repr(o)), encoding="utf-8")
    return p


def latest_session():
    files = sorted(SESSIONS.glob("reading_*.json")) if SESSIONS.exists() else []
    return files[-1] if files else None


def _no_think(o):
    """Readings saved while Qwen3 was thinking out loud: drop the <think> blocks (and a dangling one)."""
    if isinstance(o, str):
        return re.sub(r"<think>.*?(</think>|$)\s*", "", o, flags=re.S).replace("</think>", "") if "think>" in o else o
    if isinstance(o, list):
        return [_no_think(x) for x in o]
    if isinstance(o, dict):
        return {k: _no_think(v) for k, v in o.items()}
    return o


def load_session(path):
    s = _no_think(json.loads(Path(path).read_text(encoding="utf-8")))
    s["spread"] = [(c, bool(r)) for c, r in s["spread"]]
    s["qa"] = [tuple(x) for x in s.get("qa", [])]
    if s.get("falls"):
        s["falls"]["pairs"] = [tuple(p) for p in s["falls"].get("pairs", [])]
    return s


# ================================================================ what she says
def _sentences(text):
    out = []
    for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text).strip()):
        s = s.strip()
        if len(s) > 12:
            out.append(s if len(s) < 230 else s[:227].rsplit(" ", 1)[0] + "...")
    return out


def reading_sentences(text):
    """The model's (or scripted) reading as clean sentences, without tags, Q/A echoes or the card list."""
    main = text.split("Before the cards return to the deck")[0]
    main = re.sub(r"\[[^\]]*\]", " ", main)
    keep = []
    for ln in main.splitlines():
        ln = re.sub(r"^[#*\-•\s\d.]+(?=[A-Za-z])", "", ln.strip()).replace("**", "").replace("__", "")
        if ln and not re.match(r"^(Q|A)\s*:", ln) and not ln.lower().startswith(("end of reading", "you asked:")):
            keep.append(ln)
    return _sentences(" ".join(keep))


def tts_text(s):
    s = s.replace("8b/3b(L)", "eight B, three B, L").replace("8b/8b(L)", "eight B, eight B, L")
    s = s.replace("Qwen 2.5", "Kwen two point five").replace("Qwen", "Kwen")
    s = s.replace("Veyra", "Vayra").replace("Celtic", "Keltic").replace("&", "and")
    s = re.sub(r"(\d+)\s*-\s*(\d+)", r"\1 to \2", s)
    return re.sub(r"[\[\]*_#]", "", s)


def open_scene(sess):
    """The cold open: the key card falls in the first second and the reading's most urgent line is on screen at once
    (hooks.py). None for readings without cards."""
    try:
        import hooks
        op = sess.get("opening") or hooks.opening(sess)
    except Exception:
        op = None
    if not op:
        return None
    sess["opening"] = op
    bridge = op["reel_bridge"] if sess.get("reel") else op["bridge"]
    sc = {"name": "hook", "hook_cards": [tuple(c) for c in op["cards"]], "label": op["label"], "lines": [op["line"], bridge]}
    if "piece" in op:
        sc["piece"] = op["piece"]
    return sc


REEL_ENDS = ["Want the whole spread? Watch the full reading, or book your own.", "That's one card. The full reading has the rest.",
             "The rest of the cards are in the full reading. Want yours? Book a reading."]


FORTUNE_REEL_ENDS = ["That's one piece. The full reading has the other five.", "Five more pieces fell. Watch the full reading, or book your own.",
                     "Want your own table cast? Book a reading."]


def verdict_lines(sess):
    """A predictive reading's answer in its own words: the lean, the timing, the movement."""
    sents = _sentences(re.sub(r"\[[^\]]*\]", " ", sess.get("reading", "")))
    return [s for s in sents if re.match(r"(The answer|Timing:|Movement:|Situation to Obstacle|Obstacle to Outcome)", s)][:4]


def reel_cut(scenes, sess, hook):
    """The short Reel (reels.py): two elements of the reading, how they meet each other and the zodiac sign.
    Falls back to the key card's own reading, trimmed, if the reading has no two elements to set together."""
    try:
        import reels
        out = reels.script(sess, hook)
        if out:
            return out
    except Exception:
        pass
    kind = sess.get("key")
    if kind == "falling":
        want = "read0"
    else:
        spread = sess.get("spread") or []
        want = f"card{len(spread) - 1 if kind in ('predict', 'three') else 0}"
    body = next((dict(s) for s in scenes if s["name"] == want), None)
    out = [hook]
    if body:
        ls = body["lines"]
        keep = ls[:2] + [l for l in ls[2:] if "answers:" in l or l.startswith(("It asks you", "I asked the deck"))]
        words, trimmed = 0, []
        for l in keep:
            if words > 85:
                break
            trimmed.append(l)
            words += len(l.split())
        body["lines"], body["up"] = trimmed or ls[:2], True
        out.append(body)
    if kind == "predict":
        v = verdict_lines(sess)
        if v:
            out.append({"name": "table", "verdict": True, "lines": v[:2]})
    out.append({"name": "end", "lines": [random.SystemRandom().choice(REEL_ENDS)]})
    return out


def live_script(sess):
    """Replay each of the six fall positions: question, shuffle, fall, reading."""
    import questions as Q
    log = sess["falls"]["log"]
    hook = open_scene(sess)
    scenes = [hook] if hook else [{"name": "intro", "lines": ["I am Veyra. This is a Live Reading.",
                                                              "I ask the deck my own questions, and it answers by letting cards fall."]}]
    for n, e in enumerate(log):
        scenes.append({"name": f"ask{n}", "event": n, "passes": e.get("passes", 1),
                       "lines": [f"{e['opener']} {e['question']}"]})
        scenes.append({"name": f"drop{n}", "event": n, "lines": []})
        scenes.append({"name": f"read{n}", "event": n, "lines": _sentences(e["text"])})
    sents = reading_sentences(sess.get("reading", ""))
    close = [s for s in sents if re.search(r"thank|grateful|gratitude", s, re.I)][:1] or \
            [random.SystemRandom().choice(Q.CLOSINGS)]
    scenes.append({"name": "table", "lines": ["All six positions are filled. Paired falls may mean more than six cards."]})
    scenes.append({"name": "end", "lines": close})
    if sess.get("reel") and hook:
        return reel_cut(scenes, sess, hook)
    return scenes


def fortune_script(sess):
    """A Fortune Reading: the sky, the pieces falling, then each piece glowing and growing big as she reads it."""
    import items as I
    f = sess["fortune"]
    sents = reading_sentences(sess.get("reading", ""))
    used = set()
    hook = open_scene(sess)
    scenes = [hook] if hook else [{"name": "intro", "lines": ["I am Veyra. This is a Fortune Reading.",
                                                              f"No cards today: six pieces from {f['group_name']}, and where they fall."]}]
    if f.get("sky"):
        scenes.append({"name": "sky", "lines": [f"Before we begin: {f['sky']}"]})
    scenes.append({"name": "cast", "lines": ["I let them fall, and read the table."]})
    for i, o in enumerate(f["pieces"]):
        light, shadow = I.ITEMS[o["name"]][3], I.ITEMS[o["name"]][4]
        head = f"The {o['name']}, {'turned over: ' + shadow if o['turned'] else 'upright: ' + light}."
        mine = [x for x in sents if x not in used and re.search(r"\b" + re.escape(o["name"]) + r"s?\b", x, re.I)][:2]
        used.update(mine)
        mine = [x for x in mine if (shadow if o["turned"] else light) not in x] or mine[:1]        # the head already says it
        lore = [x for x in (f.get("notes") or {}).get(o["name"], [])
                if not any(_sentences(x)[0] in m or m in x for m in mine)][:2]                    # Jung, planets, seals
        scenes.append({"name": f"piece{i}", "piece": i, "lines": [head] + mine + lore})
    rest = [x for x in sents if x not in used]
    close = rest[-2:] if rest else ["The pieces have spoken. Let the rest settle."]
    scenes.append({"name": "end", "lines": close})
    if sess.get("reel") and hook:
        try:
            import reels
            out = reels.script(sess, hook)
            if out:
                return out
        except Exception:
            pass
        body = next((dict(s) for s in scenes if s.get("piece") == hook.get("piece") and s["name"].startswith("piece")), None)
        out = [hook]
        if body:
            body["lines"] = body["lines"][:4]
            out.append(body)
        return out + [{"name": "end", "lines": [random.SystemRandom().choice(FORTUNE_REEL_ENDS)]}]
    return scenes


def holiday_script(sess):
    """One scene per archetype, so the card on screen is always the one she is talking about."""
    import holiday
    return [{"name": name, "lines": [line], "card": None}
            for name, line, _i in holiday.script(sess)]


def pile_script(sess):
    """Pick a pile: the piles are shown face down with their stones while the viewer chooses, then each
    pile's cards go up in a row, still face down, and turn over one at a time as she reads them. The
    paragraphs are mapped straight across: promos.py writes a header, then one paragraph per card, then
    the takeaway, so one scene per card is exactly one card turning."""
    paras = [re.sub(r"^\[mood=\w+ fx=\w+\]\s*", "", p).strip()
             for p in (sess.get("reading") or "").split("\n\n") if p.strip() and p.strip() != "[CHANNEL]"]
    stones = sess.get("stones") or []
    per = max(1, int(sess.get("per_pile") or 1))
    n = int(sess.get("piles") or 0) or (len(sess.get("spread") or []) // per)
    starts = [i for i, p in enumerate(paras) if re.match(r"PILE \d", p)]
    hook = open_scene(sess)
    scenes = [hook] if hook else [{"name": "intro", "lines": [paras[0] if paras else "Pick a pile."]}]
    head = paras[:starts[0]] if starts else paras[:3]
    scenes.append({"name": "piles", "piles": n, "stones": stones,
                   "lines": head[1:] if hook is None and head else head})
    tail = []
    for j, s in enumerate(starts):
        nxt = starts[j + 1] if j + 1 < len(starts) else len(paras)
        body = paras[s:nxt]
        head_p, card_ps, rest = body[:1], body[1:1 + per], body[1 + per:]
        if j == len(starts) - 1:                     # the closing lines live after the last pile's takeaway
            rest, tail = rest[:1], rest[1:]
        for k in range(len(card_ps) or 1):
            lines = (head_p if k == 0 else []) + card_ps[k:k + 1] \
                    + (rest if k == max(0, len(card_ps) - 1) else [])
            scenes.append({"name": f"pile{j}_{k}", "pile": j, "slot": k, "per_pile": per,
                           "piles": n, "stones": stones, "lines": lines})
    close = tail if starts and tail else paras[-2:]
    scenes.append({"name": "end", "lines": close or ["Comment your pile number below."]})
    if sess.get("reel") and hook:
        try:
            import reels
            out = reels.script(sess, hook)
            if out:
                return out
        except Exception:
            pass
    return scenes


def build_script(sess):
    if sess.get("promo") == "holiday":
        return holiday_script(sess)
    if sess.get("promo") == "pile":
        return pile_script(sess)
    """Scenes with their lines: [{'name', 'lines': [caption, ...], 'card': index or None}]"""
    import edit
    if sess.get("key") == "fortune":
        return fortune_script(sess)
    if sess.get("key") == "falling" and (sess.get("falls") or {}).get("log"):
        sc_ = live_script(sess)
        return sc_ if sess.get("reel") else edit.weave_in(sc_, sess)
    from knowledge import position_meaning
    from spreads import SPREADS
    from spirit import named
    import questions as Q
    key, spread, dom = sess["key"], sess["spread"], sess.get("domain", "inner")
    pos = SPREADS[key]["positions"]
    sents = reading_sentences(sess.get("reading", ""))
    used = set()
    hook = open_scene(sess)
    scenes = [hook] if hook else [{"name": "intro", "lines": ["I am Veyra. I turn chance into meaning."]}]
    told = [f"Tonight's question: {sess['question'].strip().rstrip('.')}" + ("" if sess["question"].strip().endswith("?") else ".")]
    prof = dict(p.split(": ", 1) for p in sess.get("profile", "").split(", ") if ": " in p)
    if prof.get("age"):
        told.append(f"Age: {prof['age']}.")
    if prof.get("sign"):
        from knowledge import parse_sign
        sign, el = parse_sign(prof["sign"])
        art_ = "an" if el in ("air", "earth") else "a"
        told.append(f"Sign: {sign}, {art_} {el} sign." if sign else f"Element: {el or prof['sign']}.")
    for q, a in sess.get("qa", []):
        a = (a or "").strip().rstrip(".")
        if a:
            told.append(f"{q} {a[:1].upper() + a[1:]}.")
    scenes.append({"name": "interview", "lines": told})
    falls = sess.get("falls") or {}
    if sess.get("spirit_qs"):
        scenes.append({"name": "spirits", "lines": ["So I asked the spirits: " + " ".join(sess["spirit_qs"])]})
    if key == "falling":
        n_pairs = len(falls.get("pairs", []))
        scenes.append({"name": "ritual", "lines": [
            "I shuffled, and let the deck choose. Six cards fell out on their own"
            + (f", {'two of them' if n_pairs == 1 else f'{n_pairs} pairs'} together." if n_pairs else ".")]})
    else:
        what = {"celtic": "the Celtic Cross", "predict": "a strict spread: situation, obstacle and outcome"}.get(key, "past, present and future")
        scenes.append({"name": "ritual", "lines": [f"The cards are washed, cut into three, and gathered. {len(spread)} cards: {what}."]})
    scenes.append({"name": "table", "lines": []})
    for i, ((label, _), (card, rev)) in enumerate(zip(pos, spread)):
        if key == "falling":
            head = f"{label}: {named(card)}{', upside down' if rev else ''}."
        else:
            head = f"{label}: {named(card)}{', reversed' if rev else ''}."
        names = {card.lower(), card.lower().replace("the ", "")}
        mine = [s for s in sents if s not in used and any(n in s.lower() for n in names)][:2]
        used.update(mine)
        if not mine:
            mine = _sentences(position_meaning(card, rev, label, dom))[:2]
        lines = [head[:1].upper() + head[1:]]
        q = (falls.get("questions") or [None] * 6)[i] if key == "falling" else None
        if q:
            lines.append(f"I asked the deck: {q.strip().rstrip('?')}?")
        lines += mine
        for a, b in falls.get("pairs", []) if key == "falling" else []:
            if i == b:
                from knowledge import pair_reading
                pr = _sentences(pair_reading(spread[a][0], spread[a][1], card, rev, dom))
                lines += [pr[0], pr[3] if len(pr) > 3 else pr[-1]]
        scenes.append({"name": f"card{i}", "card": i, "lines": lines})
    if key == "predict" and verdict_lines(sess):            # the answer: lean, timing, movement, over the three cards
        scenes.append({"name": "table", "verdict": True, "lines": verdict_lines(sess)})
    close = [s for s in sents if s not in used and s.endswith("?")][-1:]
    close += [s for s in sents if s not in used and re.search(r"thank|grateful|gratitude", s, re.I)][:1]
    if not close:
        close = [random.SystemRandom().choice(Q.CLOSINGS)]
    scenes.append({"name": "end", "lines": close})
    if sess.get("reel") and hook:
        return reel_cut(scenes, sess, hook)
    return edit.weave_in(scenes, sess)


# ================================================================ voice
def _read_wav(path):
    import numpy as np
    with wave.open(str(path)) as w:
        sr, n, ch, sw = w.getframerate(), w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    a = np.frombuffer(raw, dtype={1: np.uint8, 2: np.int16, 4: np.int32}[sw]).astype(np.float32)
    a = (a - 128) / 128 if sw == 1 else a / float(2 ** (8 * sw - 1))
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return resample(a, sr, SR)


def resample(a, sr, to):
    import numpy as np
    if sr == to or len(a) == 0:
        return a.astype(np.float32)
    n = int(len(a) * to / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


class Voice:
    """Speaks a line with the best engine available: piper (natural), flite, espeak, or none."""

    def __init__(self, kind):
        self.kind, self._pv = kind, None        # (_pv caches the loaded Piper model)

    def say(self, text):
        if not self.kind:
            return None
        try:
            with tempfile.TemporaryDirectory() as d:
                out = Path(d) / "line.wav"
                getattr(self, "_" + self.kind)(tts_text(text), out, Path(d))
                a = _read_wav(out)
            return digitize(a, natural=self.kind == "piper") if len(a) else None
        except Exception:
            return None

    def _piper(self, text, out, d):
        import deps
        model = deps.voice_model()
        try:
            from piper import PiperVoice
            if self._pv is None:
                self._pv = PiperVoice.load(str(model))
            with wave.open(str(out), "wb") as wf:
                if hasattr(self._pv, "synthesize_wav"):
                    self._pv.synthesize_wav(text, wf)
                else:
                    self._pv.synthesize(text, wf)
        except Exception:
            import sys
            subprocess.run([sys.executable, "-m", "piper", "-m", str(model), "-f", str(out)], input=text,
                           text=True, encoding="utf-8", capture_output=True, timeout=120)

    @staticmethod
    def _flite(text, out, d):
        """The voice from the first videos: flite's 'slt' voice (through ffmpeg, or the flite program)."""
        import deps, shutil
        (d / "t.txt").write_text(speakable(text), encoding="utf-8")
        if deps.ffmpeg_has_flite():
            subprocess.run([deps.ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i",
                            f"flite=textfile={d / 't.txt'}:voice=slt", str(out)], capture_output=True, timeout=120)
        if (not out.exists() or out.stat().st_size < 1000) and shutil.which("flite"):
            subprocess.run(["flite", "-voice", "slt", "-f", str(d / "t.txt"), "-o", str(out)],
                           capture_output=True, timeout=120)

    @staticmethod
    def _espeak(text, out, d):
        import shutil
        exe = shutil.which("espeak-ng") or shutil.which("espeak")
        subprocess.run([exe, "-v", "en-us+f3", "-s", "150", "-w", str(out), speakable(text)], capture_output=True, timeout=120)


def working_voice(kind, say=print):
    """Test the chosen voice on one line before rendering; fall back to any engine that actually speaks."""
    import deps, shutil
    tried = []
    for k in [kind, "flite", "espeak", "piper"]:
        if not k or k in tried:
            continue
        tried.append(k)
        if k == "flite" and not deps.flite_ready():
            continue
        if k == "espeak" and not (shutil.which("espeak-ng") or shutil.which("espeak")):
            continue
        if k == "piper" and not deps.piper_ready():
            continue
        v = Voice(k)
        if v.say("Hello.") is not None:
            if k != kind and kind:
                say(f"The {kind} voice did not work here, so she will speak with {k}.")
            return v
    say("No voice engine could speak, so this video will have captions and music only. "
        "To fix it: sudo apt-get install -y flite")
    return Voice(None)


def digitize(x, natural=True):
    """A touch of digital colour on her voice, and no more than that.

    This used to bit-crush at 14%, run a 22% chorus over it and add an echo at 65 milliseconds. On a
    ten-second promo that reads as character. On two minutes of speech it reads as a bad phone line:
    65 ms is slapback, which lands on top of the next consonant and smears every word.

    What is left is a hint of quantisation, a slow quiet chorus and one short room tail. Set
    TAROT_VOICE_FX between 0 and 1 for none at all or for the old amount."""
    import numpy as np
    try:
        import voicepick
        dflt = voicepick.saved_fx()
    except Exception:
        dflt = 0.3
    fx = max(0.0, min(1.0, float(os.environ.get("TAROT_VOICE_FX", dflt))))
    if not natural:                                        # robotic engines: a little slower and deeper
        x = resample(x, SR, int(SR / 0.93))
    if fx <= 0.01:
        return (x / max(1e-6, np.abs(x).max()) * 0.9).astype(np.float32)
    n = len(x)
    bits = 2 ** 9
    crush = 0.16 * fx
    x = (1 - crush) * x + crush * (np.round(x * bits) / bits)
    t = np.arange(n) / SR
    delay = (0.014 + 0.002 * np.sin(2 * np.pi * 0.35 * t)) * SR      # slower and shallower than before
    x = x + (0.20 * fx) * np.interp(np.arange(n) - delay, np.arange(n), x, left=0.0)
    out = np.zeros(n + int(0.2 * SR), np.float32)
    out[:n] += x
    k = int(0.13 * SR)                                     # one tail, late enough to read as a room
    out[k:k + n] += 0.14 * fx * x
    return (out / max(1e-6, np.abs(out).max()) * 0.9).astype(np.float32)


# ================================================================ music
def _lowpass(x, a):
    import numpy as np
    try:
        from scipy.signal import lfilter
        return lfilter([a], [1, a - 1], x).astype(np.float32)
    except Exception:
        k = max(1, int(1 / a))
        return np.convolve(x, np.ones(k, np.float32) / k, mode="same").astype(np.float32)


def _convolve(x, ir, block=1 << 17):
    """Overlap-add FFT convolution (numpy only)."""
    import numpy as np
    n = len(x) + len(ir) - 1
    size = 1 << int(math.ceil(math.log2(block + len(ir))))
    IR = np.fft.rfft(ir, size)
    out = np.zeros(n + size, np.float32)
    for s in range(0, len(x), block):
        seg = np.fft.irfft(np.fft.rfft(x[s:s + block], size) * IR, size)
        out[s:s + size] += seg.astype(np.float32)
    return out[:len(x)]


def music_bed(total, seed=7):
    """An original prepared-piano piece in the spirit of Aphex Twin's 'Jynweythek': sparse, detuned,
    metallic plucks in a modal scale with a long airy room (original notes, not the song's)."""
    import numpy as np
    rng = np.random.default_rng(seed)
    N = int((total + 1) * SR)
    music = np.zeros(N, np.float32)

    def pluck(freq, length, vel):
        n = int(SR * length)
        tt = np.arange(n) / SR
        out = np.zeros(n, np.float32)
        for k in range(1, 9):
            fk = freq * k * math.sqrt(1 + 0.0006 * k * k)
            if fk > SR / 2.2:
                break
            for det in (-0.9, 0.9):
                out += (1.0 / k ** 1.1) * np.sin(2 * np.pi * (fk + det) * tt + rng.uniform(0, 6.28)) * np.exp(-(1.6 + 0.9 * k) * tt)
        for ratio, a, d in ((2.76, 0.35, 4.5), (5.40, 0.18, 7.0), (8.93, 0.08, 10.0)):
            out += a * np.sin(2 * np.pi * freq * ratio * tt) * np.exp(-d * tt)
        out = out * np.minimum(1, tt / 0.004) + rng.normal(0, 1, n) * np.exp(-tt * 90) * 0.15
        return (out * vel).astype(np.float32)

    scale, base, beat = [0, 1, 3, 5, 7, 8, 10], 146.83, 0.5
    note = lambda deg, octv=1: base * 2 ** ((scale[deg % 7] + 12 * (deg // 7) + 12 * (octv - 1)) / 12)
    motifs = [[7, 9, 11, 9, 8, None, 7, None], [7, 11, 12, 11, 9, None, None, 8],
              [4, 7, 8, 7, None, 6, 7, None], [9, 8, 7, None, 4, None, 5, None]]
    pos, bar = 0.0, 0

    def place(sig, at):
        s0 = int(max(0, at) * SR)
        music[s0:s0 + len(sig)] += sig[:max(0, N - s0)]
    while pos < total + 1:
        m = motifs[(bar // 2) % len(motifs)][:]
        if bar % 2:
            i = int(rng.integers(0, len(m)))
            if m[i] is not None:
                m[i] += int(rng.choice([-1, 1]))
        for j, deg in enumerate(m):
            at = pos + j * beat + rng.normal(0, 0.012)
            if deg is not None and at < total + 1:
                v = 0.55 + 0.35 * rng.random()
                place(pluck(note(deg), 3.0, v), at)
                if rng.random() < 0.18:
                    place(pluck(note(deg - 4), 3.4, v * 0.5), at)
        if bar % 4 == 0:
            place(pluck(note(0, 0), 4.5, 0.6), pos)
        pos += len(m) * beat
        bar += 1
    ir_n = int(SR * 2.8)
    ir = (rng.normal(0, 1, ir_n) * np.exp(-np.linspace(0, 7, ir_n))).astype(np.float32)
    ir[0] = 6.0
    music = _lowpass(_convolve(music, ir), 0.35)
    return music / max(1e-6, np.abs(music).max())


def blip(n_sec=0.12):
    import numpy as np
    n = int(SR * n_sec)
    f = np.linspace(880, 1760, n)
    return (np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-np.linspace(0, 6, n)) * 0.12).astype(np.float32)


# ================================================================ timeline
def plan(scenes, voice, say=print):
    """Synthesize every line, then lay the scenes out in time. Returns (scenes, events, total)."""
    t, events = 0.0, []
    lines = sum(len(s["lines"]) for s in scenes)
    done = 0
    for sc in scenes:
        sc["audio"] = []
        for cap in sc["lines"]:
            a = voice.say(cap)
            if a is not None and sc.get("radio"):
                import edit
                a = edit.radio(a, SR)
            dur = len(a) / SR if a is not None else max(1.6, len(cap.split()) / 2.7)
            sc["audio"].append((cap, a, dur))
            done += 1
            if say and done % 4 == 0:
                say(f"  voice {done}/{lines}")
        speech = sum(d + 0.35 for _, _, d in sc["audio"])
        import psyche
        trip = psyche.scene_time(sc, speech)
        if trip:
            dur, lead = trip
        elif sc["name"] == "hook":                 # the cold open: no lead-in, straight to the card and the line
            dur, lead = max(2.6, speech + 0.4), 0.0
        elif sc["name"] == "intro":
            dur, lead = max(5.0, speech + 1.6), 0.8
        elif sc["name"] == "table":
            dur, lead = (1.4, 0) if not sc["audio"] else (speech + 2.0, 0.6)
        elif sc["name"].startswith("ask"):
            dur, lead = max(speech + 1.0, 1.7 * min(3, sc.get("passes", 1))), 0.3
        elif sc["name"].startswith("drop"):
            dur, lead = REVEAL_AT + 0.9, 0          # a beat face down, the flip, a moment face up
        elif sc["name"].startswith("read"):
            dur, lead = speech + 0.8, 0.3
        elif sc["name"].startswith("card"):
            dur, lead = 0.6 + speech + 0.6, 0.45
        elif sc["name"] == "ritual":
            dur, lead = max(3.0, speech + 0.9), 0.3
        elif sc["name"] == "cast":
            dur, lead = max(6 * 0.5 + 2.5, speech + 1.2), 0.4
        elif sc["name"].startswith("piece"):
            dur, lead = 0.6 + speech + 0.9, 0.6     # the piece rises and grows, then settles back
        elif sc["name"] == "piles":
            dur, lead = max(4.2, speech + 1.5), 0.4   # long enough that choosing is a real beat, not a flash
        elif sc["name"].startswith("pile"):
            dur, lead = REVEAL_AT + speech + 1.0, 0.5
        elif sc["name"] == "end":
            dur, lead = speech + 2.8, 0.5
        elif sc["name"].startswith(("txin", "living")):
            dur, lead = max(2.6, speech + 1.3), 0.7
        elif sc["name"].startswith("tx"):
            dur, lead = speech + 1.4, 0.6
        else:
            dur, lead = speech + 0.9, 0.4
        sc["start"], sc["dur"] = t, dur
        x = t + lead
        for cap, a, d in sc["audio"]:
            events.append((x, cap, a, d))
            x += d + 0.35
        t += dur
    return scenes, events, t


def mix_audio(events, flips, total, path, sfx=()):
    import numpy as np
    N = int((total + 1) * SR)
    v = np.zeros(N, np.float32)
    for at, _, a, _ in events:
        if a is not None:
            s0 = int(at * SR)
            v[s0:s0 + len(a)] += a[:max(0, N - s0)]
    if np.abs(v).max() > 0:
        v = v / np.abs(v).max() * 0.9
    m = music_bed(total)[:N]
    m = np.pad(m, (0, N - len(m)))
    win = int(SR * 0.3)
    env = np.convolve(np.abs(v), np.ones(win, np.float32) / win, mode="same")
    m *= 0.22 * np.clip(1.0 - env * 9, 0.35, 1.0)
    for at in flips:
        b = blip()
        s0 = int(at * SR)
        m[s0:s0 + len(b)] += b[:max(0, N - s0)]
    for at, sig in sfx:
        s0 = int(max(0, at) * SR)
        m[s0:s0 + len(sig)] += sig[:max(0, N - s0)]
    fade = int(SR * 2.5)
    m[-fade:] *= np.linspace(1, 0, fade)
    m[:SR] *= np.linspace(0, 1, SR)
    out = np.clip(v + m, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


# ================================================================ pictures
ICONS = {
    "warn": ["....y....", "...yyy...", "...yky...", "..yykyy..", "..yykyy..", ".yyyyyyy.", ".yyykyyy.", "yyyyyyyyy"],
    "heart": [".rr...rr.", "rrrr.rrrr", "rrwrrrrrr", "rrrrrrrrr", ".rrrrrrr.", "..rrrrr..", "...rrr...", "....r...."],
    "ball": ["...ppp...", "..pwppp..", ".pwppppp.", ".ppppppp.", ".ppppppp.", "..ppppp..", "...ggg...", "..ggggg.."],
    "moon": ["..yyyy...", ".yyy.....", "yyy......", "yyy......", "yyy......", "yyy......", ".yyy.....", "..yyyy..."],
    "star": ["....y....", "....y....", "...yyy...", "yyyyyyyyy", ".yyyyyyy.", "..yyyyy..", ".yy...yy.", "yy.....yy"],
    "coin": ["..ggggg..", ".gyyyyyg.", "gyyykyyyg", "gyykkkyyg", "gyyykyyyg", "gyykkkyyg", ".gyykyyg.", "..ggggg.."],
    "wand": ["........y", ".......yy", "......yyy", ".....yy..", "....yy...", "...yy....", "..yy.....", ".yy......"],
    "crystal": ["....p....", "...ppp...", "..ppwpp..", ".pppwp...", "..ppwpp..", "...ppp...", "....p....", "....p...."],
    "fire": ["....o....", "...oro...", "...ryr...", "..ryoryr.", "..ryoryr.", "..ryoryr.", "...r.r...", "...rrr..."],
    "earth": ["....g....", "...ggg...", "..ggcgg..", ".ggggggg.", "..ggcgg..", "...ggg...", "....g....", "....g...."],
    "air": [".........", "ccc......", ".ccc.....", "..ccc....", "...ccc...", "....ccc..", ".....ccc.", "........."],
    "water": ["....b....", "...bbb...", "..bbbbb..", ".bbbbbbb.", "bbbwwbbb.", "bbbbbbbbb", ".bbbbbbb.", "...bbb..."],
}
ICON_RGB = {"y": (255, 204, 0), "k": (25, 25, 25), "r": (235, 40, 70), "w": (255, 255, 255),
            "p": (150, 80, 230), "g": (80, 190, 110), "b": (70, 170, 255),
            "c": (90, 225, 220), "o": (255, 140, 45)}
HEAVY = {"The Tower", "The Devil", "The Moon", "Ten of Swords", "Three of Swords", "Five of Swords",
         "Seven of Swords", "Nine of Swords", "Five of Pentacles"}
# Headlines stay gentle and true to a reading: no accusations, no promises, no fear-bait.
HOOKS = {
    "shadow": (["SHADOW WORK", "TURNING POINT", "A HARD CARD, GENTLY"],
               ["Some cards are heavy - and heavy cards still show the way through",
                "Six cards fell on their own - a few of them asked for honesty",
                "A reading about what you've been carrying, and how to set it down"]),
    "love": (["HEART MESSAGE", "LOVE & CONNECTION", "MATTERS OF THE HEART"],
             ["The cards had a lot to say about the heart",
              "A reading about the people who feel like home",
              "Six cards fell - most of them pointed to the heart"]),
    "money": (["WORK & ABUNDANCE", "PURPOSE & PATH", "BUILDING SOMETHING"],
              ["A reading about effort, timing and what you're building",
               "The cards spoke about work, worth and patience",
               "Six cards fell - here's what they said about your path"]),
    "spirit": (["SPIRIT MESSAGE", "DIVINE TIMING", "WRITTEN IN THE STARS"],
               ["If this found you, sit with it a moment",
                "Six cards fell on their own - here's what they said",
                "The deck chose these cards, not me"]),
    "calm": (["LIVE READING", "A GENTLE READING", "TONIGHT'S CARDS"],
             ["Whoever needs this - the deck chose these cards",
              "Take a breath - this one is gentle",
              "Six cards fell from the shuffle - here's what they said"]),
}
ZODIAC = "♈♉♊♋♌♍♎♏♐♑♒♓"
CELESTIAL = ["moon", "star", "★", "✦", "✧", "☀"]
SIGN_SYMBOLS = dict(zip(("aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra",
                         "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"), ZODIAC))
TITLE_DESIGNS = {
    "merlin": [
        (("crystal", "wand", "✦"), ("☾", "wand", "crystal")),
        (("✧", "crystal", "wand"), ("wand", "✦", "☽")),
        (("wand", "☾", "crystal"), ("✦", "crystal", "wand")),
    ],
    "lunar": [
        (("☾", "moon", "✦"), ("✧", "moon", "☽")),
        (("moon", "✧", "☽"), ("☾", "star", "moon")),
        (("✦", "☾", "moon"), ("moon", "☽", "✧")),
    ],
    "astrology": [
        (("✦", "☾", "star"), ("star", "☽", "✧")),
        (("☀", "✧", "moon"), ("moon", "✦", "☾")),
        (("star", "☽", "✦"), ("✧", "moon", "☀")),
    ],
    "fire": [
        (("fire", "✦", "wand"), ("✧", "fire", "☀")),
        (("☀", "fire", "star"), ("wand", "✦", "fire")),
        (("fire", "☾", "✧"), ("star", "fire", "✦")),
    ],
    "earth": [
        (("earth", "coin", "✦"), ("✧", "earth", "moon")),
        (("coin", "earth", "☾"), ("earth", "star", "✧")),
        (("earth", "✧", "coin"), ("☽", "earth", "✦")),
    ],
    "air": [
        (("air", "✦", "☾"), ("✧", "air", "star")),
        (("☀", "air", "✧"), ("air", "☽", "✦")),
        (("air", "star", "moon"), ("✦", "air", "☾")),
    ],
    "water": [
        (("water", "moon", "✦"), ("✧", "water", "☽")),
        (("☾", "water", "star"), ("water", "✦", "moon")),
        (("water", "✧", "☽"), ("star", "water", "✦")),
    ],
}
THEME_DESIGN = {"shadow": "merlin", "love": "lunar", "money": "earth", "spirit": "astrology", "calm": "merlin"}
TITLE_FRAGMENTS = {
    "shadow": ("a truth finding its way into the light", "the courage to set an old weight down", "a quiet turning point"),
    "love": ("a heart learning where it feels at home", "the tenderness beneath the question", "a softer way to stay connected"),
    "money": ("a new path beginning to take shape", "patience meeting possibility", "the work that is ready to grow"),
    "spirit": ("a small sign arriving at the right moment", "the wisdom waiting in the quiet", "a message taking shape between the stars"),
    "calm": ("a gentler way forward", "the feeling that is ready to be heard", "a little more room to breathe"),
}
_LAST_TITLE_DESIGN = None


SIGN_NAMES = r"\b(aries|taurus|gemini|cancer|leo|virgo|libra|scorpio|sagittarius|capricorn|aquarius|pisces)(?=s?\b|'s\b)"
SIGN_ELEMENT = {"aries": "fire", "leo": "fire", "sagittarius": "fire", "taurus": "earth", "virgo": "earth",
                "capricorn": "earth", "gemini": "air", "libra": "air", "aquarius": "air",
                "cancer": "water", "scorpio": "water", "pisces": "water"}


def _title_symbols(sess, theme, rng):
    """Zodiac emoji either side of the title: the sitter's sign leads with its element-mates beside it;
    with no sign known, six signs from across the wheel."""
    global _LAST_TITLE_DESIGN
    profile = dict(part.split(": ", 1) for part in sess.get("profile", "").split(", ") if ": " in part)
    from knowledge import parse_sign
    sign, element = parse_sign(profile.get("sign", ""))
    names = list(SIGN_SYMBOLS)
    if sign:
        me = sign.lower()
        mates = [n for n in names if SIGN_ELEMENT[n] == SIGN_ELEMENT[me] and n != me]
        rest = [n for n in names if n != me and n not in mates]
        rng.shuffle(rest)
        left, right = [me] + mates, rest[:3]
    else:
        for _ in range(8):
            pick = rng.sample(names, 6)
            if pick != _LAST_TITLE_DESIGN:
                break
        _LAST_TITLE_DESIGN = pick
        left, right = pick[:3], pick[3:]
    return tuple(SIGN_SYMBOLS[n] for n in left), tuple(SIGN_SYMBOLS[n] for n in right)


def make_hook(sess):
    """(left icons, right icons, title, line) for the pinned video headline."""
    if sess.get("hook"):
        h = tuple(sess["hook"])
        if len(h) == 4:
            left = h[0] if isinstance(h[0], (tuple, list)) else (h[0],)
            right = h[1] if isinstance(h[1], (tuple, list)) else (h[1],)
            return left, right, h[2], h[3]
    cards = [(c[0], bool(c[1])) for c in sess.get("spread", [])]
    names = [c for c, _ in cards]
    suit = lambda s: sum(1 for c in names if c.endswith(" of " + s))
    majors = sum(1 for c in names if " of " not in c.replace("Wheel of Fortune", "Wheel"))
    score = {"shadow": sum(c in HEAVY for c in names) * 1.5 + 0.5 * sum(r for _, r in cards),
             "love": suit("Cups") + 2 * sum(c in ("The Lovers", "Two of Cups", "Ten of Cups") for c in names),
             "money": suit("Pentacles") + 2 * sum(c in ("Wheel of Fortune", "Ten of Pentacles", "Ace of Pentacles") for c in names),
             "spirit": 0.7 * majors + 2 * sum(c in ("The Star", "The High Priestess", "Judgement", "The Hermit") for c in names),
             "calm": 1.0}
    rng = random.SystemRandom()
    theme = max(score, key=score.get)
    _, lines = HOOKS[theme]
    title = re.sub(r"\s+", " ", sess.get("video_title", "")).strip()
    if not title:
        title = rng.choice(FORTUNE_TITLES if sess.get("key") == "fortune" else TITLE_FRAGMENTS[theme])
    left, right = _title_symbols(sess, theme, rng)
    return left, right, title, fit_line(rng.choice(lines), sess)


FORTUNE_TITLES = ["What the pieces said", "Six small things fell", "A fortune on the table", "The cast doesn't lie",
                  "Read the table, not the cards"]
FORTUNE_LINES = ["Six small pieces fell on the table - here's what they said",
                 "No cards today: a fortune read from what fell",
                 "Where the pieces landed, and what they touched",
                 "Veyra reads the cast, piece by piece"]


def fit_line(line, sess):
    """The hook line, made true to the kind of reading: three or ten cards drawn, six that fell, or a cast."""
    key = sess.get("key")
    if key == "fortune":
        return random.SystemRandom().choice(FORTUNE_LINES)
    n = {"three": "Three", "predict": "Three", "celtic": "Ten"}.get(key)
    if n:
        line = re.sub(r"Six cards fell( on their own)?", f"{n} cards were drawn", line)
    return line


def zodiac_sprite(ch, style=0, G=18):
    """A zodiac sign drawn in the 8-bit style on a G x G grid (RGBA, unscaled). style 0 is the plain purple sign; the
    others are the designs used when the title names a sign: gold, element gradient, hollow, sparkles,
    drop shadow, dithered, rainbow and neon."""
    import numpy as np
    from PIL import Image, ImageDraw
    import canvas
    hi = G * 8
    img = Image.new("RGBA", (hi, hi), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((hi / 2, hi / 2 + 2), ch, fill=(255, 255, 255, 255),
                                  font=canvas.font(int(hi * (0.9 if style in (0, 3, 6, 7) else 0.78)),
                                                        "DejaVuSans-Bold.ttf"),
                                  anchor="mm", stroke_width=4, stroke_fill=(255, 255, 255, 255))
    m = np.asarray(img.resize((G, G), Image.BOX))[..., 3] > 90

    def shift(a, dy, dx):
        out = np.zeros_like(a)
        out[max(0, dy):G + min(0, dy), max(0, dx):G + min(0, dx)] = a[max(0, -dy):G - max(0, dy), max(0, -dx):G - max(0, dx)]
        return out
    ring = (shift(m, 1, 0) | shift(m, -1, 0) | shift(m, 0, 1) | shift(m, 0, -1)) & ~m
    inner = m & shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1)
    el = SIGN_ELEMENT[[n for n, g in SIGN_SYMBOLS.items() if g == ch][0]]
    c1, c2 = {"fire": ((214, 48, 32), (255, 176, 40)), "water": ((24, 84, 210), (60, 214, 240)),
              "air": ((70, 120, 230), (150, 205, 255)), "earth": ((34, 130, 56), (150, 104, 44))}[el]
    rgb = np.zeros((G, G, 3), np.uint8)
    a = np.zeros((G, G), bool)
    ys = np.arange(G)[:, None] / (G - 1)

    def paint(where, color):
        rgb[where] = color
        a[where] = True

    def grad(where, top, bottom):
        col = (np.array(top) * (1 - ys) + np.array(bottom) * ys).astype(np.uint8)
        full = np.broadcast_to(col[:, None, :] if col.ndim == 2 else col, (G, G, 3))
        rgb[where] = full[where]
        a[where] = True
    if style == 1:                                     # gold, dark outline
        paint(ring, (90, 52, 6))
        grad(m, (255, 226, 110), (200, 136, 18))
    elif style == 2:                                   # element gradient, dark outline
        paint(ring, (30, 16, 44))
        grad(m, c2, c1)
    elif style == 3:                                   # hollow: just the edge, in its element
        paint(m & ~inner, c1)
    elif style == 4:                                   # sparkles around the sign
        paint(m, (120, 60, 200))
        for cy, cx in ((2, 2), (G - 4, G - 3), (2, G - 4)):
            paint(np.zeros((G, G), bool) | (np.indices((G, G))[0] == cy) & (abs(np.indices((G, G))[1] - cx) <= 1)
                  | (np.indices((G, G))[1] == cx) & (abs(np.indices((G, G))[0] - cy) <= 1), (240, 180, 30))
    elif style == 5:                                   # pink with a drop shadow
        paint(shift(m, 2, 2) & ~m, (50, 14, 70))
        paint(m, (232, 70, 150))
    elif style == 6:                                   # dithered two-tone
        yy, xx = np.indices((G, G))
        paint(m & ((yy + xx) % 2 == 0), c1)
        paint(m & ((yy + xx) % 2 == 1), c2)
    elif style == 7:                                   # rainbow bands
        bands = ((228, 40, 40), (250, 140, 20), (240, 200, 20), (40, 170, 70), (40, 110, 230), (140, 60, 210))
        yy = np.indices((G, G))[0]
        for i, c in enumerate(bands):
            paint(m & (yy * len(bands) // G == i), c)
    elif style == 8:                                   # neon: light glow around a deep core
        paint(ring | shift(ring, 1, 0) & ~m, c2)
        paint(m, c1)
    else:                                              # the plain purple sign
        paint(m, (120, 60, 200))
    small = np.dstack([rgb, np.where(a, 255, 0).astype(np.uint8)])
    return Image.fromarray(small, "RGBA")


def line_symbols(hook, n_lines, first=3):
    """(left, right) symbol names for each headline line: `first` a side on the first line, one a side after.
    A title that names a sign uses only that sign (or signs), each in a different design ("♏|3");
    otherwise the hook's own symbols lead and the rest of the wheel follows, no sign repeated."""
    left, right, title = tuple(hook[0])[:first], tuple(hook[1])[:first], hook[2]
    named = list(dict.fromkeys(SIGN_SYMBOLS[n.lower()] for n in re.findall(SIGN_NAMES, title, re.I)))
    if named:
        styles = list(range(1, 9))
        random.Random(title).shuffle(styles)
        seq = [f"{named[i % len(named)]}|{styles[i % len(styles)]}" for i in range(2 * first + 2 * n_lines)]
        left, right = tuple(seq[:first]), tuple(seq[first:2 * first])
        rest = seq[2 * first:]
        return [(left, right)] + [((rest[2 * k],), (rest[2 * k + 1],)) for k in range(n_lines - 1)]
    rest = [g for g in SIGN_SYMBOLS.values() if g not in left + right] + [g for g in left + right if g in ZODIAC]
    return [(left, right)] + [((rest[(2 * k) % len(rest)],), (rest[(2 * k + 1) % len(rest)],)) for k in range(n_lines - 1)]


class Painter:
    def __init__(self, sess):
        import numpy as np
        from PIL import Image, ImageDraw, ImageFilter
        import canvas
        self.np, self.Image, self.ImageDraw, self.ImageFilter, self.canvas = np, Image, ImageDraw, ImageFilter, canvas
        self.sess = sess
        self.cap_font = canvas.font(40, "DejaVuSans-Bold.ttf")
        self.caps, self.screens, self.cards, self.rot = {}, {}, {}, {}
        self.hook = make_hook(sess)
        self.clock = 1e9                                  # compose() sets the frame time; promos stay static
        self.plain = None
        self.base = np.asarray(self._backdrop()).copy()
        self.intros = {}

    # ---------- static layers
    def _icon(self, name, px=6):
        if name and name[0] in ZODIAC:                     # a zodiac sign; "♏|3" picks one of its designs
            return self._zodiac_tile(name[0], px, int(name[2:]) if name[1:2] == "|" else 0)
        if name not in ICONS:                              # a star glyph, pixelated to match
            return self._glyph_icon(name, px)
        rows = ICONS[name]
        img = self.Image.new("RGBA", (len(rows[0]) * px, len(rows) * px), (0, 0, 0, 0))
        d = self.ImageDraw.Draw(img)
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    d.rectangle([i * px, j * px, i * px + px - 1, j * px + px - 1], fill=ICON_RGB[ch] + (255,))
        return img

    def _zodiac_tile(self, ch, px=6, style=0):
        small = zodiac_sprite(ch, style)
        k = max(2, round(px * 9 / small.width))
        return small.resize((small.width * k, small.height * k), self.Image.NEAREST)

    def _glyph_icon(self, ch, px=6):
        np = self.np
        small = self.Image.new("L", (26, 26), 0)
        f = self.canvas.font(19, "DejaVuSans-Bold.ttf")
        self.ImageDraw.Draw(small).text((13, 13), ch, fill=255, font=f, anchor="mm", stroke_width=1, stroke_fill=255)
        m = np.asarray(small) > 100
        if not m.any():
            return self._icon("star", px)
        ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
        m = m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        top, bot = np.array([255, 224, 120]), np.array([200, 120, 255])
        g = np.linspace(0, 1, m.shape[0])[:, None, None]
        rgb = (top * (1 - g) + bot * g).astype(np.uint8)
        rgba = np.zeros(m.shape + (4,), np.uint8)
        rgba[..., :3] = np.broadcast_to(rgb, m.shape + (3,))
        rgba[..., 3] = m * 255
        img = self.Image.fromarray(rgba, "RGBA")
        k = max(2, round(px * 9 / max(m.shape)))          # same size as the pixel sprites
        return img.resize((m.shape[1] * k, m.shape[0] * k), self.Image.NEAREST)

    def _backdrop(self):
        np, Image = self.np, self.Image
        import art
        W, H, S = OW // 8, BAND // 8, 8
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.45) / H) ** 2 * 0.8)
        hot, edge = np.array([238, 132, 42]), np.array([150, 12, 40])
        bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
        k = np.clip(r * 1.6 + (bayer[yy % 4, xx % 4] - 0.5) * 0.18, 0, 1)
        k = np.round(k * 5) / 5
        low = (hot[None, None] * (1 - k[..., None]) + edge[None, None] * k[..., None]).astype(np.uint8)
        ink = (70, 8, 26)
        v = art.veyra_pixels()
        for j, row in enumerate(v):                       # her silhouette printed on the tapestry
            for i, c in enumerate(row):
                if c is not None:
                    low[6 + j * 2:8 + j * 2, 84 + i * 2:86 + i * 2] = ink
        cy, cx, R = 50, 22, 10                            # crescent moon
        m = ((yy - cy) ** 2 + (xx - cx) ** 2 <= R * R) & ~(((yy - cy + 2) ** 2 + (xx - cx - 5) ** 2) <= (R - 1) ** 2)
        low[m] = (255, 214, 110)
        rng = random.Random(11)
        for _ in range(40):
            low[rng.randrange(H - 2), rng.randrange(W)] = (255, 236, 170)
        t = art.text_pixels("VEYRA")
        for j, row in enumerate(t):
            for i, c in enumerate(row):
                if c is not None:
                    low[4 + j, 4 + i] = ink
        low[H - 1] = (205, 160, 60)                       # gold edge where the tapestry meets the table
        img = Image.fromarray(low).resize((OW, BAND), Image.NEAREST)
        full = Image.new("RGB", (OW, OH), CLOTH)
        full.paste(img, (0, 0))
        d = self.ImageDraw.Draw(full)
        d.rounded_rectangle([22, BOX_TOP - 2, OW - 22, BOX_TOP + BOX + 2], 18, outline=(120, 124, 150), width=3)
        d.text((OW / 2, 1840), "VEYRA  ✦  8-bit AI tarot", fill=(150, 130, 200), font=self.canvas.font(28), anchor="mm")
        self.plain = np.asarray(full).copy()              # the backdrop before the title is drawn on
        self._pinned(full)
        return full

    def _title_at(self, t):
        """The pinned headline while it is being drawn: letters write on, then the white boxes and the
        zodiac emoji pop in one by one."""
        n = int(t * FPS)
        if n not in self.intros:
            img = self.Image.fromarray(self.plain.copy())
            self._pinned(img, t)
            self.intros = {n: self.np.asarray(img)}
        return self.intros[n]

    def _boxes(self, img, lines, y, f, size, icons=None, anim=None, rects=None):
        """Each line in a white box, with its own (left, right) zodiac symbols from icons (one pair per line).
        anim (title draw-on): (letters shown, box on, icons shown); None draws everything.
        Leaves the count of emoji still to pop in self._pop_left."""
        d = self.ImageDraw.Draw(img)
        left_chars = anim[0] if anim else 10 ** 6
        box_on = anim[1] if anim else True
        icons_left = anim[2] if anim else 10 ** 6
        for n, ln in enumerate(lines):
            w = d.textlength(ln, font=f)
            left_names, right_names = icons[n] if icons and n < len(icons) else ((), ())
            icon_size = max(4, size // 9)
            left_icons = [self._icon(name, icon_size) for name in left_names]
            right_icons = [self._icon(name, icon_size) for name in right_names]
            wl = sum(ic.width + 6 for ic in left_icons)
            wr = sum(ic.width + 6 for ic in right_icons)
            total = w + wl + wr
            x0 = (OW - total) / 2
            if box_on:
                d.rounded_rectangle([x0 - 18, y - 6, x0 + total + 18, y + size + 14], 14, fill=(255, 255, 255))
            order = left_icons[::-1] + right_icons          # emoji pop in from the title outward
            shown = {id(ic) for ic in order[:max(0, icons_left)]}
            icons_left -= len(order)
            ix = x0
            for ic in left_icons:
                if id(ic) in shown:
                    img.paste(ic, (int(ix), int(y + (size + 8 - ic.height) / 2)), ic)
                ix += ic.width + 6
            part = ln[:max(0, left_chars)]
            left_chars -= len(ln)
            if box_on:
                d.text((x0 + wl, y), part, fill=(0, 0, 0), font=f)
                if rects is not None:                     # where this line's letters sit (for the shimmer)
                    rects.append((int(x0 + wl), int(y - 4), int(x0 + wl + w + 2), int(y + size + 12)))
            elif part:
                d.text((x0 + wl, y), part, fill=(255, 255, 255), font=f, stroke_width=3, stroke_fill=(40, 6, 20))
            ix = x0 + wl + w + 6
            for ic in right_icons:
                if id(ic) in shown:
                    img.paste(ic, (int(ix), int(y + (size + 8 - ic.height) / 2)), ic)
                ix += ic.width + 6
            y += size + 20
        self._pop_left = icons_left
        return y

    def _wrap(self, text, f, width):
        d = self.ImageDraw.Draw(self.Image.new("RGB", (8, 8)))
        words, lines, cur = text.split(), [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if d.textlength(trial, font=f) <= width:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        return lines + [cur]

    def _pinned(self, img, t=None):
        """The headline: every line (title and hook) in its own white box with a drawn zodiac symbol on
        each side; the first title line carries three a side. t (seconds into the video) draws it on:
        letters first, then the boxes, then the emoji pop in line by line."""
        left, right, title, line = self.hook
        left, right = tuple(left), tuple(right)
        for size in (54, 48, 42, 38, 34):              # shrink until the whole title fits: never drop words
            f = self.canvas.font(size, "DejaVuSans-Bold.ttf")
            title_lines = self._wrap(title, f, OW - 450)
            if len(title_lines) <= 2:
                break
        title_lines = title_lines[:3]
        for hs in ((54, 48, 44, 40, 36) if size >= 48 else (48, 44, 40, 36)):   # the hook line: two lines at most
            hf = self.canvas.font(hs, "DejaVuSans-Bold.ttf")
            hook_lines = self._wrap(line, hf, OW - 300)
            if len(hook_lines) <= 2:
                break
        hook_lines = hook_lines[:3]
        icons = line_symbols(self.hook, len(title_lines) + len(hook_lines))
        anim = hook_anim = None
        if t is not None:
            letters = sum(len(ln) for ln in title_lines)
            anim = (int(letters * min(1.0, t / TITLE_WRITE)), t >= TITLE_WRITE,
                    int(max(0.0, t - TITLE_WRITE - 0.15) / ICON_POP))
        rects = [] if t is None else None
        y = self._boxes(img, title_lines, 270, f, size, icons[:len(title_lines)], anim, rects)
        if rects is not None and self.sess.get("shimmer_title"):
            self.shimmer_rects, self._shim = rects, None
        if t is not None:
            hook_anim = (10 ** 6, True, self._pop_left)
        if t is None or t >= TITLE_WRITE:
            self._boxes(img, hook_lines, y, hf, hf.size, icons[len(title_lines):], hook_anim)

    # ---------- per-frame layers
    def ui(self, size):
        if size not in self.screens:
            import tarot
            rows, cols, cw, ch = size
            scr = self.canvas.VirtualScreen(rows, cols)
            self.screens[size] = (scr, tarot.UI(scr, self.sess.get("plan")), self.canvas.Raster(cw, ch))
        return self.screens[size]

    def caption(self, text):
        if text not in self.caps:
            img = self.Image.new("RGB", (OW, CAP_H), CLOTH)
            for size in (40, 36, 32, 28):
                f = self.canvas.font(size, "DejaVuSans-Bold.ttf")
                lines = self._wrap(text, f, OW - 150)
                if len(lines) * (size + 20) <= CAP_H - 8:
                    break
            self._boxes(img, lines, (CAP_H - len(lines) * (size + 20)) / 2 + 6, f, size)
            self.caps[text] = self.np.asarray(img)
        return self.caps[text]

    def card_image(self, card, rev):
        key = (card, bool(rev))
        if key not in self.cards:
            import tarot, art
            scr = self.canvas.VirtualScreen(15, 22)
            ui = tarot.UI(scr, self.sess.get("plan"))
            ui.cells(0, 0, art.card_cells(card, bool(rev), 22, 15))
            px = self.canvas.Raster(18, 36).render(scr)
            face = self.Image.fromarray(px)
            pad = 14
            img = self.Image.new("RGBA", (face.width + 2 * pad, face.height + 2 * pad), (0, 0, 0, 0))
            self.ImageDraw.Draw(img).rounded_rectangle([0, 0, img.width - 1, img.height - 1], 20, fill=(245, 242, 235, 255))
            img.paste(face, (pad, pad))
            self.cards[key] = img
        return self.cards[key]

    def rotated(self, card, rev, angle):
        a = round(angle * 2) / 2
        key = (card, bool(rev), a)
        if key not in self.rot:
            im = self.card_image(card, rev).rotate(a, resample=self.Image.BICUBIC, expand=True)
            sh = self.Image.new("RGBA", im.size, (0, 0, 0, 0))
            sh.putalpha(im.getchannel("A").point(lambda v: v * 0.55))
            sh = sh.filter(self.ImageFilter.GaussianBlur(12))
            self.rot[key] = (im, sh)
            if len(self.rot) > 400:
                self.rot.clear()
        return self.rot[key]

    def keep_title(self, out):
        """Put the headline back on top after anything that touches the whole frame (fades, static,
        flashes, the psilocybin trip): every video keeps its title caption clear at the top."""
        np = self.np
        if self.plain is None:
            return out
        if self.clock < TITLE_DONE:
            band = self._title_at(self.clock)[:BAND]
            mask = (band != self.plain[:BAND]).any(axis=2)
        else:
            band = self.base[:BAND]
            if getattr(self, "_title_mask", None) is None:
                self._title_mask = (band != self.plain[:BAND]).any(axis=2)
            mask = self._title_mask
        if not out.flags.writeable:
            out = out.copy()
        out[:BAND][mask] = band[mask]
        if getattr(self, "shimmer_rects", None) and self.clock >= TITLE_DONE:
            out = self._shimmer(out, self.clock)
        return out

    SHIMMER = [(110, 0, 18), (190, 0, 35), (235, 30, 60), (255, 150, 0), (235, 30, 60), (190, 0, 35), (110, 0, 18)]

    def _shimmer(self, out, t):
        """The headline's letters (e.g. SCORPIO December MUST SEE!!!) shimmer: a red-to-gold band sweeps
        across them, on the white box, while the box and the drawn zodiac symbols stay as they are."""
        np = self.np
        if self._shim is None:                            # letter coverage, measured once from the still title
            self._shim = []
            span0 = min(r[0] for r in self.shimmer_rects)
            span = max(1, max(r[2] for r in self.shimmer_rects) - span0)
            for x0, y0, x1, y1 in self.shimmer_rects:
                region = self.base[y0:y1, x0:x1].astype(np.float32)
                alpha = (255 - region.mean(axis=2)) / 255.0
                alpha[region.min(axis=2) > 245] = 0          # pure white box: no letter here
                u = (np.arange(x0, x1, dtype=np.float32) - span0) / span
                self._shim.append((x0, y0, x1, y1, alpha[..., None], u))
        stops = np.linspace(0, 1, len(self.SHIMMER))
        pal = np.array(self.SHIMMER, np.float32)
        for x0, y0, x1, y1, alpha, u in self._shim:
            v = (u * 0.8 - t * 0.55) % 1.0                    # the band travels left to right, about 2 s a sweep
            col = np.stack([np.interp(v, stops, pal[:, c]) for c in range(3)], -1)[None, :, :]
            out[y0:y1, x0:x1] = (255 * (1 - alpha) + col * alpha).astype(np.uint8)
        return out

    def frame(self, content, cap=None, fade=1.0, held=None):
        np = self.np
        out = (self._title_at(self.clock) if self.clock < TITLE_DONE else self.base).copy()
        h, w = content.shape[:2]
        if h > BOX:
            content, h = content[:BOX], BOX
        y, x = BOX_TOP + (BOX - h) // 2, (OW - w) // 2
        region = out[y:y + h, x:x + w]
        mask = content.max(axis=2) > 0                    # black terminal background becomes the cloth
        region[mask] = content[mask]
        if cap:
            out[CAP_TOP:CAP_TOP + CAP_H] = self.caption(cap)
        if held:
            out = self.hold_up(out, *held)
        if fade < 1.0:
            out = self.keep_title((out.astype(np.float32) * max(0.0, fade)).astype(np.uint8))
        return out

    def hold_up(self, out, cards, local, dur):
        """Cards lifted toward the camera while she reads them, then set back down."""
        rise, hold_end = 0.5, max(2.2, min(4.2, dur * 0.55, dur - 0.5))
        if local > hold_end + 0.45:
            return out
        if local < rise:
            k = 1 - (1 - local / rise) ** 3
        elif local > hold_end:
            k = 1 - ((local - hold_end) / 0.45) ** 2
        else:
            k = 1.0
        img = self.Image.fromarray(out)
        n = len(cards)
        for i, (c, r) in enumerate(cards):
            base_a = (-6 if n == 1 else (-9 if i == 0 else 7)) + 2.2 * math.sin(local * 1.4 + i)
            im, sh = self.rotated(c, r, base_a)
            cx = OW * (0.58 if n == 1 else (0.36 + 0.34 * i))
            cy = 900 + 10 * math.sin(local * 1.1 + i) + (1 - k) * 1300
            px, py = int(cx - im.width / 2), int(cy - im.height / 2)
            img.paste(sh, (px + 18, py + 26), sh)
            img.paste(im, (px, py), im)
        return self.np.asarray(img)


REVEAL_AT = 0.5   # Live Reading videos: seconds the fallen card stays face down before Veyra turns it


def scene_content(p, sc, t, sess):
    """Draw one moment of a scene on the virtual terminal and return its pixels."""
    import tarot
    key, spread = sess["key"], sess["spread"]
    name, local = sc["name"], t - sc["start"]
    if name.startswith("tx"):
        size = LARGE
    elif name in ("intro", "hook", "end") or (key in ("celtic", "falling") and (name == "table" or name.startswith("card"))) \
            or name.startswith(("ask", "drop", "read")):
        size = WIDE
    elif name == "interview" or name.startswith(("crowd", "flash")):
        size = LARGE
    else:
        size = SMALL
    scr, ui, ras = p.ui(size)
    scr.clock = t
    import psyche
    if name.startswith("flash"):
        ui._psy_spread = spread
        psyche.draw_flash(ui, sc, local)
        return ras.render(scr)
    if name.startswith("crowd"):
        psyche.draw_crowd(ui, sc, local)
        return ras.render(scr)
    if name.startswith("tx"):
        transmission_frame(ui, sc, local)
    elif name in ("intro", "hook"):
        ui.mood = ui.plan["intro"]
        ui.intro_frame("", footer="")
    elif name == "interview":
        lines = sess["_transcript"]
        n = min(len(lines), 3 + int(len(lines) * min(1.0, local / max(1.0, sc["dur"] * 0.85))))
        scr.erase()
        ui.stars(18)
        ui.gcenter(0, "~ what you brought to the table ~")
        for i, (txt, col) in enumerate(lines[:n][-(ui.h - 3):]):
            ui.text(2 + i, 2, txt[: ui.w - 3], col)
    elif name == "spirits":
        ui.hold_frame(sess.get("spirit_qs", []), footer="")
    elif name.startswith(("ask", "drop", "read")):
        import textwrap
        log = sess["falls"]["log"]
        e = log[sc["event"]]
        before = sum(len(x["idx"]) for x in log[:sc["event"]])
        cards = [tuple(c) for c in sess["spread"]]
        upto = before + len(e["idx"])                # this event's card(s) are on the table from the ask on
        pairs = [p for p in sess["falls"].get("pairs", []) if max(p) < upto]
        saved_slots = sess["falls"].get("slots")
        st = {"fallen": cards[:upto], "pairs": pairs,
            "slots": saved_slots[:sc["event"] + 1] if saved_slots else None,
            "pass_n": 13, "page": [],
            "pass_t0": sc["start"] + (local // 1.7) * 1.7}
        face_down = e.get("slot", sc["event"]) if saved_slots else before   # face-up positions before this one
        one = len(e["idx"]) == 1
        ui.mood = ui.plan["wash"]
        if name.startswith("ask"):                   # the card falls face down while she asks its question
            st["page"] = textwrap.wrap(f"{e['opener']} {e['question']}", ui.w - 4)
            if local < 0.5:
                if saved_slots:
                    st["drop"] = {"t0": sc["start"], "slot": e.get("slot", sc["event"]), "cards": e["idx"]}
                else:
                    st["drop"] = {"t0": sc["start"], "idx": e["idx"]}
                foot = "a card falls..." if one else "two cards fall together..."
            else:
                st["upto"] = face_down
                foot = "it waits, face down" if one else "they wait, face down"
            ui.falling_frame(st, footer=foot)
        elif name.startswith("drop"):                # then she turns it over
            st["page"] = textwrap.wrap(f"{e['opener']} {e['question']}", ui.w - 4)
            if local < REVEAL_AT:
                st["upto"] = face_down
            else:
                st["flip"] = (tuple(e["idx"]), min(8, int((local - REVEAL_AT) / 0.6 * 9)))
            ui.falling_frame(st, footer="Veyra turns it over" if one else "Veyra turns them over")
        else:
            room = max(3, ui.h - 19)
            lines = textwrap.wrap(e["text"], ui.w - 4)
            pages = [lines[i:i + room] for i in range(0, len(lines), room)] or [[]]
            st["page"] = pages[min(len(pages) - 1, int(local / max(0.1, sc["dur"]) * len(pages)))]
            ui.falling_frame(st, footer="")
    elif name == "ritual" and key == "falling":
        ui.mood = ui.plan["wash"]
        cycle = 1.7
        st = {"fallen": [], "pairs": [], "pass_t0": sc["start"] + (local // cycle) * cycle, "pass_n": 13, "page": []}
        ui.falling_frame(st, footer="")
    elif name == "ritual":
        wash_d = sc["dur"] * 0.55
        if local < wash_d:
            ui.mood = ui.plan["wash"]
            if "_wash" not in sess:
                sess["_wash"] = ui.wash_cards(78, random.Random(3))
            ui.wash_frame(sess["_wash"], int(local * 28))
        else:
            ui.mood = ui.plan["cut"]
            ph = min(0.999, (local - wash_d) / max(0.1, sc["dur"] - wash_d))
            k, f = min(2, int(ph * 3)), ph * 3 - min(2, int(ph * 3))
            sizes = [31, 22, 25]
            piles = [list(range(sizes[i])) if i < k else None for i in range(3)]
            hand = list(range(78 - sum(sizes[:k])))
            ui.draw_cut(hand, piles, None, None, "the cards fall...", refresh=False)
            x1, y1 = ui.w // 2 - tarot.PW // 2, 16
            x2, y2 = ui.w // 2 + (k - 1) * (tarot.PW + 10) - tarot.PW // 2, 5
            ui.stack(int(y1 + (y2 - y1) * min(1, f * 1.4)), int(x1 + (x2 - x1) * min(1, f * 1.4)), sizes[k], label=False)
    elif name == "table":
        ui.mood = ui.plan["reveal"]
        if key == "falling":
            falls = sess.get("falls") or {}
            ui.fall_pairs = falls.get("pairs", [])
            ui.fall_slots = falls.get("slots")
            ui.fall_questions = falls.get("questions", [None] * 6)
        live_done = key == "falling" and (sess.get("falls") or {}).get("log")
        saved_slots = (sess.get("falls") or {}).get("slots")
        visible = len(saved_slots) if saved_slots else len(spread)
        ui.reveal_scene(key, spread, visible if live_done else 0, None, "", sess.get("domain", "inner"))
    elif name.startswith("card"):
        i = sc["card"]
        ui.mood = ui.plan["reveal"]
        if key == "falling":
            ui.fall_pairs = (sess.get("falls") or {}).get("pairs", [])
            ui.fall_questions = (sess.get("falls") or {}).get("questions", [None] * 6)
        if local < 0.6:
            ui.reveal_scene(key, spread, i, (i, min(8, int(local / 0.6 * 9))), "", sess.get("domain", "inner"))
        else:
            ui.reveal_scene(key, spread, i + 1, None, "", sess.get("domain", "inner"))
    else:   # end card
        ui.mood = "hope"
        ui.intro_frame("", lines=["Thank you for sitting with me.", "", "The cards are gathered", "", "with gratitude."], footer="")
        ui.center(ui.h - 3, "local AI  •  real randomness", 123, True)
    return ras.render(scr)


def transmission_frame(ui, sc, local):
    """The message coming through the veil: glyphs resolving into her words under a flickering Veyra.
    Long messages turn like pages, each page decoding as it is spoken."""
    import textwrap, fx
    lines = textwrap.wrap(sc.get("message", ""), ui.w - 4)
    vy = 0
    room = max(1, ui.h - 16)
    pages = [lines[i:i + room] for i in range(0, len(lines), room)] or [[]]
    pos = min(0.999, local / max(0.5, sc["dur"] - 0.6)) * len(pages)
    pg, k = min(len(pages) - 1, int(pos)), min(1.0, (pos - int(pos)) * 1.6)
    ui.scr.erase()
    ui.stars(50, int(local * 3), "channel")
    ui.veyra(vy, ui.w // 2 - 13, 3.0)
    ui.gcenter(vy + 14, "~ transmission ~", local * 0.4, "channel")
    full = "\n".join(pages[pg])
    step = int(len(full) * k)
    rng = random.Random(int(local * 12))
    shown = "".join(c if (i < step or c in " \n") else rng.choice(fx.GLYPHS) for i, c in enumerate(full))
    for j, ln in enumerate(shown.split("\n")):
        ui.gcenter(vy + 16 + j, ln, local * 0.3 + j * 0.1, "channel")


def cutaway_content(p, shot, t, c0, sc, sess):
    """One frame of a cutaway shot (the other parts of the ritual, cut into the reading)."""
    import tarot
    key, spread = sess["key"], sess["spread"]
    local = t - c0
    if shot == "wash" and key != "falling":
        scr, ui, ras = p.ui(SMALL)
    else:
        scr, ui, ras = p.ui(WIDE)
    scr.clock = t
    live = key == "falling" and (sess.get("falls") or {}).get("log")
    if shot in ("drop", "wash") and live:
        log = sess["falls"]["log"]
        ev = sc.get("event", 0)
        if sc["name"].startswith("card"):
            ev = next((n for n, e in enumerate(log) if sc["card"] in e["idx"]), 0)
        e = log[ev]
        before = sum(len(x["idx"]) for x in log[:ev])
        cards = [tuple(c) for c in spread]
        slots = sess["falls"].get("slots")
        st = {"fallen": cards[:before], "pairs": [q for q in sess["falls"].get("pairs", []) if max(q) < before],
              "slots": slots[:ev] if slots else None, "pass_n": 13, "page": [],
              "pass_t0": c0 + (local // 1.7) * 1.7}
        ui.mood = ui.plan["wash"]
        if shot == "drop":
            st["fallen"] = cards[:before + len(e["idx"])]
            st["slots"] = slots[:ev + 1] if slots else None
            if local < 0.6:
                st["fallen"] = cards[:before]
                st["slots"] = slots[:ev] if slots else None
                st["drop"] = ({"t0": c0, "slot": e.get("slot", ev), "cards": e["idx"]} if slots
                              else {"t0": c0, "idx": e["idx"]})
            else:
                st["flip"] = (tuple(e["idx"]), min(8, int((local - 0.6) / 0.5 * 9)))
        ui.falling_frame(st, footer="")
    elif shot in ("drop", "wash"):
        ui.mood = ui.plan["wash"]
        if "_wash" not in sess:
            sess["_wash"] = ui.wash_cards(78, random.Random(3))
        ui.wash_frame(sess["_wash"], int(t * 28))
    elif shot == "veil":
        ui.scr.erase()
        ui.stars(50, 3, "channel")
        ui.veyra(ui.h // 2 - 11, ui.w // 2 - 13, 2.0)
        ui.gcenter(ui.h // 2 + 5, "the veil thins...", local * 0.6, "channel")
    elif shot == "veyra":
        ui.mood = ui.plan["intro"]
        ui.intro_frame("", lines=["", "", "she turns a page", "in her notes..."], footer="")
    elif shot == "stars":
        ui.scr.erase()
        ui.stars(140, 11, "mystic")
        ui.gcenter(ui.h // 2, "☾  ✦  ☽", local * 0.5, "mystic")
    else:                                                  # the whole table, as it lies now
        ui.mood = ui.plan["reveal"]
        upto = len(spread)
        if sc["name"].startswith("card"):
            upto = sc["card"] + 1
        if key == "falling":
            falls = sess.get("falls") or {}
            ui.fall_pairs, ui.fall_slots = falls.get("pairs", []), falls.get("slots")
            ui.fall_questions = falls.get("questions", [None] * 6)
            if live and sc["name"].startswith("read"):
                upto = len(falls["slots"][:sc["event"] + 1]) if falls.get("slots") else \
                    sum(len(x["idx"]) for x in falls["log"][:sc["event"] + 1])
        ui.reveal_scene(key, spread, upto, None, "", sess.get("domain", "inner"))
    return ras.render(scr)


def held_cards(sc, t, sess):
    """Which cards she holds up in this moment: (cards, seconds into scene, scene length) or None."""
    name, local = sc["name"], t - sc["start"]
    if name.startswith("read") and (sess.get("falls") or {}).get("log"):
        cards = [tuple(c) for c in sess["falls"]["log"][sc["event"]]["cards"]]
    elif name.startswith("card") and "card" in sc:
        if local < 0.6:                                   # let the flip on the table play first
            return None
        cards, local = [tuple(sess["spread"][sc["card"]])], local - 0.6
    else:
        return None
    return cards, local, sc["dur"] - (0.6 if name.startswith("card") else 0)


def transcript(sess):
    """The interview as it appeared in the terminal."""
    import textwrap
    from spreads import SPREADS
    rows = [("› " + sess["question"], 231), ("A few things to help me feel you out.", 51)]
    prof = dict(p.split(": ", 1) for p in sess.get("profile", "").split(", ") if ": " in p)
    for label, k in (("Your age?", "age"), ("Your career, or what you do?", "career"), ("Your sex or gender?", "sex/gender"),
                     ("Your astrological sign, or its element?", "sign")):
        if prof.get(k):
            rows += [(label, 103), ("› " + prof[k], 231)]
    for i, (q, a) in enumerate(sess.get("qa", [])):
        rows += [(q, 141 if i % 2 else 51), ("› " + (a or "(no answer)"), 231)]
    rows.append(("To the spirits, I ask:", 51))
    rows += [("• " + q, 189) for q in sess.get("spirit_qs", [])]
    if sess["key"] == "falling":
        for i, q in enumerate((sess.get("falls") or {}).get("questions", [])[1:], 2):
            if q:
                rows.append((f"Before card {i} fell, you asked: {q}", 220))
    elif sess["key"] in SPREADS:
        rows += [("How shall the cards be laid?", 51), ("› " + SPREADS[sess["key"]]["name"], 231)]
    out = []
    for txt, col in rows:
        for j, ln in enumerate(textwrap.wrap(txt, 48) or [""]):
            out.append(("  " + ln if j else ln, col))
    return out


# ================================================================ the whole thing
def compose(p, titles, pop, scenes, sc, t, sess, cuts, cap, fade):
    """One finished frame: the scene or a cutaway, title cards, word pops and the cuts between them."""
    import edit
    p.clock = t                                    # the headline draws itself on over the first seconds,
    if sess.get("title_from_start"):              # unless it must be whole in frame 1 (the Facebook preview)
        p.clock = t + TITLE_DONE
    name, local = sc["name"], t - sc["start"]
    cut = next((c for c in cuts if c[0] <= t < c[1]), None)
    if name.startswith(("txin", "living")):
        out = p.frame(p.np.zeros((BOX, 1029, 3), p.np.uint8), cap, fade)
        out[BOX_TOP:BOX_TOP + BOX, 26:26 + 1029] = titles.draw(sc["title"], sc["anim"], local, sc["dur"],
                                                               "tx" if name.startswith("txin") else "living")
    elif cut:
        out = p.frame(cutaway_content(p, cut[2], t, cut[0], sc, sess), cap, fade)
    else:
        out = p.frame(scene_content(p, sc, t, sess), cap, fade, held_cards(sc, t, sess))
    # word tricks: the spoken word punches in right on the cut
    for c0, c1, shot, word, _ in cuts:
        if word and c0 - 0.15 <= t < c0 + 0.6:
            out = out.copy()
            out = pop.draw(out, word, (t - (c0 - 0.15)) / 0.75, OW / 2, BOX_TOP + BOX * 0.5)
    # the cuts themselves: a whip in and out of each cutaway
    for c0, c1, *_ in cuts:
        for edge, direc in ((c0, 1), (c1, -1)):
            if abs(t - edge) < 0.12:                      # only the picture on the cloth moves, never the words
                if not out.flags.writeable:
                    out = out.copy()
                box = out[BOX_TOP:BOX_TOP + BOX, 26:26 + 1029]
                out[BOX_TOP:BOX_TOP + BOX, 26:26 + 1029] = edit.whip(box, 1 - abs(t - edge) / 0.12, direc)
    # into the spirit realm: a burst of static; back to the living: a warm flash
    if name.startswith("txin") and local < 0.35:
        out = edit.static_burst(out, 1 - local / 0.35, int(t * 30))
    if name.startswith("tx") and not name.startswith("txin") and local < 0.2:
        out = edit.static_burst(out, 0.6 * (1 - local / 0.2), int(t * 30))
    if name.startswith("living") and local < 0.3:
        out = edit.flash(out, 1 - local / 0.3)
    nxt = scenes[scenes.index(sc) + 1] if scenes.index(sc) + 1 < len(scenes) else None
    if nxt and nxt["name"].startswith("txin") and sc["start"] + sc["dur"] - t < 0.25:
        out = edit.static_burst(out, 1 - (sc["start"] + sc["dur"] - t) / 0.25, int(t * 30))
    return p.keep_title(out)


def render(sess, out_path, voice_kind, say=print, progress=None):
    import deps
    sess = dict(sess)
    sess["_transcript"] = transcript(sess)
    voice = working_voice(voice_kind, say)
    say(f"Writing her lines and voicing them ({voice.kind or 'captions only'})...")
    import edit, psyche
    trip = bool(sess.get("psy") or psyche.active())
    script = build_script(sess)
    if trip and sess.get("key") != "fortune":   # psilocybin mode: the fast-cut trip
        script = psyche.trip_script(script, sess)
    scenes, events, total = plan(script, voice, say)
    if sess.get("promo") == "pile":                  # the description needs a timestamp per pile
        sess["pile_starts"] = [sc["start"] for sc in scenes if re.fullmatch(r"pile\d+_0", sc["name"])]
    flips = [sc["start"] + (REVEAL_AT if sc["name"].startswith("drop") else 0.25 if sc["name"] in ("hook", "reel_b") else 0)
             for sc in scenes if sc["name"].startswith(("card", "drop")) or sc["name"] in ("hook", "reel_b")]
    cuts = edit.plan_cuts(scenes, events, sess, calm=not trip)
    sfx = []
    for sc in scenes:
        if sc["name"].startswith("txin"):
            sfx.append((sc["start"] - 0.1, edit.static_sfx(SR)))
        elif sc["name"].startswith("living"):
            sfx.append((sc["start"] - 0.15, edit.static_sfx(SR, 0.3)))
    for c0, c1, shot, word, _ in cuts:
        sfx.append((c0 - 0.08, edit.swish_sfx(SR)))
        sfx.append((c1 - 0.08, edit.swish_sfx(SR)))
    say(f"Edit: {sum(1 for s in scenes if s['name'].startswith('txin'))} spirit transmissions, {len(cuts)} cutaways.")
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "audio.wav"
        say("Composing the music...")
        mix_audio(events, flips, total, wav, sfx)
        import pixelstyle
        if sess.get("promo") == "holiday":                            # her own artwork, over the night scene
            import hq
            say("Drawing the frames (HQ)...")
            made = hq.encode(scenes, events, total, wav, out_path, sess, FPS, progress)
            if made:
                thumb(sess, made, say)
            return made
        if pixelstyle.wanted(trip) or sess.get("key") == "fortune":   # the promo's 8-bit look (TAROT_VIDEO_STYLE=classic for the old one)
            say("Drawing the frames (8-bit)...")
            made = pixelstyle.encode(scenes, events, total, wav, out_path, sess, FPS, progress)
            if made:
                thumb(sess, made, say)
            return made
        p = Painter(sess)
        titles = edit.Titles(p, 1029, BOX)
        pop = edit.WordPop(p)
        cmd = [deps.ffmpeg(), "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-i", str(wav), *OUT_SCALE, "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "21", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-shortest",
               "-movflags", "+faststart", str(out_path)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        frames = int(total * FPS)
        ev = sorted(events, key=lambda e: e[0])
        say("Drawing the frames...")
        psyche.FORCE = trip
        trip_cuts = {int(sc["start"] * FPS) for sc in scenes if sc["name"].startswith(("flash", "crowd"))}
        for n in range(frames):
            psyche.CLOCK = n / FPS
            t = n / FPS
            sc = next(s for s in reversed(scenes) if s["start"] <= t) if t >= 0 else scenes[0]
            cap = sc["flash"] if "flash" in sc else next((c for at, c, _, d in ev if at <= t < at + d + 0.25), None)
            fade = 1.0 if sc["name"] != "end" else min(1.0, (total - t) / 1.2)
            out = compose(p, titles, pop, scenes, sc, t, sess, cuts, cap, fade)
            try:
                if trip:
                    out = p.keep_title(psyche.trip_frame(out, t, n in trip_cuts and (n // 3) % 2 == 0))
                proc.stdin.write(out.tobytes())
            except BrokenPipeError:
                break
            if progress and n % FPS == 0:
                progress(n / frames)
        psyche.FORCE, psyche.CLOCK = None, None
        proc.stdin.close()
        err = proc.stderr.read().decode(errors="ignore")
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg could not encode the video: " + err[-300:])
    if progress:
        progress(1.0)
    thumb(sess, out_path, say)                        # the classic look gets a cover and a caption too
    return out_path


def file_name(caption, reel=False):
    """The first four words of the caption headline, then REEL or FULL: e.g. 'TAURUS December MUST SEE!!! REEL'."""
    words = re.sub(r"[^A-Za-z0-9 '!&+-]", "", re.sub(r"\s+", " ", str(caption))).split()[:4]
    return " ".join(words + ["REEL" if reel else "FULL"])


def named_path(caption, reel=False):
    """VIDEOS/<first four words> <REEL|FULL>.mp4 (a number is added if the name is taken)."""
    name = file_name(caption, reel) if str(caption).strip() else ("Veyra reading " + ("REEL" if reel else "FULL"))
    out, n = VIDEOS / f"{name}.mp4", 2
    while out.exists():
        out, n = VIDEOS / f"{name} ({n}).mp4", n + 1
    return out


def thumb(sess, video_path, say=None):
    """A cover and the words to post with it, written next to the video. Every platform will freeze
    some arbitrary frame if you let it, and that frame never says what kind of reading this is; and
    the caption is wanted at upload time, hours later, when the session is long gone."""
    out = Path(video_path).with_suffix(".thumb.png")
    try:
        import pixelstyle
        if pixelstyle.make_thumbnail(sess, out) and say:
            say(f"Thumbnail: {out}")
    except Exception:
        out = None
    try:
        import promos
        side = Path(video_path).with_suffix(".txt")
        side.write_text(promos.description(sess, sess.get("pile_starts")))
        if say:
            say(f"Caption: {side}")
    except Exception:
        pass
    return out


def make(sess, ask=None, say=None, progress=None):
    """Check what is needed (asking before installing anything), then render. Returns a path or None."""
    import deps
    ask, say = ask or deps.default_ask, say or deps.default_say
    if not deps.ensure_python({"numpy": "numpy", "PIL": "pillow"}, ask, say, "Making a video"):
        return None
    if not deps.ensure_ffmpeg(ask, say):
        return None
    voice = deps.ensure_voice(ask, say)
    if not sess.get("hook"):                       # fix the headline now so the file is named after what the video shows
        sess["hook"] = list(make_hook(sess))
    out = named_path(sess["hook"][2], bool(sess.get("reel")))
    try:
        return render(sess, out, voice, say, progress)
    except Exception as e:
        say(f"The video could not be finished: {str(e)[:200]}")
        return None
