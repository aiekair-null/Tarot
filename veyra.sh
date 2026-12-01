#!/usr/bin/env bash
# Start Veyra on her own up-to-date Python (kept in .venv here), whatever the system python3 is.
#   bash veyra.sh            start her (first run sets up .venv by itself)
#   bash veyra.sh --install  also add a `veyra` command, so from then on you just type: veyra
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
python3 models.py pick || true                  # which downloaded model to think with (Enter keeps it)
exec python3 tarot.py "$@"
