"""Theory woven into the reading, never set apart: Jung, cause and effect, retrocausality and the observer, said in
one sentence at the moment a card turns over or meets the card before it. Pairs (cards 1-2, 3-4, 5-6...) are read
together, each new pair is tied back to the one before it, and now and then a card is seen against the whole spread.
Modern astrology and depth psychology only: no science fiction."""
import random

from knowledge import facts

SUIT_FUNCTION = {"Wands": "intuition", "Cups": "feeling", "Swords": "thinking", "Pentacles": "sensation"}
SUIT_ELEMENT = {"Wands": "fire", "Cups": "water", "Swords": "air", "Pentacles": "earth"}


def _jung(card):
    try:
        import jung_data as J
        if card in J.JUNG_MAJOR:
            return J.JUNG_MAJOR[card][0]
    except Exception:
        pass
    suit = facts(card).get("suit")
    return f"the {SUIT_FUNCTION[suit]} function" if suit in SUIT_FUNCTION else "a turning point in the psyche"


def _k(card, rev):
    f = facts(card)
    return f["kr1" if rev else "k1"]


def pair_line(a, b, rng):
    """Jung on two cards that landed together, or the causal thread between them."""
    (ca, ra), (cb, rb) = a, b
    ja, jb, ka, kb = _jung(ca), _jung(cb), _k(ca, ra), _k(cb, rb)
    return rng.choice([
        f"Jung would see {ja} meeting {jb} here: {ka} and {kb} are two sides of one psychic event, not two events.",
        f"Read these two as cause and effect: {ka} sets it moving, and {kb} is where it lands.",
        f"Read it backward and {cb} is what {ca} has been for all along; the ending reaches back and shapes the start.",
        f"This is the meaningful coincidence Jung called synchronicity: {ka} and {kb} showing up together on purpose.",
        f"The moment you see these two together, the situation stops being a maybe; {ka} has to answer to {kb} now.",
        f"In Jungian terms {ja} is asking {jb} to be integrated, not avoided: {ka} needs {kb} to be whole.",
    ])


def link_back(prev_pair, pair, first_num):
    """Tie a new pair to the pair before it: cards 5-6 to how they work with 3-4."""
    (pa, pra), (pb, prb) = prev_pair
    (a, ra), (b, rb) = pair
    n = first_num
    return (f"And cards {n} and {n + 1} answer cards {n - 2} and {n - 1}: what started as {_k(pa, pra)} and "
            f"{_k(pb, prb)} turns into {_k(a, ra)} and {_k(b, rb)}.")


def whole_line(card, rev, spread):
    """This card seen against the whole spread."""
    suits = [facts(c).get("suit") for c, _ in spread]
    majors = sum(1 for s in suits if not s)
    s = facts(card).get("suit")
    if majors >= max(2, len(spread) // 3) and not s:
        return f"With this many Major Arcana on the table, {card} isn't a passing mood; it's one of the big lessons of this stretch of your life."
    common = max(set(x for x in suits if x), key=suits.count, default=None)
    if s and common and s != common:
        return (f"Seen against the whole spread, which leans to {SUIT_ELEMENT[common]}, this {SUIT_ELEMENT[s]} card is "
                f"the odd one out, and the odd one out is usually the message.")
    return f"Seen from the whole spread, {card} is the thread the other cards keep pulling on: {_k(card, rev)}."


def attractor_line(spread):
    """The last card as the end that pulls the whole spread toward it."""
    (first, fr), (last, lr) = spread[0], spread[-1]
    return (f"This last card works like a magnet under the table: {_k(last, lr)} is already pulling on everything "
            f"since {first}, which is why the earlier cards look the way they do.")


def sprinkle(i, spread, rng=None):
    """The sentence(s) to open card i's paragraph with. Every new pair after the first is tied back to the pair
    before it; Jung or cause and effect on the pair itself comes now and then; the last card pulls on the rest."""
    rng = rng or random.SystemRandom()
    n, out = len(spread), []
    if i % 2 == 1:                                    # the second card of a pair has just turned over
        if rng.random() < 0.6:
            out.append(pair_line(spread[i - 1], spread[i], rng))
        if i >= 3:
            out.append(link_back(spread[i - 3:i - 1], spread[i - 1:i + 1], i))
    elif i >= 2 and rng.random() < 0.2:
        out.append(whole_line(*spread[i], spread))
    if n >= 3 and i == n - 1 and rng.random() < 0.6:
        out.append(attractor_line(spread))
    return " ".join(out)


PROMPT_RULES = (
    "Weave theory into the reading itself, never as its own section: when a card turns over or meets the card "
    "before it, now and then open with one sentence of what Jung would say about the pair, or the cause and "
    "effect between them, or the later card pulling on the earlier one (retrocausality), or how seeing it settles "
    "it. Read the cards in pairs; when a new pair lands, tie it back to the pair before it (cards 5 and 6 to 3 and "
    "4). Now and then say what a card means against the whole spread. Use modern astrology and depth psychology; "
    "no science fiction and no technology metaphors.")
