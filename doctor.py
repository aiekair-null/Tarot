#!/usr/bin/env python3
"""Veyra's doctor: works out what platform she's on, checks everything she depends on, and installs what's
missing -- Python packages into whichever Python is running her, system tools through this system's own
package manager (pacman, apt, dnf, zypper, apk, xbps, Termux pkg, Homebrew, winget, choco, scoop), and
always asking before touching the system.

    python3 doctor.py            check everything, then offer to install what's missing
    python3 doctor.py --check    report only, install nothing
    python3 doctor.py --yes      install missing Python packages without asking (system tools still ask)
    python3 doctor.py --quick    fast check of only what she can't start without (veyra.sh runs this)
    python3 doctor.py --no-system  never offer system-package installs

Written to run even on an old Python (3.6+), so it can explain an outdated Python instead of crashing on it.
"""
import importlib.util, os, platform, re, shutil, subprocess, sys, sysconfig, time

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = set(sys.argv[1:])
CHECK, YES, QUICK, NO_SYSTEM = "--check" in ARGS, "--yes" in ARGS, "--quick" in ARGS, "--no-system" in ARGS
MIN_PY = (3, 8)
TTY = sys.stdin.isatty()

G, Y, R, D, B, X = "\x1b[38;5;114m", "\x1b[38;5;221m", "\x1b[38;5;203m", "\x1b[38;5;245m", "\x1b[1m", "\x1b[0m"
if os.name == "nt" and "WT_SESSION" not in os.environ:
    G = Y = R = D = B = X = ""


def say(s=""):
    print(s)
    sys.stdout.flush()


def ask(q, default=True):
    if not TTY:
        return default and YES
    try:
        a = input("  {} [{}] ".format(q, "Y/n" if default else "y/N")).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return default if not a else a.startswith("y")


def run(cmd, show=True):
    """Run a command (list), streaming its output; True if it worked."""
    if show:
        say(D + "  $ " + " ".join(cmd) + X)
    try:
        return subprocess.call(cmd) == 0
    except (OSError, KeyboardInterrupt):
        return False


def out(cmd):
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL, universal_newlines=True, timeout=20)
    except Exception:
        return ""


# ---------------------------------------------------------------- what platform is this?
def os_release():
    info = {}
    try:
        with open("/etc/os-release") as f:
            for line in f:
                k, _, v = line.strip().partition("=")
                info[k] = v.strip('"')
    except OSError:
        pass
    return info


def cpu_flags():
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith(("flags", "Features")):
                    return set(line.split(":", 1)[1].split())
    except OSError:
        pass
    if sys.platform == "darwin":
        return set(out(["sysctl", "-n", "machdep.cpu.features", "machdep.cpu.leaf7_features"]).lower().split())
    return set()


def ram_gb():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    return int(line.split()[1]) / 1e6
    except OSError:
        pass
    if sys.platform == "darwin":
        try:
            return int(out(["sysctl", "-n", "hw.memsize"])) / 1e9
        except ValueError:
            return None
    if os.name == "nt":
        try:
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong), ("t", ctypes.c_ulonglong)] + \
                           [("x%d" % i, ctypes.c_ulonglong) for i in range(6)]
            m = MS()
            m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.t / 1e9
        except Exception:
            return None
    return None


TERMUX = "com.termux" in os.environ.get("PREFIX", "")
LINUX, MAC, WIN = sys.platform.startswith("linux"), sys.platform == "darwin", os.name == "nt"
REL = os_release()
DISTRO = (REL.get("ID", "") + " " + REL.get("ID_LIKE", "")).split()
ARCH = platform.machine().lower()
X86 = ARCH in ("x86_64", "amd64", "i686", "i386")
FLAGS = cpu_flags()
DESKTOP = bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) or WIN or MAC
IN_VENV = sys.prefix != getattr(sys, "base_prefix", sys.prefix)


def pkg_manager():
    if TERMUX and shutil.which("pkg"):
        return "pkg"
    order = ["pacman", "apt-get", "dnf", "zypper", "apk", "xbps-install", "emerge", "brew", "winget", "choco",
             "scoop"]
    if MAC:
        order = ["brew"]
    for m in order:
        if shutil.which(m):
            return m
    return None


PM = pkg_manager()


def device():
    try:
        sys.path.insert(0, HERE)
        import brain
        return brain.DEVICE
    except Exception:
        return ""


PS4 = device() == "ps4"                                # wants her engine built with Vulkan, for its GPU


def sudo_prefix():
    if WIN or TERMUX or PM == "brew" or (hasattr(os, "geteuid") and os.geteuid() == 0):
        return []
    for s in ("sudo", "doas"):
        if shutil.which(s):
            return [s]
    return []


INSTALL = {
    "pacman": ["pacman", "-S", "--needed", "--noconfirm"],
    "apt-get": ["apt-get", "install", "-y"],
    "dnf": ["dnf", "install", "-y"],
    "zypper": ["zypper", "--non-interactive", "install"],
    "apk": ["apk", "add"],
    "xbps-install": ["xbps-install", "-y"],
    "emerge": ["emerge", "--noreplace"],
    "pkg": ["pkg", "install", "-y"],
    "brew": ["brew", "install"],
    "winget": ["winget", "install", "-e", "--accept-package-agreements", "--accept-source-agreements", "--id"],
    "choco": ["choco", "install", "-y"],
    "scoop": ["scoop", "install"],
}

# tool -> {package manager: package name(s)}; "*" covers any manager not listed
SYSPKG = {
    "git": {"*": "git", "winget": "Git.Git"},
    "curl": {"*": "curl", "winget": "cURL.cURL"},
    "xterm": {"*": "xterm", "brew": None, "winget": None, "choco": None, "scoop": None, "pkg": None},
    "terminology": {"*": "terminology", "brew": None, "winget": None, "choco": None, "scoop": None, "pkg": None},
    "ffmpeg": {"*": "ffmpeg", "winget": "Gyan.FFmpeg", "emerge": "media-video/ffmpeg"},
    "tesseract": {"*": "tesseract", "apt-get": "tesseract-ocr", "pacman": "tesseract tesseract-data-eng",
                  "winget": "UB-Mannheim.TesseractOCR", "emerge": "app-text/tesseract"},
    "xdg-open": {"*": "xdg-utils", "brew": None, "winget": None, "choco": None, "scoop": None, "pkg": None},
    "cmake": {"*": "cmake", "winget": "Kitware.CMake"},
    "vulkan": {"pacman": "vulkan-headers vulkan-icd-loader vulkan-radeon shaderc vulkan-tools",
               "apt-get": "libvulkan-dev mesa-vulkan-drivers glslc vulkan-tools",
               "dnf": "vulkan-headers vulkan-loader-devel mesa-vulkan-drivers glslc vulkan-tools",
               "*": None},
    "compiler": {"pacman": "base-devel", "apt-get": "build-essential", "dnf": "gcc-c++ make",
                 "zypper": "gcc-c++ make", "apk": "build-base", "xbps-install": "base-devel", "pkg": "clang make",
                 "emerge": None, "brew": None, "winget": "Microsoft.VisualStudio.2022.BuildTools",
                 "choco": "visualstudio2022buildtools", "scoop": None},
}


def sys_names(tool):
    m = SYSPKG[tool]
    n = m.get(PM, m.get("*")) if PM else None
    return n.split() if n else []


def has_compiler():
    return any(shutil.which(c) for c in ("g++", "c++", "clang++", "cl"))


TERMINALS = ("terminology", "x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "mate-terminal", "kitty",
             "alacritty", "wezterm", "foot", "tilix", "terminator", "lxterminal", "qterminal", "urxvt",
             "rxvt-unicode", "st", "uxterm", "xterm")


def stale_arch():
    """On Arch, days since the package databases were last synced (installing onto a stale system is a
    partial upgrade, which can break it). None if not Arch or unknown."""
    if PM != "pacman":
        return None
    try:
        dbs = [os.path.join("/var/lib/pacman/sync", f) for f in os.listdir("/var/lib/pacman/sync")]
        return (time.time() - max(os.path.getmtime(p) for p in dbs)) / 86400
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- what she needs
# (import name, pip name, required?, what it's for)
PY = [
    ("llama_cpp", "llama-cpp-python", True, "her built-in AI engine"),
    ("huggingface_hub", "huggingface_hub", True, "downloading free models"),
    ("numpy", "numpy", True, "video frames and audio"),
    ("PIL", "pillow", True, "pixel art and images"),
    ("ddgs", "ddgs", False, "web search while she studies and researches"),
    ("youtube_transcript_api", "youtube-transcript-api", False, "reading YouTube captions"),
    ("pypdf", "pypdf", False, "reading PDFs"),
    ("mss", "mss", False, "taking screenshots to look at your screen"),
    ("rapidocr_onnxruntime", "rapidocr_onnxruntime", False, "reading text in images (OCR)"),
    ("imageio_ffmpeg", "imageio-ffmpeg", False, "a private ffmpeg for videos, if the system has none"),
]
if LINUX and not TERMUX:
    PY.append(("Xlib", "python-xlib", True, "placing her windows on the desktop"))
if WIN:
    PY.insert(0, ("curses", "windows-curses", True, "drawing the reading screen on Windows"))
    PY.append(("readline", "pyreadline3", False, "arrow keys and history at her prompt"))


def has_py(mod):
    try:
        return importlib.util.find_spec(mod) is not None
    except Exception:
        return False


def llama_works():
    """Import llama_cpp in a separate process: a build for the wrong CPU dies with Illegal instruction
    (SIGILL), which would otherwise take Veyra down the first time she thinks."""
    try:
        r = subprocess.call([sys.executable, "-c", "import llama_cpp"], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=120)
    except Exception:
        return False
    return r == 0


def vulkan_ready():
    """What building and running her engine on Vulkan needs: the headers, the loader, an AMD (RADV) driver,
    the glslc shader compiler, and vulkaninfo to check the GPU with."""
    import ctypes.util, glob
    return (os.path.exists("/usr/include/vulkan/vulkan.h") and bool(ctypes.util.find_library("vulkan")) and
            bool(glob.glob("/usr/share/vulkan/icd.d/radeon_icd*.json")) and bool(shutil.which("glslc")) and
            bool(shutil.which("vulkaninfo")))


def llama_has_gpu():
    try:
        return subprocess.call([sys.executable, "-c", "import llama_cpp, sys; "
                                "sys.exit(0 if llama_cpp.llama_supports_gpu_offload() else 3)"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120) == 0
    except Exception:
        return False


def need_source_build():
    return X86 and FLAGS and "avx2" not in FLAGS


def pip_install(names, source_build=False):
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade"]
    env = dict(os.environ)
    if source_build:
        cmd += ["--no-binary", "llama-cpp-python", "--no-cache-dir", "--force-reinstall"]
        env["CMAKE_ARGS"] = env.get("CMAKE_ARGS", "") + " -DGGML_NATIVE=ON"
        if PS4 and vulkan_ready():
            env["CMAKE_ARGS"] += " -DGGML_VULKAN=on"           # so she can think on the PS4's GPU
    elif "llama-cpp-python" in names and X86 and not MAC:
        cmd += ["--prefer-binary", "--extra-index-url", "https://abetlen.github.io/llama-cpp-python/whl/cpu"]
    if not IN_VENV and externally_managed():
        cmd.append("--user")
    say(D + "  $ " + " ".join(cmd + names) + X)
    try:
        return subprocess.call(cmd + names, env=env) == 0
    except (OSError, KeyboardInterrupt):
        return False


def externally_managed():
    try:
        return os.path.exists(os.path.join(sysconfig.get_paths()["stdlib"], "EXTERNALLY-MANAGED"))
    except Exception:
        return False


def requirements():
    try:
        with open(os.path.join(HERE, "requirements.txt")) as f:
            return {re.split(r"[<>=\s#]", l.strip(), 1)[0].lower() for l in f if l.strip() and not l.startswith("#")}
    except OSError:
        return set()


def has_pip():
    return subprocess.call([sys.executable, "-m", "pip", "--version"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL) == 0


# ---------------------------------------------------------------- report
def line(ok, name, why, note=""):
    mark = (G + "ok " if ok is True else Y + "-- " if ok is None else R + "!! ") + X
    say("  {}{:<24}{}{}".format(mark, name, D + why + X, ("  " + note) if note else ""))


def main():
    say("\n" + B + "Veyra doctor" + X + D + " -- what she needs, on this machine" + X)
    name = REL.get("PRETTY_NAME") or ("macOS " + platform.mac_ver()[0] if MAC else platform.platform())
    if TERMUX:
        name = "Android (Termux)"
    ram = ram_gb()
    say("  {}system{}  {} | {} | {} | Python {} {}".format(
        D, X, name, ARCH, ("%.1f GB RAM" % ram) if ram else "RAM unknown", platform.python_version(),
        "(her own .venv)" if IN_VENV else "(system Python)"))
    say("  {}cpu   {}  {}{}   {}package manager{} {}   {}desktop{} {}".format(
        D, X, "AVX2" if "avx2" in FLAGS else ("AVX only" if "avx" in FLAGS else (ARCH if not X86 else "no AVX")),
        "" if not need_source_build() else Y + " (engine must be built for this CPU)" + X,
        D, X, PM or "none found", D, X, "yes" if DESKTOP else "no (her extra windows need one)"))
    try:
        sys.path.insert(0, HERE)
        import brain
        if brain.DEVICE == "ps4":
            say("  " + G + "PS4" + X + "   detected: she'll use a {}-token context with a {} cache".format(
                brain.CTX_NOW, os.environ.get("TAROT_KV")))
    except Exception:
        pass
    if ram and ram < 7:
        say("  " + Y + "note" + X + "  with {:.0f} GB of memory, the 3B model fits; the 8B (~5-6 GB) likely won't "
            "run well".format(ram))
    say()

    problems = 0
    if sys.version_info < MIN_PY:
        line(False, "Python " + platform.python_version(), "too old: she needs 3.8 or newer")
        say("\n  Run " + B + "bash veyra.sh" + X + " instead: it sets up her own up-to-date Python in this folder "
            "(no system changes).")
        return 1

    # ---- system tools
    sys_missing, sys_optional = [], []
    if not shutil.which("git"):
        sys_missing.append("git")
    line(bool(shutil.which("git")), "git", "updates and saving her memory")
    if LINUX and DESKTOP and not TERMUX:
        term = next((t for t in TERMINALS if shutil.which(t)), None)
        line(bool(term), "terminal app", "her output/action/vitals windows", term or "")
        if not term:
            sys_missing.append("xterm")
        if not shutil.which("terminology"):              # the terminal she opens in, when it's there
            line(None, "terminology", "the terminal she opens in", "optional (uxterm otherwise)")
            sys_optional.append("terminology")
    if not QUICK:
        for tool, why in (("ffmpeg", "making reading videos"), ("tesseract", "OCR fallback"),
                          ("xdg-open", "opening links and files") if LINUX and not TERMUX else (None, None)):
            if tool:
                ok = bool(shutil.which(tool))
                line(True if ok else None, tool, why, "" if ok else "optional")
                if not ok:
                    sys_optional.append(tool)

    # ---- Python packages
    say()
    py_missing, py_optional = [], []
    for mod, pipname, req, why in PY:
        if QUICK and not req:
            continue
        ok = has_py(mod)
        line(True if ok else (False if req else None), pipname, why, "" if ok or req else "optional")
        if not ok:
            (py_missing if req else py_optional).append(pipname)
    broken_llama = False
    if not QUICK and has_py("llama_cpp") and not llama_works():
        broken_llama = True
        line(False, "llama-cpp-python", "installed, but crashes on import (built for a different CPU?)")
        if "llama-cpp-python" not in py_missing:
            py_missing.append("llama-cpp-python")

    if PS4 and not QUICK:
        vk = vulkan_ready()
        line(vk, "vulkan", "so she can think on the PS4's graphics chip (else: fall.back.charlie)")
        if not vk:
            sys_missing.append("vulkan")
        if has_py("llama_cpp") and not broken_llama and not llama_has_gpu():
            line(False, "llama-cpp-python", "built without Vulkan; rebuilding it with Vulkan")
            if "llama-cpp-python" not in py_missing:
                py_missing.append("llama-cpp-python")
    source_build = "llama-cpp-python" in py_missing and (need_source_build() or broken_llama or not X86 or PS4)
    if source_build:
        for t in ("cmake", "compiler"):
            ok = bool(shutil.which("cmake")) if t == "cmake" else has_compiler()
            line(ok, t, "needed to build the AI engine for this CPU")
            if not ok:
                sys_missing.append(t)

    problems = len(sys_missing) + len(py_missing)
    if not problems and not (sys_optional or py_optional) or CHECK:
        say("\n  " + (G + "All set." if not problems else R + "{} thing(s) missing.".format(problems)) + X)
        return 1 if problems else 0
    if QUICK and not problems:
        return 0

    # ---- install: system tools first (the engine build needs them)
    say()
    if (sys_missing or sys_optional) and not NO_SYSTEM:
        if not PM:
            say("  " + Y + "No package manager found" + X + "; install by hand: " + ", ".join(sys_missing + sys_optional))
        else:
            days = stale_arch()
            default = True
            if days is not None and days > 14:
                default = False
                say("  " + Y + "careful:" + X + " this Arch system last synced its package lists {:.0f} days ago. "
                    "Installing onto it without a full update first (pacman -Syu) is a partial upgrade, which "
                    "can break things. Saying no is safe; she runs without these.".format(days))
            for group, req in ((sys_missing, True), (sys_optional, False)):
                pkgs = [p for t in group for p in sys_names(t)]
                if not pkgs:
                    continue
                q = "Install {} with {}{}?".format(" ".join(pkgs), PM, "" if req else " (optional)")
                if ask(q, default and req):
                    base = INSTALL[PM]
                    if PM == "winget":
                        ok = all(run(base + [p]) for p in pkgs)
                    else:
                        ok = run(sudo_prefix() + base + pkgs)
                    say("  " + (G + "done" if ok else R + "that didn't finish") + X)

    # ---- install: Python packages into the Python running her
    if (py_missing or py_optional) and not has_pip():
        say("  pip is missing; trying to add it...")
        run([sys.executable, "-m", "ensurepip", "--upgrade"])
    if not IN_VENV and externally_managed() and (py_missing or py_optional):
        say("  " + Y + "note" + X + " this is the system's own Python; packages go to your user folder. "
            "`bash veyra.sh` gives her a separate Python instead, which is cleaner.")
    if YES:                                            # setup mode: what requirements.txt lists comes along too
        listed = [p for p in py_optional if p.lower() in requirements()]
        py_missing += listed
        py_optional = [p for p in py_optional if p not in listed]
    rest = [p for p in py_missing if p != "llama-cpp-python"]
    if rest and (YES or ask("Install required Python packages: {}?".format(" ".join(rest)))):
        pip_install(rest)
    if "llama-cpp-python" in py_missing:
        if source_build:
            say("  Building her AI engine for this CPU{} from source -- this can take 20-60 minutes on a slow "
                "machine.".format(" with Vulkan" if PS4 and vulkan_ready() else ""))
        if YES or ask("Install her AI engine (llama-cpp-python)?"):
            pip_install(["llama-cpp-python"], source_build=source_build)
    if py_optional and not QUICK and ask("Also install the optional extras: {}?".format(" ".join(py_optional)),
                                         default=False):
        pip_install(py_optional)

    # ---- re-check
    left = [p for m, p, req, _ in PY if req and not has_py(m)]
    left += [t for t in sys_missing if t not in ("cmake", "compiler", "vulkan") and not shutil.which(t)]
    if PS4 and not vulkan_ready():
        left.append("vulkan (she'll fall back to the CPU and the 3B)")
    if "llama-cpp-python" not in left and has_py("llama_cpp") and not llama_works():
        left.append("llama-cpp-python (crashes on import)")
    say("\n  " + (G + "All set -- she has everything she needs." if not left
                  else R + "Still missing: " + ", ".join(left)) + X)
    return 1 if left else 0


def ask_research():
    """The startup question: research mode? Exit 0 for yes (veyra.sh then sets VEYRA_RESEARCH=1), 1 for no.
    Enter (or no keyboard) means no."""
    if not sys.stdin.isatty():
        return 1
    try:
        a = input("\n  Research mode?  Veyra chat runs on her abliterated Qwen3 8B with her 3B helper beside it: the\n"
                  "  helper rewords each search, hunts those too, and hands her notes; they keep a research ledger. [y/N] ")
    except (EOFError, KeyboardInterrupt):
        print()
        return 1
    return 0 if a.strip().lower().startswith("y") else 1


if __name__ == "__main__":
    if "--research-ask" in ARGS:
        sys.exit(ask_research())
    sys.exit(main())
