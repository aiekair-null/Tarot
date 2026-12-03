"""The cold open: the first two seconds of every reading video. A card falls by the one-second mark and the
most urgent line of the reading is on screen at once, so a stranger scrolling past knows it is for them.

Every sign gets its own voice (what that sign tends to carry), and the wording changes every time: a run
through all twelve signs never repeats an opening, and the same sign gets a new one on its next video."""
import random, re, time

# What each sign is often wrestling with: (noun phrase for "it's about ___", a "you" clause). Our own words.
FLAVOR = {
    "Aries": [("the fight you keep picking", "you've been charging ahead without looking"),
              ("your patience", "you want it now, and the deck says wait"),
              ("the fire you started", "you started something you're not sure you can finish")],
    "Taurus": [("what you're holding onto", "you've been holding on too tightly"),
               ("something you built", "something you worked hard for is about to shift"),
               ("the change you've been resisting", "you hate change, and this card knows it")],
    "Gemini": [("the two voices in your head", "you've been saying one thing and feeling another"),
               ("a message that's coming", "someone has something to tell you"),
               ("the choice you keep flipping on", "you've changed your mind three times this week")],
    "Cancer": [("the people you protect", "you've been taking care of everyone but yourself"),
               ("home", "something at home has been weighing on you"),
               ("an old feeling", "your heart hasn't let go of something")],
    "Leo": [("the spotlight", "someone is watching you closer than you think"),
            ("your pride", "your pride is standing in the way of what you want"),
            ("being seen", "you've been waiting for someone to notice")],
    "Virgo": [("the detail you keep missing", "you've been fixing everything except the real problem"),
              ("letting it be imperfect", "you keep waiting until it's perfect"),
              ("the worry you can't put down", "you've been overthinking this for weeks")],
    "Libra": [("the choice you're avoiding", "you've been keeping the peace at your own expense"),
              ("what's fair", "something feels unbalanced and you know it"),
              ("a relationship at a tipping point", "you've been waiting for them to decide")],
    "Scorpio": [("the secret", "something hidden is about to come up"),
                ("what you buried", "you already know the truth, you just haven't said it"),
                ("trust", "someone close has been testing your trust")],
    "Sagittarius": [("the road ahead", "you've been ready to run"),
                    ("the truth you've been dodging", "you keep joking about something that isn't funny"),
                    ("freedom", "you want out, but you're not sure what it costs")],
    "Capricorn": [("all that work", "you've been carrying it all alone"),
                  ("the climb", "you're closer to the top than you think"),
                  ("what you've sacrificed", "you've put yourself last again")],
    "Aquarius": [("something unexpected", "you've felt one step outside everything lately"),
                 ("your people", "the right people are closer than you think"),
                 ("the idea you can't shake", "you've been sitting on a big idea")],
    "Pisces": [("the dream you keep having", "your intuition was right"),
               ("where you've been drifting", "you've been escaping instead of choosing"),
               ("what you feel but can't explain", "you've been feeling things you can't put into words")],
}
GENERIC = [("what you've been carrying", "you've been carrying this alone"), ("the question you came with", "you already half-know the answer"),
           ("a turning point", "something is about to turn"), ("the thing you keep avoiding", "you've been putting this off")]

# how the key card arrived, for each kind of reading: (upright, reversed)
ARRIVED = {
    "falling": ("fell out of the deck", "fell out of the deck upside down"),
    "celtic": ("landed at the heart of your reading", "landed reversed at the heart of your reading"),
    "predict": ("came up as the outcome for your {area}", "came up reversed as the outcome for your {area}"),
    "three": ("showed up as your future", "showed up reversed as your future"),
}
LABEL = {"falling": "FIRST TO FALL", "celtic": "HEART OF THE MATTER", "predict": "THE OUTCOME", "three": "THE FUTURE"}
AREA_WORDS = {"love": "love life", "work": "work", "money": "money", "decision": "big decision", "home": "home",
              "health": "health", "journey": "next move"}

# {meaning}/{Meaning} and {advice} come from the key card as it fell in this reading; {about}/{you} from the sign
TEMPLATES = [
    "{Sign}, you need to hear why {card} {arrived} this {month}. It means {meaning}.",
    "Stop scrolling, {Sign}. {Card} just {arrived}: {meaning}, and it's about {about}.",
    "{Sign}, {you}. {Card} just {arrived}, and its answer is {meaning}.",
    "If you're {a_sign}, {card} {arrived} with one instruction: {advice}.",
    "{Sign}, {card} doesn't show up by accident. This {month} it means {meaning}, and it's pointing at {about}.",
    "This one's for you, {Sign}. {Card} {arrived}: {meaning}. Here's what it wants you to do.",
    "{Sign}, {you}. {Card} says: {advice}.",
    "{Sign}, I didn't expect {card}. It means {meaning}, and it's about {about}.",
    "{Sign}: {card}, {meaning}. {You}? Don't skip this.",
    "{Sign}, your {month} card is {card}, and it's telling you to {advice}.",
    "Wait, {Sign}. {Card} {arrived}, and it hits {about}: {meaning}.",
    "{Sign}, {card} {arrived}. It's about {about}, and the answer is {meaning}.",
    "{Sign}, the deck picked {card} for you: {meaning}. It's not what you think.",
    "Okay {Sign}, {you}, right? {Card} {arrived}, and it says {advice}.",
]
PREDICT_TEMPLATES = [
    "{Sign}, your {area} prediction is in, and it {lean}. {Card} is the outcome.",
    "{Sign}, will it happen? The cards say it {lean}, and {card} shows when.",
    "{Sign}, {card} just {arrived}: {meaning}. And the timing is {when}.",
    "{Sign}, I asked about your {area} for {month}. It {lean}, and it lands {when}.",
    "{Sign}, here's what's coming for your {area}: {meaning}, {when}.",
    "{Sign}, {you}. Your {area} reading {lean}, and {card} says {advice}.",
]
BRIDGES = {
    "falling": ["Stay with me. The rest of the cards tell you what to do about it.", "Watch to the end: the last card changes it.",
                "Five more cards fell after it. Here's the whole story.", "Let me show you what fell next."],
    "celtic": ["Here's the whole cross, card by card.", "Stay to the end: the last card is where it lands.",
               "Nine more cards. Let me walk you through them.", "Here's what the rest of the cross says."],
    "predict": ["Here's what's coming, and when.", "Stay for the timing: it's sooner than you think.",
                "The other two cards tell you what stands in the way.", "Here's the whole prediction."],
    "three": ["Here's how you got here, and where it goes.", "Let me show you the past and present behind it."],
}
REEL_BRIDGES = ["Here's what it means.", "Here's what it's telling you.", "Listen to this.", "This is the part you need."]

FORTUNE_TEMPLATES = [
    "{Sign}, the {piece} landed at the heart of your table: {meaning}. And it's about {about}.",
    "Stop scrolling, {Sign}. Six things fell, and the {piece} landed dead center, {state}: {meaning}.",
    "{Sign}, {you}. The {piece} just landed {state} in the middle of the cast to tell you why.",
    "If you're {a_sign}, the {piece} has one word for your {month}: {meaning}.",
    "{Sign}, I cast six pieces for you and the {piece} landed in the middle. It means {meaning}.",
    "{Sign}, your {month} fortune starts with the {piece}, {state}: {meaning}.",
    "Wait, {Sign}. The {piece} fell {state}, right on {about}: {meaning}.",
    "{Sign}: the {piece}, {meaning}. {You}? Don't skip this.",
    "{Sign}, of everything on the table, the {piece} landed closest to your heart: {meaning}.",
    "{Sign}, the {piece} doesn't land in the center by accident. This {month} it means {meaning}.",
]
FORTUNE_BRIDGES = ["Here's what the other five pieces said.", "Stay for what's leaving and what's coming.",
                   "Watch to the end for the one thing to do this week.", "Let me read you the whole table."]

_USED = set()                   # openings used in this run (a zodiac run never repeats one)


def _sign(sess):
    m = re.search(r"sign:\s*([A-Za-z]+)", sess.get("profile", "") or "")
    s = m.group(1).capitalize() if m else None
    return s if s in FLAVOR else None


def _month(sess):
    try:
        return time.strftime("%B", time.strptime(sess.get("date", "")[:10], "%Y-%m-%d"))
    except Exception:
        return time.strftime("%B")


def _card_name(card):
    if card.startswith("The ") or " of " not in card:
        return card
    return "the " + card


def key_card(sess):
    """(card, reversed, label) the video opens on, or None (no cards, e.g. a fortune reading)."""
    kind = sess.get("key")
    log = (sess.get("falls") or {}).get("log") or []
    spread = [tuple(c) for c in sess.get("spread") or []]
    if kind == "falling" and log and log[0].get("cards"):
        c, r = log[0]["cards"][0]
    elif kind == "predict" and spread:
        c, r = spread[-1]
    elif kind == "three" and len(spread) >= 3:
        c, r = spread[2]
    elif spread and kind != "fortune":
        c, r = spread[0]
    else:
        return None
    return c, bool(r), LABEL.get(kind, "THE CARD")


def _from_reading(sess):
    """(lean, when) from a predictive reading's own words, if it has them."""
    text = sess.get("reading", "") or ""
    m = re.search(r"The answer (leans toward yes|leans toward no, or not yet|is mixed)", text)
    lean = {"leans toward yes": "leans yes", "leans toward no, or not yet": "says not yet",
            "is mixed": "could go either way"}.get(m.group(1) if m else "", "could go either way")
    w = re.search(r"Timing: ([^;.]+)", text)
    when = (w.group(1).split(", or ")[0].split(", ")[0].strip() if w else "sooner than you think")
    return lean, when


def opening(sess, rng=None):
    """The cold open, built from this reading: {'cards', 'label', 'line', 'bridge', 'reel_bridge'} or None.
    The line names the sign, the card that came up, what that card means in this reading (upright or reversed)
    and its advice, so every sign's opening is its own."""
    rng = rng or random.SystemRandom()
    if sess.get("key") == "fortune":
        return _fortune_opening(sess, rng)
    kc = key_card(sess)
    if not kc:
        return None
    card, rev, label = kc
    from knowledge import facts
    f = facts(card)
    kind = sess.get("key")
    sign = _sign(sess)
    month = _month(sess)
    about, you = rng.choice(FLAVOR.get(sign) or GENERIC)
    area = AREA_WORDS.get(sess.get("area"), "future")
    arrived = ARRIVED.get(kind, ("came up for you", "came up reversed for you"))[rev].format(area=area)
    meaning = f["kr1" if rev else "k1"]
    lean, when = _from_reading(sess)
    pool = [("t", i) for i in range(len(TEMPLATES))]
    if kind == "predict":
        pool = [("p", i) for i in range(len(PREDICT_TEMPLATES))] * 2 + pool      # predictions lead with the answer
    choices = [x for x in pool if x not in _USED]
    if not choices:
        _USED.clear()
        choices = pool
    pick = rng.choice(choices)
    _USED.add(pick)
    tpl = (PREDICT_TEMPLATES if pick[0] == "p" else TEMPLATES)[pick[1]]
    who = sign or "Friend"
    name = _card_name(card)
    line = tpl.format(Sign=who, a_sign=(("an " if who[0] in "AEIOU" else "a ") + who) if sign else "reading this",
                      card=name, Card=name[:1].upper() + name[1:], arrived=arrived, month=month, about=about, you=you,
                      You=you[:1].upper() + you[1:], meaning=meaning, Meaning=meaning[:1].upper() + meaning[1:], advice=f["advice"], area=area,
                      lean=lean, when=when)
    line = line.replace("If you're reading this,", "If this found you,")
    return {"cards": [[card, rev]], "label": label, "line": line, "you": you, "about": about,
            "bridge": rng.choice(BRIDGES.get(kind, BRIDGES["falling"])), "reel_bridge": rng.choice(REEL_BRIDGES)}


def _fortune_opening(sess, rng):
    """The cold open for a fortune cast: the piece at the heart of the table grows big at once, with its line."""
    import items as I
    fo = sess.get("fortune") or {}
    pieces = fo.get("pieces") or []
    if not pieces:
        return None
    names = [p["name"] for p in pieces]
    idx = names.index(fo["heart"]) if fo.get("heart") in names else 0
    p = pieces[idx]
    _, _, _, light, shadow, _ = I.ITEMS[p["name"]]
    sign = _sign(sess)
    about, you = rng.choice(FLAVOR.get(sign) or GENERIC)
    pool = [("f", i) for i in range(len(FORTUNE_TEMPLATES))]
    choices = [x for x in pool if x not in _USED] or pool
    if len(choices) == len(pool):
        for x in pool:
            _USED.discard(x)
    pick = rng.choice(choices)
    _USED.add(pick)
    who = sign or "Friend"
    meaning = shadow if p["turned"] else light
    line = FORTUNE_TEMPLATES[pick[1]].format(
        Sign=who, a_sign=(("an " if who[0] in "AEIOU" else "a ") + who) if sign else "reading this", piece=p["name"],
        state="turned over" if p["turned"] else "upright", meaning=meaning, about=about, you=you,
        You=you[:1].upper() + you[1:], month=_month(sess))
    line = line.replace("If you're reading this,", "If this found you,")
    return {"piece": idx, "cards": [], "label": "THE HEART OF THE CAST", "line": line, "you": you, "about": about,
            "bridge": rng.choice(FORTUNE_BRIDGES), "reel_bridge": rng.choice(REEL_BRIDGES)}
