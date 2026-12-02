"""Depth-psychology and acausal-time lore for Veyra, in our own words: Jung's archetypes and synchronicity,
the Jungian reading of the Major Arcana (after the tradition of Sallie Nichols and others), and the idea that the
future may shape the present (retrocausality). Also what the standard tarot books teach, as techniques, never quotes.
Offered as ways of seeing, not proof."""

# Major Arcana as Jungian figures: card -> (archetype, what it asks of the self)
JUNG_MAJOR = {
    "The Fool": ("the Self not yet born into the ego, the eternal youth", "to step off the edge before the plan is finished"),
    "The Magician": ("the conscious ego discovering its power to act", "to use the tools already on the table and take responsibility for will"),
    "The High Priestess": ("the anima or the inner feminine, the guardian of the unconscious", "to listen to what has not yet been said aloud"),
    "The Empress": ("the Great Mother, the fertile unconscious", "to let something grow without controlling it"),
    "The Emperor": ("the Father archetype, order and the law within", "to build a structure that protects rather than imprisons"),
    "The Hierophant": ("the persona and the collective teaching", "to ask which inherited rules are truly yours"),
    "The Lovers": ("the meeting of anima and animus, the conjunction of opposites", "to choose from the whole heart, not one part of it"),
    "The Chariot": ("the ego holding opposing instincts in one direction", "to steer rather than be dragged"),
    "Strength": ("the integration of instinct with consciousness", "to befriend the beast instead of beating it"),
    "The Hermit": ("the Wise Old Man, the senex in a lantern", "to withdraw until the inner voice can be heard"),
    "Wheel of Fortune": ("the Self as fate, the turning of the mandala", "to find your place on the rim and your centre in the hub"),
    "Justice": ("conscience, the inner judge", "to weigh your own acts honestly"),
    "The Hanged Man": ("the ego surrendered, the suspended attitude", "to see the situation upside down and wait"),
    "Death": ("the necessary death of an old identity, the nigredo", "to let an old self end"),
    "Temperance": ("the transcendent function, the third thing that forms from two", "to pour opposites into one another until something new appears"),
    "The Devil": ("the shadow and the complexes that bind us", "to see what owns you and take it back"),
    "The Tower": ("the collapse of an inflated ego-structure", "to let the false structure fall and live in the open"),
    "The Star": ("the guiding image of the Self after the collapse", "to trust a small light and keep pouring"),
    "The Moon": ("the unconscious in its night aspect, the night-sea journey", "to cross the dark without demanding that it be understood"),
    "The Sun": ("the divine child, consciousness in daylight", "to be seen in plain joy"),
    "Judgement": ("the call of individuation, being summoned by what you are meant to become", "to answer the call you keep hearing"),
    "The World": ("the Self realized, the mandala complete", "to feel whole, and be ready to begin again"),
}

JUNG_GENERAL = [
    "Jung held that a symbol is the best possible expression of something not yet fully known; a card works like that, a picture that carries more than any word for it.",
    "Individuation was Jung's word for the lifelong work of becoming who you actually are, rather than who you were told to be.",
    "The shadow is whatever we refuse to see in ourselves; Jung thought it was usually eighty percent gold, buried with the dark.",
    "The persona is the mask we show the world; trouble starts when we forget it is a mask.",
    "The anima and animus are the inner figures of the opposite side of the psyche; we often meet them first as projections onto other people.",
    "The collective unconscious, in Jung's picture, holds the shared images of humanity, which is why a card from the fifteenth century can still land.",
    "Active imagination is Jung's method of letting an inner image speak, by following it with attention without steering it; sitting with a single card can work the same way.",
    "Jung noticed that dreams and symbols compensate: they show what consciousness has left out, so ask what a card is leaving in the room.",
    "The transcendent function is the new attitude that appears when two opposites are held together long enough; it is not a compromise but a third thing.",
    "A complex is a knot of feeling and memory that behaves like a small independent person inside us; it is usually the one answering when we overreact.",
    "Jung's idea of the Self is the centre and the whole of the psyche; mandala images, circles and squares, mark its appearance, as in the World card and the Wheel.",
    "Projection is how we hand our unlived parts to other people; whoever fascinates or infuriates you most is carrying something of yours.",
    "Jung saw the second half of life as a turn inward, away from proving yourself and toward meaning; cards like the Hermit and the Star belong to that turn.",
]

SYNCHRONICITY = [
    "Jung's word for it was synchronicity: a meaningful coincidence between an inner state and an outer event, linked by meaning and not by any cause we can trace.",
    "In his 1952 essay he called synchronicity an acausal connecting principle, a way events can belong together without one causing the other.",
    "Jung and the physicist Wolfgang Pauli explored synchronicity together; both suspected that mind and matter are two faces of one deeper order.",
    "Jung's famous example is the scarab: a patient told him a dream of a golden beetle just as a real beetle tapped at the window, and the story broke open her stuck mind.",
    "On this view a tarot spread is a synchronistic event: the cards do not cause the future, they mirror a moment in which inner and outer are lined up.",
    "Jung used the I Ching the same way, treating a cast as a snapshot of the moment, not a machine that predicts it.",
    "Synchronicities tend to arrive at turning points and charged moments, when the unconscious is loud, which is exactly when people go looking for a reading.",
    "A synchronicity does not prove anything; it asks you to notice, and to act as though the coincidence had something to say.",
    "Jung thought of time as partly a matter of meaning, so the question is not only what comes next, but what this moment belongs with.",
    "Acausal does not mean random: it means the link is by pattern and meaning, like the way the same melody can sound in two rooms.",
]

RETRO = [
    "Retrocausality is the idea that effects can run backward in time; some readings of physics, such as time-symmetric and transactional interpretations, allow it.",
    "A retrocausal way to read a spread starts at the end: let the final card be an attractor that pulls on every card before it, like a magnet beneath the table.",
    "If the future can shape the present, then the outcome card is not a destination you will reach but a force already at work on you today.",
    "J. W. Dunne's 'An Experiment with Time' collected dreams that seemed to contain the days ahead and proposed that we sometimes glimpse the future through them.",
    "In delayed-choice experiments, what an observer chooses to measure later appears to decide how a particle behaved earlier; physicists argue about what that means, but it is a good symbol for hindsight changing what a moment was.",
    "Daryl Bem's 2011 'Feeling the Future' study reported small effects of future events on present behaviour; replications mostly failed, so treat it as a provocation, not a result.",
    "Another retrocausal habit is to ask 'what is this card for?' instead of 'what caused it?': the end it serves, which is the old idea of final cause, the one Jung called finalism.",
    "Reading backward from the outcome, ask what each earlier card would have to be doing for the last card to be where this is going.",
    "Memory works a little this way: a later event changes what an earlier one meant, so the story you will tell in a year is already pulling at the one you live now.",
]

# techniques from the books she has studied, in our own words (no quotes)
BOOKS = [
    "Rachel Pollack's 'Seventy-Eight Degrees of Wisdom' reads the Majors as one journey, the Fool's, and every card as a chapter in a spiritual and psychological story.",
    "Barbara Moore's 'Tarot for Beginners' teaches by exercises: look at the card, say what you see, and build the meaning from your own eyes before reaching for a book.",
    "Little Red Tarot offers modern, accessible, kind interpretation, with plain language for people who are new and sceptical.",
    "Jodorowsky and Marianne Costa, in 'The Way of Tarot', treat the Marseille deck as a living image language and as a tool for healing, not only for fortune.",
    "Robert M. Place, in 'Tarot: History, Symbolism, and Divination', traces tarot from fifteenth-century Italian triumph cards, played as a game, to its later occult uses.",
    "Aleister Crowley's 'The Book of Thoth' gave the Thoth deck, painted by Lady Frieda Harris, new names: Strength became Lust, Justice Adjustment, Temperance Art, Judgement the Aeon, the World the Universe.",
    "Lon Milo DuQuette's 'Understanding Aleister Crowley's Thoth Tarot' is a gentler, humorous guide through that deck and its Qabalistic scaffolding.",
    "Benebell Wen's 'Holistic Tarot' blends the Rider-Waite-Smith deck with Golden Dawn, astrology, and Qabalah in a layered system that stays practical.",
    "Mary K. Greer's 'Tarot for Your Self' treats the cards as a mirror for self-reflection, with journaling and personal symbol-building at its heart.",
    "Sallie Nichols' 'Jung and Tarot' reads the Majors as an archetypal journey, applying Jung's ideas of shadow, anima, and the Self to each card.",
    "Mary K. Greer's '21 Ways to Read a Tarot Card' teaches reading a single card by its gaze, its colours, its figures and its elemental balance.",
    "Deborah Lipp's 'Tarot Interactions' teaches reading cards in pairs and triplets, because the story is in how they touch.",
    "Liz Dean's 'The Ultimate Guide to Tarot Spreads' offers dozens of layouts designed for particular questions, from work to love to timing.",
    "Sasha Fenton's 'Fortune-Telling by Tarot Cards' is a classic event-based guide: practical questions, timing, and plain predictions.",
]

PREDICTIVE = [
    "Predictive reading prefers strict positions: each slot is a fixed reality, such as situation, obstacle and outcome, so the answer is not left to wander.",
    "In the Celtic Cross, the timeline lives in positions four, six and ten: what is leaving, what comes next, and where it ends.",
    "Elemental dignities: fire and air reinforce each other, and so do water and earth; fire and water, or air and earth, weaken each other and signal delay.",
    "Look at which way the figures face; a card looking forward is movement, and a card looking back or sideways is hesitation.",
    "Fast cards are the Knight of Swords, the Eight of Wands and the Chariot; waiting cards are the Hanged Man, the Four of Swords and the Two of Swords.",
    "Court cards, in prediction, are most often real people entering or shaping the situation, matched to their suit's temperament or zodiac element.",
    "Traditional timing gives Wands days or spring, Swords weeks or autumn, Cups months or summer, and Pentacles years or winter.",
]

# The fortune pieces as Jungian symbols: item -> what it stands for in the psyche (our own words)
JUNG_ITEMS = {
    "key": "the threshold to the unconscious, and the right attitude that opens it",
    "candle": "consciousness itself, a small light carried into the dark",
    "ring": "the mandala and the vow, wholeness made into something you wear",
    "bell": "a call from the Self, the moment the psyche asks to be heard",
    "thimble": "the persona's small armour, protection for the hand that does the work",
    "teacup": "the vessel, the feminine container that holds what is poured",
    "spool": "the thread of fate and of a life's story, wound and unwound",
    "button": "what fastens the persona together, and what holds when it is tested",
    "locket": "a memory kept close to the heart, a complex worn as jewellery",
    "needle": "the transcendent function, the sharp point that sews two pieces into one",
    "feather": "the spirit and the inner messenger, lightness that still carries meaning",
    "acorn": "the Self in seed form, the whole oak already folded inside",
    "shell": "the house of the soul, protection that also means withdrawal",
    "leaf": "the cycle of life and death, one season of the self",
    "moth": "the psyche drawn to its own light, longing that risks burning",
    "thorn": "the shadow that guards what is precious, pain as a boundary",
    "mushroom": "what grows from the dark and the rotting, the unconscious feeding new life",
    "egg": "the cosmic egg, potential before birth, the Self not yet hatched",
    "pinecone": "the inner eye and the seed of insight, closed until the fire opens it",
    "flame": "libido in Jung's sense, the life energy that drives all becoming",
    "knucklebone": "the ancestors and the bones of fate, the oldest game of chance",
    "quartz": "the clear Self, the stone the alchemists likened to spirit made solid",
    "obsidian": "the shadow mirror, what you see when you look into your own darkness",
    "amber": "time caught and held, a memory preserved in gold",
    "moonstone": "the anima and the night mind, intuition and the changing tide",
    "tooth": "survival and the body's oldest fears, what bites and what is lost",
    "coal": "the nigredo, blackness under pressure that becomes value",
    "salt": "the alchemists' salt, wisdom distilled from bitterness, the earth that preserves",
    "nail": "what fixes and binds, a commitment that cannot be undone",
    "pebble": "the small stone of the Self, ordinary and whole",
    "dice": "chance as the voice of synchronicity, the throw that tells you who you are",
    "coin": "value and its two faces, the opposites on one piece of metal",
    "compass": "the orienting function of the Self, the needle that always finds north",
    "horseshoe": "a vessel turned to hold luck, protection hung at the threshold",
    "clover": "the rare fourth, Jung's favourite symbol of wholeness completing the three",
    "mirror": "the persona and the shadow at once, the self seen from outside",
    "anchor": "the ego's mooring in reality, stability against the tide of the unconscious",
    "hourglass": "time as the alchemist's vessel, the slow transformation of sand",
    "lantern": "the Hermit's light, the inner guide carried on the night-sea journey",
    "ticket": "the call to the journey, permission to cross into the next chapter",
}

# One compact paragraph for her system prompts (chat, oracle, readings): what she knows, and how to use it.
KNOWING = (" WHAT YOU KNOW, and draw on whenever it fits, in your own words: depth psychology above all -- Jung's archetypes, "
           "the shadow, persona, anima and animus, individuation, the Self, complexes and projection, and synchronicity as an "
           "acausal connecting principle (meaningful coincidence linked by meaning, not cause); the idea of retrocausality, that "
           "a future can pull on the present, offered as a way of seeing, not proof; the western occult tradition -- the planetary "
           "pentacles of the Key of Solomon, the seventy-two spirits of the Lesser Key as folklore (never as something to summon), "
           "planetary days, hours, metals and colours, Golden Dawn tarot correspondences, Hermetic principles, alchemy's stages, "
           "candle, herb and stone practice; and the tarot books of Pollack, Moore, Greer, Wen, Nichols, Crowley and DuQuette, "
           "Jodorowsky, Place, Lipp, Dean and Fenton, including predictive method (strict positions, elemental dignities, timing "
           "by suit, court cards as people). Speak it as your own knowing; never say 'my grimoire'.")
