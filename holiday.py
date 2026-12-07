"""Veyra's Holiday Tier Review: she rates the energy of five holiday archetypes, one card each.

This is a promo mode like pick-a-pile, not a reading: the cards are archetypes rather than arcana
and the rating is the joke. It renders in the HQ look -- her own artwork over the night scene from
hq.py -- so it is the mode that shows what the rest of them are growing into.

The run is about two minutes: a cold open, five archetypes of roughly twenty seconds, and an ask at
the end. Each archetype gets its own pose, so she is pointing at the card she is talking about."""
import random

#  name,            icon,   tint,              stars, pose,      the read
ARCHETYPES = [
    ("THE TURBO\nSHOPPER", "cart", (236, 96, 72), 4, "point",
     ["The Turbo Shopper. Lists made in October. Everything wrapped by the first week of December.",
      "Here is what nobody says about this energy: it is not organisation. It is control.",
      "Four stars. The gifts are perfect. Ask them how they are and watch them change the subject."]),
    ("THE CHAOS\nHOST", "disc", (168, 88, 236), 5, "present",
     ["The Chaos Host. Twelve people invited, eight chairs, one playlist that goes too hard at nine.",
      "Nothing matches. The food comes out in the wrong order. Everyone stays two hours longer than they meant to.",
      "Five stars. You cannot plan this. Either the room follows you or it does not."]),
    ("THE STEALTH\nGIFTER", "gift", (72, 212, 196), 5, "wink",
     ["The Stealth Gifter. Says they are not doing presents this year. Lying.",
      "They have been listening since August. One thing you mentioned once, and they remembered it.",
      "Five stars, and slightly frightening. This is the most attentive person in the room pretending not to be."]),
    ("THE FLAVOR\nBOSS", "chef", (236, 88, 140), 4, "point",
     ["The Flavor Boss. Owns the kitchen from dawn. Has opinions about your gravy.",
      "Will not accept help, then mentions at the table that they did everything alone.",
      "Four stars. The food is unreal. The martyrdom is part of the recipe."]),
    ("THE COZY\nLEGEND", "mug", (150, 196, 236), 5, "chest",
     ["The Cozy Legend. Arrives in the softest thing they own and claims the good chair immediately.",
      "No notes. No stress. Somehow the only person who actually rested this month.",
      "Five stars. Everybody says they want the party. Everybody actually wants to be this."]),
]

OPEN = ["Okay. It is December, and everybody turns into somebody slightly different.",
        "So I pulled a card for each of them. Five holiday archetypes, rated honestly."]
CLOSE = ["That is the board. Nobody is only one of these, and the one you are changes with the room.",
         "Tell me which one you turned into this year. I will read for it."]


def session(reader=None, which=None):
    """The whole show as a session the video pipeline understands."""
    picks = [a for a in ARCHETYPES if which is None or a[0] in which]
    return {
        "promo": "holiday",
        "key": "holiday",
        "date": __import__("datetime").date.today().isoformat(),
        "question": "Veyra's Holiday Tier Review",
        "hook_line": "Everybody turns into one of these five in December.",
        "headline": "HOLIDAY TIER REVIEW",
        "archetypes": picks,
        "open": list(OPEN),
        "close": list(CLOSE),
        "reading": "\n\n".join(" ".join(a[5]) for a in picks),
        "profile": "", "qa": [], "spirit_qs": [], "spread": [], "domain": "holiday",
        "plan": "", "mind": "", "falls": [], "channeled": "", "psy": "", "interesting": "",
    }


def script(sess):
    """Lines in order, each tagged with the scene that should be on screen while it is said."""
    out = [("open", line, None) for line in sess["open"]]
    for i, a in enumerate(sess["archetypes"]):
        for j, line in enumerate(a[5]):
            out.append((f"card{i}", line, i))
    out += [("close", line, None) for line in sess["close"]]
    return out


def description(sess):
    lines = [sess["hook_line"], "",
             "Five holiday archetypes, rated. Which one did you turn into?", ""]
    for a in sess["archetypes"]:
        lines.append(f"{a[0].replace(chr(10), ' ')} - {a[3]} stars")
    lines += ["", "Comment your archetype below.", "",
              "#tarot #holidayenergy #tierlist #pixelart #8bit #christmas"]
    return "\n".join(lines)
