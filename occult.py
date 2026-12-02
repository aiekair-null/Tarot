"""Turns the occult library (occult_data.py) into what Veyra says: for any card, a different set of
correspondences, seal lore, old spirit names, timing, herbs, stones, candles and small workings every
single time. She states these as what she knows -- never as 'my grimoire' -- and mixes them so no two
readings of the same card match. Pure functions; true randomness comes from the caller's rng."""
import random
from occult_data import *
import jung_data as J
from knowledge import split

ELEMENT_PLANETS = {"fire": ["Mars", "Sun"], "water": ["Moon", "Venus"], "air": ["Mercury", "Jupiter"], "earth": ["Saturn", "Venus"]}
DOMAIN_THEMES = {"love": ["love", "friends", "healing"], "work": ["honour", "craft", "speech", "action"],
                 "money": ["wealth", "trade", "honour"], "inner": ["knowledge", "hidden", "time", "change"]}
DOMAIN_WORKING = {"love": "love", "work": "voice", "money": "money", "inner": "clarity"}
THEME_WORKING = {"conflict": "courage", "courage": "courage", "protection": "protection", "endings": "release", "hidden": "dreams", "dreams": "dreams",
                 "healing": "healing", "justice": "justice", "law": "justice", "speech": "voice", "knowledge": "clarity", "clarity": "clarity",
                 "love": "love", "friends": "love", "wealth": "money", "trade": "money", "growth": "beginning", "cycles": "release"}
THEME_CANDLE = {"love": "pink", "friends": "pink", "wealth": "green", "trade": "green", "growth": "green", "protection": "black", "endings": "black",
                "conflict": "red", "courage": "red", "action": "red", "clarity": "yellow", "knowledge": "yellow", "speech": "blue", "healing": "blue",
                "hidden": "silver", "dreams": "silver", "cycles": "silver", "honour": "gold", "vitality": "gold", "success": "gold", "law": "blue",
                "art": "pink", "pleasure": "pink", "discipline": "black", "travel": "orange"}


def info(card, rev=False, rng=None):
    """What the tradition attaches to a card: planet, sign, element, letter, path, sephirah."""
    rng = rng or random.SystemRandom()
    rank, suit = split(card)
    d = {"card": card, "planet": None, "sign": None, "element": None, "letter": None, "path": None, "seph": None, "suit": suit}
    if suit is None:
        letter, ruler, path = MAJOR.get(card, (None, None, None))
        d["letter"], d["path"] = letter, path
        r = (ruler or "").replace("the ", "")
        if r in PLANETS or r == "Sun" or r == "Moon":
            d["planet"] = r
        elif r in SIGN_PLANET:
            d["sign"], d["planet"] = r, SIGN_PLANET[r]
        elif r:
            d["element"] = r.split()[0].lower()
        if d["planet"] is None:
            d["planet"] = rng.choice(ELEMENT_PLANETS.get(d["element"] or "air", ["Mercury"]))
        return d
    d["element"] = SUIT_ELEMENT[suit]
    num = {"Ace": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5, "Six": 6, "Seven": 7, "Eight": 8, "Nine": 9, "Ten": 10}.get(rank)
    if num:
        d["seph"] = SEPHIRAH[num]
        if num in DECANS[suit]:
            d["planet"], d["sign"] = DECANS[suit][num]
    if d["planet"] is None:
        d["planet"] = rng.choice(ELEMENT_PLANETS[d["element"]])
    return d


def themes_for(card_info, domain):
    t = list(PLANETS[card_info["planet"]][8]) if card_info["planet"] in PLANETS else []
    return t + DOMAIN_THEMES.get(domain, DOMAIN_THEMES["inner"])


def _spirit(themes, rng):
    ts = set(themes)
    pool = [s for s in GOETIA if ts & set(s[3])] or GOETIA
    return rng.choice(pool)


def _cap(s):
    return s[:1].upper() + s[1:]


def _a(w):
    return "an " + w if w[:1].lower() in "aeiou" else "a " + w


def _the(p):
    return "the " + p if p in ("Sun", "Moon") else p


def _hour_phrase(planet, rng):
    return rng.choice([f"in an hour of {_the(planet)}", f"during the hour ruled by {_the(planet)}", f"when {_the(planet)} rules the hour"])


# ---- each generator takes (card info, reversed?, domain, rng) and returns a sentence or None
def f_planet(ci, rev, dom, rng):
    p = ci["planet"]
    if p not in PLANETS:
        return None
    day, metal, col, inc, stone, num, ang, olym, th, nature = PLANETS[p]
    return rng.choice([
        f"The old tables give this {ci.get('noun', 'card')} to {_the(p)}, {nature}. Its day is {day}, its metal {metal}, its colour {col}.",
        f"{_cap(_the(p))} stands behind this one. {_cap(_the(p))} is {nature}; its stones are {stone}, and its number is {num}.",
        f"In the planetary scheme this {ci.get('noun', 'card')} carries {_the(p)}: {day}, {metal}, {col}, and the smell of {inc.split(',')[0]}."])


def f_decan(ci, rev, dom, rng):
    s = ci["sign"]
    if not s:
        return None
    el, herb, stone, body = SIGN_FACTS[s]
    return rng.choice([
        f"It sits in {s} ({el}), where the old lists place {herb} and {stone}, and where the body speaks through the {body}.",
        f"The decan that rules it lies in {s}: {el}, herb of {herb}, stone of {stone}. Notice your {body}; it often knows first.",
        f"Its sign is {s}, which pairs with {herb} and {stone}, and which presses on the {body} when it is troubled."])


def f_letter(ci, rev, dom, rng):
    if not ci["letter"]:
        return None
    return rng.choice([
        f"The Qabalists link it to the letter {ci['letter']}, and to path {ci['path']} on the Tree of Life.",
        f"Its Hebrew letter is {ci['letter']}; it runs along path {ci['path']} between the spheres of the Tree.",
        f"On the Tree of Life it is path {ci['path']}, whose letter is {ci['letter']}."])


def f_seph(ci, rev, dom, rng):
    if not ci["seph"]:
        return None
    n, mean = ci["seph"]
    word = rng.choice(["Its number puts it in", "It belongs to", "The Tree places it in"])
    tail = "turned inward or held back" if rev else "free to flow"
    return f"{word} {n}, {mean}; in this reading that sphere is {tail}."


def f_pentacle(ci, rev, dom, rng):
    p = ci["planet"]
    if p not in PENTACLES:
        return None
    pent = rng.choice(PENTACLES[p])
    return rng.choice([
        f"The Key of Solomon gives {p} its own pentacles; one of them is {pent}.",
        f"Among the seals of Solomon's tradition, {_the(p)} has {pent}.",
        f"There is a pentacle of {_the(p)} in the old Key: {pent}."])


def f_goetia(ci, rev, dom, rng):
    n, rank, office, _ = _spirit(themes_for(ci, dom), rng)
    return rng.choice([
        f"One name from the Solomonic lists suits this: {n}, {_a(rank.lower())} said to be for {office}. Treat it as old folklore, a mirror, not a command.",
        f"The old catalogues of spirits name {n}, {_a(rank.lower())} whose office is {office}. I mention it as lore, not as an invitation.",
        f"In the lists of seventy-two, {n} the {rank.lower()} stands for {office}; it works well as a symbol for what this {ci.get('noun', 'card')} stirs."])


def f_olympic(ci, rev, dom, rng):
    p = ci["planet"]
    if p not in PLANETS:
        return None
    day, _, _, _, _, _, ang, olym, _, _ = PLANETS[p]
    return rng.choice([
        f"Of the Olympic spirits that rule the planets, {olym} governs {_the(p)}; the angel of {day} is {ang}.",
        f"The Arbatel names {olym} for {_the(p)}, and the old angel tables give {day} to {ang}.",
        f"{day} belongs to {ang}, and the Olympic spirit of {_the(p)} is {olym}."])


def f_timing(ci, rev, dom, rng):
    p = ci["planet"]
    if p not in PLANETS:
        return None
    day = PLANETS[p][0]
    return rng.choice([
        f"If you wish to work with it, the tradition says to begin on {day}, {_hour_phrase(p, rng)}.",
        f"The best time to act on this {ci.get('noun', 'card')} is {day}, {_hour_phrase(p, rng)}; planetary hours are the oldest clock in magic.",
        f"Choose {day}, {_hour_phrase(p, rng)}, to give its work the right wind."])


def f_moon(ci, rev, dom, rng):
    phase = rng.choice(MOON[4:] if rev else MOON[:5])
    return rng.choice([
        f"Because it fell {'turned' if rev else 'upright'}, the {phase[0]} suits it: {phase[1]}; {phase[2]}.",
        f"Work with it near a {phase[0]}, {phase[1]}. The tradition says to {phase[2]}.",
        f"The {phase[0]} is its natural time ({phase[1]}), so {phase[2]}."])


def f_candle(ci, rev, dom, rng):
    th = [t for t in themes_for(ci, dom) if t in THEME_CANDLE]
    c = THEME_CANDLE[rng.choice(th)] if th else rng.choice(list(CANDLES))
    return rng.choice([f"A {c} candle fits it: {CANDLES[c]}.", f"If you burn something for this, make it {c}; that colour is for {CANDLES[c]}.",
                       f"Candle workers would choose {c} here, for {CANDLES[c]}."])


def f_herb(ci, rev, dom, rng):
    h = rng.choice(list(HERBS))
    return rng.choice([f"{h.capitalize()} is the plant for it: {HERBS[h]}.", f"An herb that agrees with it is {h}, kept for {HERBS[h]}.",
                       f"Put {h} nearby; the old herbals give it to {HERBS[h]}."])


def f_crystal(ci, rev, dom, rng):
    c = rng.choice(list(CRYSTALS))
    return rng.choice([f"Hold {c} while you think on it; it is kept for {CRYSTALS[c]}.", f"A stone that speaks to it is {c}: {CRYSTALS[c]}.",
                       f"Carry {c} this week, a stone of {CRYSTALS[c]}."])


def f_hermetic(ci, rev, dom, rng):
    return rng.choice([f"A Hermetic thought to keep with it: {rng.choice(HERMETIC).lower()}", f"The Hermetic teaching speaks here: {rng.choice(HERMETIC).lower()}"])


def f_alchemy(ci, rev, dom, rng):
    stage, text = rng.choice(ALCHEMY)
    return rng.choice([f"The alchemists would call this {stage}, {text}.", f"In the Great Work it sits near {stage}: {text}."])


def f_quarter(ci, rev, dom, rng):
    el = ci["element"]
    if el not in ELEMENT_QUARTERS:
        return None
    d, ang, hour, tool = ELEMENT_QUARTERS[el]
    return rng.choice([f"Its element is {el}, held in the {d} by {ang}, hour of {hour}; the tools for it are {tool}.",
                       f"{el.capitalize()} belongs to the {d}: face that way, think of {ang}, and keep {tool} close."])


def f_seals(ci, rev, dom, rng):
    return rng.choice(OTHER_SEALS)


def f_divine(ci, rev, dom, rng):
    return rng.choice(DIVINE_ARTS)


def f_day(ci, rev, dom, rng):
    day, (planet, uses) = rng.choice(list(DAY_USES.items()))
    return f"Each weekday has its own work: {day}, under {planet}, is for {uses}."


def f_jung(ci, rev, dom, rng):
    c = ci["card"]
    if c in J.JUNG_ITEMS:
        return rng.choice([f"As a symbol, Jung would see in the {c} {J.JUNG_ITEMS[c]}.", f"In depth psychology the {c} is {J.JUNG_ITEMS[c]}.",
                           f"The {c} is an old image of {J.JUNG_ITEMS[c]}."]) + (" Turned over, that image is in shadow." if rev else "")
    if c in J.JUNG_MAJOR:
        arch, task = J.JUNG_MAJOR[c]
        return rng.choice([f"In Jungian terms this is {arch}; it asks you {task}.", f"Sallie Nichols' Jungian reading would call it {arch}, and its work for you is {task}.",
                           f"Depth psychology sees {arch} here, and its invitation is {task}."]) + (" Reversed, that work is being resisted or turned inward." if rev else "")
    return rng.choice(J.JUNG_GENERAL)


def f_sync(ci, rev, dom, rng):
    return rng.choice(J.SYNCHRONICITY)


def f_retro(ci, rev, dom, rng):
    return rng.choice(J.RETRO)


def f_book(ci, rev, dom, rng):
    return rng.choice(J.BOOKS)


def f_predict(ci, rev, dom, rng):
    return rng.choice(J.PREDICTIVE)


JUNGIAN = [f_jung, f_sync, f_retro]


def ritual(card, rev, domain, rng=None, ci=None):
    """One small, symbolic working for this card (or piece), fitted to its theme (never a promise)."""
    rng = rng or random.SystemRandom()
    ci = ci or info(card, rev, rng)
    ts = [t for t in themes_for(ci, domain) if t in THEME_WORKING]
    key = THEME_WORKING[rng.choice(ts)] if ts else DOMAIN_WORKING.get(domain, "clarity")
    if rev:
        key = rng.choice([key, "release", "healing"])
    return rng.choice(["If you want to put your hands on it: ", "A small working: ", "One thing to do with it: ", "To turn it into practice: "]) + rng.choice(WORKINGS[key])


FACETS = [f_planet, f_decan, f_letter, f_seph, f_pentacle, f_goetia, f_olympic, f_timing, f_moon, f_candle, f_herb, f_crystal,
          f_hermetic, f_alchemy, f_quarter, f_seals, f_divine, f_day, f_book, f_predict]


GENERIC = {f_seals, f_divine, f_day, f_hermetic, f_alchemy, f_book, f_predict}


def lines(card, rev=False, domain="inner", rng=None, n=4, used=None, working=True, ci=None):
    """About n different things she knows about this card, never the same set twice. `used` (a set the
    caller keeps across the whole reading) stops a repeat within one reading."""
    rng = rng or random.SystemRandom()
    used = used if used is not None else set()
    ci = ci or info(card, rev, rng)
    out_first = []
    piece = ci.get("noun") == "piece"
    if piece:                                      # a fortune piece: its own Jungian symbol first, synchronicity now and then
        firsts = [f_jung] + ([f_sync] if rng.random() < 0.4 else [])
    else:                                          # Jung, synchronicity and retrocausality come first, most of the time
        firsts = rng.sample(JUNGIAN, rng.choice([1, 2])) if rng.random() < 0.9 else []
    for fn in firsts:
        s = fn(ci, rev, domain, rng)
        if s and s not in used:
            used.add(s)
            out_first.append(s)
    facets = [f for f in FACETS if not (piece and f in (f_predict, f_book, f_divine, f_day))]
    specific = [f for f in facets if f not in GENERIC]
    generic = [f for f in facets if f in GENERIC]
    rng.shuffle(specific)
    rng.shuffle(generic)
    order = specific[:]
    for g in generic[:2]:                          # a general piece of lore now and then, never crowding the card's own
        order.insert(rng.randrange(1, len(order) + 1) if rng.random() < 0.5 else len(order), g)
    out = list(out_first)
    n += len(out_first)
    for fn in order:
        if len(out) >= n:
            break
        s = fn(ci, rev, domain, rng)
        if s and s not in used and fn.__name__ not in used:
            used.add(s)
            out.append(s)
    if working and rng.random() < 0.6:
        w = ritual(card, rev, domain, rng, ci)
        if w not in used:
            used.add(w)
            out.append(w)
    return out


def pair_lines(a, b, rng=None, n=2, used=None):
    """What she knows about two cards that fell together: shared planet, element, or opposed quarters."""
    rng = rng or random.SystemRandom()
    ia, ib = info(a, False, rng), info(b, False, rng)
    out = []
    if ia["planet"] == ib["planet"]:
        out.append(f"Both are held by {ia['planet']}, so the same planet speaks twice; treat it as one voice raised.")
    elif ia["element"] and ia["element"] == ib["element"]:
        out.append(f"They share the element of {ia['element']}, which strengthens one another.")
    else:
        pa, pb = ia["planet"], ib["planet"]
        out.append(f"{_cap(_the(pa))} meets {_the(pb)} here: {PLANETS[pa][9]}, against {PLANETS[pb][9]}.")
    more = lines(a if rng.random() < 0.5 else b, False, "inner", rng, n=max(0, n - 1), used=used, working=False)
    return out + more


def model_notes(spread, domain="inner", rng=None, per_card=4):
    """Facts for the model, for cards drawn in any spread: a fresh handful per card, to adapt and not recite."""
    rng = rng or random.SystemRandom()
    used = set()
    block = []
    for c, rev in spread:
        block.append(f"{c}{' (rev)' if rev else ''}: " + " ".join(lines(c, rev, domain, rng, per_card, used, working=False)))
    return ("Occult knowledge you hold (speak it as your own knowing, in your own words, varying it every time; "
            "never say the word 'grimoire'):\n" + "\n".join(block))


def size():
    """How much she knows, for a count: facts across the library."""
    return {"spirits": len(GOETIA), "pentacles": sum(len(v) for v in PENTACLES.values()), "herbs": len(HERBS), "stones": len(CRYSTALS),
            "workings": sum(len(v) for v in WORKINGS.values()), "decans": sum(len(v) for v in DECANS.values())}


# ---------------------------------------------------------------- the fortune pieces
MODERN = {"Neptune": ("Jupiter", "Pisces"), "Pluto": ("Mars", "Scorpio"), "Uranus": ("Saturn", "Aquarius")}


def item_info(name):
    """A fortune piece in the same shape as info(): its element and its planet (outer planets folded back into the seven)."""
    import items as I
    _, el, planet = I.ITEMS[name][:3]
    p = planet.split("'s ")[-1].strip()
    modern = None
    if p in MODERN:
        modern, p = p, MODERN[p][0]
    return {"card": name, "planet": p if p in PLANETS else "Mercury", "sign": None, "element": el, "letter": None,
            "path": None, "seph": None, "suit": None, "noun": "piece", "modern": modern}


def item_lines(name, turned=False, domain="inner", rng=None, n=3, used=None, working=False):
    """What she knows about a fortune piece: Jung's reading of the symbol, its planet and element, seals,
    spirits, timing, herbs and stones, a fresh handful every time (never repeating within one reading)."""
    rng = rng or random.SystemRandom()
    ci = item_info(name)
    out = []
    if ci["modern"] and rng.random() < 0.5:
        m = ci["modern"]
        s = (f"Modern astrology gives the {name} to {m}; the older tables, which know only seven planets, "
             f"hand {MODERN[m][1]} to {ci['planet']}.")
        if used is None or s not in used:
            out.append(s)
            if used is not None:
                used.add(s)
    return out + lines(name, turned, domain, rng, n, used, working, ci)
