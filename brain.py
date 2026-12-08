"""Veyra's brain. Free and local first; nothing here sends a bill.

Order tried (unless TAROT_BACKEND says otherwise):
  1. llama  - a GGUF model running INSIDE this program via llama-cpp-python (the built-in model)
  2. ollama - an Ollama server on this machine (http://localhost:11434)
  3. openai - any local OpenAI-compatible server at TAROT_LOCAL_URL (LM Studio, llama.cpp server...)
  4. none   - no model: Veyra reads from her scripted knowledge, which is complete on its own.
Hugging Face's paid router is only used if you explicitly set TAROT_BACKEND=hf.

Get the built-in model:  python models.py download        (one-time, free, ~2.1 GB, Qwen2.5 3B)
"""
import json, os, sys, threading, urllib.request
from pathlib import Path

MODELS_DIR = Path(os.environ.get("TAROT_MODELS_DIR", "models"))
ACTIVE = MODELS_DIR / "active.txt"
OLLAMA = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
if not OLLAMA.startswith("http"):
    OLLAMA = "http://" + OLLAMA

# Free GGUF files (public, no token needed). key: (repo, file, size, note)
DEFAULT = "medium"
CATALOG = {
    "medium": ("Qwen/Qwen2.5-3B-Instruct-GGUF", "qwen2.5-3b-instruct-q4_k_m.gguf", "2.1 GB",
               "DEFAULT: rich readings; 2-5 min per reading on 2 cores (the ritual covers the wait)"),
    "qwen3-8b": ("Qwen/Qwen3-8B-GGUF", "Qwen3-8B-Q4_K_M.gguf", "5.0 GB",
                 "Qwen3 8B, higher capacity; needs about 5 GB of disk and more memory"),
    "qwen3-8b-abl": ("bartowski/mlabonne_Qwen3-8B-abliterated-GGUF", "mlabonne_Qwen3-8B-abliterated-Q4_K_M.gguf",
                     "5.0 GB", "Qwen3 8B abliterated (refusals removed by mlabonne); same size and speed as qwen3-8b"),
    "small": ("Qwen/Qwen2.5-1.5B-Instruct-GGUF", "qwen2.5-1.5b-instruct-q4_k_m.gguf", "1.1 GB",
              "faster, simpler readings; for slow machines"),
    "llama": ("bartowski/Llama-3.2-3B-Instruct-GGUF", "Llama-3.2-3B-Instruct-Q4_K_M.gguf", "2.0 GB",
              "a different voice, similar size to medium"),
    "helper": ("mradermacher/Qwen2.5-3B-Instruct-abliterated-GGUF", "Qwen2.5-3B-Instruct-abliterated.Q4_K_M.gguf",
               "1.9 GB", "RESEARCH HELPER (3B abliterated): reads her search results and pages, keeps a summary "
               "of long chats, does study and reflection; runs beside her main model, never as it"),
}
HELPER = "helper"
OLLAMA_PREFER = ("qwen3", "qwen2.5", "llama3", "gemma", "mistral", "phi")
BRIDGE = MODELS_DIR / "bridge.txt"      # the Ollama model chosen at startup; empty means run a local file
CHOICE = MODELS_DIR / "brain.json"      # cloud or local, and which model on each
OPENROUTER = os.environ.get("OPENROUTER_URL", "https://openrouter.ai/api/v1").rstrip("/")


def choice():
    try:
        return json.loads(CHOICE.read_text())
    except Exception:
        return {}


def set_choice(**kw):
    d = choice()
    d.update(kw)
    try:
        CHOICE.parent.mkdir(parents=True, exist_ok=True)
        CHOICE.write_text(json.dumps(d, indent=1))
    except Exception:
        pass
    return d


def openrouter_key():
    return (os.environ.get("OPENROUTER_API_KEY") or os.environ.get("OPENROUTER_KEY")
            or choice().get("openrouter_key") or "").strip()


# What to put at the top of the list, in order, with why. Matched loosely against whatever
# OpenRouter is actually serving that day, so an id that disappears costs a line rather than a crash.
# Checked December 2026; the free roster turns over fast, so treat the notes as a starting point.
RECOMMENDED = [
    ("hermes-4-405b",            "405B", "character writing and voice; the usual pick when a base model reads dry"),
    ("nemotron-3-ultra",         "550B", "the biggest free one, 1M context; reasoning, so it can run long"),
    ("trinity-large",            "big",  "built for storytelling and roleplay specifically"),
    ("deepseek-v4.1-flash",      "big",  "most-used for roleplay; fast, 1M context, unmoderated"),
    ("nemotron-3.5-super",       "big",  "1M context, quicker than Ultra"),
    ("minimax-m3.1-flash",       "big",  "holds a scene well and answers quickly"),
    ("gemma-4-31b",              "31B",  "small and fast; good when the lines are short"),
    ("llama-4",                  "big",  "solid all-rounder"),
    ("qwen-3",                   "big",  "even-handed, good at following a format"),
    ("mistral-large",            "big",  "clean prose, less padding than most"),
]


def params_of(name):
    """Billions of parameters out of a model id: 550b-a55b -> 550, hermes-4-405b -> 405."""
    import re
    m = re.findall(r"(\d+(?:\.\d+)?)\s*b\b", name.lower())
    return max((float(x) for x in m), default=0.0)


def ranked_models(limit=10):
    """The shortlist: the recommended ones that are actually being served, in order, then the biggest
    free models left over. Each entry is (id, note, free, context)."""
    raw = openrouter_raw()
    if not raw:
        return []
    def free(m):
        p = m.get("pricing") or {}
        try:
            return float(p.get("prompt", 1)) == 0 and float(p.get("completion", 1)) == 0
        except Exception:
            return False
    out, taken = [], set()
    for frag, size, note in RECOMMENDED:
        hit = next((m for m in raw if frag in m.get("id", "").lower()
                    and free(m) and m["id"] not in taken), None)
        if hit:
            taken.add(hit["id"])
            out.append((hit["id"], note, True, hit.get("context_length") or 0))
    rest = sorted((m for m in raw if free(m) and m["id"] not in taken),
                  key=lambda m: params_of(m["id"]), reverse=True)
    for m in rest:
        if len(out) >= limit:
            break
        n = params_of(m["id"])
        out.append((m["id"], f"{n:g}B" if n else "free", True, m.get("context_length") or 0))
    return out[:limit]


def openrouter_ok():
    """Does this key actually work? /api/v1/key needs authentication, unlike /models, which is public
    and will happily answer a key that is wrong, expired or absent. Returns (ok, why not)."""
    key = openrouter_key()
    if not key:
        return False, "no OPENROUTER_API_KEY"
    try:
        req = urllib.request.Request(OPENROUTER + "/key", headers={"Authorization": "Bearer " + key})
        with urllib.request.urlopen(req, timeout=12) as r:
            json.load(r)
        return True, ""
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return False, ("OpenRouter rejected the key (401). Check it at openrouter.ai/settings/keys "
                           "-- a key that was pasted into a terminal may have lost characters.")
        return False, f"OpenRouter answered {e.code}"
    except Exception as e:
        return False, f"could not reach OpenRouter: {str(e)[:90]}"


def openrouter_raw():
    try:
        req = urllib.request.Request(OPENROUTER + "/models",
                                     headers={"Authorization": "Bearer " + openrouter_key()})
        with urllib.request.urlopen(req, timeout=12) as r:
            return json.load(r).get("data", [])
    except Exception:
        return []


def openrouter_models(limit=60):
    """What OpenRouter will serve this key. Free models first -- they are the ones worth defaulting
    to, and the list is otherwise hundreds long."""
    try:
        req = urllib.request.Request(OPENROUTER + "/models",
                                     headers={"Authorization": "Bearer " + openrouter_key()})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.load(r).get("data", [])
    except Exception:
        return []
    def free(m):
        p = m.get("pricing") or {}
        try:
            return float(p.get("prompt", 1)) == 0 and float(p.get("completion", 1)) == 0
        except Exception:
            return False
    ids = [m["id"] for m in sorted(data, key=lambda m: (not free(m), m.get("id", "")))]
    return ids[:limit]


def params(name):
    """Billions of parameters read out of an Ollama name: qwen3:8b -> 8.0, llama3.3:70b -> 70.0."""
    import re
    m = re.findall(r"(\d+(?:\.\d+)?)\s*b\b", name.lower())
    return max((float(x) for x in m), default=0.0)


def flavour(name):
    """abliterated / uncensored / dolphin cuts, against everything else."""
    n = name.lower()
    return "abliterated" if any(w in n for w in ("abliterat", "uncensor", "dolphin", "nemo-instruct-abl")) else "instruct"


def bridge_choice():
    try:
        return BRIDGE.read_text().strip()
    except Exception:
        return ""


KV_TYPES = {"f16": 1, "q8_0": 8, "q4_0": 2}          # TAROT_KV: the context cache's precision (ggml type ids)


def is_ps4():
    """Running Linux on a PS4 (any model: original, Slim, Pro)? TAROT_DEVICE=ps4 forces it (anything else set
    there rules it out). Otherwise any one of these, each seen on real PS4 Linux installs:
      - DMI calls the machine a PlayStation 4 (newer kernels: "Sony Interactive Entertainment Inc. PlayStation 4")
      - the CPU's model name starts with DG1 (DG1000.., DG1101.., DG1201.., DG1501.. -- never "Jaguar")
      - a Sony-made PCI device (its Aeolia/Belize/Baikal southbridge) alongside an AMD family-22 (Jaguar) CPU;
        a Sony device alone isn't enough, since a PS5 running Linux has those too (with a Zen 2 CPU)"""
    dev = os.environ.get("TAROT_DEVICE", "").lower()
    if dev:
        return dev == "ps4"
    if not sys.platform.startswith("linux"):
        return False
    try:
        if "playstation 4" in Path("/sys/class/dmi/id/product_name").read_text().lower():
            return True
    except OSError:
        pass
    model, family = "", ""
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            k, _, v = line.partition(":")
            k = k.strip()
            if k == "model name" and not model:
                model = v.strip()
            elif k == "cpu family" and not family:
                family = v.strip()
    except OSError:
        pass
    if model.upper().startswith("DG1"):
        return True
    if family == "22":
        try:
            return any((d / "vendor").read_text().strip().lower() == "0x104d"
                       for d in Path("/sys/bus/pci/devices").iterdir())
        except OSError:
            pass
    return False


def gguf_shape(path):
    """Layer count, KV-head count and key/value widths from a .gguf file's header, without loading the model:
    what decides how many bytes each token of context costs. None if the file can't be read."""
    import struct
    want, got, arch = ("block_count", "attention.head_count_kv", "attention.head_count", "attention.key_length",
                       "attention.value_length", "embedding_length", "context_length"), {}, None
    sizes = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
    fmts = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}
    try:
        with open(path, "rb") as f:
            if f.read(4) != b"GGUF":
                return None
            version, = struct.unpack("<I", f.read(4))
            if version < 2:
                return None
            _tensors, nkv = struct.unpack("<QQ", f.read(16))

            def string():
                n, = struct.unpack("<Q", f.read(8))
                return f.read(n).decode("utf-8", "replace")

            def value(t):
                if t == 8:
                    return string()
                if t == 9:
                    et, n = struct.unpack("<IQ", f.read(12))
                    if et == 8:
                        for _ in range(n):
                            string()
                    elif et == 9:
                        raise ValueError("nested array")
                    else:
                        f.seek(sizes[et] * n, 1)
                    return None
                return struct.unpack(fmts[t], f.read(sizes[t]))[0]

            for _ in range(nkv):
                key = string()
                t, = struct.unpack("<I", f.read(4))
                v = value(t)
                if key == "general.architecture":
                    arch = v
                elif arch and key.startswith(arch + ".") and key[len(arch) + 1:] in want:
                    got[key[len(arch) + 1:]] = v
                if arch and {"block_count", "attention.head_count_kv"} <= set(got) and \
                        ("attention.key_length" in got or {"embedding_length", "attention.head_count"} <= set(got)) \
                        and "context_length" in got:
                    break
    except (OSError, ValueError, KeyError, struct.error):
        return None
    if "block_count" not in got:
        return None
    heads = got.get("attention.head_count") or 1
    kv_heads = got.get("attention.head_count_kv") or heads
    head_dim = (got.get("embedding_length") or 0) // heads
    return {"layers": got["block_count"], "kv_heads": kv_heads,
            "k_dim": got.get("attention.key_length") or head_dim,
            "v_dim": got.get("attention.value_length") or head_dim,
            "trained_ctx": got.get("context_length")}


AUTO_NOTE = ""                                       # set by auto_ctx when the model itself won't fit
KV_BYTES = {"f16": 2.0, "q8_0": 34 / 32, "q4_0": 18 / 32}   # bytes per cached value, by cache type


def mem_available_mb():
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def auto_ctx(path, kv="q8_0,q4_0", reserve_mb=500, compute_mb=450, low=2048):
    """The biggest context that fits in memory right now: what's available, minus `reserve_mb` left for the
    system, minus the model file and her working buffers, divided by what one token of cache costs for this
    model and cache type. Rounded down to 1024; never past what the model was trained for (with YaRN, Qwen3
    may go 4x that). None if it can't be worked out."""
    shape, avail = gguf_shape(path), mem_available_mb()
    if not shape or not avail:
        return None
    k, v = ([x.strip() for x in kv.split(",")] + [kv.split(",")[0].strip()])[:2]
    per_token = shape["layers"] * shape["kv_heads"] * (shape["k_dim"] * KV_BYTES.get(k, 2.0) +
                                                        shape["v_dim"] * KV_BYTES.get(v, 2.0))
    free_mb = avail - reserve_mb - Path(path).stat().st_size / 2**20 - compute_mb
    ctx = int(free_mb * 2**20 / per_token) // 1024 * 1024 if per_token else 0
    global AUTO_NOTE
    if ctx < low:
        AUTO_NOTE = ("only {} MB free -- not enough for {} plus a usable context and your {} MB reserve. "
                     "Pick a smaller model (the 3B fits easily) or free some memory.".format(
                         avail, Path(path).name, reserve_mb))
    cap = (shape.get("trained_ctx") or 32768) * (4 if "qwen3" in Path(path).name.lower() else 1)
    return max(low, min(ctx, cap))


def vulkan_status():
    """(True, "") if her engine was built with GPU support and a real Vulkan GPU is present, else (False, reason
    in the words fall.back.charlie shows). A software renderer (llvmpipe) doesn't count -- that's the CPU."""
    try:
        import llama_cpp
        if not llama_cpp.llama_supports_gpu_offload():
            return False, "VULKAN NOT INSTALLED"
    except Exception:
        return False, "VULKAN NOT INSTALLED"
    import ctypes.util, shutil, subprocess
    if not ctypes.util.find_library("vulkan") and not Path("/usr/lib/libvulkan.so.1").exists():
        return False, "VULKAN NOT INSTALLED"
    if not shutil.which("vulkaninfo"):
        return True, ""                                # can't double-check; let the load itself decide
    try:
        out = subprocess.run(["vulkaninfo", "--summary"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True, timeout=20).stdout
    except Exception:
        return True, ""
    gpus = [l for l in out.splitlines() if "deviceType" in l and "CPU" not in l]
    names = [l for l in out.splitlines() if "deviceName" in l and "llvmpipe" not in l.lower()]
    return (True, "") if gpus and names else (False, "NO VULKAN GPU FOUND")


def ps4_plan(chosen):
    """The PS4 order: Vulkan + 8B, then Vulkan + 3B, then the CPU + 3B (fall.back.charlie). Returns
    [(model path, gpu layers, fallback reason)] for the models that are actually downloaded."""
    files = sorted(MODELS_DIR.glob("*.gguf")) if MODELS_DIR.exists() else []
    pick = lambda tag: (chosen if tag in chosen.name.lower() else
                        next((f for f in files if tag in f.name.lower()), None))
    m8, m3 = pick("8b"), pick("3b")
    small = m3 or (min(files, key=lambda f: f.stat().st_size) if files else chosen)
    ok, reason = vulkan_status()
    plan = []
    if ok:
        plan += [(m, -1, "") for m in (m8, m3) if m]
    return plan + [(small, 0, reason or "VULKAN FAILED")]


def charlie(reason, out=None, secs=3.0):
    """fall.back.charlie: flashing red letters with yellow !!!! flashing on both sides, for when the PS4 had to
    drop to the CPU and the 3B. Flashes for `secs` (letters and bangs taking turns), then stays on screen with
    the terminal's own blink."""
    import time as _t
    out = out or sys.stdout
    text, bang = f"fall.back.charlie initiated, [{reason}]", "!!!!"
    R, Y, OFF, X = "\x1b[1;38;5;196m", "\x1b[1;38;5;226m", "\x1b[38;5;52m", "\x1b[0m"
    frames = int(secs / 0.25)
    for i in range(frames):
        lit = i % 2 == 0
        out.write("\r  " + (Y if not lit else OFF) + bang + "  " + (R if lit else OFF) + text + "  " +
                  (Y if not lit else OFF) + bang + X)
        out.flush()
        _t.sleep(0.25)
    out.write("\r  \x1b[5m" + Y + bang + "  " + R + text + "  " + Y + bang + X + "\n")
    out.flush()


def find_gguf():
    """The GGUF to load: TAROT_GGUF, then the explicit 8B default, then active.txt."""
    p = os.environ.get("TAROT_GGUF")
    if p and Path(p).exists():
        return Path(p)
    try:                                               # the model you picked with `models.py use` wins
        a = MODELS_DIR / ACTIVE.read_text().strip()
        if a.is_file() and a.name != CATALOG[HELPER][1]:
            return a
    except Exception:
        pass
    qwen3 = MODELS_DIR / CATALOG["qwen3-8b"][1]
    if qwen3.exists():
        ACTIVE.write_text(qwen3.name)
        return qwen3
    pref = MODELS_DIR / CATALOG[DEFAULT][1]
    if pref.exists():
        return pref
    found = sorted((f for f in MODELS_DIR.glob("*.gguf") if f.name != CATALOG[HELPER][1]), key=lambda f: f.stat().st_mtime, reverse=True) if MODELS_DIR.exists() else []
    return found[0] if found else None


def download(key=DEFAULT, log=print, asked=True):
    """Fetch a free GGUF from Hugging Face (a plain file download, not paid inference).

    asked=False means nobody requested this one -- a default, a fallback, a convenience. Those never
    run in a Codespace: it is rented disk, and gigabytes should arrive only when you say so.
    The research helper is never made the active (main) model."""
    if not asked and os.environ.get("CODESPACE_NAME"):
        log("Not downloading a model here: a Codespace fetches one only when you ask for it by name.")
        return None
    repo, fname, size, _ = CATALOG[key]
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    dest = MODELS_DIR / fname
    if not dest.exists():
        log(f"Downloading {fname} ({size}) from huggingface.co/{repo} ...")
        try:
            from huggingface_hub import hf_hub_download
            hf_hub_download(repo, fname, local_dir=str(MODELS_DIR))
        except Exception:                     # missing, or installed but its DLL will not load
            url = f"https://huggingface.co/{repo}/resolve/main/{fname}"
            tmp = dest.with_suffix(".part")
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Veyra/2"})) as r, \
                    open(tmp, "wb") as f:
                total, got = int(r.headers.get("Content-Length", 0)), 0
                while chunk := r.read(1 << 20):
                    f.write(chunk)
                    got += len(chunk)
                    if total:
                        sys.stdout.write(f"\r  {got * 100 // total:3d}%  {got >> 20} / {total >> 20} MB")
                        sys.stdout.flush()
            print()
            tmp.replace(dest)
    if key != HELPER:
        ACTIVE.write_text(fname)
    return dest


def _get_json(url, timeout=2.0, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def ollama_models():
    try:
        return [m["name"] for m in _get_json(OLLAMA + "/api/tags").get("models", [])]
    except Exception:
        return []



class NoThink:
    """Drops <think>...</think> blocks from a token stream, even when a tag is split across pieces.
    An unfinished think block (the model ran out of tokens mid-thought) is dropped too."""
    OPEN, CLOSE = "<think>", "</think>"

    def __init__(self):
        self.buf, self.inside, self.started = "", False, False

    @staticmethod
    def _partial(text, tag):
        """How many characters at the end of text could be the start of tag."""
        for k in range(min(len(tag) - 1, len(text)), 0, -1):
            if text.endswith(tag[:k]):
                return k
        return 0

    def feed(self, piece):
        self.buf += piece
        out = []
        while True:
            if self.inside:
                i = self.buf.find(self.CLOSE)
                if i < 0:
                    self.buf = self.buf[-(len(self.CLOSE) - 1):]
                    break
                self.buf, self.inside = self.buf[i + len(self.CLOSE):], False
                if not self.started:
                    self.buf = self.buf.lstrip()
                continue
            i, j = self.buf.find(self.OPEN), self.buf.find(self.CLOSE)
            if j >= 0 and (i < 0 or j < i):          # a stray closing tag: just remove it
                self.buf = self.buf[:j] + self.buf[j + len(self.CLOSE):]
                continue
            if i >= 0:
                if self.buf[:i]:
                    out.append(self.buf[:i])
                self.buf, self.inside = self.buf[i + len(self.OPEN):], True
                continue
            keep = max(self._partial(self.buf, self.OPEN), self._partial(self.buf, self.CLOSE))
            text, self.buf = (self.buf[:-keep], self.buf[-keep:]) if keep else (self.buf, "")
            if not self.started:
                text = text.lstrip()
            if text:
                self.started = True
                out.append(text)
            break
        return out

    def flush(self):
        text, self.buf = ("" if self.inside else self.buf), ""
        return [text] if text and (self.started or text.strip()) else []


class ThinkTap:
    """Same tag-finding as NoThink, but tags each piece (is_think, text) instead of dropping the <think>
    content -- so a caller that wants to show her reasoning live can, while one that doesn't still gets a
    clean answer out of the (False, text) pieces."""
    OPEN, CLOSE = NoThink.OPEN, NoThink.CLOSE
    _partial = staticmethod(NoThink._partial)

    def __init__(self):
        self.buf, self.inside, self.started = "", False, False

    def feed(self, piece):
        self.buf += piece
        out = []
        while True:
            tag = self.CLOSE if self.inside else self.OPEN
            if self.inside:
                i = self.buf.find(self.CLOSE)
                if i < 0:
                    keep = len(self.CLOSE) - 1
                    text, self.buf = self.buf[:-keep] if keep else self.buf, self.buf[-keep:] if keep else ""
                    if text:
                        out.append((True, text))
                    break
                think, self.buf = self.buf[:i], self.buf[i + len(self.CLOSE):]
                if think:
                    out.append((True, think))
                self.inside = False
                if not self.started:
                    self.buf = self.buf.lstrip()
                continue
            i, j = self.buf.find(self.OPEN), self.buf.find(self.CLOSE)
            if j >= 0 and (i < 0 or j < i):          # a stray closing tag: just remove it
                self.buf = self.buf[:j] + self.buf[j + len(self.CLOSE):]
                continue
            if i >= 0:
                if self.buf[:i]:
                    out.append((False, self.buf[:i]))
                self.buf, self.inside = self.buf[i + len(self.OPEN):], True
                continue
            keep = max(self._partial(self.buf, self.OPEN), self._partial(self.buf, self.CLOSE))
            text, self.buf = (self.buf[:-keep], self.buf[-keep:]) if keep else (self.buf, "")
            if not self.started:
                text = text.lstrip()
            if text:
                self.started = True
                out.append((False, text))
            break
        return out

    def flush(self):
        text, self.buf = self.buf, ""
        return [(self.inside, text)] if text else []


class Brain:
    def __init__(self, connect=True):
        self.lock = threading.RLock()
        self.kind, self.label, self.err = "none", "scripted knowledge (no model)", ""
        self.fallback, self.load_errors, self.on_gpu = "", [], False
        self.llm = self.client = None
        self.url = self.model = ""
        self.headers = {}
        self.progress = 0
        self.load_stage = "waking"
        if connect:
            self.connect()

    def verify(self, timeout=45):
        """Ask for one token and see who answers. Connecting only means an address resolved; this is
        what tells you a model is actually loaded and willing, and what it calls itself."""
        if self.kind in ("none", ""):
            return None
        try:
            if self.kind in ("ollama", "openai", "openrouter"):
                body = {"model": self.model, "messages": [{"role": "user", "content": "hi"}],
                        "max_tokens": 1, "stream": False}
                req = urllib.request.Request(self.url + "/chat/completions", json.dumps(body).encode(),
                                             {"Content-Type": "application/json", **getattr(self, "headers", {})})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.load(r).get("model") or self.model
            if self.kind == "llama":
                list(self.stream([{"role": "user", "content": "hi"}], max_tokens=1, wait=False))
                return self.model or self.label
        except Exception as e:
            self.err = str(e)[:200]
            return None
        return self.model or self.label

    @property
    def online(self):
        return self.kind != "none"

    @property
    def local(self):
        return self.kind in ("llama", "ollama", "openai")

    # ---- connecting ------------------------------------------------------------
    def connect(self, prefer=None):
        prefer = (prefer or os.environ.get("TAROT_BACKEND", "auto")).lower()
        self.progress, self.load_stage = 5, "looking for a model"
        self.kind, self.label, self.err, self.llm, self.client = "none", "scripted knowledge (no model)", "", None, None
        self.headers = {}
        if prefer in ("none", "scripted", "off"):
            return self
        where = choice().get("where", "")
        order = [prefer] if prefer != "auto" else (["openai"] if os.environ.get("TAROT_LOCAL_URL") else []) + ["llama", "ollama"]
        if prefer == "auto":
            if where == "cloud":                     # her mind in the cloud, the bridge as the net,
                order = ["openrouter", "ollama", "llama"]     # and a local 3B as the floor
            elif bridge_choice() or os.environ.get("CODESPACE_NAME"):
                order = ["openai"] * (1 if os.environ.get("TAROT_LOCAL_URL") else 0) + ["ollama", "llama"]
        notes = []
        for k in order:
            try:
                if getattr(self, "_try_" + k)():
                    self.kind = k
                    self.progress, self.load_stage = 100, "Veyra is awake"
                    return self
            except Exception as e:
                notes.append(f"{k}: {str(e)[:120]}")
        self.err = "; ".join(notes) or "no model found"
        self.progress, self.load_stage = 100, "scripted knowledge is ready"
        return self

    def _try_llama(self):
        path = find_gguf()
        if not path:
            raise RuntimeError("no .gguf in models/ (run: python models.py download)")
        self.progress, self.load_stage = 25, "finding the familiar pages"
        try:
            from llama_cpp import Llama  # noqa: F401
        except Exception:                     # missing, or installed but its DLL will not load
            raise RuntimeError("llama-cpp-python not installed (run: bash setup_local.sh)")
        self.fallback = ""
        attempts = ps4_plan(path) if DEVICE == "ps4" else \
            [(path, int(os.environ.get("TAROT_GPU_LAYERS", "0")), "")]
        errors = []
        for model, gpu_layers, fallback in attempts:
            where = "the graphics chip (Vulkan)" if gpu_layers else "the CPU"
            self.progress, self.load_stage = 45, f"warming the candle: {model.name} on {where}"
            try:
                self.llm = self._load(model, gpu_layers)
            except Exception as e:                    # out of graphics memory, driver trouble, ...
                errors.append(f"{model.name} on {where}: {e}")
                self.llm = None
                continue
            path, self.fallback, self.on_gpu = model, fallback, bool(gpu_layers)
            break
        if self.llm is None:
            raise RuntimeError("couldn't load any model -- " + "; ".join(errors))
        self.load_errors = errors
        self.progress, self.load_stage = 100, "Veyra is awake"
        self.label = f"built-in {path.name}" + (" on Vulkan" if self.on_gpu else "") + \
            (f" ({self.ctx // 1024}k context)" if getattr(self, "ctx", 0) else "")
        return True

    def _load(self, path, gpu_layers):
        from llama_cpp import Llama
        ctx, reserve = plan_ctx(path)                         # room for the helper too, if it fits beside her
        ctx = ctx or (CTX_NOW if CTX_AUTO else int(os.environ.get("TAROT_CTX", "8192")))
        self.ctx = ctx
        base = dict(model_path=str(path), n_ctx=ctx,
                    n_threads=int(os.environ.get("TAROT_THREADS", os.cpu_count() or 2)),
                    n_gpu_layers=gpu_layers, verbose=False)
        extra = {}
        # TAROT_KV: context-cache precision, like llama.cpp's -ctk/-ctv. "q8_0" sets both; "q8_0,q4_0" sets
        # keys then values (keys are the sensitive half; values tolerate q4 better). q8_0 halves the memory.
        kv = [k.strip() for k in os.environ.get("TAROT_KV", "").lower().split(",") if k.strip()]
        kk, kvv = (kv + kv)[:2] if kv else (None, None)
        if kk in KV_TYPES and kvv in KV_TYPES:
            extra.update(type_k=KV_TYPES[kk], type_v=KV_TYPES[kvv], flash_attn=True)
        if "qwen3" in path.name.lower() and ctx > 32768:  # Qwen3 is trained to 32k; YaRN stretches it further
            extra.update(rope_scaling_type=2, yarn_orig_ctx=32768)
        try:
            return Llama(**base, **extra)
        except TypeError:                                 # an older engine without those options: a full-size
            if CTX_AUTO:                                  # cache, so the context is re-sized to still fit
                base["n_ctx"] = auto_ctx(path, "f16", reserve) or 8192
                self.ctx = base["n_ctx"]
            return Llama(**base)

    def _try_ollama(self):
        names = ollama_models()
        if not names:
            raise RuntimeError(f"no Ollama server with models at {OLLAMA}")
        want = os.environ.get("TAROT_OLLAMA_MODEL") or bridge_choice()
        if want in names:
            pick = want
        else:                                   # nothing is downloaded over the bridge, so size is free:
            fam = [n for p in OLLAMA_PREFER for n in names if p in n.lower()] or names
            pick = max(fam, key=params)         # take the biggest one already being served
        self.url, self.model, self.label = OLLAMA + "/v1", pick, f"Ollama {pick}"
        return True

    def _try_openrouter(self):
        key = openrouter_key()
        if not key:
            raise RuntimeError("no OPENROUTER_API_KEY")
        ok, why = openrouter_ok()                    # the real check: /models is public, so listing
        if not ok:                                   # it says nothing about whether the key works
            raise RuntimeError(why)
        want = os.environ.get("TAROT_OPENROUTER_MODEL") or choice().get("openrouter")
        if not want:
            names = openrouter_models()
            if not names:
                raise RuntimeError("OpenRouter did not answer")
            want = names[0]
        self.url, self.model = OPENROUTER, want
        self.headers = {"Authorization": "Bearer " + key,
                        "HTTP-Referer": "https://github.com/aiekair-null/Tarot", "X-Title": "Veyra"}
        self.label = f"OpenRouter {want}"
        return True

    def _try_openai(self):
        self.url = os.environ.get("TAROT_LOCAL_URL", "").rstrip("/")
        if not self.url:
            raise RuntimeError("TAROT_LOCAL_URL not set")
        self.model = os.environ.get("TAROT_MODEL", "local")
        self.label = f"local server {self.url}"
        return True

    def _try_hf(self):
        token, model = os.environ.get("HF_TOKEN"), os.environ.get("TAROT_MODEL", "")
        if not model:
            try:
                model = Path(os.environ.get("TAROT_MODEL_FILE", "model.txt")).read_text().strip()
            except Exception:
                pass
        model, _, prov = model.partition("::")
        if not (token and model):
            raise RuntimeError("HF needs HF_TOKEN and TAROT_MODEL (and costs credits)")
        from huggingface_hub import InferenceClient
        self.client = InferenceClient(model=model, token=token, provider=prov or "auto")
        self.label = f"Hugging Face {model} (paid)"
        return True

    # ---- talking ---------------------------------------------------------------
    def thinks(self):
        """Qwen3 (and other reasoning models) write a hidden <think> block before answering."""
        name = (getattr(self, "label", "") + " " + str(getattr(self, "model", ""))).lower()
        return any(k in name for k in ("qwen3", "qwq", "deepseek-r1", "-r1"))

    def stream(self, msgs, max_tokens=600, temperature=0.8, wait=True, _control=False, show_think=False):
        """Yield text pieces as they are generated. wait=False yields nothing if the model is busy.
        The control room (Ctrl+W) can pause it between tokens and tunes how it samples;
        _control=True is the control room's own agent talking, which is never paused or tuned.
        show_think=True leaves her reasoning (Qwen3's <think> block) turned on and yields (is_think, text)
        tuples instead of plain strings, so a caller that wants to show her thinking process live can;
        leave it False (the default, unchanged for every other caller) for a plain string stream with the
        reasoning stripped out before you ever see it."""
        if not self.online:
            return
        if not self.lock.acquire(blocking=wait):
            return
        import control
        if not _control:
            msgs = [dict(m) for m in msgs]
            note = control.operator_note()
            if note and msgs and msgs[0].get("role") == "system":
                msgs[0]["content"] += note
            elif note:
                msgs.insert(0, {"role": "system", "content": note.strip()})
            max_tokens = control.max_tokens(max_tokens)
        if self.thinks() and not show_think:         # Qwen3: answer straight away, no reasoning out loud
            msgs = [dict(m) for m in msgs]
            if msgs and msgs[0].get("role") == "system":
                msgs[0]["content"] = msgs[0]["content"].rstrip() + "\n/no_think"
            else:
                msgs.insert(0, {"role": "system", "content": "/no_think"})
        tune = {} if _control else control.sampling(self.kind)
        flt = ThinkTap() if show_think else NoThink()

        def out(piece):
            if not _control:
                control.gate()                      # Ctrl+W: hold here until the control room closes
                control.saw(piece if isinstance(piece, str) else piece[1])
            return piece
        try:
            if self.kind == "llama":
                msgs, max_tokens = fit_context(self.llm, msgs, max_tokens)   # never overflow her window
                extra = dict(tune)
                if not _control:
                    bias = control.logit_bias(self.llm.tokenize)
                    if bias:
                        extra["logit_bias"] = bias
                extra.setdefault("repeat_penalty", 1.12)
                try:
                    it = self.llm.create_chat_completion(messages=msgs, max_tokens=max_tokens, temperature=temperature,
                                                         stream=True, **extra)
                except TypeError:                   # an older llama-cpp-python without some knob
                    it = self.llm.create_chat_completion(messages=msgs, max_tokens=max_tokens, temperature=temperature,
                                                         repeat_penalty=extra["repeat_penalty"], stream=True)
                for ch in it:
                    piece = ch["choices"][0].get("delta", {}).get("content")
                    if piece:
                        for t in flt.feed(piece):
                            yield out(t)
            elif self.kind in ("ollama", "openai"):
                body = {"model": self.model, "messages": msgs, "max_tokens": max_tokens,
                        "temperature": temperature, "stream": True, **tune}
                if self.kind == "ollama" and self.thinks():
                    body["think"] = show_think
                req = urllib.request.Request(self.url + "/chat/completions", json.dumps(body).encode(),
                                             {"Content-Type": "application/json", **getattr(self, "headers", {})})
                with urllib.request.urlopen(req, timeout=600) as r:
                    for raw in r:
                        line = raw.decode("utf-8", "ignore").strip()
                        if not line.startswith("data:") or line.endswith("[DONE]"):
                            continue
                        try:
                            piece = json.loads(line[5:])["choices"][0].get("delta", {}).get("content")
                        except Exception:
                            piece = None
                        if piece:
                            for t in flt.feed(piece):
                                yield out(t)
            elif self.kind == "hf":
                for ch in self.client.chat_completion(messages=msgs, max_tokens=max_tokens,
                                                      temperature=temperature, stream=True):
                    piece = ch.choices[0].delta.content if ch.choices else None
                    if piece:
                        for t in flt.feed(piece):
                            yield out(t)
            for t in flt.flush():
                yield out(t)
        finally:
            self.lock.release()

    def busy(self):
        """True while another thread is using the model (so quick jobs can skip it)."""
        if self.lock.acquire(blocking=False):
            self.lock.release()
            return False
        return True

    def chat(self, msgs, max_tokens=600, temperature=0.8, wait=True, _control=False):
        return "".join(self.stream(msgs, max_tokens, temperature, wait, _control)).strip()

    def check(self):
        """One tiny call so problems show before the ritual starts."""
        if not self.online:
            return False, self.err
        try:
            self.chat([{"role": "user", "content": "Reply with the single word: ready"}], 8, 0.1)
            return True, ""
        except Exception as e:
            self.err = str(e)[:200]
            self.kind, self.label = "none", "scripted knowledge (model failed)"
            return False, self.err


HELPER_NOTE = ""
HELPER_AUTO_OFF = [False]                               # plan_ctx (not you) turned the helper off for room


def plan_ctx(path):
    """(context, reserve_mb) for her main model. With TAROT_CTX=auto: the biggest context that fits, after
    setting aside memory for the research helper -- unless the helper would leave her main model less than
    TAROT_HELPER_MIN_CTX tokens (default 8192), in which case the helper stays off for this run (HELPER_NOTE
    says why) and she gets that memory instead. Without auto: (None, reserve) and TAROT_CTX decides."""
    global HELPER_NOTE
    reserve = int(os.environ.get("TAROT_RESERVE_MB", "500"))
    if not CTX_AUTO:
        return None, reserve
    kv = os.environ.get("TAROT_KV") or "f16"
    helper_mb = HELPER_BRAIN.footprint_mb()
    if helper_mb:
        floor = int(os.environ.get("TAROT_HELPER_MIN_CTX", "8192"))
        beside = auto_ctx(path, kv, reserve + helper_mb, low=0) or 0
        if beside < floor:
            alone = auto_ctx(path, kv, reserve, low=0) or 0
            os.environ["TAROT_HELPER"] = "0"
            HELPER_AUTO_OFF[0] = True
            HELPER_NOTE = ("research helper left off this time: beside it, {} would only have {} tokens of memory "
                           "(it needs {}); alone it gets {}. Free some RAM before starting, or use a smaller main "
                           "model, and they both run.".format(Path(path).name, beside, floor, alone))
            helper_mb = 0
        else:
            HELPER_NOTE = ""
    return auto_ctx(path, kv, reserve + helper_mb), reserve + helper_mb


# --- device defaults, decided once at import (after find_gguf exists)
PS4_DEFAULTS = {"TAROT_KV": "q8_0,q4_0"}              # keys are the sensitive half; values tolerate q4 better
DEVICE = "ps4" if is_ps4() else ""
if DEVICE == "ps4":
    for _k, _v in PS4_DEFAULTS.items():
        os.environ.setdefault(_k, _v)                   # anything you set yourself still wins
    os.environ.setdefault("TAROT_RESERVE_MB", "800")    # Vulkan + OS safety margin on the PS4 (600-800 MB)
os.environ.setdefault("TAROT_KV", "q8_0")               # every machine: context cache at 8 bits, half the memory (PS4: q8_0,q4_0)
os.environ.setdefault("TAROT_CTX", "auto")              # every machine: the biggest context that fits (TAROT_CTX=N to fix it)
CTX_AUTO = os.environ.get("TAROT_CTX", "").lower() == "auto"   # re-sized per model as it loads (see _load)



# ---- keeping her memory from overflowing -------------------------------------------
def _count(llm, msgs):
    text = "".join(m.get("content", "") for m in msgs)
    try:
        return len(llm.tokenize(text.encode("utf-8", "ignore"), add_bos=False)) + 12 * len(msgs) + 16
    except Exception:
        return len(text) // 3 + 12 * len(msgs) + 16


def fit_context(llm, msgs, max_tokens, helper=None):
    """Make the prompt plus the answer fit the model's context window, so a long session never dies with
    "Requested tokens exceed context window". First the answer budget gives a little; if the prompt itself
    is too big, the answer keeps up to a quarter of the window and the biggest message is condensed by the
    research helper (when loaded), else trimmed in the middle. The newest message counts double, so it is
    shortened last."""
    try:
        ctx = llm.n_ctx()
    except Exception:
        return msgs, max_tokens
    need = _count(llm, msgs)
    if need + max_tokens <= ctx:
        return msgs, max_tokens
    want = max_tokens
    max_tokens = max(64, min(max_tokens, ctx - need))
    if need + max_tokens <= ctx:
        return msgs, max_tokens
    max_tokens = min(want, max(64, ctx // 4))
    msgs = [dict(m) for m in msgs]
    helper = helper or HELPER_BRAIN
    for _ in range(6):
        over = need + max_tokens - ctx
        if over <= 0:
            break
        last = len(msgs) - 1
        size = lambda i: len(msgs[i].get("content", "")) * (0.5 if i == last else 1)
        i = max((j for j in range(len(msgs)) if len(msgs[j].get("content", "")) > 300), key=size, default=None)
        if i is None:
            break
        text = msgs[i].get("content", "")
        share = _count(llm, [msgs[i]]) or 1
        keep = max(200, int(len(text) * (1 - (over + 64) / share)))
        short = helper.condense(text, keep) if helper.ready() else None
        if not short or len(short) >= len(text):
            half = keep // 2
            short = text[:half] + "\n[...]\n" + text[-half:]
        msgs[i]["content"] = short
        need = _count(llm, msgs)
    return msgs, max_tokens


class Helper:
    """The research helper: Qwen2.5 3B abliterated, loaded beside her main model. It reads what her searches
    and pages bring back and hands her a short brief, keeps a running summary of a long chat, and does her
    study and reflection, so the main model keeps its context for talking to you. Loads on first use (in the
    background via warm()); TAROT_HELPER=0 turns it off; TAROT_HELPER_CTX sets its window (default 4096).
    Not her voice, so the control room never pauses or tunes it."""

    def __init__(self):
        self.lock = threading.Lock()
        self._load_lock = threading.Lock()
        self.llm, self.err, self._tried = None, "", False
        self.path = MODELS_DIR / CATALOG[HELPER][1]

    def enabled(self):
        return os.environ.get("TAROT_HELPER", "1") != "0"

    def installed(self):
        return self.path.exists()

    def available(self):
        """On, and loaded or installed (so it can load)."""
        return self.enabled() and (self.llm is not None or self.installed())

    def ctx(self):
        return int(os.environ.get("TAROT_HELPER_CTX", "4096"))

    def footprint_mb(self):
        """Memory the helper will take once loaded (0 if it is off or not installed), so the main model's
        automatic context sizing leaves room for it."""
        if self.llm is not None or not (self.enabled() and self.installed()):
            return 0
        shape = gguf_shape(self.path) or {}
        per_token = shape.get("layers", 36) * shape.get("kv_heads", 2) * \
            (shape.get("k_dim", 128) + shape.get("v_dim", 128)) * KV_BYTES["q8_0"]
        return int(self.path.stat().st_size / 2**20 + self.ctx() * per_token / 2**20 + 300)

    def ready(self):
        """True if the helper is loaded or loads now (never downloads)."""
        if self.llm is not None:
            return True
        if self._tried or not (self.enabled() and self.installed()):
            return False
        with self._load_lock:
            if self.llm is None and not self._tried:
                self._tried = True
                try:
                    from llama_cpp import Llama
                    base = dict(model_path=str(self.path), n_ctx=self.ctx(), verbose=False,
                                n_threads=int(os.environ.get("TAROT_HELPER_THREADS",
                                                             max(1, (os.cpu_count() or 2) // 2))))
                    try:
                        self.llm = Llama(**base, type_k=KV_TYPES["q8_0"], type_v=KV_TYPES["q8_0"], flash_attn=True)
                    except TypeError:
                        self.llm = Llama(**base)
                except Exception as e:
                    self.err = str(e)[:200]
        return self.llm is not None

    def warm(self):
        """Load it in the background so the first brief does not wait for the load."""
        if self.llm is None and not self._tried and self.enabled() and self.installed():
            threading.Thread(target=self.ready, daemon=True).start()

    def busy(self):
        if self.lock.acquire(blocking=False):
            self.lock.release()
            return False
        return True

    def chat(self, msgs, max_tokens=300, temperature=0.4, wait=True):
        if not self.ready() or not self.lock.acquire(blocking=wait):
            return None
        try:
            msgs, max_tokens = fit_context(self.llm, msgs, max_tokens, helper=_NoHelper)
            r = self.llm.create_chat_completion(messages=msgs, max_tokens=max_tokens, temperature=temperature,
                                                repeat_penalty=1.1)
            return (r["choices"][0]["message"]["content"] or "").strip() or None
        except Exception as e:
            self.err = str(e)[:200]
            return None
        finally:
            self.lock.release()

    def condense(self, text, chars):
        """Shrink text to about `chars` characters, keeping names, cards, numbers and instructions."""
        words = max(30, chars // 6)
        out = self.chat([{"role": "system", "content": "You condense text for another model. Keep every name, "
                          "card, number, date, link, decision and instruction. Drop repetition and filler. "
                          "Reply with the condensed text only."},
                         {"role": "user", "content": f"Condense to at most {words} words:\n\n{text}"}],
                        max_tokens=int(words * 1.6) + 20, temperature=0.2)
        return out[:chars + 200] if out else None

    def digest(self, question, what, text, words=220):
        """A research result (search hits, a page, captions, command output) boiled down to what answers
        the question, with the facts, numbers and links kept. None if the helper is not available."""
        out = self.chat([{"role": "system", "content": "You are a research assistant reading material for "
                          "someone else, who will answer the person from your brief. Report only what the "
                          "material actually says that bears on the question: facts, numbers, names, dates, "
                          "quotes, links and errors, plus one line on anything important that is missing. "
                          "No opinions, no advice, no greeting. Plain sentences or short dashes."},
                         {"role": "user", "content": f"Question: {question}\nMaterial ({what}):\n{text}\n\n"
                          f"Write the brief, at most {words} words."}],
                        max_tokens=int(words * 1.7) + 30, temperature=0.2)
        return out

    def recap(self, earlier, older_summary="", words=160):
        """A running summary of the part of a chat that no longer fits her window."""
        convo = "\n".join(f"{m['role']}: {m['content']}" for m in earlier)
        out = self.chat([{"role": "system", "content": "You keep a running summary of a conversation for the "
                          "assistant in it, whose memory only holds the newest messages. Keep who the person "
                          "is, what they are working on, decisions made, promises, open questions, and exact "
                          "names, numbers, paths and links. Write in third person, plainly."},
                         {"role": "user", "content": (f"Summary so far:\n{older_summary}\n\n" if older_summary else "")
                          + f"Messages to fold in:\n{convo}\n\nWrite the updated summary, at most {words} words."}],
                        max_tokens=int(words * 1.7) + 30, temperature=0.2)
        return out


class _NoHelper:                    # the helper never asks itself for help
    @staticmethod
    def ready():
        return False


HELPER_BRAIN = Helper()


# sized last, once the research helper exists, so its memory is set aside first
if CTX_AUTO:                                            # size the context to the memory actually free now
    try:
        _g = find_gguf()
        _c = plan_ctx(_g)[0] if _g else None
    except Exception:
        _c = None
    CTX_NOW = _c or 8192
else:
    try:
        CTX_NOW = int(os.environ.get("TAROT_CTX", "8192"))
    except ValueError:
        CTX_NOW = 8192
# TAROT_CTX itself stays "auto": anything she starts (Veyra chat from the menu, her windows) sizes its own
# context for its own model, instead of inheriting this process's number.
os.environ["TAROT_CTX_NOW"] = str(CTX_NOW)
