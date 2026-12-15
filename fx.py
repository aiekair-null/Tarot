"""Terminal effects: cool neon moods, animated text, and the channeling animation.
Colors are 256-color indexes (blues, violets, cyans) on black. Ctrl-C skips animation."""
import math, os, queue, random, re, shutil, sys, textwrap, threading, time
if os.name == "nt":                                   # Windows: turn on ANSI colors + UTF-8 output
    os.system("")
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

FAST = os.environ.get("TAROT_FAST") == "1"
SKIP = False
RESET = "\x1b[0m"
MOODS = {   # dark -> bright
    "calm": [17, 18, 19, 25, 31, 38, 44, 80],
    "mystic": [54, 55, 56, 57, 93, 99, 135, 141],
    "dread": [17, 53, 54, 55, 60, 61, 97, 98],
    "hope": [24, 30, 37, 44, 45, 51, 87, 123],
    "storm": [19, 21, 27, 33, 39, 45, 51, 159],
    "grief": [17, 18, 24, 60, 61, 67, 68, 110],
    "ecstatic": [57, 93, 129, 135, 141, 171, 177, 183],
    "channel": [57, 63, 69, 75, 81, 87, 123, 159],
}
FX = ("type", "shimmer", "glitch", "fade", "pulse")
SPEED = {"calm": 1.2, "mystic": 1.0, "dread": 1.5, "hope": 1.0, "storm": 0.6,
         "grief": 1.6, "ecstatic": 0.6, "channel": 1.0}
GLYPHS = "*+·:✦✧⋆˚*+·:*"          # stars and twinkles: the sparkle in her text effects (no heavy blocks)


def pause(s):
    if not (FAST or SKIP):
        time.sleep(s)


def _V(i):
    """A colour as the terminal should show it: more vivid (vivid.py)."""
    try:
        from vivid import vivid
        return vivid(int(i))
    except Exception:
        return i


def pal(mood):
    import psyche
    if psyche.active():
        return psyche.palette()
    return MOODS.get(mood, MOODS["mystic"])


def idx_at(p, x):
    x %= 2.0
    if x > 1:
        x = 2 - x
    return p[min(len(p) - 1, int(x * len(p)))]


def paint(s, p, phase=0.0, spread=0.04):
    return "".join(f"\x1b[38;5;{_V(idx_at(p, phase + i * spread))}m{c}" for i, c in enumerate(s)) + RESET


def _out(s):
    sys.stdout.write(s)
    sys.stdout.flush()


def _line(text, mood, fx):
    p, sp = pal(mood), SPEED.get(mood, 1.0)
    if fx == "type":
        for i, ch in enumerate(text):
            _out(f"\x1b[38;5;{_V(idx_at(p, i * 0.03))}m{ch}")
            pause(0.01 * sp)
        _out(RESET + "\n")
    elif fx == "glitch":
        n = len(text)
        for k in range(0, n + 1, max(1, n // 18)):
            s = "".join(text[i] if (i < k or text[i] == " ") else random.choice(GLYPHS) for i in range(n))
            _out("\r" + paint(s, p, k * 0.05))
            pause(0.05 * sp)
        _out("\r" + paint(text, p, 0.3) + "\n")
    elif fx == "fade":
        for c in p:
            _out(f"\r\x1b[38;5;{_V(c)}m{text}{RESET}")
            pause(0.07 * sp)
        _out("\n")
    elif fx == "pulse":
        for k in range(16):
            _out(f"\r\x1b[38;5;{_V(idx_at(p, 0.5 + 0.5 * math.sin(k * 0.7)))}m{text}{RESET}")
            pause(0.05 * sp)
        _out("\r" + paint(text, p, 0.3) + "\n")
    else:  # shimmer
        for k in range(18):
            _out("\r" + paint(text, p, k * 0.06))
            pause(0.05 * sp)
        _out("\r" + paint(text, p, 0.3) + "\n")


def say(text, mood="mystic", fx="type", indent=2):
    global SKIP
    mood = mood if mood in MOODS else "mystic"
    fx = fx if fx in FX else "type"
    width = max(30, min(78, shutil.get_terminal_size().columns - indent - 2))
    for para in str(text).split("\n"):
        if not para.strip():
            print()
            continue
        for ln in textwrap.wrap(para, width):
            try:
                _line(" " * indent + ln, mood, fx)
            except KeyboardInterrupt:
                SKIP = True
                _out("\r" + paint(" " * indent + ln, pal(mood), 0.3) + "\n")


def show(text, mood="hope", indent=2):
    print(" " * indent + paint(text, pal(mood), 0.3))


CTRL_W = "\x17"


class Back(BaseException):
    """Esc: go back one level. Raised by every prompt and choice screen; each mode catches it and steps back
    (a BaseException, so the many `except Exception` blocks let it through, like Ctrl+C)."""


_ANSI = __import__("re").compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x01\x02]")


def read_line(prompt="", history=None):
    """One line from the keyboard, in Veyra's own small line editor (so a single Esc can mean 'back'):
      Enter ends it; Backspace / Delete / Ctrl+U edit it; Left / Right / Home / End move along it;
      Up / Down walk `history` (a list, newest last, if given); Ctrl+W opens the control room (returned as \x17);
      Esc on its own raises Back. Ctrl+C still interrupts. Falls back to input() when there is no terminal."""
    try:
        import termios, select, shutil
        fd = sys.stdin.fileno()
        if not os.isatty(fd):
            raise OSError
        old = termios.tcgetattr(fd)
    except Exception:
        return input(prompt.replace("\x01", "").replace("\x02", ""))
    shown = prompt.replace("\x01", "").replace("\x02", "")
    plen = len(_ANSI.sub("", shown))
    buf, cur, pend = [], 0, b""
    hist = list(history or [])
    hpos, draft = len(hist), ""
    width = lambda: max(20, shutil.get_terminal_size((80, 24)).columns)
    state = {"cur": 0}                                   # where the terminal's cursor is, counted in characters

    def redraw():
        W = width()
        up = (plen + state["cur"]) // W
        s = "\r" + (f"\x1b[{up}A" if up else "") + shown + "".join(buf) + "\x1b[J"
        end = plen + len(buf)
        back_rows = end // W - (plen + cur) // W
        s += (f"\x1b[{back_rows}A" if back_rows > 0 else "") + "\r"
        col = (plen + cur) % W
        s += f"\x1b[{col}C" if col else ""
        _out(s)
        state["cur"] = cur

    new = termios.tcgetattr(fd)
    new[3] &= ~(termios.ICANON | termios.ECHO)            # one key at a time, echoed by us (Ctrl+C still works)
    new[6][termios.VMIN], new[6][termios.VTIME] = 1, 0
    try:
        termios.tcsetattr(fd, termios.TCSANOW, new)
        _out(shown)
        sys.stdout.flush()
        while True:
            ch = os.read(fd, 1)
            if not ch:
                if not buf:
                    raise EOFError
                break
            if ch == b"\x1b":
                seq = b""
                while select.select([fd], [], [], 0.05)[0]:      # an arrow or function key sends more at once
                    seq += os.read(fd, 1)
                    if seq[:1] not in (b"[", b"O") or (len(seq) > 1 and 64 <= seq[-1] <= 126):
                        break
                if not seq:
                    _out("\n")
                    raise Back()
                key = seq[-1:]
                if key == b"D" and cur > 0:
                    cur -= 1
                elif key == b"C" and cur < len(buf):
                    cur += 1
                elif key in (b"H",) or seq in (b"[1~", b"[7~"):
                    cur = 0
                elif key in (b"F",) or seq in (b"[4~", b"[8~"):
                    cur = len(buf)
                elif seq == b"[3~" and cur < len(buf):           # Delete
                    del buf[cur]
                elif key in (b"A", b"B") and hist:
                    if hpos == len(hist):
                        draft = "".join(buf)
                    hpos = max(0, hpos - 1) if key == b"A" else min(len(hist), hpos + 1)
                    buf = list(hist[hpos] if hpos < len(hist) else draft)
                    cur = len(buf)
                else:
                    continue
                redraw()
                continue
            if ch in (b"\r", b"\n"):
                cur = len(buf)
                redraw()
                _out("\n")
                break
            if ch == b"\x17":                                    # Ctrl+W: the control room
                _out("\n")
                return "".join(buf) + "\x17"
            if ch in (b"\x7f", b"\x08"):
                if cur > 0:
                    del buf[cur - 1]
                    cur -= 1
                    if cur == len(buf):
                        _out("\b \b") if (plen + cur + 1) % width() else redraw()
                        state["cur"] = cur
                    else:
                        redraw()
                continue
            if ch == b"\x15":                                    # Ctrl+U: clear the line
                buf, cur = [], 0
                redraw()
                continue
            if ch == b"\x01":                                    # Ctrl+A / Ctrl+E: start / end
                cur = 0
                redraw()
                continue
            if ch == b"\x05":
                cur = len(buf)
                redraw()
                continue
            if ch == b"\x04":
                if not buf:
                    raise EOFError
                continue
            if ch < b" " and ch != b"\t":
                continue
            pend += ch
            try:
                c = pend.decode("utf-8")
            except UnicodeDecodeError:
                if len(pend) < 4:
                    continue                                     # the rest of a multi-byte letter is coming
                c = pend.decode("utf-8", "ignore")
            pend = b""
            buf.insert(cur, c)
            cur += 1
            if cur == len(buf):                                  # typing at the end: just echo it
                _out(c)
                state["cur"] = cur
            else:
                redraw()
        return "".join(buf)
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, old)


def _input_keep_ctrl_w():
    return read_line("")


def prompt(mood="storm"):
    while True:
        ans = read_line(f"\x1b[38;5;{_V(pal(mood)[-1])}m  › {RESET}")
        if CTRL_W in ans:
            open_control()
            continue
        return ans.strip()


class _Keys:
    """Watch for Ctrl+W while a reading streams (cbreak mode: Ctrl+C still works)."""

    def __enter__(self):
        self.fd, self.old = None, None
        try:
            import termios, tty
            if sys.stdin.isatty():
                self.fd = sys.stdin.fileno()
                self.old = termios.tcgetattr(self.fd)
                tty.setcbreak(self.fd)
        except Exception:
            self.fd = None
        self.win = self.fd is None and os.name == "nt" and sys.stdin.isatty()
        return self

    def ctrl_w(self):
        if self.win:                                  # Windows: no termios, read the console directly
            import msvcrt
            hit = False
            while msvcrt.kbhit():
                hit = hit or msvcrt.getwch() == CTRL_W
            return hit
        if self.fd is None:
            return False
        import select
        hit = False
        while select.select([sys.stdin], [], [], 0)[0]:
            ch = os.read(self.fd, 1)
            if not ch:
                break
            hit = hit or ch == b"\x17"
        return hit

    def suspend(self):
        if self.fd is not None:
            import termios
            termios.tcsetattr(self.fd, termios.TCSANOW, self.old)

    def resume(self):
        if self.fd is not None:
            import tty
            tty.setcbreak(self.fd)

    def pause_for_room(self):
        self.suspend()
        open_control()
        self.resume()

    def __exit__(self, *a):
        if self.fd is not None:
            import termios
            termios.tcsetattr(self.fd, termios.TCSANOW, self.old)


def banner(text, mood="mystic", frames=30):
    cols = shutil.get_terminal_size().columns
    line = text.center(cols - 1)
    print()
    for k in range(frames):
        _out("\r" + paint(line, pal(mood), k * 0.05, 0.02))
        pause(0.05)
    print("\n")


def run_with_animation(fn, min_frames=40, titles=("~ channeling the spirit realm ~", "words coming through now...")):
    """Animate 'channeling...' while fn() runs in a thread; returns fn's result (or None)."""
    res = {}

    def work():
        try:
            res["v"] = fn()
        except Exception:
            res["v"] = None
    t = threading.Thread(target=work, daemon=True)
    t.start()
    cols, k, order = shutil.get_terminal_size().columns, 0, ["mystic", "storm", "dread", "channel"]
    while t.is_alive() or k < min_frames:
        title = titles[0] if k < 20 else titles[-1]
        _out("\r\x1b[2K" + paint(title.center(cols - 1), SHEEN, k * 0.045, 0.03))
        time.sleep(0.002 if FAST else 0.06)
        k += 1
    _out("\r\x1b[2K")
    return res.get("v")


TAG = re.compile(r"^\s*\[\s*(?:mood\s*[=:]\s*(\w+))?[\s;,]*(?:fx\s*[=:]\s*(\w+))?\s*\]\s*", re.I)


def parse_segments(text):
    """Split a reading into ('text', body, mood, fx) and ('channel',...) segments."""
    segs = []
    for para in re.split(r"\n\s*\n", text.strip()):
        p = para.strip()
        if not p:
            continue
        if p.upper().startswith("[CHANNEL]"):
            segs.append(("channel", "", None, None))
            p = p[9:].strip()
            if not p:
                continue
        m = TAG.match(p)
        mood = fx = None
        if m:
            mood, fx = (m.group(1) or "").lower() or None, (m.group(2) or "").lower() or None
            p = p[m.end():]
        segs.append(("text", p, mood, fx))
    return segs


def strip_tags(text):
    return re.sub(r"\[(?:\s*mood|\s*fx|CHANNEL)[^\]]*\]", "", text, flags=re.I)


def print_cells(rows, indent=2):
    """Print art cell rows (from art.py) as ANSI, centered if indent is None."""
    import art
    cols = shutil.get_terminal_size().columns
    pad = max(0, (cols - len(rows[0])) // 2) if indent is None else indent
    for ln in art.ansi(rows):
        print(" " * pad + ln)


def play_stream(gen, default_mood="mystic", on_channel=None,
                titles=("~ the cards are speaking ~", "~ Veyra is listening ~")):
    """Show a reading while it is still being written: each finished line is rendered with its
    own mood and effect; a shimmering title waits in between. Returns the full text."""
    q, END = queue.Queue(), object()

    def work():
        try:
            for piece in gen:
                q.put(piece)
        except Exception as e:
            q.put(f"\n(the connection to the other side wavered: {str(e)[:80]})")
        q.put(END)
    threading.Thread(target=work, daemon=True).start()
    buf, full, finished, k, pending = "", [], False, 0, [None, None]
    cols = shutil.get_terminal_size().columns
    keys = _Keys().__enter__()

    def render(line):
        line = re.sub(r"^\s*#+\s*|\*\*|__", "", line).strip()
        if not line:
            return
        if line.upper().startswith("[CHANNEL]"):
            if on_channel:
                keys.suspend()                     # she may ask for Enter: normal typing again
                try:
                    on_channel()
                finally:
                    keys.resume()
            line = line[9:].strip()
            if not line:
                return
        m = TAG.match(line)
        if m and m.group(0).strip():
            mood, fxn = (m.group(1) or "").lower() or None, (m.group(2) or "").lower() or None
            line = line[m.end():].strip()
            if not line:                       # tag alone on its line: apply to the next one
                pending[:] = [mood, fxn]
                return
        else:
            mood, fxn = pending
        pending[:] = [None, None]
        say(strip_tags(line), mood or default_mood, fxn or "type")

    try:
        return _stream_loop(q, END, keys, buf, full, finished, k, cols, titles, render)
    finally:
        keys.__exit__()


def _stream_loop(q, END, keys, buf, full, finished, k, cols, titles, render):
    while True:
        if keys.ctrl_w():
            _out("\r\x1b[2K")
            keys.pause_for_room()
        try:
            while True:
                item = q.get_nowait()
                if item is END:
                    finished = True
                    break
                buf += item
                full.append(item)
        except queue.Empty:
            pass
        if "\n" in buf:
            line, buf = buf.split("\n", 1)
            _out("\r\x1b[2K")
            render(line)
            continue
        if finished:
            _out("\r\x1b[2K")
            render(buf)
            break
        title = titles[(k // 40) % len(titles)]
        _out("\r\x1b[2K" + paint(title.center(cols - 1), SHEEN, k * 0.045, 0.03))
        time.sleep(0.06)
        k += 1
    return "".join(full)


# Veyra's own shimmer: dark purple and deep blue rising to bright white, sliding across the words.
SHEEN = [53, 54, 55, 17, 18, 19, 56, 57, 63, 69, 105, 147, 189, 195, 231, 255]


def shimmer_until(text, done, indent=2):
    """Hold a line on screen, shimmering, until done() is true."""
    if FAST:
        print(" " * indent + text)
        return
    k = 0
    while not done():
        _out("\r" + " " * indent + paint(text, SHEEN, k * 0.045, 0.05))
        time.sleep(0.05)
        k += 1
    _out("\r" + " " * indent + paint(text, SHEEN, 0.5, 0.05) + "\n")
MOODS["sheen"] = SHEEN
SPEED["sheen"] = 1.0


# ---- the animated chooser: Up/Down (or a number) picks, Enter confirms, Esc steps back --------------------
# "ocean": white foam riding purple and deep-blue swells.  "transmute": red letters that keep turning into
# alchemical signs and back.  "plain": no animation.
OCEAN = [26, 27, 33, 39, 63, 99, 135, 141, 147, 153, 189, 195, 231, 255]
EMBER = [124, 160, 196, 197, 203, 210, 203, 196, 160]
ALCHEMY = "☉☽☿♀♂♃♄△▽⊕✶✧"
ALCHEMY_ASCII = "*+#%&$@?"


def _ocean(text, t):
    import math
    out, top = [], len(OCEAN) - 1
    for i, ch in enumerate(text):
        v = 0.5 + 0.32 * math.sin(i * 0.33 - t * 2.4) + 0.18 * math.sin(i * 0.11 + t * 1.1)
        out.append(f"\x1b[38;5;{_V(OCEAN[max(0, min(top, int(v * top + 0.5)))])}m{ch}")
    return "".join(out) + RESET


def _transmute(text, t, state, glyphs):
    import random
    frame = int(t * 20)
    for i, ch in enumerate(text):                          # a few letters start turning each frame
        if ch.strip() and i not in state and random.random() < 0.015:
            state[i] = (random.choice(glyphs), frame + random.randint(2, 7))
    out = []
    for i, ch in enumerate(text):
        g = state.get(i)
        if g and g[1] <= frame:
            del state[i]
            g = None
        if g:
            out.append(f"\x1b[1;38;5;{_V(217)}m{g[0]}\x1b[22m")
        else:
            shade = EMBER[int((t * 3 + i * 0.12) % len(EMBER))]
            out.append(f"\x1b[38;5;{_V(shade)}m{ch}")
    return "".join(out) + RESET


DEAD_GLYPHS = "\u2591\u2592\u2593\u25a0\u25a1\u2022\u00b7\u2500\u253c\u2592ABCDEF0123456789\u00a7\u00b6\u2020"
DEAD_ASCII = "#%*.:-=+?!/\\|_0123456789ABCDEF"


def _dead_row(width, t, row, unicode_ok=True):
    """A row of the terminal above, still shimmering with whatever was in it. Not random noise --
    the same cells each time, decaying and reviving on their own clocks, so it reads as something
    left behind rather than as static."""
    pool = DEAD_GLYPHS if unicode_ok else DEAD_ASCII
    out = []
    for x in range(width):
        seed = (x * 7919 + row * 104729) % 9973
        life = math.sin(t * (0.3 + (seed % 17) / 34.0) + seed) 
        if life < 0.55:
            out.append(" ")
            continue
        ch = pool[(seed + int(t * (1 + seed % 3))) % len(pool)]
        shade = 236 + int((life - 0.55) / 0.45 * 6)
        out.append(f"\x1b[38;5;{shade}m{ch}")
    return "".join(out) + RESET


def choose_shimmer(options, default=0, prompt="", unicode_ok=True):
    """options: [(label, style)]. Returns the chosen index; raises Back on Esc. Falls back to a typed
    number when there's no real terminal (or TAROT_FAST=1)."""
    n = len(options)
    try:
        import termios, tty, select
        fd = sys.stdin.fileno()
        if FAST or not os.isatty(fd) or not sys.stdout.isatty():
            raise OSError
        old = termios.tcgetattr(fd)
    except Exception:
        for i, (label, _style) in enumerate(options):
            print(f"  {label}")
        a = input(f"  {prompt}[Enter = {default + 1}]: ").strip()
        return int(a) - 1 if a.isdigit() and 1 <= int(a) <= n else default

    glyphs = ALCHEMY if unicode_ok else ALCHEMY_ASCII
    marks = ("▸ ", "  ") if unicode_ok else ("> ", "  ")
    sel, states, t0 = default, [{} for _ in options], time.time()
    hint = f"  {prompt}\x1b[2m↑/↓ · Enter · Esc keeps it\x1b[22m" if unicode_ok else f"  {prompt}up/down, Enter, Esc keeps it"
    DEAD = 0 if FAST else 3                        # rows of the terminal above, still shimmering
    # The trace runs to the bottom of the terminal, not a fixed six rows. The point of the colour
    # is that your pick follows you all the way down the screen, so it has to actually reach the
    # bottom; stopping partway reads as the line giving up.
    TRACE = max(6, shutil.get_terminal_size((80, 24)).lines - (0 if FAST else 3) - n - 3)
    H, V, TOP, BOT, TIP = ("─", "│", "┐", "┘", "◄") if unicode_ok else ("-", "|", "+", "+", "<")
    HEAD = "▼" if unicode_ok else "v"
    rows_total = DEAD + n + 1 + TRACE
    trace = {"on": False, "step": 0, "path": [], "tint": ""}

    def build_path(col, run=6, depth=4, back=None):
        """Out along the chosen row, a corner down, the drop, then a corner left and the arrow."""
        back = run + 12 if back is None else back
        p = [(0, col + i, H) for i in range(run)]
        p.append((0, col + run, TOP))
        p += [(d, col + run, V) for d in range(1, depth + 1)]
        p.append((depth + 1, col + run, BOT))
        p += [(depth + 1, col + run - 1 - i, H) for i in range(back - 1)]
        p.append((depth + 1, col + run - back, TIP))
        return p

    def draw(first=False, final=False):
        t = time.time() - t0
        W = max(20, shutil.get_terminal_size((80, 24)).columns - 4)   # one screen row per option, always
        s = [] if first else [f"\x1b[{rows_total - 1}A"]
        for r in range(DEAD):                      # the dead band, fading in toward the options
            s.append("\r\x1b[2K  " + _dead_row(min(W, 58), t * (0.5 + r * 0.25), r, unicode_ok) + "\n")
        for i, (label, style) in enumerate(options):
            label = label[:W]
            if style == "ocean":
                body = _ocean(label, t if not final else 0.4)
            elif style == "transmute":
                body = _transmute(label, t, states[i] if not final else {}, glyphs)
            else:
                body = label
            dim = "" if i == sel else "\x1b[2m"
            row = f"{marks[0] if i == sel else marks[1]}{body}\x1b[22m{RESET}"
            s.append(f"\r\x1b[2K{dim}{row}")
            s.append(_trace_on_row(i - sel) + "\n")
        s.append("\r\x1b[2K" + (hint if not final else "") + RESET)
        s.append(_trace_on_row(n - sel) + "\n")
        for r in range(1, TRACE):
            s.append("\r\x1b[2K" + _trace_on_row(n - sel + r) + "\n")
        _out("".join(s))

    def _trace_on_row(dr):
        """Whatever the arrow has drawn on the row dr below the chosen one, as absolute columns."""
        if not trace["on"]:
            return ""
        cells = {c: ch for (d, c, ch) in trace["path"][:trace["step"]] if d == dr}
        if trace["step"] < len(trace["path"]):     # the live head, out in front of the line
            hd, hc, _ = trace["path"][trace["step"]]
            if hd == dr:
                cells[hc] = HEAD if hd else trace["path"][trace["step"]][2]
        if not cells:
            return ""
        out = []
        for c in sorted(cells):
            out.append(f"\x1b[{max(1, c)}G{trace['tint']}{cells[c]}{RESET}")
        return "".join(out)

    try:
        tty.setcbreak(fd)
        _out("\x1b[?25l")
        draw(first=True)
        while True:
            draw()
            if not select.select([fd], [], [], 0.05)[0]:
                continue
            k = os.read(fd, 16)
            if k == b"\x1b" and select.select([fd], [], [], 0.06)[0]:
                k += os.read(fd, 16)                       # the rest of an arrow key's escape sequence
            if k in (b"\x1b[A", b"\x1bOA", b"k"):
                sel = (sel - 1) % n
            elif k in (b"\x1b[B", b"\x1bOB", b"j", b"\t"):
                sel = (sel + 1) % n
            elif k in (b"\r", b"\n"):
                break
            elif k.isdigit() and 1 <= int(k) <= n:
                sel = int(k) - 1
                break
            elif k == b"\x1b":
                raise Back
            elif k == b"\x03":
                raise KeyboardInterrupt
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        try:
            if not FAST:                       # the arrow travels while the options keep shimmering
                trace["tint"] = "\x1b[38;5;45m" if options[sel][1] == "ocean" else "\x1b[38;5;203m"
                trace["path"] = build_path(max(len(l) for l, _ in options) + 4)
                trace["on"] = True
                for step in range(len(trace["path"]) + 1):
                    trace["step"] = step
                    draw()
                    time.sleep(0.05 if step <= 7 else 0.022)
            draw(final=True)
        finally:
            _out("\x1b[?25h")
    return sel
