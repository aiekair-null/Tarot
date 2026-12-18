"""Promos: the videos Veyra makes to be posted, rather than readings for one person in the room.

Two formats, both generated with nobody at the keyboard:

    year ahead   one short video per sign, built from where the year's slow transits land in that sign's
                 houses -- "TAURUS: your 2027 money rebuild" -- computed, not written out by hand, so the
                 same code still works when the transit table is updated for the next year.
    pick a pile  three piles, face down. The viewer chooses one before the cards turn, and each pile is
                 read as a whole message to one person, not as a story across three positions.

What the month and the week need is looked up rather than guessed: refresh() searches the web through
netsense (the same search her research runs use) and keeps the notes in sessions/promo_trends.json --
the month's sky and seasonal themes once every 30 days, whatever is trending in tarot and astrology once
every 3. Entering PROMOS refreshes whatever has gone stale, so the format follows what people are
actually watching instead of what was true when this was written."""

import json, random, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRENDS = HERE / "sessions" / "promo_trends.json"

MONTH_DAYS, WEEK_DAYS = 30, 3     # the month every 30 days; what is trending every 3
SYS = random.SystemRandom()

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
ELEMENT = {"Aries": "fire", "Leo": "fire", "Sagittarius": "fire", "Taurus": "earth", "Virgo": "earth",
           "Capricorn": "earth", "Gemini": "air", "Libra": "air", "Aquarius": "air",
           "Cancer": "water", "Scorpio": "water", "Pisces": "water"}

# What each house is about, in plain words -- the second half of every year-ahead line.
HOUSE = {
    1:  ("yourself", "who you are, how you come across, the body you walk around in"),
    2:  ("money and worth", "what you earn, what you own, and what you think you are worth"),
    3:  ("how you talk", "words, siblings, short trips, the daily back-and-forth"),
    4:  ("home and roots", "the house, the family, where you came from"),
    5:  ("what you make", "creative work, romance, children, play"),
    6:  ("work and health", "the daily job, the routine, the body's upkeep"),
    7:  ("partnership", "marriage, business partners, the person across from you"),
    8:  ("shared things", "other people's money, debts, intimacy, what has to end"),
    9:  ("belief and distance", "study, travel, religion, the bigger picture"),
    10: ("career and standing", "your public name, the top of the chart, who you are to strangers"),
    11: ("friends and hopes", "groups, networks, the future you want"),
    12: ("rest and endings", "what is finishing, what is hidden, the year before a new cycle"),
}

# The slow transits of the year. Updated once a year; everything per-sign is computed from this.
YEAR = 2027
TRANSITS = [
    ("Saturn",  "Aries",  "all year",      "the thing you have to build the hard way, with limits on it"),
    ("Neptune", "Aries",  "all year",      "a dream that has not got edges yet: inspiration and fog together"),
    ("Uranus",  "Gemini", "all year",      "sudden change, the part you did not plan for"),
    ("Pluto",   "Aquarius", "all year",    "slow total remaking, with nothing left the way it was"),
    ("Jupiter", "Leo",    "until 26 July", "growth and luck, the door that opens"),
    ("Jupiter", "Virgo",  "from 26 July",  "growth and luck, moving to new ground"),
]
EVENTS = [
    ("10 January to 1 April", "Mars goes retrograde in Virgo and Leo, the only one of the year"),
    ("3 April and 11 July",   "Jupiter trines Saturn: effort and luck pulling the same way"),
    ("15 June",               "Uranus trines Pluto, a rare easy angle between the two slowest forces"),
    ("26 July",               "Jupiter leaves Leo for Virgo"),
    ("2 August",              "a total solar eclipse in Leo"),
    ("9 August to 24 December", "Saturn is retrograde"),
]


def house_of(transit_sign, native_sign):
    """Which house a transiting sign falls in for a given sun sign. Aries is the 1st for an Aries, the
    12th for a Taurus, and so on round the wheel."""
    return (SIGNS.index(transit_sign) - SIGNS.index(native_sign)) % 12 + 1


# Which placement becomes the headline. A planet in the 1st house is the loudest thing that can happen
# to a sign, and Jupiter changing signs is the year's event, so both are weighted up. Without this the
# headline goes to whichever transit happens to be listed first, which puts Virgo's expansion year
# behind a middling Uranus placement.
HOUSE_WEIGHT = {1: 10, 10: 8, 7: 7, 2: 7, 4: 6, 12: 5, 5: 4, 6: 4, 8: 4, 3: 3, 9: 3, 11: 3}
PLANET_WEIGHT = {"Jupiter": 9, "Saturn": 9, "Pluto": 8, "Uranus": 7, "Neptune": 5}
HOUSE_WORD = {1: "REBUILD", 2: "MONEY YEAR", 3: "YEAR OF WORDS", 4: "HOME SHIFT", 5: "CREATIVE YEAR",
              6: "WORK AND HEALTH RESET", 7: "PARTNERSHIP TEST", 8: "YEAR OF ENDINGS",
              9: "YEAR OF DISTANCE", 10: "CAREER SHIFT", 11: "YEAR OF NEW PEOPLE", 12: "QUIET YEAR"}


def year_lines(sign):
    """Every slow transit of the year, placed in this sign's houses. Saturn and Neptune share a line
    while they share a sign, because two identical sentences in a row is how a video loses someone.
    Returns ((planet, house, area), [lines])."""
    merged, seen = [], {}
    for planet, where, when, what in TRANSITS:
        key = (where, when)
        if key in seen and planet in ("Saturn", "Neptune") and seen[key][0] in ("Saturn", "Neptune"):
            i = seen[key][1]
            p0, w0, wh0, what0 = merged[i]
            merged[i] = (f"{p0} and {planet}", w0, wh0,
                         "the long work of building something real inside a fog that has not lifted yet")
            continue
        seen[key] = (planet, len(merged))
        merged.append((planet, where, when, what))

    lines, best, best_score = [], None, -1
    for planet, where, when, what in merged:
        h = house_of(where, sign)
        area, detail = HOUSE[h]
        lines.append((planet, where, when, h, area, detail, what))
        score = HOUSE_WEIGHT.get(h, 3) * max(PLANET_WEIGHT.get(p, 6) for p in planet.split(" and "))
        if score > best_score:
            best, best_score = (planet, h, area), score
    return best, lines


def year_headline(sign):
    """The on-screen hook: TAURUS: YOUR 2027 CAREER SHIFT."""
    _, h, _ = year_lines(sign)[0]
    return f"{sign.upper()}: YOUR {YEAR} {HOUSE_WORD.get(h, 'TURNING POINT')}"


# ---------------------------------------------------------------- what the month and the week need

def _load():
    try:
        return json.loads(TRENDS.read_text())
    except Exception:
        return {}


def _save(data):
    try:
        TRENDS.parent.mkdir(parents=True, exist_ok=True)
        TRENDS.write_text(json.dumps(data, indent=1))
    except Exception:
        pass


def _age_days(entry):
    if not entry or not entry.get("at"):
        return 1e9
    return (time.time() - entry["at"]) / 86400.0


def _due(entry, span):
    """Is this due for another look? A lookup that came back with nothing (no network, every engine
    blocked) is retried the next day rather than sat on for the full month."""
    if not entry:
        return True
    return _age_days(entry) > (1 if not entry.get("notes") else span)


def _hunt(queries, per=4):
    """Search the web for each query and keep the title-and-snippet lines. Quiet on failure: no network
    is a reason to fall back on what is already cached, not to stop the run."""
    notes = []
    try:
        import netsense
    except Exception:
        return notes
    for q in queries:
        try:
            out = netsense.search(q, n=per)
        except Exception:
            continue
        if netsense.blank(out):
            continue
        for h in (out if isinstance(out, list) else out.get("hits", []))[:per]:
            if not isinstance(h, dict):
                continue
            title = (h.get("title") or "").strip()
            snip = (h.get("snippet") or h.get("body") or "").strip()
            if title:
                notes.append(f"{title}: {snip}"[:400])
    return notes


def refresh(note=None, force=False):
    """Bring the month's and the trending notes up to date. The month is re-searched every 30 days,
    what is trending every 3. Returns (did_month, did_trending)."""
    say = note or (lambda *_: None)
    data = _load()
    now = time.time()
    did_m = did_w = False
    stamp = time.strftime("%B %Y")

    if force or _due(data.get("month"), MONTH_DAYS):
        say(f"Looking up what {stamp} needs...")
        notes = _hunt([f"{stamp} astrology transits forecast",
                       f"{stamp} horoscope what to expect every sign",
                       f"{time.strftime('%B')} tarot themes readings"])
        if notes or "month" not in data:
            data["month"] = {"at": now, "for": stamp, "notes": notes}
            did_m = True

    if force or _due(data.get("week"), WEEK_DAYS):
        say("Looking up what is trending this week...")
        notes = _hunt(["trending tarot reading format this week",
                       "pick a pile tarot trending now",
                       "astrology trending topic this week",
                       "viral tarot short video format"])
        if notes or "week" not in data:
            data["week"] = {"at": now, "notes": notes}
            did_w = True

    if did_m or did_w:
        _save(data)
    return did_m, did_w


def month_notes():
    return (_load().get("month") or {}).get("notes") or []


def week_notes():
    return (_load().get("week") or {}).get("notes") or []


def status():
    """One line each for the month and the week, for the screen."""
    d = _load()
    out = []
    for key, span in (("month", MONTH_DAYS), ("week", WEEK_DAYS)):
        e = d.get(key)
        if not e:
            out.append(f"{key}: never looked up")
        else:
            age = _age_days(e)
            n = len(e.get("notes") or [])
            out.append(f"{key}: {n} notes, {age:.0f} days old"
                       + (" (will retry)" if _due(e, span) else ""))
    return "   ".join(out)


# ---------------------------------------------------------------- the readings themselves

def _para(mood, fxn, text):
    return f"[mood={mood} fx={fxn}] {text}"


def year_session(reader, sign, label=None):
    """One sign's year ahead, built from the transit table. No cards are drawn for this one: the sky is
    the reading. Returns a session the video pipeline can render."""
    import cards, occult, psyche
    from knowledge import tone
    element = ELEMENT[sign]
    big, lines = year_lines(sign)
    head = year_headline(sign)
    deck = cards.build_deck()                       # three cards for the year's three acts, so there is
    SYS.shuffle(deck)                               # something to turn over on screen while the sky is read
    spread = [(deck.pop(SYS.randrange(len(deck))), SYS.random() < 0.3) for _ in range(3)]
    used = set()
    paras = [_para("mystic", "fade", f"{sign}, this is your {YEAR}.")]
    for planet, where, when, h, area, detail, what in lines:
        heavy = "Saturn" in planet or "Pluto" in planet
        sits = "sit" if " and " in planet else "sits"
        paras.append(_para("storm" if heavy else "hope", "pulse",
                           f"{planet} in {where}, {when}, {sits} in your {_ord(h)} house: {area}. "
                           f"{detail.capitalize()}. What it brings is {what}."))
    ev = SYS.sample(EVENTS, k=min(3, len(EVENTS)))
    paras.append(_para("channel", "shimmer", "Mark these dates: "
                       + "; ".join(f"{when}, {what}" for when, what in ev) + "."))
    for label, (card, rev) in zip(("THE OPENING", "THE MIDDLE", "WHERE IT LEAVES YOU"), spread):
        mood, fxn = tone(card, rev)
        body = occult.lines(card, rev, "inner", SYS, n=2, used=used, working=False)
        paras.append(_para(mood, fxn, f"{label}: {card}{' (reversed)' if rev else ''}. " + " ".join(body)))
    _, h, area = big
    paras += ["[CHANNEL]",
              _para("calm", "fade", f"The year's real work for you is {area}. Everything else is weather."),
              _para("hope", "shimmer", f"Follow for your month-by-month, {sign}.")]
    return {"date": time.strftime("%Y-%m-%d %H:%M"), "question": f"{sign}: the year ahead, {YEAR}",
            "profile": f"sign: {sign} ({element})", "qa": [], "spirit_qs": [], "key": "three",
            "spread": spread, "domain": "inner", "reading": "\n\n".join(paras),
            "plan": {"intro": "calm", "wash": "storm", "cut": "mystic", "reveal": "hope", "reading": "mystic"},
            "mind": getattr(reader, "label", ""), "falls": None, "channeled": [],
            "psy": psyche.active(), "interesting": [], "promo": "year", "headline": head}


def _ord(n):
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


# Readers on YouTube label their piles with crystals rather than bare numbers -- amethyst, green
# aventurine -- so a viewer remembers which one is theirs. These are the 8-bit equivalents: sprites the
# items deck already draws, one per pile, shown face down while the viewer chooses.
PILE_STONES = ["quartz", "obsidian", "amber", "moonstone"]

# Hook first, then the format. The pages that hold non-followers open on a specific emotional claim --
# a sentence about one person's actual situation -- not on "welcome to today's pick a card". The format
# announcement can wait two seconds; the claim cannot. Each hook is paired with the theme it sets up so
# the opening line and the reading are about the same thing.
HOOKS = [
    ("Someone is rehearsing what to say to you.", "what they are working up to telling you"),
    ("They know exactly what they lost. That is the part they cannot sit with.", "why they went quiet"),
    ("The thing you have been waiting on has already started moving.", "what the next 48 hours bring you"),
    ("You are about to find out who was never on your side.", "who shows their hand this month"),
    ("Stop waiting for the apology. It is coming from somewhere else entirely.", "where your closure comes from"),
    ("Something you gave up on is circling back around.", "what returns to you"),
    ("You already know. You are here to hear someone else say it.", "the thing you will not say out loud"),
    ("One conversation this month changes the whole shape of it.", "what changes before this month ends"),
    ("The door you keep checking is not the one that opens.", "where the opening actually is"),
    ("They are not confused. They have decided and not told you.", "the answer you came for"),
]
THEMES = [t for _, t in HOOKS]

# The curated vibe, in 8-bit. Other readers stage a teacup, a pocket watch, lace -- a whole mood before
# a single card turns. These are the sprites that do the same job on her table.
PROPS = ["teacup", "candle", "hourglass"]

# Every channel says a version of this, and it is worth saying: the reading is general, and one of
# these piles is going to miss.
RESONATE = ("This is a general reading. Take what lands for you and leave the rest where it is.")


def pile_session(reader, theme=None, piles=3, depth=2, hook=None, per_pile=1):
    """Pick a pile, built the way the readers who do this well build it: the piles go down face first,
    the viewer chooses before anything turns, and each pile is then read all the way through as one
    message to one person -- never as a story across three positions. depth is how many things she says
    about each card: 2 for a Reel, 5 or 6 for a long reading with chapters. per_pile is how many cards
    go down on each pile -- they all start face down and turn one at a time as she reads them."""
    import cards, occult, psyche
    from knowledge import facts, tone
    piles = max(2, min(piles, len(PILE_STONES)))
    deck = cards.build_deck()
    SYS.shuffle(deck)
    per_pile = max(1, per_pile)
    spread = [(deck.pop(SYS.randrange(len(deck))), SYS.random() < 0.3) for _ in range(piles * per_pile)]
    if hook is None:
        hook, picked = SYS.choice(HOOKS)                  # the hook and its theme are chosen together
        theme = theme or picked
    theme = theme or SYS.choice(THEMES)
    stones = PILE_STONES[:piles]
    used = set()

    # The claim lands first and the format second. Two seconds of "welcome to today's reading" is two
    # seconds a stranger spends deciding to scroll.
    paras = [_para("dread", "pulse", hook),
             _para("mystic", "fade", f"Pick a pile, and I will tell you {theme}."),
             _para("calm", "fade", "They are face down. Take the one your eye went to first, before "
                                   "you hear a word of what is in it. Pile " + ", pile ".join(
                                       f"{i}, the {s}" for i, s in enumerate(stones, 1)) + ".")]
    for i, stone in enumerate(stones, 1):
        mine = spread[(i - 1) * per_pile: i * per_pile]
        paras.append(_para("channel", "shimmer", f"PILE {i}, THE {stone.upper()}. If this one is yours, listen."))
        for card, rev in mine:                       # one paragraph per card: the video turns one card per paragraph
            mood, fxn = tone(card, rev)
            body = occult.lines(card, rev, "inner", SYS, n=depth, used=used, working=False)
            paras.append(_para(mood, fxn, f"{card}{' (reversed)' if rev else ''}. " + " ".join(body)))
        paras.append(_para("calm", "fade", f"Pile {i}, take this with you: {facts(mine[-1][0])['ask']}"))
    paras += ["[CHANNEL]",
              _para("calm", "fade", RESONATE),
              _para("hope", "shimmer", "Tell me your pile number in the comments and I will read "
                                       "deeper for you.")]
    return {"date": time.strftime("%Y-%m-%d %H:%M"), "question": f"Pick a pile: {theme}",
            "profile": "", "qa": [], "spirit_qs": [], "key": "pile", "spread": spread, "domain": "inner",
            "reading": "\n\n".join(paras),
            "plan": {"intro": "mystic", "wash": "storm", "cut": "dread", "reveal": "hope", "reading": "mystic"},
            "mind": getattr(reader, "label", ""), "falls": None, "channeled": [],
            "psy": psyche.active(), "interesting": [], "promo": "pile", "stones": stones,
            "piles": piles, "per_pile": per_pile,
            "props": PROPS[:2], "hook_line": hook,
            "headline": _pile_headline(hook), "face_down": True, "timeless": True}


def _pile_headline(hook):
    """The band across the top carries the claim, not the format. A viewer who reads only the band
    should still have been told something about their own life."""
    t = hook.split(". ")[0].upper().rstrip(".")      # the first sentence, whole -- never a hanging clause
    if len(t) > 44:
        t = t[:44].rsplit(" ", 1)[0]
    return t


def description(sess, chapter_seconds=None):
    """The words to post with the video. The first line is the title wherever it is uploaded, so it is
    the hook and nothing else -- the same claim that is on the thumbnail, because a viewer who clicks
    the hook and lands on a different promise leaves.

    Timestamps are how a pick-a-pile is navigated: every channel that does this well puts them in the
    description, YouTube turns them into chapters, and a viewer who cannot jump to their own pile goes
    somewhere that lets them."""
    pile = sess.get("promo") == "pile"
    lines = [sess.get("hook_line") or sess.get("question") or "A reading from Veyra", ""]
    if sess.get("promo"):                               # a general reading needs the disclaimer; a personal one does not
        lines += [RESONATE, ""]
    stones = sess.get("stones") or []
    if chapter_seconds:
        lines.append("Timestamps")
        for i, secs in enumerate(chapter_seconds, 1):
            stone = f" ({stones[i - 1]})" if i <= len(stones) else ""
            lines.append(f"Pile {i}{stone}: {int(secs) // 60}:{int(secs) % 60:02d}")
        lines.append("")
    lines.append("Comment your pile number below." if pile else
                 "Comment what you are sitting with and I will read for you.")
    lines.append("")
    lines.append("#pickapile #tarot #tarotreading #timeless #pixelart" if pile else
                 "#tarot #tarotreading #tarotcommunity #pixelart #8bit")
    return "\n".join(lines)
