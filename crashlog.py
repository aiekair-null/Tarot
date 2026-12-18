"""Keep the last of what was on screen, so a crash in a window that closes can still be read.

A terminal app that dies takes its own error message with it: the window shuts, and whatever would
have told you what happened is gone. This keeps a rolling tail of everything printed, and on an
unexpected stop writes that tail, the traceback and a little about the machine into crashes/.

It is deliberately dumb. No network, no uploads, nothing to configure, and it never raises from
inside its own handler -- a crash reporter that crashes is worse than none.

    import crashlog; crashlog.install()        # once, at the top of the program

Ctrl-C and a clean exit are not crashes and write nothing. Everything else does."""
import datetime
import io
import os
import platform
import sys
import traceback
from pathlib import Path

LINES = int(os.environ.get("VEYRA_CRASH_LINES", "40"))      # how much of the tail to keep
MAXLEN = int(os.environ.get("VEYRA_CRASH_LINE_MAX", "400"))  # longest single line kept
HERE = Path(__file__).resolve().parent
DIR = Path(os.environ.get("VEYRA_CRASH_DIR", HERE / "crashes"))
KEEP = 20                                                   # how many reports to keep around
_tail: list = []


def _last_state(line):
    """What a terminal would actually be showing: everything before the final \r was overwritten."""
    return line.rsplit("\r", 1)[-1] if "\r" in line else line


def _push(line):
    """Add one line to the rolling tail, truncated so a single runaway line cannot swallow it."""
    if len(line) > MAXLEN:
        line = line[:MAXLEN] + f"  ...[{len(line) - MAXLEN} more characters cut]"
    _tail.append(line)
    if len(_tail) > LINES:
        del _tail[0]
_installed = False


class _Tee:
    """Passes everything through untouched and remembers the last LINES lines of it."""

    def __init__(self, stream, label):
        self._s, self._label, self._buf = stream, label, ""

    def write(self, text):
        try:
            self._buf += text
            while "\n" in self._buf:
                line, self._buf = self._buf.split("\n", 1)
                _push(f"{self._label} {_last_state(line)}")
            # A progress bar overwrites itself with \r and never sends a newline. Without this the
            # whole bar -- every percent of it -- piles up as one enormous line and pushes the lines
            # that actually say what happened out of the tail. Keep only what a terminal would show.
            if "\r" in self._buf:
                self._buf = self._buf.rsplit("\r", 1)[1]
        except Exception:
            pass
        return self._s.write(text)

    def __getattr__(self, name):
        return getattr(self._s, name)


def note(text):
    """Put a line in the tail without printing it -- for things worth having in a report that the
    person on the other side of the screen does not need to see."""
    _push(f"..  {text}")


def _strip_ansi(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == "\x1b":
            j = i + 1
            while j < len(s) and s[j] not in "mHJKABCDGhlsu":
                j += 1
            i = j + 1
            continue
        out.append(s[i])
        i += 1
    return "".join(out)


def write_report(exc_type, exc, tb, why="crash"):
    """The report itself. Returns its path, or None if even this could not be done."""
    try:
        DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        path = DIR / f"{why}-{stamp}.txt"
        head = io.StringIO()
        print(f"Veyra {why} report  {datetime.datetime.now():%Y-%m-%d %H:%M:%S}", file=head)
        print(f"  command   {' '.join(sys.argv)}", file=head)
        print(f"  python    {platform.python_version()} on {platform.platform()}", file=head)
        print(f"  cwd       {os.getcwd()}", file=head)
        for k in ("TAROT_VIDEO_RES", "TAROT_VOICE", "TAROT_VOICE_FX", "TAROT_FAST",
                  "CODESPACE_NAME", "TERM"):
            if os.environ.get(k):
                print(f"  {k:9} {os.environ[k]}", file=head)
        try:                                                # the commit, so a report dates itself
            import subprocess
            rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE,
                                 capture_output=True, text=True, timeout=5).stdout.strip()
            if rev:
                print(f"  commit    {rev}", file=head)
        except Exception:
            pass
        print(f"\n--- the last {len(_tail)} lines on screen " + "-" * 32, file=head)
        for line in _tail:
            print(_strip_ansi(line).rstrip(), file=head)
        print("\n--- what went wrong " + "-" * 44, file=head)
        if exc_type is not None:
            traceback.print_exception(exc_type, exc, tb, file=head)
        else:
            print(f"({why}: no exception)", file=head)
        path.write_text(head.getvalue())
        _prune()
        return path
    except Exception:
        return None                                         # never raise out of the handler


def _prune():
    try:
        reports = sorted(DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime)
        for old in reports[:-KEEP]:
            old.unlink()
    except Exception:
        pass


def _hook(exc_type, exc, tb):
    if issubclass(exc_type, KeyboardInterrupt):             # not a crash; she was told to stop
        sys.__excepthook__(exc_type, exc, tb)
        return
    path = write_report(exc_type, exc, tb)
    try:
        sys.stderr.write("\x1b[0m\n")
        traceback.print_exception(exc_type, exc, tb)
        if path:
            sys.stderr.write(f"\nThis was written down: {path}\n"
                             f"Send me that file and I can read what happened.\n")
    except Exception:
        pass


def install(tee=True):
    """Call once, as early as possible. Safe to call twice."""
    global _installed
    if _installed:
        return
    _installed = True
    sys.excepthook = _hook
    if tee:
        try:
            sys.stdout = _Tee(sys.stdout, "  ")
            sys.stderr = _Tee(sys.stderr, "! ")
        except Exception:
            pass
    try:                                                    # a crash in a thread is still a crash
        import threading
        if hasattr(threading, "excepthook"):
            def _thread_hook(args):
                if issubclass(args.exc_type, KeyboardInterrupt):
                    return
                write_report(args.exc_type, args.exc_value, args.exc_traceback, "thread-crash")
            threading.excepthook = _thread_hook
    except Exception:
        pass


def latest():
    try:
        return max(DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime)
    except Exception:
        return None


if __name__ == "__main__":
    reports = sorted(DIR.glob("*.txt"), key=lambda p: p.stat().st_mtime, reverse=True) if DIR.exists() else []
    if "--last" in sys.argv and reports:
        print(reports[0].read_text())
    elif reports:
        print(f"{len(reports)} report(s) in {DIR}:")
        for r in reports:
            first = next((l for l in r.read_text().splitlines() if "Error" in l or "error" in l), "")
            print(f"  {r.name}   {first[:70]}")
        print("\npython3 crashlog.py --last   to read the newest")
    else:
        print(f"No crash reports in {DIR}. Good.")
