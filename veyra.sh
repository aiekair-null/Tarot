#!/usr/bin/env bash
# Start Veyra on her own up-to-date Python (kept in .venv here), whatever the system python3 is.
#   bash veyra.sh            start her (first run sets up .venv by itself)
#   bash veyra.sh --install  also add a `veyra` command, so from then on you just type: veyra
#   veyra chat               her chat with her windows (see the list near the end)
# Nothing here uses pacman or sudo: uv puts a separate Python inside your home folder and leaves the
# system Python (which other tools depend on) untouched.
set -e
HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
PY_VERSION="${VEYRA_PYTHON:-3.12}"
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"

if [ "$1" = "--install" ]; then
    shift
    mkdir -p "$HOME/.local/bin"
    ln -sf "$HERE/veyra.sh" "$HOME/.local/bin/veyra"
    chmod +x "$HERE/veyra.sh"
    if ! grep -qs 'HOME/.local/bin' "$HOME/.bashrc"; then
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
    fi
    echo "Installed. From any new terminal, just type: veyra"
fi

cd "$HERE"

# --- UTF-8: a locale that speaks it, and a terminal font that can draw it (no boxes for her symbols) ---
utf8=$(locale -a 2>/dev/null | grep -iE '^(en_US|C)\.utf-?8$' | head -1)
[ -z "$utf8" ] && utf8=$(locale -a 2>/dev/null | grep -iE 'utf-?8' | head -1)
if [ -n "$utf8" ]; then
    export LANG="$utf8" LC_ALL="$utf8"
else
    echo "(no UTF-8 locale on this system; to add one, as root: uncomment en_US.UTF-8 in /etc/locale.gen and run locale-gen)"
fi
FONT_DIR="$HOME/.local/share/fonts"
if [ ! -f "$FONT_DIR/DejaVuSansMono.ttf" ]; then          # her bundled font, installed for you only (no root)
    mkdir -p "$FONT_DIR" && cp assets/DejaVuSansMono*.ttf "$FONT_DIR/" && command -v fc-cache >/dev/null &&
        fc-cache -f "$FONT_DIR" >/dev/null 2>&1
fi
if [ -n "$DISPLAY" ] && command -v xrdb >/dev/null; then  # every new xterm this session uses it, in UTF-8
    printf '%s\n' 'XTerm*faceName: DejaVu Sans Mono' 'XTerm*faceSize: 10' 'XTerm*utf8: 1' 'XTerm*locale: true' \
        'UXTerm*faceName: DejaVu Sans Mono' 'UXTerm*faceSize: 10' | xrdb -merge 2>/dev/null
fi
# Open her in her own terminal, maximized: Terminology if it's installed, else uxterm with her font -- the command
# that worked before:  uxterm -fa "DejaVu Sans Mono" -fs 10.  VEYRA_TERM=uxterm (or terminology) picks one;
# skipped if we're already in it, there's no desktop, or neither is installed; VEYRA_NO_UXTERM=1 turns it off.
TERM_APP="${VEYRA_TERM:-}"
if [ -z "$TERM_APP" ]; then
    if command -v terminology >/dev/null; then TERM_APP=terminology; else TERM_APP=uxterm; fi
fi
if [ -z "$VEYRA_IN_UXTERM" ] && [ -z "$VEYRA_NO_UXTERM" ] && [ -n "$DISPLAY" ] && command -v "$TERM_APP" >/dev/null; then
    case "${1:-}" in chat|bid|out|web|tv) MAX="" ;; *) MAX="-maximized" ;; esac   # her chat lays out its own windows
    if [ "$TERM_APP" = terminology ]; then
        [ -n "$MAX" ] && MAX="-M"
        CMD="bash $(printf %q "$HERE/veyra.sh")"
        for a in "$@"; do CMD="$CMD $(printf %q "$a")"; done
        VEYRA_IN_UXTERM=1 setsid -f terminology $MAX -f "${VEYRA_TERM_FONT:-DejaVu Sans Mono/10}" -T "Veyra" \
            -e "$CMD" >/dev/null 2>&1 && exit 0
    else
        VEYRA_IN_UXTERM=1 setsid -f uxterm $MAX -fa "DejaVu Sans Mono" -fs 10 -T "Veyra" -e bash "$HERE/veyra.sh" "$@" \
            >/dev/null 2>&1 && exit 0
    fi
fi
# Her window opens maximized (-maximized / -M above); if the window manager ignored that, ask it again by window id
if [ -n "$VEYRA_IN_UXTERM" ] && [ -n "$WINDOWID" ] && ! [[ "${1:-}" =~ ^(chat|bid|out|web|tv)$ ]]; then
    if command -v wmctrl >/dev/null; then
        wmctrl -i -r "$WINDOWID" -b add,maximized_vert,maximized_horz 2>/dev/null
    elif command -v xdotool >/dev/null; then
        xdotool windowsize "$WINDOWID" 100% 100% 2>/dev/null
    fi
fi

if [ ! -x .venv/bin/python3 ]; then
    echo "First run: setting up her own Python $PY_VERSION (one time only)..."
    if ! command -v uv >/dev/null 2>&1; then
        curl -LsSf https://astral.sh/uv/install.sh | sh
        export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    fi
    uv venv --seed --python "$PY_VERSION" .venv
    source .venv/bin/activate
    bash setup_local.sh
else
    source .venv/bin/activate
fi

python3 doctor.py --quick || true                # anything she can't start without? offers to install it
export PYTHONUTF8=1

# Her research helper (Qwen2.5 3B Instruct, abliterated, 1.9 GB): fetched once, the first time it's missing.
# It reads her research and keeps a summary of long chats so her own memory lasts. TAROT_HELPER=0 skips it.
HELPER_FILE="models/Qwen2.5-3B-Instruct-abliterated.Q4_K_M.gguf"
if [ "${TAROT_HELPER:-1}" != "0" ] && [ ! -f "$HELPER_FILE" ]; then
    echo "Fetching her research helper (Qwen2.5 3B Instruct, 1.9 GB, one time only)..."
    python3 models.py download helper || echo "(couldn't fetch the helper now; she'll try again next start)"
fi

# Research mode: asked only when her chat starts (veyra chat), never when tarot.py's menu opens
# (VEYRA_RESEARCH=1 / 0 answers it ahead of time).
if [ -z "${VEYRA_RESEARCH:-}" ] && [[ "${1:-}" =~ ^(chat|bid)$ ]]; then
    if python3 doctor.py --research-ask; then export VEYRA_RESEARCH=1; else export VEYRA_RESEARCH=0; fi
fi

# The same commands the packaged launcher had (packaging/arch/veyra):
#   veyra chat [text]   her chat: portrait, "What is thy bidding?" and her windows (bidding.py)
#   veyra oracle [1|3]  the intuition oracle        veyra promo [...]  a promo video
#   veyra web           her chat as a neon page     veyra out          her output window
#   veyra setup         rebuild her engine          veyra update       pull the newest code
#   veyra <anything else>  passed to tarot.py (no argument: the menu)
case "${1:-}" in
    chat|bid)  shift; exec python3 bidding.py "$@" ;;
    oracle)    shift; exec python3 oracle.py "$@" ;;
    promo)     shift; exec python3 veyra_promo.py "$@" ;;
    web|tv)    shift; exec python3 webchat.py "$@" ;;
    out)       shift; exec python3 runner.py "$@" ;;
    setup)     shift; exec bash setup_local.sh "$@" ;;
    update)    exec git -C "$HERE" pull --rebase --autostash ;;
esac

python3 models.py pick || true                  # cloud or local brain (Enter keeps it, Esc leaves it as is)
export VEYRA_BRAIN_ASKED=1                       # so tarot.py doesn't ask it a second time
# Keep the tail of a run that dies before Python can catch it -- a segfault in a C extension, a
# killed process, or an error while the crash handler is still being imported. Python's own reports
# go to crashes/ ; this is the net underneath that.
mkdir -p crashes 2>/dev/null
LOG="crashes/last-run.log"
if command -v script >/dev/null 2>&1; then
    script -qefc "python3 tarot.py $*" "$LOG" </dev/tty
    rc=$?
else
    python3 tarot.py "$@" 2>&1 | tee "$LOG"
    rc=${PIPESTATUS[0]}
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 130 ]; then
    echo
    echo "  She stopped unexpectedly (exit $rc)."
    echo "  What was on screen is in $LOG, and any traceback is in crashes/."
    echo "  Send me whichever is newest and I can read what happened."
fi
exit "$rc"
