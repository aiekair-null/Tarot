#!/usr/bin/env python3
"""Manage Veyra's brain.
  python models.py                  show what's installed and what's free to download
    python models.py download [key]   download a free built-in model (medium = default | qwen3-8b | small | llama)
    python models.py download helper     add the 3B abliterated research helper (1.9 GB, runs beside her)
  python models.py use <key|file>   switch the built-in model
  python models.py pick             list downloaded models and choose one (veyra.sh asks this each start)
    python models.py download qwen3-8b   install Qwen3-8B (about 5 GB)
    python models.py use qwen3-8b         select it for the next launch
  python models.py hf [word]        (optional, PAID) list Hugging Face router models"""
import json, os, sys, urllib.request
import brain

FLAG = ("abliterated", "uncensored", "heretic", "dolphin")


def hf_available(token=None):
    """[(model_id, [providers])] from the paid Hugging Face router catalog."""
    h = {"Authorization": f"Bearer {token}"} if token else {}
    with urllib.request.urlopen(urllib.request.Request("https://router.huggingface.co/v1/models", headers=h),
                                timeout=20) as r:
        data = json.load(r)
    return [(m["id"], [p.get("provider") for p in m.get("providers", [])]) for m in data.get("data", []) if m.get("id")]


def status():
    active = brain.find_gguf()
    print("Built-in models (free, run on this machine):")
    for key, (repo, f, size, note) in brain.CATALOG.items():
        have = (brain.MODELS_DIR / f).exists()
        mark = "*" if active and active.name == f else (" " if have else " ")
        if key == brain.HELPER:                       # + = installed and helping
            mark = "+" if have and os.environ.get("TAROT_HELPER", "1") != "0" else " "
        print(f"  {mark} {key:<7} {size:>7}  {'installed' if have else 'download '}  {note}")
    others = [p.name for p in brain.MODELS_DIR.glob("*.gguf")] if brain.MODELS_DIR.exists() else []
    extra = [o for o in others if o not in {v[1] for v in brain.CATALOG.values()}]
    for o in extra:
        print(f"  {'*' if active and active.name == o else ' '} {o}")
    try:
        import llama_cpp  # noqa
        print("  llama-cpp-python: installed")
    except Exception:                     # missing, or installed but its DLL will not load
        print("  llama-cpp-python: NOT installed  ->  bash setup_local.sh")
    om = brain.ollama_models()
    print("Ollama:", ", ".join(om) if om else "not running (optional)")
    b = brain.Brain()
    print(f"\nVeyra will use: {b.label}" + (f"   ({b.err})" if not b.online and b.err else ""))


def confirm(where=None):
    """Connect and wait until a model actually answers. Reaching an address is not the same as
    having a mind on the other end of it, and the difference only shows on the first question."""
    print("  Waking her up...", end="", flush=True)
    b = brain.Brain().connect()
    name = b.verify() if b.online else None
    if name:
        print(f"\r  Confirmed: {b.label}  ({name})" + " " * 20)
        return b, name
    why = (b.err or "no answer")[:120]
    print(f"\r  {b.label or 'nothing'} did not answer: {why}" + " " * 10)
    return b, None


def openrouter_menu():
    """Pick a model on OpenRouter. Free ones are listed first; they are what a daily reading should
    cost, and the paid ones are a decision rather than a default."""
    key = brain.openrouter_key()
    if not key:
        print("\n  No OpenRouter key here. Set OPENROUTER_API_KEY (in Codespaces: GitHub ->")
        print("  Settings -> Codespaces -> Secrets), or paste one now to keep in models/brain.json.")
        import getpass
        try:                                        # never echoed: a key on screen is a key in a photo
            k = getpass.getpass("  Key (hidden, Enter to skip): ").strip()
        except (EOFError, KeyboardInterrupt):
            print(); return None
        if not k:
            return None
        brain.set_choice(openrouter_key=k)
        ok, why = brain.openrouter_ok()
        if not ok:
            print(f"  {why}")
            return None
    shortlist = brain.ranked_models(10)
    if not shortlist:
        print("  OpenRouter would not list its models. Either the key is wrong or it is unreachable.")
        return None
    cur = brain.choice().get("openrouter")
    print("\n  Ten worth using on OpenRouter, best first. All free.")
    print("  (Free models are rate limited -- roughly 20 a minute and 50 a day on a fresh key.)\n")
    for i, (mid, note, _free, ctx) in enumerate(shortlist, 1):
        mark = "*" if mid == cur else " "
        size = brain.params_of(mid)
        print(f"  {mark}{i:2}) {mid}")
        print(f"       {f'{size:g}B  ' if size else ''}{ctx // 1000}K context -- {note}")
    print("   all) every free model, unranked")
    try:
        a = input(f"  Which model? [Enter = {cur or shortlist[0][0]}]: ").strip()
    except (EOFError, KeyboardInterrupt):
        print(); a = ""
    if a == "all":
        names = brain.openrouter_models()
        for i, n in enumerate(names[:40], 1):
            print(f"   {i:2}) {n}")
        try:
            a = input("  Which one? ").strip()
        except (EOFError, KeyboardInterrupt):
            print(); a = ""
        pickd = names[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(names[:40]) else (cur or names[0])
    elif a.isdigit() and 1 <= int(a) <= len(shortlist):
        pickd = shortlist[int(a) - 1][0]
    else:
        pickd = cur or shortlist[0][0]
    brain.set_choice(where="cloud", openrouter=pickd)
    return pickd


def cloud_first():
    """OpenRouter, then the bridge, then whatever is on the disk. Each step is confirmed before she
    starts, so a key that does not work is found now rather than halfway through a reading."""
    if openrouter_menu():
        b, name = confirm()
        if name:
            return True
        print("  Falling back to the bridge.")
    served = brain.ollama_models()
    if served:
        if bridge_menu():
            b, name = confirm()
            if name:
                return True
        print("  The bridge did not answer either.")
    brain.set_choice(where="local")
    try:
        brain.BRIDGE.unlink()
    except Exception:
        pass
    have = sorted(brain.MODELS_DIR.glob("*.gguf")) if brain.MODELS_DIR.exists() else []
    small = [f for f in have if "3b" in f.name.lower()]
    if small:
        brain.ACTIVE.write_text(small[0].name)
        print(f"  Falling back to {small[0].name} on this machine.")
        confirm()
        return True
    print("  Nothing left to fall back to: no cloud, no bridge, no model file here.")
    print("  Get the small one with:  python3 models.py download medium")
    return False


def bridge_menu():
    """Everything Ollama is serving, by parameter size, with the abliterated cut beside the instruct
    one for each. Nothing is downloaded over the bridge, so the only question is which to talk to."""
    served = brain.ollama_models()
    if not served:
        return None
    sizes = {}
    for n in served:
        sizes.setdefault(brain.params(n), {}).setdefault(brain.flavour(n), []).append(n)
    rows, order = [], sorted(sizes, reverse=True)
    print("\n  Over the bridge ({}):".format(brain.OLLAMA))
    print("     {:<9} {:<34} {}".format("size", "instruct", "abliterated"))
    for p in order:
        inst = sorted(sizes[p].get("instruct", []), key=len)
        abl = sorted(sizes[p].get("abliterated", []), key=len)
        label = f"{p:g}B" if p else "unsized"
        for i in range(max(len(inst), len(abl), 1)):
            a, c = (inst[i] if i < len(inst) else ""), (abl[i] if i < len(abl) else "")
            na = len(rows) + 1 if a else None
            nc = len(rows) + (2 if a else 1) if c else None
            if a:
                rows.append(a)
            if c:
                rows.append(c)
            print("   {:<9} {:<34} {}".format(label if i == 0 else "", 
                                              f"{na}) {a}" if a else "   --", f"{nc}) {c}" if c else "--"))
    if not rows:
        return None
    cur = brain.bridge_choice()
    big = max(rows, key=brain.params)
    try:
        a = input(f"  Which model? [Enter = {cur or big}]: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return cur or big
    chosen = rows[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(rows) else (cur or big)
    brain.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    brain.BRIDGE.write_text(chosen)
    print("  Veyra will think over the bridge with", chosen)
    return chosen


def _utf8():
    """Can this terminal draw the alchemy signs and arrows?"""
    enc = (getattr(sys.stdout, "encoding", "") or "").lower()
    return "utf" in enc or os.environ.get("PYTHONUTF8") == "1"


def pick():
    """Where should she think: in the cloud, or on this machine? Everything else follows from that."""
    helper = brain.CATALOG[brain.HELPER][1]           # the research helper is never her main brain
    files = sorted(f for f in brain.MODELS_DIR.glob("*.gguf") if f.name != helper) if brain.MODELS_DIR.exists() else []
    if not sys.stdin.isatty():
        return
    import fx
    was = brain.choice().get("where", "")
    now = brain.choice().get("openrouter", "")
    uni = _utf8()
    print(f"\n  {fx.RESET}Where should she think?")
    try:                                              # cloud shimmers like the ocean, local burns red and transmutes
        i = fx.choose_shimmer(
            [(f"1) A cloud brain -- OpenRouter{', now: ' + now if now else ''}", "ocean"),
             ("2) A local brain -- the bridge, or a model file on this machine", "transmute")],
            default=0 if was == "cloud" else 1, unicode_ok=uni)
    except (fx.Back, EOFError, KeyboardInterrupt):     # Esc: leave the brain as it was
        print(); return
    w = str(i + 1)
    if w == "1":
        return cloud_first()
    brain.set_choice(where="local")
    served = brain.ollama_models()
    if served:
        was = brain.bridge_choice()
        if not files:
            print(f"\n  No model file here; Ollama is serving {len(served)}.")
            return bridge_menu()
        print("\n  Which local brain?")
        try:
            i = fx.choose_shimmer(
                [(f"1) The bridge -- {len(served)} model(s) on Ollama{', now: ' + was if was else ''}", "transmute"),
                 (f"2) A model file on this machine ({len(files)} here)", "transmute")],
                default=0 if was else 1, unicode_ok=uni)
        except (fx.Back, EOFError, KeyboardInterrupt):
            print()
            return
        w = str(i + 1)
        if w == "1":
            return bridge_menu()
        try:
            brain.BRIDGE.unlink()                     # back to a local file until you say otherwise
        except Exception:
            pass
    if not files:
        return
    names = {v[1]: (k, v[3]) for k, v in brain.CATALOG.items()}
    try:
        cur = brain.find_gguf()
        cur = cur.name if cur else None
    except Exception:
        cur = None
    print("\n  {}context: {} tokens{} -- the most that fits in the memory free now (set TAROT_CTX to fix a size){}".format(
        "PS4 detected: " if brain.DEVICE == "ps4" else "", brain.CTX_NOW,
        ", cache " + os.environ["TAROT_KV"] if os.environ.get("TAROT_KV") else "",
        "" if brain.CTX_AUTO else " [fixed by you: TAROT_CTX={} -- control room > Wiring > Context size, set it to auto]".format(
            os.environ.get("TAROT_CTX"))))
    if brain.AUTO_NOTE:
        print("  Careful: " + brain.AUTO_NOTE)
    if brain.HELPER_NOTE:
        print("  Note: " + brain.HELPER_NOTE)
    elif brain.HELPER_BRAIN.available():
        print("  research helper: on (Qwen2.5 3B) -- it reads her research and keeps the gist of long chats")
    print("\n  Models she has:")
    for i, f in enumerate(files, 1):
        key, desc = names.get(f.name, ("", ""))
        mark = "*" if f.name == cur else " "
        size = f.stat().st_size / 1e9
        print(f"   {mark} {i}) {key or f.stem}  ({size:.1f} GB){'  - ' + desc if desc else ''}")
    try:
        a = input(f"  Which one? [Enter = keep {names.get(cur, (cur,))[0] or cur}]: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if a.isdigit() and 1 <= int(a) <= len(files):
        brain.ACTIVE.write_text(files[int(a) - 1].name)
        print("  Veyra will think with", files[int(a) - 1].name)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        status()
    elif a[0] == "download":
        key = a[1] if len(a) > 1 else brain.DEFAULT
        if key not in brain.CATALOG:
            sys.exit(f"choose one of: {', '.join(brain.CATALOG)}")
        print("saved:", brain.download(key))
    elif a[0] == "pick":
        pick()
    elif a[0] == "use" and len(a) > 1:
        if a[1] == brain.HELPER:
            sys.exit("The research helper runs beside her main model and is used automatically once downloaded.")
        f = brain.CATALOG[a[1]][1] if a[1] in brain.CATALOG else a[1]
        if not (brain.MODELS_DIR / f).exists():
            sys.exit(f"{f} isn't in {brain.MODELS_DIR}/ yet. Try: python models.py download {a[1]}")
        brain.ACTIVE.write_text(f)
        print("Veyra will now think with", f)
    elif a[0] == "hf":
        try:
            items = hf_available(os.environ.get("HF_TOKEN"))
        except Exception as e:
            sys.exit(f"Could not fetch the model list: {e}")
        term = a[1] if len(a) > 1 else ""
        hits = sorted([(m, p) for m, p in items if term.lower() in m.lower()],
                      key=lambda x: (not any(f in x[0].lower() for f in FLAG), x[0].lower()))
        for i, (m, p) in enumerate(hits[:60], 1):
            print(f"{i:>3}) {m}  [{', '.join(filter(None, p[:3]))}]")
        print("\nPaid route. To use one: export TAROT_BACKEND=hf TAROT_MODEL=<id> HF_TOKEN=...")
    else:
        print(__doc__)
