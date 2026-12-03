"""Predictive reading, the strict way: fixed positions, elemental dignities between neighbours, movement versus
waiting, court cards as real people, traditional timing by suit, and a retrocausal pass where the outcome is read as
an attractor. Veyra picks two or three questions for a sign, draws a short strict spread for each, and answers.
Frames are tradition (Lipp, Greer, Fenton, Dean and others, in our own words), offered as a lean, never a promise."""
import random
from knowledge import split, facts, SUIT_PERSON, card_name
from lore import LIGHT, HEAVY
from occult import info, _cap
import jung_data as J

TIMING = {"Wands": ("days", "spring"), "Swords": ("weeks", "autumn"), "Cups": ("months", "summer"), "Pentacles": ("years", "winter")}
ELEM = {"Wands": "fire", "Swords": "air", "Cups": "water", "Pentacles": "earth"}
FRIENDLY = [{"fire", "air"}, {"water", "earth"}]
HOSTILE = [{"fire", "water"}, {"air", "earth"}]
FAST = {"Knight of Swords", "Eight of Wands", "The Chariot", "Ace of Wands", "Knight of Wands", "Six of Swords", "Wheel of Fortune", "Ace of Swords",
        "Three of Wands", "Judgement", "The Tower", "Page of Swords", "Page of Wands", "Knight of Cups", "Knight of Pentacles"}
SLOW = {"The Hanged Man", "Four of Swords", "Two of Swords", "Eight of Swords", "Four of Pentacles", "Seven of Pentacles", "The Hermit", "Four of Cups",
        "Five of Pentacles", "Justice", "Death", "The Moon", "Knight of Pentacles"}
SLOW.discard("Knight of Pentacles")
FAST.discard("Knight of Pentacles")
SIGN_DATES = {"Aries": "late March into April", "Taurus": "late April into May", "Gemini": "late May into June", "Cancer": "late June into July",
              "Leo": "late July into August", "Virgo": "late August into September", "Libra": "late September into October",
              "Scorpio": "late October into November", "Sagittarius": "late November into December", "Capricorn": "late December into January",
              "Aquarius": "late January into February", "Pisces": "late February into March"}
RANK_PERSON = {"Page": "a young person, a student, or a message carrier", "Knight": "someone in motion, pursuing something, who arrives or leaves fast",
               "Queen": "a mature person who holds the feeling of the room and works through care", "King": "someone with authority, who decides and is responsible"}
PLANET_DAY = {"Saturn": "Saturday", "Jupiter": "Thursday", "Mars": "Tuesday", "Sun": "Sunday", "Venus": "Friday", "Mercury": "Wednesday", "Moon": "Monday"}

AREAS = {   # area -> predictive question templates, each a real question about what comes next
    "love": ["Will there be a deepening, a beginning, or an ending in love, and when?", "Will the person on my mind come closer or drift, and when will I know?",
             "Will a new love arrive, or an old one change shape?", "Will a hard conversation with someone I love go well, and what then?"],
    "work": ["Will a change of work or position come, and in what time?", "Will the project I am pushing toward land, and how soon?",
             "Will recognition or a reward arrive, and from whom?", "Will a work conflict resolve, and who moves first?"],
    "money": ["Will money ease or tighten, and when will it turn?", "Will a financial decision I am weighing pay off?",
              "Will an unexpected sum or opportunity arrive, and how?", "Will a debt or burden lift, and by what date?"],
    "decision": ["Will the choice in front of me open up, and what is the better path?", "Will I move forward soon, or will the waiting continue?",
                 "Will I get the answer I am waiting for, and how will it come?", "Will the situation I keep circling finally resolve?"],
    "home": ["Will a move, a repair, or a change in the household come, and when?", "Will family or home life steady, and what will it take?",
             "Will a person from my past return to the picture?", "Will rest and safety come back to my home, and by when?"],
    "health": ["Will my energy and wellbeing improve, and what helps?", "Will a recurring worry settle, and when?",
               "Will a change in routine hold, and what will it cost?", "Will I find the steadiness I keep reaching for, and where?"],
    "journey": ["Will a trip or a relocation come, and when?", "Will a message I am waiting for arrive, and what will it carry?",
                "Will a new door open in the next season, and where?", "Will a change of scenery change me?"],
}
ELEMENT_AREAS = {"fire": ["work", "journey", "decision", "love"], "earth": ["money", "home", "work", "health"],
                 "air": ["decision", "journey", "work", "love"], "water": ["love", "home", "health", "decision"]}
SUIT_AREA = {"Wands": "work", "Cups": "love", "Swords": "decision", "Pentacles": "money"}


def pick_questions(sign, element, celtic_spread, rng, n=None):
    """Two or three predictive questions, chosen from the sign's element and the suit that dominated her Celtic Cross."""
    n = n or rng.choice([2, 3, 3])
    suits = {}
    for c, _ in celtic_spread:
        s = split(c)[1]
        if s:
            suits[s] = suits.get(s, 0) + 1
    areas = []
    if suits:
        top = max(suits, key=lambda s: (suits[s], rng.random()))
        areas.append(SUIT_AREA[top])
    pool = ELEMENT_AREAS.get(element, list(AREAS))[:]
    rng.shuffle(pool)
    for a in pool + rng.sample(list(AREAS), len(AREAS)):
        if a not in areas:
            areas.append(a)
        if len(areas) >= n:
            break
    rng.shuffle(areas)
    return [(a, rng.choice(AREAS[a])) for a in areas[:n]]


def dignity(a, b):
    """How two neighbouring cards meet by element: reinforce, weaken or neither."""
    ea, eb = (_el(a), _el(b))
    if not ea or not eb:
        return "neutral", None
    pair = {ea, eb}
    if ea == eb or pair in FRIENDLY:
        return "reinforce", (f"{ea} with {eb} reinforces" if ea == eb else f"{ea} and {eb} reinforce each other")
    if pair in HOSTILE:
        return "weaken", f"{ea} and {eb} weaken each other"
    return "neutral", f"{ea} and {eb} neither help nor hinder"


def _el(card):
    s = split(card)[1]
    if s:
        return ELEM[s]
    ci = info(card)
    return ci.get("element")


def movement(card):
    return "fast" if card in FAST else "slow" if card in SLOW else None


def positive(card, rev):
    """+1 leans toward yes, -1 toward no, 0 mixed."""
    if card in LIGHT:
        return -1 if rev else 1
    if card in HEAVY:
        return 0 if rev else -1
    return -0.3 if rev else 0.3


def timing(spread, rng):
    """When: from the outcome card's suit (or planet for a Major), sped or slowed by movement cards."""
    card, rev = spread[-1]
    suit = split(card)[1]
    if suit:
        unit, season = TIMING[suit]
        base = f"on the scale of {unit}, or around {season}"
    else:
        ci = info(card, rev, rng)
        if ci["sign"] in SIGN_DATES:
            base = f"when the Sun is in {ci['sign']}, {SIGN_DATES[ci['sign']]}"
        elif ci["planet"] in PLANET_DAY:
            base = f"as {ci['planet']}'s turn comes round, most easily on a {PLANET_DAY[ci['planet']]}"
        else:
            base = "not by the clock but when the pattern is ready"
    fast = [c for c, _ in spread if movement(c) == "fast"]
    slow = [c for c, _ in spread if movement(c) == "slow"]
    if fast and not slow:
        return base + f"; with {fast[0]} in the line it comes sooner than you expect"
    if slow and not fast:
        return base + f"; with {slow[0]} in the line it comes later than you want"
    if fast and slow:
        return base + f"; {fast[0]} pushes and {slow[0]} holds, so expect a stop and then a rush"
    return base


def person(card, rev, element):
    rank, suit = split(card)
    if rank not in RANK_PERSON:
        return None
    temper = SUIT_PERSON[suit]
    el = ELEM[suit]
    return f"{card} is a person, most likely {RANK_PERSON[rank]}, {temper}, with the temperament of {el}; look for {'an' if el[0] in 'aeiou' else 'a'} {el} sign or someone who behaves like one" \
           + (", though reversed they may be absent, guarded, or acting against their own best interest" if rev else "")


def read_spread(question, area, cards, sign, rng, used=None):
    """Three strict positions: Situation, Obstacle, Outcome, with dignities, movement, people, timing, a lean, and a retrocausal pass."""
    labels = ["Situation", "Obstacle", "Outcome"]
    lines = [f"Question: {question}"]
    for lab, (c, r) in zip(labels, cards):
        f = facts(c)
        meaning = f["rev"] if r else f["k1"]
        lines.append(f"{lab}: {c}{' (reversed)' if r else ''}, {meaning}.")
    score = sum(positive(c, r) for c, r in cards) + positive(*cards[-1])      # the outcome counts double
    notes = []
    for (a, _), (b, _), lab in ((cards[0], cards[1], "Situation to Obstacle"), (cards[1], cards[2], "Obstacle to Outcome")):
        kind, txt = dignity(a, b)
        if kind == "reinforce":
            score += 0.4
            notes.append(f"{lab}: {txt}{'' if 'each other' in txt else ' itself'}, so the movement is smooth.")
        elif kind == "weaken":
            score -= 0.4
            notes.append(f"{lab}: {txt}, so expect delay or frustration.")
    lines += notes
    for c, r in cards:
        p = person(c, r, None)
        if p:
            lines.append(p + ".")
    mov = [(c, movement(c)) for c, _ in cards if movement(c)]
    if mov:
        lines.append("Movement: " + "; ".join(f"{c} is {'moving fast' if m == 'fast' else 'a waiting card'}" for c, m in mov) + ".")
    lean = "leans toward yes" if score >= 1.2 else "leans toward no, or not yet" if score <= -0.6 else "is mixed: it can go either way, and your choices matter"
    lines.append(f"The answer {lean}. Timing: {timing(cards, rng)}.")
    out, oc = cards[-1]
    lines.append(f"Read backward, {card_name(out)} is an attractor already pulling on {card_name(cards[0][0])} and {card_name(cards[1][0])}; "
                 f"ask what each would have to do for {card_name(out)} to be where this is going.")
    if rng.random() < 0.6:
        lines.append(rng.choice(J.SYNCHRONICITY))
    return " ".join(lines)


def timeline(celtic):
    """Positions 4, 6 and 10 of a Celtic Cross read as a timeline, with the dignities between them."""
    (a, ra), (b, rb), (c, rc) = celtic[3], celtic[5], celtic[9]
    k1, t1 = dignity(a, b)
    k2, t2 = dignity(b, c)
    flow = {("reinforce", "reinforce"): "a smooth run from leaving to arriving", ("weaken", "weaken"): "a hard run with two stalls",
            ("reinforce", "weaken"): "a good start that stalls near the end", ("weaken", "reinforce"): "a slow start that finds its footing"}.get((k1, k2), "a mixed run")
    return (f"The timeline is the cards in positions four, six and ten: {a}{' (reversed)' if ra else ''} leaves, {b}{' (reversed)' if rb else ''} comes next, "
            f"and {c}{' (reversed)' if rc else ''} is where it ends. {_cap(t1 or 'no clear pull')} between the first two, and {t2 or 'no clear pull'} between the last two: {flow}.")


def retrocausal(celtic, rng):
    """Read the Celtic Cross from the end: the final card as an attractor that shapes everything before it."""
    out, oro = celtic[-1]
    f = facts(out)
    first = celtic[0][0]
    return (f"Now the backward reading. {_cap(card_name(out))}{' (reversed)' if oro else ''}, {f['kr1' if oro else 'k1']}, is the attractor: "
            f"suppose it is already at work. Then {card_name(first)} at the heart of things is not just a cause but a response, a shape the situation takes in order to reach {card_name(out)}. "
            + rng.choice(J.RETRO))


def jung_pass(celtic, rng):
    """A Jungian read of the cross: the Majors named as figures of the psyche, with the shadow, the Self, the call."""
    majors = [(c, r) for c, r in celtic if c in J.JUNG_MAJOR]
    if not majors:
        return rng.choice(J.JUNG_GENERAL)
    bits = []
    for c, r in majors[:3]:
        arch, task = J.JUNG_MAJOR[c]
        bits.append(f"{c}{' (reversed)' if r else ''} is {arch}; its task for you is {task}")
    return "In the Jungian view: " + "; ".join(bits) + ". " + rng.choice(J.JUNG_GENERAL) + " " + rng.choice(J.SYNCHRONICITY)


def section(deck, celtic, sign, element, rng, take, used=None, spreads=True):
    """The whole predictive part for a sign: Jung, the timeline, retrocausality, then two or three strict spreads.
    `take` draws one (card, reversed) from the deck. Returns (paragraphs, [(question, cards)])."""
    paras = ["[mood=mystic fx=fade] " + jung_pass(celtic, rng)]
    if len(celtic) >= 10:                                    # the Celtic Cross timeline: positions 4, 6 and 10
        paras.append("[mood=storm fx=pulse] " + timeline(celtic))
    paras.append("[mood=channel fx=shimmer] " + retrocausal(celtic, rng))
    asked = []
    for k, (area, q) in (enumerate(pick_questions(sign, element, celtic, rng), 1) if spreads else []):
        cards = [take() for _ in range(3)]
        asked.append((q, cards))
        paras.append(f"[mood=mystic fx=type] PREDICTION {k} ({area}): " + read_spread(q, area, cards, sign, rng, used))
    return paras, asked
    for k, (area, q) in enumerate(pick_questions(sign, element, celtic, rng), 1):
        cards = [take() for _ in range(3)]
        asked.append((q, cards))
        paras.append(f"[mood=mystic fx=type] PREDICTION {k} ({area}): " + read_spread(q, area, cards, sign, rng, used))
    return paras, asked
