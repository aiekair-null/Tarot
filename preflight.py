"""Find stdlib modules used as `mod.thing` without an import that reaches them.

This is the bug that crashed pile_long: tarot.py used re.match() in two places but only
imported re inside unrelated functions. It compiles fine. It passes every test that does not
walk that exact line. It dies in front of the user.
"""
import ast, sys, pathlib

STDLIB = {"re","os","sys","json","math","time","random","shutil","subprocess","glob","textwrap",
          "hashlib","tempfile","wave","datetime","threading","queue","difflib","itertools",
          "collections","pathlib","argparse","base64","struct","csv","copy","traceback","socket",
          "urllib","unicodedata","string","statistics","functools","pickle","signal","locale"}

def bound_at_module(tree):
    names = set()
    for n in tree.body:
        if isinstance(n, ast.Import):
            names |= {(a.asname or a.name).split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            names |= {(a.asname or a.name) for a in n.names}
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, ast.Assign):
            for t in n.targets:
                for s in ast.walk(t):
                    if isinstance(s, ast.Name): names.add(s.id)
        elif isinstance(n, (ast.Try, ast.If)):
            for s in ast.walk(n):
                if isinstance(s, ast.Import):
                    names |= {(a.asname or a.name).split(".")[0] for a in s.names}
                elif isinstance(s, ast.ImportFrom):
                    names |= {(a.asname or a.name) for a in s.names}
    return names

def local_import_ranges(tree):
    """(start, end, {names}) per function: what it imports AND what it binds locally.

    Binding matters as much as importing. `wave = Waveform()` inside a function makes every
    `wave.tick()` below it a local object, not the stdlib module -- flagging those is how a
    checker cries wolf until nobody reads it.
    """
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            got = {a.arg for a in n.args.args} | {a.arg for a in n.args.kwonlyargs}
            if n.args.vararg: got.add(n.args.vararg.arg)
            if n.args.kwarg:  got.add(n.args.kwarg.arg)
            for s in ast.walk(n):
                if isinstance(s, ast.Import):
                    got |= {(a.asname or a.name).split(".")[0] for a in s.names}
                elif isinstance(s, ast.ImportFrom):
                    got |= {(a.asname or a.name) for a in s.names}
                elif isinstance(s, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                    tg = s.targets if isinstance(s, ast.Assign) else [s.target]
                    for t in tg:
                        for q in ast.walk(t):
                            if isinstance(q, ast.Name): got.add(q.id)
                elif isinstance(s, (ast.For, ast.AsyncFor)):
                    for q in ast.walk(s.target):
                        if isinstance(q, ast.Name): got.add(q.id)
                elif isinstance(s, ast.withitem) and s.optional_vars is not None:
                    for q in ast.walk(s.optional_vars):
                        if isinstance(q, ast.Name): got.add(q.id)
                elif isinstance(s, ast.ExceptHandler) and s.name:
                    got.add(s.name)
            if got: out.append((n.lineno, n.end_lineno, got))
    return out

bad = 0
for p in sorted(pathlib.Path(".").glob("*.py")):
    try: tree = ast.parse(p.read_text())
    except SyntaxError as e:
        print(f"{p}: SYNTAX ERROR {e}"); bad += 1; continue
    mod = bound_at_module(tree)
    locals_ = local_import_ranges(tree)
    hits = {}
    for n in ast.walk(tree):
        if (isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
                and n.value.id in STDLIB and n.value.id not in mod):
            if any(a <= n.lineno <= b and n.value.id in g for a, b, g in locals_):
                continue
            hits.setdefault(n.value.id, []).append(n.lineno)
    for name, lns in sorted(hits.items()):
        print(f"{p}:{','.join(map(str, sorted(set(lns))))}: uses `{name}.` with no import in scope")
        bad += 1
print(("FAIL: %d problem(s)" % bad) if bad else "OK: every stdlib use has an import that reaches it")
sys.exit(1 if bad else 0)
