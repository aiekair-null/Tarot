"""Veyra's occult library: raw tables, all written in our own words from the open western tradition
(Key of Solomon and Lesser Key lists, Golden Dawn tarot attributions, Hermetic and planetary magic,
candle/herb/crystal practice shared in witchcraft circles). Plain data only; occult.py turns it into
things she says. Offices and uses are folklore and history, offered as lore, never as promises."""

# ---------------------------------------------------------------- the seven planets
# key: (day, metal, colour, incense/herb, stone, number, angel of the day, Olympic spirit, themes, one-line nature)
PLANETS = {
    "Saturn":  ("Saturday", "lead", "black", "myrrh, cypress, yew, comfrey", "obsidian, jet, onyx", 3, "Cassiel", "Aratron",
                ["protection", "endings", "discipline", "hidden"], "the keeper of limits, time, and the thing you cannot talk your way around"),
    "Jupiter": ("Thursday", "tin", "blue", "cedar, clove, nutmeg, sage", "lapis lazuli, amethyst, sodalite", 4, "Sachiel", "Bethor",
                ["wealth", "honour", "growth", "law"], "the giver of growth, luck, law and the generous long view"),
    "Mars":    ("Tuesday", "iron", "red", "dragon's blood, pepper, basil, nettle", "bloodstone, garnet, red jasper", 5, "Samael", "Phaleg",
                ["conflict", "courage", "action", "protection"], "the cutting edge: courage, heat, boundaries, and the fight worth having"),
    "Sun":     ("Sunday", "gold", "yellow or gold", "frankincense, bay, rosemary, sunflower", "citrine, tiger's eye, amber", 6, "Michael", "Och",
                ["honour", "vitality", "clarity", "success"], "the centre that gives everything else a place to stand"),
    "Venus":   ("Friday", "copper", "green", "rose, myrtle, vanilla, apple blossom", "rose quartz, emerald, malachite", 7, "Anael", "Hagith",
                ["love", "friends", "art", "pleasure"], "the great attractor: love, beauty, taste, and what we agree to value"),
    "Mercury": ("Wednesday", "quicksilver", "orange or mixed colours", "lavender, mint, fennel, marjoram", "agate, aventurine, fluorite", 8, "Raphael", "Ophiel",
                ["speech", "knowledge", "travel", "trade"], "the messenger: words, contracts, errands, wit and cunning"),
    "Moon":    ("Monday", "silver", "silver or white", "jasmine, mugwort, willow, camphor", "moonstone, selenite, pearl", 9, "Gabriel", "Phul",
                ["dreams", "hidden", "travel", "cycles"], "the tide: dreams, memory, the body's rhythm, and what rises at night"),
}

# the old order of the hours (Chaldean): each hour of the day belongs to the next planet down this list
HOUR_ORDER = ["Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon"]

# ---------------------------------------------------------------- pentacles of the Key of Solomon (themes, as the tradition tells them)
PENTACLES = {
    "Saturn":  ["a seal said to make a magician fearless before dark spirits", "a seal for stopping, binding and bringing a matter to its end",
                "a seal of darkness and cover, to be unseen when it matters", "a seal for protection from harm and from what hides in the dark"],
    "Jupiter": ["a seal for honour, standing and being taken seriously", "a seal for riches and the end of lack", "a seal for protection on a dangerous road",
                "a seal for peace between quarrelling parties", "a seal for learning where treasure and good fortune lie"],
    "Mars":    ["a seal of victory and courage in conflict", "a seal of protection from violence and sudden harm", "a seal against the plots of enemies",
                "a seal for strength to stand firm when everyone else leaves", "a seal said to scatter chaos and break a siege"],
    "Sun":     ["a seal of glory, rank and being seen at your best", "a seal for light in the mind and clear vision", "a seal for the favour of the powerful",
                "a seal of health and vitality returning", "a seal that sets a heart at the centre of its own life"],
    "Venus":   ["a seal for love, welcome and being wanted", "a seal for friendship that lasts", "a seal for harmony in a home",
                "a seal for charm, and ease in a room full of strangers", "a seal for honour won through kindness"],
    "Mercury": ["a seal for eloquence and persuasive speech", "a seal for learning, memory and quick study", "a seal for finding what was hidden or lost",
                "a seal for safe travel and swift errands", "a seal for understanding a language not your own"],
    "Moon":    ["a seal for safe journeys and travel over water", "a seal for dreams that carry real messages", "a seal of protection against night fears",
                "a seal for finding what the tide took", "a seal for guarding the sleep of a house", "a seal to turn back a spell cast at you"],
}

OTHER_SEALS = [
    "The Seal of Solomon, a six-pointed star of two triangles, joins fire and water, above and below; tradition says it held the spirits Solomon bound.",
    "The Sator square (SATOR AREPO TENET OPERA ROTAS) reads the same in every direction; folk magic used it for protection and to stop fire.",
    "A magic square is a grid of numbers that sums the same every way; the seven planets each have one, from Saturn's three-by-three to the Moon's nine-by-nine.",
    "The Circle of Art in the Key of Solomon is drawn before any working: a bounded place where the magician stands and the work is held.",
    "Solomon's ring is said to have given him command over spirits and the ability to understand the speech of animals.",
    "A sigil, in the modern sense, is a wish reduced to a single drawn shape and then released, so the mind stops gripping it.",
    "A talisman gathers a planet's day, hour, metal and colour into one object; an amulet simply guards, and a charm asks.",
]

# ---------------------------------------------------------------- the seventy-two spirits of the Lesser Key (Goetia)
# name | rank | what the old lists say it is for | themes
_GOETIA = """
Bael|King|making the magician unseen, and wisdom|hidden,knowledge
Agares|Duke|teaching languages and calling back those who ran away|speech,travel
Vassago|Prince|telling things past and to come, and finding what is lost|time,hidden
Gamigin|Marquis|teaching the liberal arts and speaking for the drowned dead|knowledge
Marbas|President|answering hidden questions and curing sickness|healing,hidden
Valefor|Duke|giving good familiars, and tempting toward theft|craft
Amon|Marquis|reconciling friends and telling what is to come|friends,time
Barbatos|Duke|understanding the speech of animals and finding hidden treasure|nature,wealth
Paimon|King|teaching arts and sciences and revealing secrets|knowledge,hidden
Buer|President|teaching philosophy and the use of herbs, and healing|healing,nature
Gusion|Duke|answering about past and future and making friendships hold|time,friends
Sitri|Prince|kindling desire between people|love
Beleth|King|stirring love, said to be hard to approach|love
Leraje|Marquis|starting and settling battles|conflict
Eligos|Duke|discovering hidden things and knowing how wars will go|hidden,conflict
Zepar|Duke|turning another person's affection toward the magician|love
Botis|President|telling past and future and reconciling friends and foes|time,friends
Bathin|Duke|knowing herbs and stones and carrying people between places|travel,nature
Sallos|Duke|kindling love, kindly and courtly|love
Purson|King|finding hidden things and treasure, and answering truly|hidden,wealth
Marax|President|teaching astronomy and the virtue of herbs|knowledge,nature
Ipos|Earl|giving courage and sharpness of wit|courage,knowledge
Aim|Duke|taking cities by fire and making people witty|conflict,knowledge
Naberius|Marquis|teaching arts, rhetoric, and restoring lost standing|speech,honour
Glasya-Labolas|President|teaching arts and foretelling bloodshed, and winning friends|knowledge,friends
Bune|Duke|bringing wealth, eloquence and wisdom|wealth,speech
Ronove|Marquis|teaching tongues and rhetoric and winning favours|speech,honour
Berith|Duke|telling past, present and future, and changing metals|time,change
Astaroth|Duke|telling all things past and present and teaching the sciences|time,knowledge
Forneus|Marquis|teaching rhetoric, languages and a good name|speech,honour
Foras|President|teaching logic, herbs, stones, and giving long life|healing,knowledge
Asmoday|King|teaching mathematics and astronomy, and showing hidden treasure|knowledge,wealth
Gaap|Prince|giving knowledge of philosophy, and turning love and hate|knowledge,love
Furfur|Earl|stirring love between two people, and raising storms|love,nature
Marchosias|Marquis|a strong and faithful fighter|conflict,courage
Stolas|Prince|teaching astronomy and the properties of herbs and stones|knowledge,nature
Phenex|Marquis|teaching the sciences and writing fine verse|knowledge,art
Halphas|Earl|building towers and arming them for war|conflict,craft
Malphas|President|building houses and learning enemies' thoughts|craft,hidden
Raum|Earl|stealing treasure, and bringing favour from the great|wealth,honour
Focalor|Duke|moving winds and seas|nature,travel
Vepar|Duke|guiding ships and the waters they ride|travel,nature
Sabnock|Marquis|building strong fortifications and healing wounds|protection,healing
Shax|Marquis|taking away sight or hearing, and finding hidden things|hidden
Vine|King|discovering hidden things, witches and the future|hidden,time
Bifrons|Earl|teaching astrology, geometry and the power of herbs and stones|knowledge,nature
Uvall|Duke|winning love and friendship, and knowing things to come|love,time
Haagenti|President|making people wise and turning one thing into another|knowledge,change
Crocell|Duke|teaching geometry and the arts and warming waters|knowledge,nature
Furcas|Knight|teaching philosophy, astrology, logic and divination|knowledge,time
Balam|King|answering about past, present and future, and making people witty|time,knowledge
Alloces|Duke|teaching astronomy and the arts, and giving good familiars|knowledge
Caim|President|giving understanding of the voices of birds and animals|nature,knowledge
Murmur|Duke|teaching philosophy and calling the dead to speak|knowledge,hidden
Orobas|Prince|answering about past and future, and giving honour and favour|time,honour
Gremory|Duke|telling things past and to come, and winning affection|time,love
Ose|President|teaching the liberal arts and shifting how a person sees themselves|knowledge,change
Amy|President|teaching astrology and the arts, and showing treasure|knowledge,wealth
Orias|Marquis|teaching astrology and changing people's shapes and favour|knowledge,honour
Vapula|Duke|teaching crafts, philosophy and the sciences|craft,knowledge
Zagan|King|making people witty and turning metal into coin|change,wealth
Valac|President|showing where treasure lies and where serpents sleep|wealth,hidden
Andras|Marquis|sowing quarrels between people|conflict
Flauros|Duke|answering all things true, and burning enemies who attack the magician|time,protection
Andrealphus|Marquis|teaching geometry and astronomy and changing into birds|knowledge,change
Kimaris|Marquis|teaching grammar, logic and where lost things lie|knowledge,hidden
Amdusias|Duke|making music heard though no instrument plays, and bending trees|art,nature
Belial|King|giving favours and good standing from friends and the powerful|honour,friends
Decarabia|Marquis|knowing the virtue of herbs and stones, and showing birds|nature,knowledge
Seere|Prince|going and coming at speed and bringing all things to pass|travel,action
Dantalion|Duke|teaching all arts and knowing and shifting thoughts|knowledge,speech
Andromalius|Earl|bringing back thieves and what was stolen, and exposing wickedness|justice,hidden
"""
GOETIA = [tuple(p.strip() for p in line.split("|")) for line in _GOETIA.strip().splitlines()]
GOETIA = [(n, r, o, tuple(t.split(","))) for n, r, o, t in GOETIA]

# ---------------------------------------------------------------- tarot correspondences (Golden Dawn tradition)
# Major: card -> (Hebrew letter and meaning, ruler, path on the Tree)
MAJOR = {
    "The Fool": ("Aleph, the ox", "Air", 11), "The Magician": ("Beth, the house", "Mercury", 12),
    "The High Priestess": ("Gimel, the camel", "the Moon", 13), "The Empress": ("Daleth, the door", "Venus", 14),
    "The Emperor": ("Heh, the window", "Aries", 15), "The Hierophant": ("Vav, the nail", "Taurus", 16),
    "The Lovers": ("Zayin, the sword", "Gemini", 17), "The Chariot": ("Cheth, the fence", "Cancer", 18),
    "Strength": ("Teth, the serpent", "Leo", 19), "The Hermit": ("Yod, the hand", "Virgo", 20),
    "Wheel of Fortune": ("Kaph, the palm", "Jupiter", 21), "Justice": ("Lamed, the ox-goad", "Libra", 22),
    "The Hanged Man": ("Mem, the water", "Water", 23), "Death": ("Nun, the fish", "Scorpio", 24),
    "Temperance": ("Samekh, the prop", "Sagittarius", 25), "The Devil": ("Ayin, the eye", "Capricorn", 26),
    "The Tower": ("Peh, the mouth", "Mars", 27), "The Star": ("Tzaddi, the fishhook", "Aquarius", 28),
    "The Moon": ("Qoph, the back of the head", "Pisces", 29), "The Sun": ("Resh, the head", "the Sun", 30),
    "Judgement": ("Shin, the tooth", "Fire (spirit)", 31), "The World": ("Tav, the cross", "Saturn", 32),
}

# Minor: (suit, number) decan rulers: planet, and the sign it sits in
DECANS = {
    "Wands":     {2: ("Mars", "Aries"), 3: ("Sun", "Aries"), 4: ("Venus", "Aries"), 5: ("Saturn", "Leo"), 6: ("Jupiter", "Leo"),
                  7: ("Mars", "Leo"), 8: ("Mercury", "Sagittarius"), 9: ("Moon", "Sagittarius"), 10: ("Saturn", "Sagittarius")},
    "Cups":      {2: ("Venus", "Cancer"), 3: ("Mercury", "Cancer"), 4: ("Moon", "Cancer"), 5: ("Mars", "Scorpio"), 6: ("Sun", "Scorpio"),
                  7: ("Venus", "Scorpio"), 8: ("Saturn", "Pisces"), 9: ("Jupiter", "Pisces"), 10: ("Mars", "Pisces")},
    "Swords":    {2: ("Moon", "Libra"), 3: ("Saturn", "Libra"), 4: ("Jupiter", "Libra"), 5: ("Venus", "Aquarius"), 6: ("Mercury", "Aquarius"),
                  7: ("Moon", "Aquarius"), 8: ("Jupiter", "Gemini"), 9: ("Mars", "Gemini"), 10: ("Sun", "Gemini")},
    "Pentacles": {2: ("Jupiter", "Capricorn"), 3: ("Mars", "Capricorn"), 4: ("Sun", "Capricorn"), 5: ("Mercury", "Taurus"), 6: ("Moon", "Taurus"),
                  7: ("Saturn", "Taurus"), 8: ("Sun", "Virgo"), 9: ("Venus", "Virgo"), 10: ("Mercury", "Virgo")},
}
SUIT_ELEMENT = {"Wands": "fire", "Cups": "water", "Swords": "air", "Pentacles": "earth"}
SIGN_PLANET = {"Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury", "Cancer": "Moon", "Leo": "Sun", "Virgo": "Mercury", "Libra": "Venus",
               "Scorpio": "Mars", "Sagittarius": "Jupiter", "Capricorn": "Saturn", "Aquarius": "Saturn", "Pisces": "Jupiter"}
SIGN_FACTS = {   # sign: (element and mode, herb, stone, body part)
    "Aries": ("fire, cardinal", "nettle", "bloodstone", "head"), "Taurus": ("earth, fixed", "rose", "emerald", "throat"),
    "Gemini": ("air, mutable", "lavender", "agate", "hands and lungs"), "Cancer": ("water, cardinal", "jasmine", "moonstone", "chest and stomach"),
    "Leo": ("fire, fixed", "marigold", "citrine", "heart and spine"), "Virgo": ("earth, mutable", "fennel", "peridot", "gut"),
    "Libra": ("air, cardinal", "mint", "lapis", "lower back"), "Scorpio": ("water, fixed", "basil", "garnet", "pelvis"),
    "Sagittarius": ("fire, mutable", "sage", "turquoise", "hips and thighs"), "Capricorn": ("earth, cardinal", "comfrey", "onyx", "knees and bones"),
    "Aquarius": ("air, fixed", "frankincense", "amethyst", "ankles"), "Pisces": ("water, mutable", "mugwort", "aquamarine", "feet"),
}
SEPHIRAH = {1: ("Kether", "the crown, the first spark of being"), 2: ("Chokmah", "wisdom, the outward-flowing force"),
            3: ("Binah", "understanding, the dark mother who gives form"), 4: ("Chesed", "mercy, generous expansion"),
            5: ("Geburah", "strength, severity, the necessary cut"), 6: ("Tiphareth", "beauty, the heart of the tree"),
            7: ("Netzach", "victory, desire and endurance"), 8: ("Hod", "splendour, mind, language and craft"),
            9: ("Yesod", "foundation, dream, the unconscious tide"), 10: ("Malkuth", "the kingdom: body, home, the finished world")}
ELEMENT_QUARTERS = {"air": ("east", "Raphael", "dawn", "a feather, incense smoke, a bell"), "fire": ("south", "Michael", "noon", "a candle or a blade"),
                    "water": ("west", "Gabriel", "dusk", "a cup of water or a shell"), "earth": ("north", "Uriel", "midnight", "salt, a stone, a coin")}

# ---------------------------------------------------------------- a moon-phase and timing almanac
MOON = [
    ("new moon", "a dark threshold: set an intention quietly, begin nothing loudly", "plant the seed, write the wish, say little"),
    ("waxing crescent", "the first pull of growth", "take one small action toward the wish, light a candle for it"),
    ("first quarter", "a crisis of action, where the plan meets friction", "decide, commit, push through the first resistance"),
    ("waxing gibbous", "refinement before the peak", "adjust, practise, tidy the details of the working"),
    ("full moon", "everything lit and exposed", "charge tools, give thanks, read signs, finish workings of love and abundance"),
    ("waning gibbous", "sharing what the peak taught", "teach, give back, journal what was revealed"),
    ("last quarter", "a crisis of release", "forgive, cut cords, let go of what no longer fits"),
    ("waning crescent", "rest before the dark", "banish, cleanse the space, sleep on it"),
]

HERMETIC = [
    "All is mind: the world you read is first the world you have been holding in thought.",
    "As above, so below: a pattern in the sky and a pattern in a life are the same shape at two sizes.",
    "Everything vibrates; nothing rests, so nothing is permanent, and the heaviest card is still a moving thing.",
    "Everything has its poles: hot and cold are one thing in different degrees, so a grief can be turned by degrees toward its opposite.",
    "Everything flows in tides: the swing out is paid for by the swing back, and wise people do not mistake the top of a wave for forever.",
    "Every cause has its effect, and nothing is mere chance; chance is only a law we have not yet named.",
    "Everything has a masculine and a feminine side: the one that gives and the one that receives, and both are needed for anything to be made.",
]

ALCHEMY = [
    ("nigredo", "the blackening: rot, grief and breakdown, which looks like ruin but is the first honest step"),
    ("albedo", "the whitening: washing what is left until it is clear and simple"),
    ("citrinitas", "the yellowing: dawn in the mind, when understanding begins to shine"),
    ("rubedo", "the reddening: the work made whole and lived in the body"),
    ("solve et coagula", "dissolve, then bind again: take apart what no longer holds, and put it back better"),
]

# ---------------------------------------------------------------- candles, herbs, crystals, and small workings
CANDLES = {
    "white": "clearing, peace, a clean start, and anything you want unlabelled", "black": "protection, banishing, endings, and honesty about the dark",
    "red": "courage, passion, will and the drive to act", "pink": "gentle love, friendship and self-kindness", "green": "money, growth, health and luck",
    "blue": "calm, truthful speech, healing and sleep", "purple": "intuition, spiritual authority and dream work", "yellow": "thought, study, joy and confidence",
    "orange": "momentum, creativity and attracting opportunity", "brown": "home, animals, grounding and steady work", "silver": "the Moon, dreams, memory and hidden things",
    "gold": "the Sun, success, recognition and joy",
}
HERBS = {
    "rosemary": "memory, cleansing and protection", "sage": "clearing a space and clearing the mind", "lavender": "calm, sleep and peace in the home",
    "mugwort": "dreaming, scrying and the thinning of the veil", "bay": "wishes written on a leaf and burned, victory, and prophecy", "mint": "money, travel and a fresh mind",
    "basil": "luck, courage and keeping a house prosperous", "cinnamon": "heat, speed, success and desire", "thyme": "courage, grace and clean air",
    "rue": "turning back ill will and clearing curses", "yarrow": "courage, boundaries and divination", "chamomile": "sleep, patience and a stalled luck",
    "vervain": "protection, blessing and a clear conscience", "hyssop": "purification, a bath before an important day", "dill": "protection, luck and attraction",
    "fennel": "strength, clarity and the courage to speak", "juniper": "purifying smoke and protection of a threshold", "cedar": "steadiness, prosperity and protection",
    "myrrh": "grief, healing and the crossing of a threshold", "frankincense": "lifting the mood of a room and drawing the sacred", "rose": "love, in every sense, and the heart's courage",
    "nettle": "reversing harm and firing up the will", "angelica": "guardianship and breaking a run of bad luck", "clove": "stopping gossip, and drawing money and love",
    "cypress": "mourning, ending and gentle passage", "willow": "grief, the Moon and the flexibility to bend without breaking", "poppy": "dreams, rest and fertility",
    "elder": "protection, boundaries and the protection of what is old", "ivy": "fidelity and holding on", "garlic": "protection and warding", "salt": "cleansing, a boundary, and what endures",
}
CRYSTALS = {
    "clear quartz": "amplification, clarity and the wish made plain", "amethyst": "calm, intuition and sobriety of mind", "rose quartz": "tenderness and self-love",
    "black tourmaline": "a shield against drain and bad weather", "obsidian": "an honest mirror; it shows what you have been avoiding", "citrine": "joy, confidence and a bright start",
    "moonstone": "cycles, dreaming and emotional tides", "labradorite": "protecting the aura and showing the gift behind the gloom", "selenite": "clearing other stones and a room",
    "carnelian": "motivation, nerve and creativity", "malachite": "transformation, and the honest feel of change", "lapis lazuli": "truth and speaking it",
    "fluorite": "focus when the mind is scattered", "garnet": "stamina and devotion", "jade": "quiet luck and a balanced heart", "tiger's eye": "courage and clear sight about money",
    "hematite": "grounding, especially after a shock", "smoky quartz": "releasing worry and carrying a heavy day", "aventurine": "luck and willingness to try", "sodalite": "calm reasoning",
    "amber": "warmth, protection and old memory", "jet": "grief and protection for the traveller", "bloodstone": "courage and the circulation of strength", "turquoise": "protection on journeys and honest friendship",
}

DAY_USES = {   # weekday: (planet, what it favours)
    "Sunday": ("Sun", "success, health, recognition, clear thinking, asking for a promotion"),
    "Monday": ("Moon", "dreams, family, home, memory, the body, anything tidal"),
    "Tuesday": ("Mars", "courage, argument, exercise, boundaries, starting something hard"),
    "Wednesday": ("Mercury", "writing, study, contracts, trade, repairing a miscommunication"),
    "Thursday": ("Jupiter", "money, luck, law, teaching, generosity, long plans"),
    "Friday": ("Venus", "love, beauty, friendship, art, reconciliation, treating yourself"),
    "Saturday": ("Saturn", "endings, discipline, banishing, protection, boundaries, hard truths"),
}

WORKINGS = {   # theme: list of small, safe, symbolic workings she can suggest
    "love": ["On a Friday, light a pink or green candle and write down three qualities you want to be to someone, not just from them; burn the paper in a dish.",
             "Carry rose quartz for a week and each night say aloud one thing you honestly like about yourself.",
             "Brew a tea of rose petals and mint, drink it slowly, and notice what you wish to say to someone before you say it."],
    "money": ["On a Thursday, put a green candle beside a coin and a bay leaf with your goal written on it; keep the leaf in your wallet until it is met.",
              "Count what you owe and what you own aloud, once, calmly; magic starts with looking at the real number.",
              "Dress a green candle with a little cinnamon or basil and do one practical money task while it burns."],
    "protection": ["Sprinkle a thin line of salt across the threshold and sweep it out the door at dawn, saying that what does not belong goes with it.",
                   "Carry black tourmaline and hang rosemary or bay by the door; renew them at the dark moon.",
                   "Trace a circle with a candle or a bell around where you will sleep, stating clearly who and what is welcome inside."],
    "clarity": ["On a Sunday, burn a yellow or gold candle and write what you actually know against what you fear; read both aloud.",
                "Rinse your hands in cold water, name the question, and sit in silence for as long as it takes a candle's first inch to burn.",
                "Place clear quartz or fluorite by your notebook and write for ten minutes without lifting the pen."],
    "release": ["On a waning moon, write what you are releasing on a bay leaf, tear it, and let it go in running water or a fire.",
                "Tie a knot in a black cord for each worry, then untie them one at a time, naming the worry as it loosens.",
                "Take a salt bath or foot soak, and let the water drain with the words 'this is not mine to keep'."],
    "courage": ["On a Tuesday, light a red candle and do the one thing you have been avoiding while it burns, however small.",
                "Hold a bloodstone or carnelian, stand tall, and speak aloud the sentence you are afraid to say.",
                "Write 'I have already survived' and then list three real things you survived."],
    "healing": ["Keep a blue candle burning during a slow, honest bath or a long walk; end with a word of thanks to your body.",
                "Make a tea of chamomile and lavender and spend its cooling time doing nothing at all.",
                "Place a hand on the part of you that hurts, breathe slowly, and ask what it needs from you this week."],
    "dreams": ["Put mugwort or lavender under the pillow, a glass of water by the bed and a notebook beside it, and write the first scrap on waking.",
               "On a Monday, light a silver or white candle and ask for a dream about the question; do not press it, just ask."],
    "justice": ["On a Thursday or Saturday, write out the true story of what happened, no adjectives, then decide what is fair.",
                "Set a white candle and a pair of scales or two stones, one for your part and one for theirs, and be honest about the weights."],
    "voice": ["On a Wednesday, write the message in full, read it aloud to a mirror, and send the shorter honest version.",
              "Hold a lapis or sodalite stone and speak the hard sentence out loud once, alone, before saying it to anyone."],
    "beginning": ["At the new moon, write the first small step on paper, place it under a white candle, and do the step the next morning.",
                  "Plant something, even a pot of basil, and name it for what you are starting."],
}

DIVINE_ARTS = [
    "Scrying means gazing softly into dark water, a mirror or a crystal until the eyes tire and the mind offers images; it is a way of listening, not seeing.",
    "A pendulum answers yes or no only by the tiny movements of the hand, so it is best used to learn what you already half-know.",
    "Bibliomancy asks a question and opens a book at random; the line your eye falls on becomes a prompt, not a verdict.",
    "Casting lots, from bones to runes to coins, works by taking a question out of the thinking mind and giving it to chance.",
    "Geomancy casts sixteen figures of dots from random marks in the earth and reads them like a short poem.",
    "Tasseography reads the shapes left in tea leaves or coffee grounds, a quiet table art from cafes and kitchens.",
    "Oneiromancy is divination by dreams, and traditionally asks you to write the dream before you speak to anyone.",
    "Astragalomancy is divination by dice, ancient and practical; it always asked the people who threw them to behave honestly.",
    "Cartomancy is the reading of cards, including playing cards, long before the tarot became the standard tool.",
]
