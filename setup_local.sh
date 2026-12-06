#!/usr/bin/env bash
# One-time setup for Veyra. Usage: bash setup_local.sh [medium|small|llama]
# Every step is optional: if one fails, Veyra still runs and asks for it again when it is needed.
cd "$(dirname "$0")"
step() { echo; echo "== $1"; }

step "Python packages"
python3 -m pip install --upgrade pip -q
# finds what's missing on this platform (Python packages, the AI engine -- built from source on CPUs without
# AVX2 -- and system tools through this system's own package manager, always asking first)
python3 doctor.py --yes || echo "(something is still missing; run: python3 doctor.py)"

# A Codespace is rented disk and a metered build: never pull gigabytes into one without being asked.
# Ask for a model there by name and it is still fetched -- it is the automatic download that stops.
NO_AUTO_MODEL=""
[ -n "${CODESPACE_NAME:-}" ] && [ -z "$1" ] && NO_AUTO_MODEL=1

step "Free AI model"
if [ -n "$NO_AUTO_MODEL" ]; then
    echo "skipped in Codespaces (nothing is downloaded here on its own)."
    echo "  Use Ollama, or fetch one deliberately: python3 models.py download qwen3-8b"
elif [ -z "$1" ] && ls models/*.gguf 2>/dev/null | grep -qv "Qwen2.5-3B-Instruct-abliterated"; then
    echo "already have one (keeping her current model; to fetch another: python3 models.py download <name>)"
else
    python3 models.py download "${1:-medium}" || echo "(model download failed; run: python3 models.py download)"
fi

step "Research helper (3B abliterated, 1.9 GB; skip with TAROT_HELPER=0)"
if [ -n "$NO_AUTO_MODEL" ]; then echo "skipped in Codespaces"
elif [ "${TAROT_HELPER:-1}" != "0" ]; then
    python3 models.py download helper || echo "(helper download failed; run: python3 models.py download helper)"
else echo "skipped"; fi

step "ffmpeg (for reading videos)"
if command -v ffmpeg >/dev/null; then echo "already installed"
elif command -v apt-get >/dev/null; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"
  $SUDO apt-get update -qq && $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq ffmpeg \
    || echo "(ffmpeg did not install; Veyra will offer again when you make a video)"
else echo "(install ffmpeg from https://ffmpeg.org to make videos)"; fi

step "Her video voice (flite, free)"
if command -v flite >/dev/null; then echo "already installed"
elif command -v apt-get >/dev/null; then
  SUDO=""; [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"
  $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq flite \
    || echo "(flite did not install; Veyra will offer again when you make a video)"
else echo "(no apt-get; Veyra will look for a voice when you make a video)"; fi

echo
python3 models.py
echo
echo "Done. Start a reading with:  python3 tarot.py"
