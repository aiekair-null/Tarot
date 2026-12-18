"""Cosmic Message: a layered sign reading in four decks, shaped on the format of a reading that landed hard.

  1. Opening: welcome the sign; the reading covers love, money and the soul's path.
  2. The Moonlit Intuition deck: the bottom card first, then her picks: the situation, the energy around it.
  3. A charm cast: small objects, two initials and a number fall on the table.
  4. Deck switch, the Angel cards: asked about love, money and the soul's path, with the sky each answers to.
  5. Deck switch, the tarot: two story rows, love then money, with the people's signs and timing.
  6. The thread: whatever kept coming back across the decks, named, with a short lesson.
  7. Two clarifier cards, then the close.

Jung, cause and effect and the backward read are woven into the card moments, never a separate part.

Veyra lays each deck in a half circle and walks along it, back and forth, and picks each card herself. It is never
a dice roll: the pick follows the question, the sign, the moment and what she chose before, and she never repeats an
earlier pattern of picks. She says so in the reading. Runs hands-off with a progress line, then makes the video."""
import hashlib
import json
import math
import random
import re
import time
from pathlib import Path

import angels
import cyber_angels
import oracle_deck
import weave

PICKS = Path.home() / ".veyra_cosmic_picks.json"       # her past pick patterns, so she never repeats one
SYS = random.SystemRandom()

# The clarifier cards: short closing messages, Veyra's own words.
TRANSMISSIONS = [
    ("Quiet Love", "the love meant for you doesn't need you to audition for it"),
    ("Already Enough", "you don't have to prove your worth before you're allowed to receive"),
    ("Clean Ending", "what ended was a door closing behind you, not in front of you"),
    ("The Return", "what's yours finds its way back without being chased"),
    ("Room to Breathe", "you're allowed to take up all the space you need"),
    ("Fresh Start", "starting over isn't failing; it's choosing again with more data"),
    ("Steady Hands", "you can hold this, and you won't have to hold it alone"),
    ("True North", "your instincts have been right more often than you admit"),
    ("Open Door", "let the good in; you've been guarding the gate against the wrong things"),
    ("Long Game", "what you're building outlasts what's trying to knock it down"),
    ("Unbothered", "their noise isn't your assignment"),
    ("Homecoming", "peace is where you're headed, and it's closer than it looks"),
]

THEMES_OF_SUIT = {"Cups": "love", "Pentacles": "money", "Swords": "truth", "Wands": "change"}
MAJOR_THEME = {
    "The Fool": "change", "The Magician": "growth", "The High Priestess": "insight", "The Empress": "money",
    "The Emperor": "protection", "The Hierophant": "insight", "The Lovers": "love", "The Chariot": "travel",
    "Strength": "growth", "The Hermit": "rest", "Wheel of Fortune": "luck", "Justice": "truth",
    "The Hanged Man": "release", "Death": "release", "Temperance": "balance", "The Devil": "release",
    "The Tower": "change", "The Star": "healing", "The Moon": "insight", "The Sun": "luck", "Judgement": "truth",
    "The World": "travel"}
MAJOR_SIGN = {
    "The Emperor": "Aries", "The Hierophant": "Taurus", "The Lovers": "Gemini", "The Chariot": "Cancer",
    "Strength": "Leo", "The Hermit": "Virgo", "Justice": "Libra", "Death": "Scorpio", "Temperance": "Sagittarius",
    "The Devil": "Capricorn", "The Star": "Aquarius", "The Moon": "Pisces"}
SUIT_SIGNS = {"Wands": ("Aries", "Leo", "Sagittarius"), "Cups": ("Cancer", "Scorpio", "Pisces"),
              "Swords": ("Gemini", "Libra", "Aquarius"), "Pentacles": ("Taurus", "Virgo", "Capricorn")}
SUIT_TIMING = {"Wands": "fast, within days to a couple of weeks", "Cups": "within a few weeks",
               "Swords": "suddenly, within days", "Pentacles": "slowly, over the next few months"}
ORACLE_THEME = {"guidance": "insight", "access": "luck", "threshold": "change"}

STYLE = (
    "You are Veyra, reading out loud on camera for one zodiac sign. Talk like a warm, blunt reader reacting live as "
    "cards land: short spoken sentences, little reactions ('oh, look at this', 'there it is again'). Read the small "
    "details in each card's name and picture. Turn the cards into concrete guesses about real life (a person, a "
    "trip, a message, money, a jealous friend, a reunion) and hedge them ('could be', 'maybe', 'possibly'). Give "
    "timing when the cards give it. Name other people's zodiac signs when a card carries one. When something repeats "
    "across decks, say so and lean on it. Stay on the listener's side: protective and encouraging. No swearing. No "
    "lists, no headings, no stage directions. Never call the cards random: you chose each one yourself. Never say "
    "who told you something; just say what it is. " + weave.PROMPT_RULES)


# ---------------------------------------------------------------------------------------------------------------- picks
def _history():
    try:
        return json.loads(PICKS.read_text())
    except Exception:
        return []


def _save_history(h):
    try:
        PICKS.write_text(json.dumps(h[-400:]))
    except Exception:
        pass


class Chooser:
    """How Veyra picks: the deck lies in a half circle; she walks along it, back and forth, and stops where her
    attention lands. Where it lands follows the question, the sign, the moment and her last picks. A pattern she has
    used before is never used again, so every reading she chooses differently."""

    def __init__(self, sign):
        self.sign, self.hist, self.new, self.said = sign, _history(), [], set()

    def pick(self, arc, k, question):
        n = len(arc)
        for attempt in range(50):
            h = hashlib.sha256(f"{self.sign}|{question}|{time.time_ns()}|{self.hist[-6:]}|{attempt}".encode()).digest()
            pos, step, d, chosen, path = h[0] % n, 2 + h[1] % 5, 1, [], []
            for i in range(k):
                for _ in range(h[2 + i % 20] % 4 + 1):           # she drifts along the arc before settling
                    pos = (pos + d * step) % n
                    path.append(pos)
                while pos in chosen:
                    pos = (pos + d) % n
                chosen.append(pos)
                d = -d                                           # then turns back the other way
            pattern = f"{n}:{','.join(map(str, chosen))}"
            if pattern not in self.hist:
                break
        self.hist.append(pattern)
        self.new.append(pattern)
        _save_history(self.hist)
        return [arc[i] for i in chosen], chosen, path

    def tell(self, chosen, n):
        """How she says it, different each time."""
        a = ", ".join(_ordinal(i + 1) for i in chosen[:-1]) + (" and " if len(chosen) > 1 else "") + _ordinal(chosen[-1] + 1)
        lines = [
            f"I walk my hand along the arc, back and forth, and I choose: the {a} of {n}. Not random. Mine.",
            f"These aren't random. I move over the half circle until something pulls, and I take the {a}.",
            f"I pick them myself, I always do, and never the same way twice. Today it's the {a}.",
            f"Watch my hand: left, back right, and stop. The {a} of {n}. I choose these, the deck doesn't.",
            f"Nobody rolled dice here. I went back and forth over all {n} and chose the {a}.",
            f"The {a}. My choice, made on purpose, and not the choice I made last time.",
            f"I let my hand hover, go past them, come back. The {a}. I decide, not chance.",
            f"Out of {n} on the arc, I'm taking the {a}. I always choose them myself.",
        ]
        fresh = [l for l in lines if l[:24] not in self.said] or lines
        line = SYS.choice(fresh)
        self.said.add(line[:24])
        return line


def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


# ------------------------------------------------------------------------------------------------------------- helpers
def next_full_moon(now=None):
    """Date of the next full moon (mean synodic month from a known new moon; good to within about a day)."""
    now = now or time.time()
    syn, new_ref = 29.530588853 * 86400, 947182440     # 2000-01-06 18:14 UTC
    full = new_ref + syn / 2
    k = math.ceil((now - full) / syn)
    return time.strftime("%B %-d", time.localtime(full + k * syn))


def _split(card):
    for s in SUIT_SIGNS:
        if card.endswith(" of " + s):
            return card[: -len(" of " + s)], s
    return None, None


def tarot_info(card):
    rank, suit = _split(card)
    if suit:
        signs = SUIT_SIGNS[suit]
        return {"theme": THEMES_OF_SUIT[suit], "signs": signs, "timing": SUIT_TIMING[suit]}
    return {"theme": MAJOR_THEME.get(card, "change"), "signs": (MAJOR_SIGN[card],) if card in MAJOR_SIGN else (),
            "timing": "around the next full moon"}


_STYLE_NOW = [STYLE]                                   # swapped for the Cyber Angels reading (run(cyber=True))


def _say(reader, phase, facts, sign, thread, fallback, tokens=260):
    """One spoken paragraph from the model in her reading voice; the written fallback if no model is awake."""
    if not getattr(reader, "online", False):
        return fallback
    prompt = (f"Sign: {sign}. Part of the reading: {phase}.\nWhat's on the table:\n{facts}\n"
              f"{('Theme that keeps coming back so far: ' + thread + '.') if thread else ''}\n"
              "Say this part of the reading in 3 to 6 spoken sentences.")
    try:
        out = reader.brain.chat([{"role": "system", "content": _STYLE_NOW[0]}, {"role": "user", "content": prompt}], tokens, 0.85)
        out = re.sub(r"\s+", " ", re.sub(r"[*#_`]", "", out or "")).strip()
        return out if len(out) > 40 else fallback
    except Exception:
        return fallback


def _progress(msg):
    print(f"  · {msg}", flush=True)


# --------------------------------------------------------------------------------------------------------- the reading
def session(reader, sign, element, quiet=False, cyber=False):
    """Build the whole Cosmic Message for one sign; returns a session the video is made from."""
    import tarot
    from spreads import SPREADS
    step = (lambda m: None) if quiet else _progress
    ch, paras, themes = Chooser(sign), [], []
    fm = next_full_moon()

    def tag(mood, fx, text):
        paras.append(f"[mood={mood} fx={fx}] {text}")

    def thread():
        if not themes:
            return ""
        top, n = max(((t, themes.count(t)) for t in set(themes)), key=lambda x: x[1])
        return top if n >= 2 else ""

    # 1. Opening
    tag("mystic", "fade", _say(reader, "the welcome", "nothing yet", sign, "",
        f"Welcome in, {sign}. Let's get a message from the cosmos today: what your spirit team wants you to know about "
        f"love, money and your soul's path. What's coming through for {sign}?"))

    # 2. The Moonlit Intuition deck
    step("Moonlit Intuition deck: shuffling, the bottom card, her picks")
    deck = list(oracle_deck.DECK)
    SYS.shuffle(deck)
    bottom, arc = deck[-1], deck[:-1]
    picks, idx, _ = ch.pick(arc, 4, "what's coming through")
    for c in [bottom] + picks:
        themes.append(ORACLE_THEME.get(c["word"], "insight"))
    facts = "\n".join([f"- on the bottom of the deck: {bottom['name']} ({bottom['meaning']})"] +
                      [f"- {c['name']}: {c['meaning']} Shadow: {c['shadow']}." for c in picks])
    tag("mystic", "shimmer", ch.tell(idx, len(arc)))
    tag("calm", "fade", _say(reader, "the first deck, the overall energy", facts, sign, thread(),
        f"We have {bottom['name']} on the bottom: {bottom['meaning']} Then {', '.join(c['name'] for c in picks)}. "
        + " ".join(f"{c['name']}: {c['meaning']}" for c in picks[:2])))

    # 3. The charm cast
    step("charm cast")
    import items
    names = list(items.ITEMS)
    SYS.shuffle(names)
    charms, _, _ = ch.pick(names, 5, "charms")
    letters = "".join(SYS.choice("ABCDEJKLMNRST") for _ in range(2))
    signs = SYS.sample(tarot.SIGNS if hasattr(tarot, "SIGNS") else
                       ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius",
                        "Capricorn", "Aquarius", "Pisces"], 3)
    cf = [f"- {n}: {items.ITEMS[n][3]} ({items.ITEMS[n][5]})" for n in charms]
    tag("mystic", "pulse", _say(reader, "the charm cast: small objects thrown on the table",
        "\n".join(cf) + f"\n- initials: {letters[0]} and {letters[1]}\n- signs in the energy: {', '.join(signs)}\n"
        f"- the next full moon: {fm}", sign, thread(),
        f"The charms: {', '.join(charms)}. {items.ITEMS[charms[0]][5].capitalize()}. The initials {letters[0]} and "
        f"{letters[1]}, and {', '.join(signs)} energy around you. Something about the next full moon, {fm}."))

    # 4. Deck switch: the Angel cards, asked about love, money and the soul's path
    dname = "the Cyber Angels" if cyber else "the Angel cards"
    step(f"{dname[4:]}: love, money, the soul's path")
    tag("storm", "pulse", f"Oh, we're going to use a different deck. {dname[0].upper() + dname[1:]}.")
    deck = list(cyber_angels.DECK if cyber else angels.DECK)
    SYS.shuffle(deck)
    bottom, arc, prev = deck[-1], deck[:-1], None
    for area, k in (("love", 2), ("money", 2), ("the soul's path", 3)):
        picks, idx, _ = ch.pick(arc, k, area)
        arc = [c for c in arc if c not in picks]
        if SYS.random() < 0.35 and arc:                  # a jumper: a card that comes out on its own
            jump = arc.pop(SYS.randrange(len(arc)))
            picks.append(jump)
        lines = []
        for c in picks:
            themes.append(c["theme"])
            link = f" Coming after {prev['name']}, it {c['takes']}." if prev else ""
            was = f"was the {c['original']}; " if cyber else ""
            lines.append(f"- {c['name']} ({was}Jung's {c['archetype']}; answers to {c['sky']}): "
                         f"{c['meaning']}. Shadow: {c['shadow']}.{link} It hands on {c['feeds']}.")
            prev = c
        if area == "money":
            lines.append(f"- on the bottom of the deck: {bottom['name']}: {bottom['meaning']}")
        tag("mystic", "fade", ch.tell(idx, len(arc) + len(idx)))
        tag("hope" if area != "money" else "calm", "fade", _say(reader, f"{dname}, asked about {area}",
            "\n".join(lines), sign, thread(),
            f"Spirit, what can we know about {area} for {sign}? {picks[0]['name']}: {picks[0]['meaning']}. "
            + (f"Then {picks[1]['name']}, which {picks[1]['takes']}: {picks[1]['meaning']}." if len(picks) > 1 else "")))

    # 5. Deck switch: the tarot, two story rows
    step("tarot: the love row, then the money row")
    tag("storm", "pulse", "Now the tarot.")
    tdeck = tarot.build_deck()
    SYS.shuffle(tdeck)
    spread = []
    for area in ("love", "money matters"):
        picks, idx, _ = ch.pick(tdeck, 5, area)
        tdeck = [c for c in tdeck if c not in picks]
        row = [(c, SYS.random() < 0.25) for c in picks]
        spread += row
        lines = []
        from knowledge import facts as kf
        base = len(spread) - len(row)
        woven = []
        for j, (c, rev) in enumerate(row):
            info, f = tarot_info(c), kf(c)
            themes.append(info["theme"])
            w = weave.sprinkle(base + j, spread, SYS)
            if w:
                woven.append(w)
            lines.append(f"- {c}{' (reversed)' if rev else ''}: {f['kwr'] if rev else f['kw']}; signs "
                         f"{', '.join(info['signs']) or 'none'}; timing {info['timing']}" + (f". Theory to weave in here: {w}" if w else ""))
        if base:
            woven.append(weave.link_back(spread[base - 2:base], row[:2], base + 1))
            lines.append(f"- tie this row back to the love row: {woven[-1]}")
        tag("mystic", "fade", ch.tell(idx, len(tdeck) + len(idx)))
        tag("dread" if any(r for _, r in row) else "hope", "fade", _say(reader, f"the tarot row for {area}",
            "\n".join(lines), sign, thread(),
            f"When it comes to {area} for {sign}: " + " ".join(
                f"{c}{' in reverse' if r else ''}, {kf(c)['kr1' if r else 'k1']}"
                + (f", {' or '.join(tarot_info(c)['signs'])} energy." if tarot_info(c)['signs'] else ".") for c, r in row)
            + f" {tarot_info(row[0][0])['timing'].capitalize()}." + (" " + " ".join(woven[:2]) if woven else ""), 340))

    # 6. The thread, with a short lesson
    t = thread() or "change"
    step(f"the thread: {t}")
    tag("storm", "pulse", _say(reader, "the thread: what kept showing up across every deck, plus a short lesson about it",
        f"- the theme that came up again and again: {t}\n- next full moon: {fm}", sign, t,
        f"Same energy, different deck: {t} keeps coming up for you, {sign}. That's not an accident. Watch it around "
        f"the next full moon, {fm}."))

    # 7. Clarifiers and the close
    step("clarifiers")
    clar, _, _ = ch.pick(TRANSMISSIONS, 2, "clarify")
    tag("hope", "shimmer", _say(reader, "the clarifiers that close the reading",
        "\n".join(f"- {n}: {m}" for n, m in clar), sign, t,
        f"Let's clarify. {clar[0][0]}: {clar[0][1]}. And {clar[1][0]}: {clar[1][1]}."))
    tag("hope", "fade", f"That's what came through for you, {sign}. Things shift within a few weeks. "
        "If you want a reading of your own, contact Veyra. See you in the next one.")

    SPREADS.setdefault("cosmic", {
        "name": "Cosmic Message (four decks, love and money rows)",
        "use": "A sign reading in layers: oracle, charms, Angel cards, two tarot rows, clarifiers.",
        "positions": [(f"Love {i}", "the love row of the tarot") for i in range(1, 6)] +
                     [(f"Money {i}", "the money row of the tarot") for i in range(1, 6)]})
    text = "\n\n".join(paras)
    return {"date": time.strftime("%Y-%m-%d %H:%M"), "question": f"A cosmic message for {sign}",
            "profile": f"sign: {sign} ({element})", "qa": [], "spirit_qs": [], "key": "cosmic", "spread": spread,
            "domain": "inner", "reading": text,
            "plan": {"intro": "calm", "wash": "storm", "cut": "mystic", "reveal": "dread", "reading": "mystic"},
            "mind": getattr(reader, "label", ""), "falls": None, "channeled": [], "psy": False,
            "interesting": [], "thread": t}


def run(reader, signs=None, cyber=False):
    """Cosmic Message for one sign, several, or all twelve: hands-off, a progress line, then the video and Reel.
    cyber=True deals the Cyber Angels as the third deck instead of the Angel cards (python3 tarot.py cyber)."""
    _STYLE_NOW[0] = STYLE.replace("no science fiction and no technology metaphors.",
                                  "no science fiction outside the Cyber Angels.") + " " + cyber_angels.STYLE_NOTE \
        if cyber else STYLE
    import tarot
    import video
    month = time.strftime("%B")
    todo = [z for z in tarot.ZODIAC_MONTHS if not signs or z[1].lower() in [s.lower() for s in signs]]
    made = []
    for n, (_, sign, element) in enumerate(todo, 1):
        print(f"\n{n}/{len(todo)}  COSMIC MESSAGE: {sign.upper()}", flush=True)
        sess = session(reader, sign, element, cyber=cyber)
        hook = list(video.make_hook(sess))
        hook[2] = f"{sign.upper()} {month}: " + ("THE CYBER ANGELS SPEAK" if cyber else "A MESSAGE FROM THE COSMOS")
        sess["hook"], sess["shimmer_title"], sess["title_from_start"] = hook, True, True
        video.save_session(sess)
        _progress("making the video")
        made += tarot._video_and_reel(sess, sign.upper())
    return made
