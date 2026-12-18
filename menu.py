"""The main menu: six big tiles in two rows -- TAROT, FORTUNE, VIDEO / OPTIONS, STUDY, GRIMOIRE. The arrows move between
them and the chosen tile lights up light purple. Enter makes the tile dissolve away, and the modes behind it show up
underneath, in its place; the arrows move through those, Enter picks one, Esc (or Left) brings the tile back.

run(scr, psy_on) returns the action name; main() in tarot.py does the action."""
import curses, random, time

LIGHT = 183            # light purple: the highlighted tile and the highlighted mode
DARK = 54              # deep purple: the writing on a highlighted tile
EDGE = 97              # a tile's edge when not chosen
WORD = 141             # a tile's word when not chosen
MODE = 189             # a mode's name in a list
LIST_BG = 235

TILES = [   # (word on the tile, [(mode, action, what it is)])
    ("TAROT", [("Three-Card", "three", "past, present and future: three cards"),
               ("Celtic Cross", "celtic", "ten cards for a layered situation"),
               ("Cosmic message", "cosmic", "four decks in layers for a sign, her picks, then the video"),
               ("Live Reading", "live", "Veyra asks the deck her own questions and six cards fall"),
               ("Predictive", "predict", "what is coming and when: strict three-card spreads"),
               ("Veyra chooses", "choose", "she listens first, then picks the spread"),
               ("Oracle: 1 card", "oracle1", "the Moonlit Intuition deck, one card"),
               ("Oracle: 3 cards", "oracle3", "the Moonlit Intuition deck, three cards")]),
    ("FORTUNE", [("Fortune reading", "fortune", "six small things are cast on the table and read"),
                 ("Your stars", "stars", "your star chart and today's horoscope"),
                 ("Veyra chat", "bidding", "her full chat: 'What is thy bidding?', with her windows"),
                 ("Fortune chat", "chat", "a gentle fortune-teller's talk, here in this window")]),
    ("PROMOS", [("Pick a pile", "pile", "three piles face down, read for whoever chose each: a Reel"),
                ("Pick a pile (long)", "pile_long", "four piles of four cards, face down, turned one at a time as she reads"),
                ("Year ahead", "yearahead", "one video per sign: where the year's transits land for them"),
                ("Zodiac run", "zodiac", "a reading and a video for every sign, one after another"),
                ("Last reading", "video_last", "a full video of your last reading"),
                ("Reel of last", "reel_last", "a short Reel of your last reading"),
                ("Promo video", "promo", "Veyra's promo reel"),
                ("What's trending", "trends", "look up what this month and this week need"),
                ("Her voice", "voice", "which voice she speaks in, and how much colour is on it"),
                ("Holiday tier review", "holiday", "five holiday archetypes, rated, in the HQ look"),
                ("Upload a video", "upload", "send your newest video to YouTube or Facebook"),
                ("Where uploads go", "uploadset", "pick YouTube, Facebook or both, and sign in")]),
    ("OPTIONS", [("Switch model", "model", "choose which local model she thinks with"),
                 ("Psilocybin", "psy", "the colours melt: turn psilocybin mode on or off"),
                 ("Control room", "control", "settings, tools and windows (Ctrl+W anywhere)"),
                 ("Leave", "leave", "close Veyra")]),
    ("STUDY", [("Study: 3 topics", "study3", "Veyra studies on her own and keeps notes"),
               ("Study: 10 topics", "study10", "a long study session")]),
    ("GRIMOIRE", [("Open grimoire", "grimoire", "browse every card and every position meaning")]),
]

# a 3 x 5 pixel font for the tile words, drawn with half blocks so each word is three rows tall
FONT = {
    "A": ["###", "#.#", "###", "#.#", "#.#"], "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": ["###", "#..", "#.#", "#.#", "###"], "I": ["#", "#", "#", "#", "#"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"], "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#"],
    "O": ["###", "#.#", "#.#", "#.#", "###"], "P": ["###", "#.#", "###", "#..", "#.."],
    "R": ["###", "#.#", "##.", "#.#", "#.#"], "S": ["###", "#..", "###", "..#", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."], "U": ["#.#", "#.#", "#.#", "#.#", "###"],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."], "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
}
HALF = {(0, 0): " ", (1, 0): "▀", (0, 1): "▄", (1, 1): "█"}

_last = {"tile": 0, "item": {}}           # the menu remembers where you were


def big_word(word):
    """The word as three rows of half-block text (five pixels tall)."""
    px = [[] for _ in range(6)]
    for i, ch in enumerate(word):
        g = FONT.get(ch, ["...", "...", "...", "...", "..."])
        g = g + ["." * len(g[0])]
        for r in range(6):
            px[r] += [c == "#" for c in g[r]] + ([False] if i < len(word) - 1 else [])
    return ["".join(HALF[(int(px[2 * r][x]), int(px[2 * r + 1][x]))] for x in range(len(px[0]))) for r in range(3)]


class Menu:
    def __init__(self, scr, psy_on=False):
        import tarot
        self.scr = tarot._sized(scr)
        self.scr.esc_back = False                                 # the menu handles Esc itself
        self.ui = tarot.UI(self.scr)
        self.psy_on = psy_on
        self.seed = random.randrange(1 << 20)

    # ---- layout
    def rects(self):
        """Six tiles, with the bottom row meeting the status bar rather than stopping short of it.

        Dividing the height by two and rounding down left a dead row above the bar on most
        terminals. The bottom row takes the remainder instead, and the whole grid is pinned up from
        the bar, so the last line of a tile is always the line above it."""
        h, w = self.ui.h, self.ui.w
        gx, gy = 3, 1
        tw = max(14, (w - 4 - 2 * gx) // 3)
        x0 = max(0, (w - (3 * tw + 2 * gx)) // 2)
        bar = h - 1                                       # the status bar owns the last row
        avail = max(10, bar - 3 - gy)                     # everything between the help line and it
        th = max(5, min(11, avail // 2))
        th2 = max(5, min(13, avail - th))                 # the odd row goes to the bottom tiles
        y0 = max(3, bar - (th + gy + th2))                # pinned up from the bar, not down from 3
        return [(y0 if i < 3 else y0 + th + gy, x0 + (i % 3) * (tw + gx),
                 th if i < 3 else th2, tw) for i in range(6)]

    # ---- drawing
    def backdrop(self):
        ui = self.ui
        self.scr.erase()
        r = random.Random(self.seed)
        for _ in range(ui.w * ui.h // 40):                        # a faint star-dot field, like the sketch's paper
            ui.put(r.randrange(ui.h), r.randrange(ui.w - 1), "·", ui.attr(r.choice((238, 239, 60))))
        ui.center(0, "~  V E Y R A  ~", LIGHT, True)
        ui.center(1, "arrows: move    Enter: open    Esc: back    q: leave", 103)

    def tile(self, i, chosen, shrink=0.0):
        """One tile. shrink (0..1) is the dissolve: the square folds into its centre line and is gone."""
        ui = self.ui
        y, x, th, tw = self.rects()[i]
        if shrink >= 1:
            return
        cut = int((th // 2) * shrink)
        top, bot = y + cut, y + th - 1 - cut
        if bot < top:
            return
        edge = ui.attr(DARK if chosen else EDGE, LIGHT if chosen else 16, chosen)
        fill = ui.attr(DARK, LIGHT if chosen else 16, True)
        ui.put(top, x, "╭" + "─" * (tw - 2) + "╮", edge)
        for yy in range(top + 1, bot):
            ui.put(yy, x, "│", edge)
            ui.put(yy, x + 1, " " * (tw - 2), fill)
            ui.put(yy, x + tw - 1, "│", edge)
        ui.put(bot, x, "╰" + "─" * (tw - 2) + "╯", edge)
        if shrink > 0:
            return
        ui.put(bot, x + 2, f" {i + 1} ", edge)      # press this number to open the tile from anywhere
        name = TILES[i][0]
        rows = big_word(name)
        wa = ui.attr(DARK if chosen else WORD, LIGHT if chosen else 16, chosen)
        if len(rows[0]) <= tw - 4 and th >= 5:
            ty = y + (th - 3) // 2
            for k, row in enumerate(rows):
                ui.put(ty + k, x + (tw - len(row)) // 2, row, wa)
        else:
            word = " ".join(name)
            ui.put(y + th // 2, x + (tw - len(word)) // 2, word, wa)

    def grid(self, sel, skip=None, shrink=0.0):
        self.backdrop()
        for i in range(6):
            if i != skip:
                self.tile(i, i == sel)
        if skip is not None:
            self.tile(skip, True, shrink)

    def items(self, i):
        out = []
        for label, act, about in TILES[i][1]:
            if act == "psy":
                label += " [ON]" if self.psy_on else " [off]"
            out.append((label, act, about))
        return out

    def drop(self, i, k, shown=None):
        """The modes behind tile i, drawn where the tile was (running down past it if there are many)."""
        ui = self.ui
        y, x, th, tw = self.rects()[i]
        items = self.items(i)
        bw = tw                                                   # the list stays inside its own square
        bh = len(items) + 2
        y = min(y, ui.h - bh - 2)
        n = len(items) if shown is None else shown
        edge = ui.attr(LIGHT, 16, True)
        ui.put(y, x, "╭─ " + TILES[i][0].lower() + " " + "─" * max(0, bw - len(TILES[i][0]) - 5) + "╮", edge)
        for j in range(len(items)):
            yy = y + 1 + j
            ui.put(yy, x, "│", edge)
            ui.put(yy, x + bw - 1, "│", edge)
            if j >= n:
                ui.put(yy, x + 1, " " * (bw - 2), ui.attr(MODE, LIST_BG))
                continue
            label = items[j][0][:bw - 6]
            on = j == k
            text = (" > " if on else "   ") + label
            ui.put(yy, x + 1, text.ljust(bw - 2)[:bw - 2], ui.attr(DARK if on else MODE, LIGHT if on else LIST_BG, on))
        ui.put(y + bh - 1, x, "╰" + "─" * (bw - 2) + "╯", edge)
        about = f"{items[k][0]}: {items[k][2]}"                    # what the highlighted mode is
        ui.put(ui.h - 1, 0, " " * (ui.w - 1), ui.attr(MODE, 16))
        ui.center(ui.h - 1, about[:ui.w - 2], LIGHT)

    # ---- running
    def run(self):
        scr = self.scr
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        scr.keypad(True)
        sel = _last["tile"]
        if _last.pop("reopen", False):                            # back from a mode (Esc): its tile's list again
            act = self.open(sel, fold=False)
            if act:
                return act
        while True:
            self.grid(sel)
            scr.refresh()
            key = scr.getch()
            if key in (curses.KEY_LEFT, ord("h")):
                sel = sel - 1 if sel % 3 else sel + 2
            elif key in (curses.KEY_RIGHT, ord("l")):
                sel = sel + 1 if sel % 3 < 2 else sel - 2
            elif key in (curses.KEY_UP, curses.KEY_DOWN, ord("k"), ord("j")):
                sel = (sel + 3) % 6
            elif key in (10, 13, curses.KEY_ENTER, ord(" ")):
                _last["tile"] = sel
                act = self.open(sel)
                if act:
                    return act
            elif ord("1") <= key <= ord("6"):   # straight in, no arrowing about
                sel = key - ord("1")
                _last["tile"] = sel
                act = self.open(sel)
                if act:
                    return act
            elif key in (ord("q"), ord("Q"), 27):
                return "leave"
            elif key == curses.KEY_RESIZE:
                continue

    def open(self, i, fold=True):
        """The tile dissolves, the modes show up underneath it; returns the chosen action or None (back)."""
        scr = self.scr
        items = self.items(i)
        for f in range(1, 6) if fold else ():                    # the square folds away
            self.grid(i, skip=i, shrink=f / 5)
            scr.refresh()
            time.sleep(0.035)
        k = _last["item"].get(i, 0) % len(items)
        for n in range(1, len(items) + 1):                        # the modes appear, one by one
            self.grid(i, skip=i, shrink=1)
            self.drop(i, k, n)
            scr.refresh()
            time.sleep(0.025)
        while True:
            self.grid(i, skip=i, shrink=1)
            self.drop(i, k)
            scr.refresh()
            key = scr.getch()
            if key in (curses.KEY_UP, ord("k")):
                k = (k - 1) % len(items)
            elif key in (curses.KEY_DOWN, ord("j")):
                k = (k + 1) % len(items)
            elif key in (10, 13, curses.KEY_ENTER, ord(" "), curses.KEY_RIGHT):
                _last["item"][i] = k
                return items[k][1]
            elif key in (27, curses.KEY_LEFT, curses.KEY_BACKSPACE, 127, 8, ord("q")):
                for f in range(4, -1, -1):                        # the square comes back
                    self.grid(i, skip=i, shrink=f / 5)
                    scr.refresh()
                    time.sleep(0.03)
                return None


def run(scr, psy_on=False):
    return Menu(scr, psy_on).run()


def choose(psy_on=False):
    """The menu on the real terminal; returns the action name."""
    import os
    os.environ.setdefault("ESCDELAY", "25")                       # Esc answers at once
    return curses.wrapper(run, psy_on)
