"""Fortune Reading (casting items on a big table) and Chat with Veyra.

She asks which of four groups of items you want. From that group she picks the pieces she feels are
significant today (the sky weighs in, and never the same set twice in a row), they fall on a large
table, and she reads where they landed and how they touch, together with today's sky."""
import curses, math, random, re, shutil, time

import art, fx, items as I, astro


def _today():
    """Today's sky from astro.py (the same sky as Your stars)."""
    try:
        return astro.day_reading()
    except Exception:
        return None


def search_loop(reader, question, rounds=3, max_tokens=500):
    """Let the model search the web for whatever it wants: it answers 'SEARCH: query' to look something up."""
    import research
    msgs = reader._msgs(question + "\n\nIf you need current facts, reply with exactly one line `SEARCH: your query` "
                        "and nothing else; you may search up to " + str(rounds) + " times. Otherwise answer.")
    seen, out = [], None
    for _ in range(rounds + 1):
        out = reader.brain.chat(msgs, max_tokens, 0.5)
        m = re.match(r"\s*SEARCH:\s*(.+)", out or "")
        if not m or len(seen) >= rounds:
            return out, seen
        q = m.group(1).strip()[:120]
        found = research.search(q, 4)
        seen.append(q)
        msgs += [{"role": "assistant", "content": out},
                 {"role": "user", "content": "Search results for '" + q + "':\n" + ("\n".join(found) or "(nothing found)")
                  + "\nSearch again or answer now."}]
    return out, seen

SYS = random.SystemRandom()
ZONES = {"left": "what is leaving or behind you", "right": "what is coming toward you",
         "top": "what is above you: hopes, ideals, the mind", "bottom": "your foundation and roots",
         "center": "the heart of the matter"}


# ---------------------------------------------------------------- choosing and casting
def significance(name, reader, sign_el):
    """How strongly she feels this piece today: the sky's elements, your element, and a little chance."""
    el, planet = I.ITEMS[name][1], I.ITEMS[name][2]
    b = getattr(reader, "_day", None) or {}
    w = 1.0 + 0.9 * (astro.element_effect(el, b) if b else 0)
    if sign_el == el:
        w += 0.7
    if b and el in (astro.element_of(b["sun"]), astro.element_of(b["moon"])):
        w += 0.4
    if planet.startswith("Moon") and "moon" in b.get("phase", ""):
        w += 0.3
    return max(0.15, w) * (0.6 + SYS.random())


def pick_items(group, reader, sign_el=None, n=6):
    """Six pieces from the group, weighted by significance, never close to the same set as last time."""
    pool = I.GROUPS[group][2]
    last = set((reader.mem.get("last_cast") or {}).get("items", []))
    best = None
    for _ in range(40):
        left, chosen = list(pool), []
        while len(chosen) < n:
            ws = [significance(x, reader, sign_el) for x in left]
            c = SYS.choices(left, ws)[0]
            chosen.append(c)
            left.remove(c)
        if len(set(chosen) & last) <= 3 and set(chosen) != last:
            return chosen
        best = best or chosen
    return best


def cast(names, W, H):
    """Where each piece lands on a W x H table (cells). Returns placements with a turned/upright state."""
    sw, sh = I.N, I.N // 2
    out = []
    for nm in names:
        for _ in range(60):
            x, y = SYS.randint(1, max(1, W - sw - 1)), SYS.randint(1, max(1, H - sh - 1))
            near = [abs(x - o["x"]) < sw - 2 and abs(y - o["y"]) < sh - 2 for o in out]
            if sum(near) <= 1 and (not near or not any(near) or SYS.random() < 0.55):
                break
        out.append({"name": nm, "x": x, "y": y, "turned": SYS.random() < 0.35})
    return out


def interactions(pl, W, H):
    """Plain facts about how the pieces lie: zones, edges, touching, covering, the loner and the heart."""
    sw, sh = I.N, I.N // 2
    for o in pl:
        o["cx"], o["cy"] = o["x"] + sw / 2, o["y"] + sh / 2
        dx, dy = (o["cx"] - W / 2) / (W / 2), (o["cy"] - H / 2) / (H / 2)
        o["zone"] = "center" if math.hypot(dx, dy) < 0.28 else (
            ("right" if dx > 0 else "left") if abs(dx) * 0.9 > abs(dy) else ("bottom" if dy > 0 else "top"))
        o["edge"] = o["x"] <= 2 or o["y"] <= 1 or o["x"] + sw >= W - 2 or o["y"] + sh >= H - 1
    facts = []
    for i, a in enumerate(pl):
        for b in pl[i + 1:]:
            ddx, ddy = abs(a["cx"] - b["cx"]), abs(a["cy"] - b["cy"]) * 2
            if ddx < sw * 0.6 and ddy < sh * 1.2:
                top, under = (a, b) if pl.index(a) > pl.index(b) else (b, a)
                facts.append(f"the {top['name']} lies over the {under['name']}")
            elif ddx < sw * 1.15 and ddy < sh * 1.9:
                facts.append(f"the {a['name']} touches the {b['name']}")
    dist = lambda a: sum(math.hypot(a["cx"] - b["cx"], (a["cy"] - b["cy"]) * 2) for b in pl if b is not a)
    loner = max(pl, key=dist)
    heart = min(pl, key=lambda a: math.hypot(a["cx"] - W / 2, (a["cy"] - H / 2) * 2))
    return facts, loner, heart


def compose(pl, W, H, seed=3):
    """The table as terminal cells: dark cloth with stars, a border, and the pieces where they fell."""
    rng = random.Random(seed)
    grid = [[(" ", 16, 16) for _ in range(W)] for _ in range(H)]
    for _ in range(W * H // 22):
        grid[rng.randrange(H)][rng.randrange(W)] = (rng.choice("·+*"), rng.choice((60, 61, 67, 103, 140)), 16)
    for o in pl:
        rows = art.halfblock(_flip(I.sprite(o["name"]), o["turned"]))
        for j, row in enumerate(rows):
            for i, cell in enumerate(row):
                if cell[0] == " " and cell[2] == 16:
                    continue
                if 0 <= o["y"] + j < H and 0 <= o["x"] + i < W:
                    grid[o["y"] + j][o["x"] + i] = cell
    for x in range(W):
        grid[0][x] = ("─", 54, 16)
        grid[H - 1][x] = ("─", 54, 16)
    for y in range(H):
        grid[y][0] = ("│", 54, 16)
        grid[y][W - 1] = ("│", 54, 16)
    grid[0][0], grid[0][W - 1], grid[H - 1][0], grid[H - 1][W - 1] = ("╭", 54, 16), ("╮", 54, 16), ("╰", 54, 16), ("╯", 54, 16)
    return grid


def _flip(px, turned):
    return [row[::-1] for row in px] if turned else px


def table_screen(scr, names, reader):
    """The large table: pieces fall onto it one by one, then rest while you look."""
    import tarot
    scr = tarot._sized(scr)
    ui = tarot.UI(scr)
    ui.mood = (_today() or {}).get("mood", "mystic")
    W, H = ui.w - 2, ui.h - 4
    pl = cast(names, W, H)
    facts, loner, heart = interactions(pl, W, H)
    t0 = time.monotonic()
    done = False
    while True:
        t = time.monotonic() - t0
        scr.erase()
        ui.gcenter(0, "~ the cast ~", t * 0.4, ui.mood)
        for x in range(W):                                    # the table: border and star-dust
            ui.put(1, 1 + x, "─", ui.attr(54)); ui.put(H + 2, 1 + x, "─", ui.attr(54))
        for y in range(H):
            ui.put(2 + y, 0, "│", ui.attr(54)); ui.put(2 + y, W + 1, "│", ui.attr(54))
        ui.stars(int(W * H / 26), mood=ui.mood)
        for k, o in enumerate(pl):
            p = (t - k * 0.5) / 0.55
            if p <= 0:
                continue
            drop = 0 if p >= 1 else int((1 - p) ** 2 * (H + 4))
            bounce = int(1.5 * abs(math.sin((p - 1) * 6)) * max(0, 1.4 - p)) if 1 <= p < 1.4 else 0
            rows = art.halfblock(_flip(I.sprite(o["name"]), o["turned"]))
            ui.cells(2 + o["y"] - drop - bounce, 1 + o["x"], rows)
        landed = t > len(pl) * 0.5 + 0.7
        ui.center(ui.h - 2, ("the pieces have settled" if landed else "they fall...")[: ui.w - 2], 141)
        if landed:
            ui.footer("press Enter")
            done = True
        scr.refresh()
        k = scr.getch()
        if done and k in (10, 13, curses.KEY_ENTER):
            return pl, W, H


def describe(o, loner, heart):
    nm = o["name"]
    _, el, planet, light, shadow, line = I.ITEMS[nm]
    state = f"turned over, so its shadow side speaks: {shadow}" if o["turned"] else f"upright, so its light speaks: {light}"
    where = ZONES[o["zone"]]
    extra = " It lies right at the edge of the table: it is leaving or not yet arrived." if o["edge"] else ""
    return (f"the {nm} ({el}, {planet}) — {line}. It fell {state}. It lies in the zone of {where}.{extra}"
            + (" It lies apart from the rest." if o is loner else "") + (" It sits at the heart of the cast." if o is heart else ""))


def narrate(reader, prompt, fallback, mood, title="~ Veyra reads the cast ~"):
    text = None
    if reader.online:
        text = fx.run_with_animation(lambda: reader.brain.chat(reader._msgs(prompt), 650, 0.8), 25, (title,))
    text = re.sub(r"\[[^\]]*\]", "", text or "").replace("**", "").strip()
    if len(text) < 120:
        text = fallback
    for para in [p for p in text.split("\n") if p.strip()]:
        fx.say(para, mood, "fade")
    return text


def piece_notes(pl, rng=None):
    """For each piece on the table, a fresh handful of what she knows: its Jungian symbol, planet, seals, spirits,
    timing, herbs and stones (occult.py), never repeating a line within one cast."""
    import occult
    rng = rng or SYS
    used = set()
    return {o["name"]: occult.item_lines(o["name"], o["turned"], "inner", rng, n=rng.choice([2, 3]), used=used) for o in pl}


def scripted(pl, facts, loner, heart, sign, element, cur, group, notes, rng=None):
    """The whole fortune in her own scripted voice (no model needed): the heart, every piece with what she knows
    about it, how they touch, what is leaving and coming read backward from the future, the sky, one thing to do."""
    import occult, jung_data as J
    rng = rng or SYS
    s = cur or {}
    state = lambda o: "turned over" if o["turned"] else "upright"
    mean = lambda o: I.ITEMS[o["name"]][4 if o["turned"] else 3]
    paras = [f"The {heart['name']} lies at the heart of your cast, {state(heart)}: {mean(heart)}. "
             f"It is {I.ITEMS[heart['name']][5]}. " + " ".join(notes.get(heart["name"], []))]
    for o in pl:
        if o is heart:
            continue
        extra = " It lies apart from the rest: the part of your life standing back." if o is loner else ""
        paras.append(f"The {o['name']} fell {state(o)} in the place of {ZONES[o['zone']]}: {mean(o)}, "
                     f"{I.ITEMS[o['name']][5]}.{extra} " + " ".join(notes.get(o["name"], [])[:2]))
    if facts:
        paras.append(f"{facts[0][:1].upper() + facts[0][1:]}" + (f", and {'; '.join(facts[1:3])}" if len(facts) > 1 else "") +
                     ". Pieces that touch speak as one. " + rng.choice(J.SYNCHRONICITY))
    else:
        paras.append("None of the pieces touch: each part of your life is speaking on its own right now. " + rng.choice(J.SYNCHRONICITY))
    left = [o for o in pl if o["zone"] == "left"]
    right = [o for o in pl if o["zone"] == "right"]
    if left or right:
        lw = f"Leaving you: the {left[0]['name']}, {mean(left[0])}. " if left else ""
        rw = f"Coming toward you: the {right[0]['name']}, {mean(right[0])}. " if right else ""
        back = (f"Read it backward and the {right[0]['name']} is already pulling on everything on the table. " if right else "")
        paras.append(lw + rw + back + rng.choice(J.RETRO))
    benefit, warn = s.get("benefit", []), s.get("warn", [])
    if s:
        tone = ("even-handed" if not element else "kind" if astro.element_effect(element, cur) > 0 else "testing" if astro.element_effect(element, cur) < 0 else "even-handed")
        paras.append(f"{s.get('summary', '')} The signs that gain are {', '.join(benefit) or 'many'}; take care, {', '.join(warn) or 'all of us'}."
                     + (f" As {'an' if sign[:1] in 'AEIOU' else 'a'} {sign}, you meet this sky through {element}, and today it is {tone} to you."
                        if sign and element else ""))
    paras.append("This week: " + occult.ritual(heart["name"], heart["turned"], "inner", rng, occult.item_info(heart["name"])).split(": ", 1)[-1])
    return "\n".join(p.strip() for p in paras if p.strip())


def auto_session(reader, sign, element, group=None, cur=None, W=96, H=30):
    """A fortune cast for one sign with nobody at the keyboard: the pieces chosen, cast on the table, read in her own
    voice with everything she knows. Returns the session a video is made from."""
    reader._day = cur
    group = group or SYS.randint(1, 4)
    names = pick_items(group, reader, element)
    pl = cast(names, W, H)
    facts, loner, heart = interactions(pl, W, H)
    reader.mem["last_cast"] = {"group": group, "items": names}
    notes = piece_notes(pl)
    text = scripted(pl, facts, loner, heart, sign, element, cur, group, notes)
    s = cur or {}
    return {"date": time.strftime("%Y-%m-%d %H:%M"), "question": f"A fortune cast for {sign} from {I.GROUPS[group][0]}",
            "profile": f"sign: {sign} ({element})" if sign else "", "qa": [], "spirit_qs": [], "key": "fortune", "spread": [],
            "domain": "inner", "reading": text, "plan": None, "mind": getattr(reader, "label", ""), "falls": None,
            "channeled": [], "psy": False, "interesting": [],
            "fortune": {"group": group, "group_name": I.GROUPS[group][0], "W": W, "H": H,
                        "pieces": [{"name": o["name"], "x": o["x"], "y": o["y"], "turned": o["turned"]} for o in pl],
                        "heart": heart["name"], "loner": loner["name"], "notes": notes,
                        "sky": (f"the Moon is a {s['phase']} in {s['moon']}, and the Sun is in {s['sun']}. "
                                f"Favoured today: {', '.join(s['benefit'])}." if s.get("phase") else "")}}


def fortune_videos(reader, signs=None):
    """Fortune mode, automatic: a six-piece cast for every sign, one at a time, a video (and a Reel) after each.
    The headline reads e.g. "LEO December FORTUNE!!!" and shimmers, whole in the first frame."""
    import tarot, video
    month = time.strftime("%B")
    todo = [z for z in tarot.ZODIAC_MONTHS if not signs or z[1].lower() in signs]
    cur = _today()
    fx.say(f"Fortune videos: {len(todo)} signs, a six-piece cast each, one video each. Ctrl+C stops after the current one.",
           "mystic", "fade")
    made, groups = [], list(I.GROUPS)
    SYS.shuffle(groups)
    try:
        for n, (_, sign, element) in enumerate(todo, 1):
            group = groups[(n - 1) % len(groups)]                 # the four groups take turns across the signs
            fx.say(f"{n}/{len(todo)}  {sign.upper()}: six pieces from {I.GROUPS[group][0]} fall...", "mystic", "fade")
            sess = auto_session(reader, sign, element, group, cur)
            hook = list(video.make_hook(sess))
            hook[2] = f"{sign.upper()} {month} FORTUNE!!!"
            sess["hook"], sess["shimmer_title"], sess["title_from_start"] = hook, True, True
            video.save_session(sess)
            try:
                reader._save()
            except Exception:
                pass
            made += tarot._video_and_reel(sess, f"{sign.upper()} fortune")
    except KeyboardInterrupt:
        fx.say("Stopped.", "calm", "fade")
    fx.say(f"Made {len(made)} fortune videos (full readings + Reels). They're in {video.VIDEOS}.", "hope", "shimmer")
    return made


# ---------------------------------------------------------------- the whole reading
def fortune_reading(reader):
    """A fortune cast. Esc steps back: from the cast to the choice of group, from there to the zodiac screen."""
    import tarot
    return tarot.stepping(lambda: tarot.choose_zodiac(reader, "Fortune reading: choose your sign, or AUTOMATIC for every sign"),
                          lambda z: _fortune_after_sign(reader, *z))


def _fortune_after_sign(reader, month, sign, element, auto_index):
    import tarot
    if sign == tarot.AUTOMATIC:
        return fortune_videos(reader)
    # NONE on the zodiac screen: a normal fortune with no zodiac lens (sign and element stay None)
    cur = _today()
    reader._day = cur
    mood = (cur or {}).get("mood", "mystic")
    if cur:
        fx.say(f"Before we begin: {cur['summary']}", mood, "fade")
        if cur.get("events"):
            fx.say("What the sky is doing now and in the next few days: " + "; ".join(cur["events"]) + ".", mood, "fade")
    def pick_group():
        fx.say("A fortune reading. I keep four groups of small things. Which will you have?  (Esc: back)", "hope", "type")
        for g, (name, about, its) in I.GROUPS.items():
            fx.say(f"{g}) {name} — {about}", "calm", "fade")
        c = ""
        while c not in ("1", "2", "3", "4"):
            c = fx.prompt("hope")
            if c.lower() in ("q", "quit", "back"):
                raise fx.Back()
        return int(c)

    return tarot.stepping(pick_group, lambda group: _fortune_cast(reader, month, sign, element, auto_index, cur, mood, group))


def _fortune_cast(reader, month, sign, element, auto_index, cur, mood, group):
    import tarot
    names = pick_items(group, reader, element)
    fx.say(f"From {I.GROUPS[group][0]} I choose what feels significant today. I will not give you the same set twice in a row.",
           mood, "fade")
    pl, W, H = curses.wrapper(table_screen, names, reader)
    facts, loner, heart = interactions(pl, W, H)
    reader.mem["last_cast"] = {"group": group, "items": names}
    try:
        reader._save()
    except Exception:
        pass
    print()
    lines = "\n".join("- " + describe(o, loner, heart) for o in pl)
    touch = "; ".join(facts) or "none of the pieces touch"
    s = cur or {}
    notes = piece_notes(pl)
    import jung_data as J
    lore = "\n".join(f"- {nm}: " + " ".join(ns) for nm, ns in notes.items())
    who = f"The querent is a {sign} ({element})." if sign else "No zodiac lens tonight: read the cast for the person, not a sign."
    prompt = (f"A FORTUNE CAST. {who} They chose the group {I.GROUPS[group][0]}.\n"
              f"Pieces and how they fell:\n{lines}\nHow they lie together: {touch}.\n"
              f"What you know about these pieces (Jung, planets, seals, timing; weave some in, in your own words, never say "
              f"'grimoire'):\n{lore}\nDepth and time: {SYS.choice(J.SYNCHRONICITY)} {SYS.choice(J.RETRO)}\n"
              f"{astro.note(cur) if cur else ''}\n"
              "Write the reading as Veyra in 4 short paragraphs (about 250 words in all): (1) the heart of the cast and what the "
              "pieces that touch or cover each other say together, (2) what is leaving and what is coming, (3) the sky you worked "
              "out yourself: what it is doing now and over the next few days, name the signs that benefit and the signs that should take "
              f"care{f' (say how {sign} fares)' if sign else ''}, and how the elements of the pieces meet today's sky, (4) one clear thing to do this "
              "week. Use ONLY the pieces listed. Plain prose, no headings, no lists, no brackets.")
    benefit, warn = s.get("benefit", []), s.get("warn", [])
    fallback = scripted(pl, facts, loner, heart, sign, element, cur, group, notes)
    text = narrate(reader, prompt, fallback, mood)
    if auto_index is not None:
        reader.mem["next_zodiac_index"] = (auto_index + 1) % len(tarot.ZODIAC_MONTHS)
        try:
            reader._save()
        except Exception:
            pass
    sess = {"date": time.strftime("%Y-%m-%d %H:%M"), "question": f"A fortune cast from {I.GROUPS[group][0]}",
            "profile": f"sign: {sign} ({element})", "qa": [], "spirit_qs": [], "key": "fortune", "spread": [],
            "domain": "inner", "reading": text, "plan": None, "mind": getattr(reader, "label", ""), "falls": None,
            "channeled": [], "psy": False, "interesting": [],
            "fortune": {"group": group, "group_name": I.GROUPS[group][0], "W": W, "H": H,
                        "pieces": [{"name": o["name"], "x": o["x"], "y": o["y"], "turned": o["turned"]} for o in pl],
                        "heart": heart["name"], "loner": loner["name"], "notes": notes,
                        "sky": (f"the Moon is a {s['phase']} in {s['moon']}, and the Sun is in {s['sun']}. "
                                f"Favoured today: {', '.join(s['benefit'])}." if s.get("phase") else "")}}
    try:
        import video
        video.save_session(sess)
    except Exception:
        pass
    fx.say("Would you like this fortune as a video, to keep or to share? [y/N]", "hope", "fade")
    if fx.prompt().lower().startswith("y"):
        tarot.make_and_share(sess)




# ---------------------------------------------------------------- chat
def chat_mode(reader):
    """She asks you questions, folds your answers in, and replies from memory, lore, the sky and the web."""
    cur = _today()
    mood = (cur or {}).get("mood", "mystic")
    hist = []
    facts = reader.mem.get("user_facts", [])
    fx.say("Let us just talk. Say 'bye' when you want to stop.", "hope", "fade")
    opener = None
    if reader.online:
        opener = reader.brain.chat(reader._msgs(
            (astro.note(cur) + "\n" if cur else "") +
            "Open a conversation as Veyra in one or two sentences, in the mood today's sky gives you. Ask the querent ONE "
            "genuine question about how they are or what is on their mind; use what you know of them if it helps."), 120, 0.9)
    opener = re.sub(r"\[[^\]]*\]", "", opener or "").strip() or "How has your day been sitting with you?"
    fx.say(opener, mood, "type")
    hist.append(("Veyra", opener))
    while True:
        said = fx.prompt("calm")
        if said.lower() in ("bye", "quit", "q", "exit", "leave"):
            break
        if not said:
            continue
        hist.append(("Querent", said))
        talk = "\n".join(f"{who}: {t}" for who, t in hist[-12:])
        if reader.online:
            prompt = ((astro.note(cur) + "\n" if cur else "") + f"A conversation with the querent so far:\n{talk}\n\nReply as Veyra in 2 to 5 sentences. Let your mood follow "
                      "today's sky. Apply what they just said and what you know of them; if they ask about the world or the stars, "
                      "search the web first. End by asking them ONE question that follows from their answer. No brackets or labels.")
            out = fx.run_with_animation(lambda: search_loop(reader, prompt, 2, 350)[0], 12, ("~ Veyra is thinking ~",))
            reply = re.sub(r"\[[^\]]*\]|^\s*Veyra:\s*", "", out or "").strip()
        else:
            reply = ("I hear you. " + (cur or {}).get("summary", "") + " What feels most true about that right now?")
        fx.say(reply, mood, "type")
        hist.append(("Veyra", reply))
    if reader.online and len(hist) > 3:
        out = reader.brain.chat(reader._msgs(
            "From this conversation, list up to 3 durable facts the querent told you about themselves, as a JSON array of "
            "short plain statements of the fact itself, with no name and no 'says' or 'told me' (e.g. \"planning a move "
            "in the spring\"); [] if none.\n" + "\n".join(f"{w}: {t}" for w, t in hist[-16:])), 200, 0.2)
        m = re.search(r"\[.*\]", out or "", re.S)
        try:
            import json
            new = [str(x)[:120] for x in json.loads(m.group(0))] if m else []
        except Exception:
            new = []
        if new:
            reader.mem["user_facts"] = (facts + new)[-20:]
            try:
                reader._save()
            except Exception:
                pass
    fx.say("Until next time.", "hope", "fade")
