"""The Reel: a short, clean cut of a reading built around two elements of it and how they meet.

    1  the cold open: the key card falls (or the heart piece rises) with the hook line
    2  what that card means here, in one plain sentence
    3  a second element falls beside it (the card crossing it, the card it fell with, the obstacle, the piece closest)
    4  the two together: do their elements feed each other or fight, and the story from one to the other
    5  the zodiac sign: how the sign's element meets each of them, the sign's own struggle, and one thing to do
    6  the call to action

Every line is written fresh from this reading, in plain words, with no lore dumps; the wording varies each time."""
import random, re

from knowledge import facts, split
import hooks

EL_WORD = {"fire": "drive", "water": "feeling", "air": "thinking", "earth": "practical ground"}
PLANET_EL = {"Mars": "fire", "Sun": "fire", "Jupiter": "fire", "Moon": "water", "Venus": "earth", "Mercury": "air",
             "Saturn": "earth"}
SIGN_EL = {"Aries": "fire", "Leo": "fire", "Sagittarius": "fire", "Taurus": "earth", "Virgo": "earth", "Capricorn": "earth",
           "Gemini": "air", "Libra": "air", "Aquarius": "air", "Cancer": "water", "Scorpio": "water", "Pisces": "water"}
FRIENDLY = [{"fire", "air"}, {"water", "earth"}]
HOSTILE = [{"fire", "water"}, {"air", "earth"}]
DOMAIN_SAY = {"love": "In love", "work": "At work", "money": "With money", "inner": "Inside you"}
AREA_DOMAIN = {"love": "love", "work": "work", "money": "money", "home": "inner", "health": "inner",
               "decision": "inner", "journey": "inner"}


def element(card):
    """A card's element: its suit, or for a Major the element of its sign or planet."""
    suit = split(card)[1]
    if suit:
        return {"Wands": "fire", "Cups": "water", "Swords": "air", "Pentacles": "earth"}[suit]
    import occult
    ci = occult.info(card, False, random.Random(0))
    if ci.get("sign"):
        return SIGN_EL.get(ci["sign"], "air")
    if ci.get("element") in EL_WORD:
        return ci["element"]
    return PLANET_EL.get(ci.get("planet"), "air")


def meet(a, b):
    if a == b:
        return "same"
    if {a, b} in FRIENDLY:
        return "feed"
    if {a, b} in HOSTILE:
        return "fight"
    return "side"


def _name(card):
    return hooks._card_name(card)


def _cap(s):
    return s[:1].upper() + s[1:]


def _clean(s):
    s = re.sub(r"\s+", " ", s).strip().rstrip(".;,")
    return s


# ---- the two elements of each kind of reading: ((name, reversed), role label, is_piece)
def pair(sess):
    kind = sess.get("key")
    spread = [tuple(c) for c in sess.get("spread") or []]
    if kind == "fortune":
        fo = sess.get("fortune") or {}
        pcs = fo.get("pieces") or []
        if len(pcs) < 2:
            return None
        names = [p["name"] for p in pcs]
        hi = names.index(fo["heart"]) if fo.get("heart") in names else 0
        h = pcs[hi]
        near = min((p for p in pcs if p is not h), key=lambda p: (p["x"] - h["x"]) ** 2 + ((p["y"] - h["y"]) * 2) ** 2)
        return (h["name"], h["turned"], hi), (near["name"], near["turned"], pcs.index(near)), "CLOSEST TO IT"
    if kind == "falling":
        log = (sess.get("falls") or {}).get("log") or []
        if not log:
            return None
        first = log[0]["cards"]
        a = tuple(first[0])
        if len(first) > 1:
            return a, tuple(first[1]), "FELL WITH IT"
        last = log[-1]["cards"][-1]
        return a, tuple(last), "LAST TO FALL"
    if kind == "celtic" and len(spread) >= 2:
        return spread[0], spread[1], "CROSSING IT"
    if kind == "predict" and len(spread) >= 3:
        return spread[2], spread[1], "IN THE WAY"
    if kind == "three" and len(spread) >= 3:
        return spread[2], spread[1], "WHERE YOU ARE NOW"
    if len(spread) >= 2:
        return spread[0], spread[1], "BESIDE IT"
    return None


def _piece(name, turned):
    import items as I
    _, el, _, light, shadow, line = I.ITEMS[name]
    return el, (shadow if turned else light), line


def script(sess, hook_scene, rng=None):
    """The Reel's scenes, or None when the reading has no two elements to set together."""
    rng = rng or random.SystemRandom()
    p = pair(sess)
    if not p:
        return None
    (a, ra, *ai), (b, rb, *bi), role = p
    fortune = sess.get("key") == "fortune"
    sign = hooks._sign(sess)
    domain = AREA_DOMAIN.get(sess.get("area"), sess.get("domain") if sess.get("domain") in DOMAIN_SAY else "inner")
    op = sess.get("opening") or {}

    if fortune:
        ea, ma, la = _piece(a, ra)
        eb, mb, lb = _piece(b, rb)
        A, B = f"the {a}", f"the {b}"
        say_a = rng.choice([f"{_cap(A)} landed in the middle{', turned over' if ra else ''}: {ma}. It is {la}.",
                            f"In the centre, {A}{' turned over' if ra else ''}: {ma}, {la}."])
        say_b = rng.choice([f"Right beside it, {B}{' turned over' if rb else ''}: {mb}.",
                            f"The piece that landed closest is {B}{', turned over' if rb else ''}: {mb}."])
        adv = None
    else:
        fa, fb = facts(a), facts(b)
        ea, eb = element(a), element(b)
        ma, mb = _clean(fa["kr1" if ra else "k1"]), _clean(fb["kr1" if rb else "k1"])
        A, B = _name(a), _name(b)
        parts = [p.strip() for p in (fa["rev"] if ra else fa[domain]).split(",") if p.strip()]
        rest = [p for p in parts if p.lower() != ma.lower()] or parts       # the hook already said the keyword
        here = _clean(", ".join(rest[:3]))
        say_a = rng.choice([f"{DOMAIN_SAY[domain]}, {A}{' reversed' if ra else ''} shows up as {here}.",
                            f"{DOMAIN_SAY[domain]}, that looks like {here}.",
                            f"Here, {A}{' reversed' if ra else ''} means {here}."])
        lead = {"CROSSING IT": "Crossing it", "FELL WITH IT": "It fell together with", "LAST TO FALL": "The last card to fall",
                "IN THE WAY": "In the way", "WHERE YOU ARE NOW": "Where you are now", "BESIDE IT": "Beside it"}[role]
        say_b = (f"{lead} {B}{' reversed' if rb else ''}: {mb}." if role == "FELL WITH IT"
                 else f"{lead}: {B}{' reversed' if rb else ''}, {mb}.")
        adv = _clean(fb["advice"] if role in ("IN THE WAY", "CROSSING IT") else fa["advice"])

    # 4. the two together
    m = meet(ea, eb)
    wa, wb = EL_WORD[ea], EL_WORD[eb]
    together = {
        "feed": [f"{_cap(A)} and {B} feed each other. {_cap(ea)} and {eb} move together, so this comes faster and lands harder.",
                 f"These two are on the same side: {wa} and {wb} push in one direction, so expect it to move quickly."],
        "fight": [f"{_cap(A)} and {B} pull against each other. {_cap(ea)} meets {eb}, so expect a delay, or a part of you that resists.",
                  f"These two fight: {wa} against {wb}. That friction is why this has felt stuck."],
        "same": [f"{_cap(A)} and {B} are both {ea}, so it doubles down. There is no ignoring it now.",
                 f"Both are {ea}: the same {wa}, twice. Whatever this is, it is loud."],
        "side": [f"{_cap(A)} and {B} sit side by side without fighting: {wa} and {wb} each do their own job.",
                 f"{_cap(ea)} and {eb} neither help nor block each other, so it all comes down to what you do."],
    }[m]
    story = {"CROSSING IT": f"Read together: {ma}, crossed by {mb}.",
             "FELL WITH IT": f"Read together: {ma} and {mb}, arriving at the same time.",
             "LAST TO FALL": f"Read together: {ma} at the start, {mb} at the end.",
             "IN THE WAY": f"Read together: {mb} in the way, and {ma} where it lands.",
             "WHERE YOU ARE NOW": f"Read together: {mb} now, turning into {ma}.",
             "CLOSEST TO IT": f"Read together: {ma}, held close by {mb}."}.get(role, f"Read together: {ma} and {mb}.")
    pair_lines = [rng.choice(together), story]

    # 5. the sign
    sign_lines = []
    if sign:
        se = SIGN_EL[sign]
        art = "an" if se[0] in "aeiou" else "a"
        ka, kb = meet(se, ea), meet(se, eb)
        good = {"feed", "same"}
        if ka in good and kb in good:
            s = f"For you, {sign}, {art} {se} sign, both of these are on your side: your {EL_WORD[se]} works with them, not against them."
        elif ka == "fight" and kb == "fight":
            s = f"For {sign}, both rub against your {se}. This asks you to work outside your comfort zone."
        elif "fight" in (ka, kb):
            hard, easy = (A, B) if ka == "fight" else (B, A)
            s = f"For {sign}, the hard part is {hard}: it rubs against your {se}. {_cap(easy)} is the easier one; lean on it."
        else:
            s = f"For {sign}, {art} {se} sign, these neither fight you nor carry you: the move is yours."
        sign_lines.append(s)
        you = op.get("you") or rng.choice(hooks.FLAVOR.get(sign) or hooks.GENERIC)[1]
        if rng.random() < 0.35:                          # the sign's own struggle, now and then (keeps the Reel short)
                sign_lines.append(rng.choice([f"{_cap(you)}, and this pair shows why.",
                                          f"{_cap(you)}. These two {'pieces' if fortune else 'cards'} explain it."]))
    if sess.get("key") == "predict":                     # a prediction ends on its answer and its timing
        lean, when = hooks._from_reading(sess)
        sign_lines.append(f"The answer {lean}, and it comes {when}.")
    if adv:
        sign_lines.append(f"So{', ' + sign if sign else ''}: {adv}.")
    elif fortune:
        sign_lines.append(f"So{', ' + sign if sign else ''}: keep {A} close this week, and watch what {B} brings.")

    ends = (["Want your own table cast? Book a reading.", "That's two pieces. The full reading has all six."] if fortune else
            ["That's two cards. The full reading has the rest.", "Want the whole spread? Watch the full reading, or book your own."])

    scenes = [hook_scene]
    if fortune:
        scenes += [{"name": "piece_a", "piece": ai[0], "lines": [say_a]},
                   {"name": "piece_b", "piece": bi[0], "lines": [say_b]},
                   {"name": "cast", "lines": pair_lines}]
        if sign_lines:
            scenes.append({"name": "cast", "lines": sign_lines})
    else:
        lab_a = hook_scene.get("label", "THE CARD")
        scenes += [{"name": "reel_a", "show": [(a, ra)], "label": lab_a, "mode": "up", "lines": [say_a]},
                   {"name": "reel_b", "show": [(b, rb)], "label": role, "mode": "drop", "lines": [say_b]},
                   {"name": "reel_pair", "show": [(a, ra), (b, rb)], "label": "TOGETHER", "mode": "up", "lines": pair_lines}]
        if sign_lines:
            scenes.append({"name": "reel_sign", "show": [(a, ra), (b, rb)], "label": (sign or "YOU").upper(), "mode": "up",
                           "lines": sign_lines})
    scenes.append({"name": "end", "lines": [rng.choice(ends)]})
    return scenes
