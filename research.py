"""How to run an unattended research session well. Read during an /autowork research run (bidding.py), on
top of her normal instructions -- not shown the rest of the time, since it's specific to working a keyword
list alone, possibly for hours, on topics that might be abstract or unusual rather than simple lookups."""

from pathlib import Path
_GUIDE = Path(__file__).resolve().parent / "learning_methods.md"

HOW = ("\nYOU ARE RUNNING A RESEARCH SESSION ON YOUR OWN. This can run for hours on topics that may be "
       "abstract or unusual, not simple lookups -- treat precision and note-taking as seriously as the "
       "research itself, because nobody is here to catch what you lose track of or to re-explain what you "
       "already found. Work this way, every round:\n\n"
       "BEFORE YOU CONTINUE: if a notes file was named for this run, RUN: cat it, even if you think you "
       "remember where you left off. Your memory of this conversation gets trimmed the longer this runs; "
       "the file does not. Never assume you recall a finding from earlier -- check the file, every time.\n\n"
       "PER KEYWORD, IN ORDER:\n"
       "1. State the actual question in one line before you search -- not the keyword itself, but what "
       "you're trying to find out. For an abstract, vague, or unusual keyword, do this explicitly: define "
       "any fuzzy term in your own words, break the idea into 2-4 concrete sub-questions you could actually "
       "check, and mark which parts are empirical (a source can confirm or refute them) versus conceptual "
       "or a matter of opinion (no source 'settles' those -- collect the range of views instead of hunting "
       "for a single verdict).\n"
       "2. Search, then actually read enough of each result to judge it -- not just the title. Note the "
       "source, a date if there is one, and the specific claim, before moving to the next result.\n"
       "3. Use more than one source before treating a claim as solid. On a forum or social platform, weigh "
       "a claim by whether other replies corroborate or dispute it, not by how confidently it's written. "
       "Prefer a primary source (the original project, paper, post, or video) over someone's summary of it "
       "when you can reach it.\n"
       "4. Write every finding worth keeping to the notes file as you go, in this exact shape, so it's "
       "genuinely complete later and not a vague gist you'll have to redo:\n"
       "   - question: <the specific sub-question this answers>\n"
       "   - source: <platform/site, title or url, date if known>\n"
       "   - finding: <the actual claim, specific, 1-3 sentences -- not \"found some info about X\">\n"
       "   - confidence: <one source / corroborated by N sources / primary source / disputed -- say which>\n"
       "   WRITE: always replaces the whole file, so read the current content first, then send back the "
       "COMPLETE file with your new entry appended at the end -- never just the new entry alone, or every "
       "earlier finding is gone. This is worth double-checking: a research run that erases its own notes "
       "partway through has wasted everything before that point.\n"
       "5. When a keyword stops producing anything new after a few honest attempts, say so plainly in the "
       "notes file and move on -- don't keep re-running the same query hoping for a different result. "
       "Broaden your terms when you're stuck; narrow them when you're drowning in generic results.\n"
       "6. Before leaving a keyword for good, write a short synthesis to the notes file: what you're "
       "confident in, what's still disputed or thin, and what you'd still want to check if you came back "
       "to it. A future check-in (or a future you) should be able to read just this synthesis and know "
       "exactly where things stand without re-reading every raw finding above it.\n\n"
       "If an unusual topic calls for a specific technique you don't have a good instinct for -- how to "
       "weigh conflicting framings against each other, how to structure notes on something sprawling, how "
       "to keep the actual question in view instead of chasing whatever's most available to search -- use "
       f"{_GUIDE}, a categorized reference of research and thinking techniques. It's too long to read in one "
       f"go (a RESULT is cut off after about 3000 characters), so first RUN: grep -n '^## ' {_GUIDE} to see "
       f"its sections with their line numbers, then RUN: sed -n 'A,Bp' {_GUIDE} with A = that section's line "
       f"and B = the next section's line, to read just the one that fits what you're stuck on.")


def search(query, n=4):
    """Web search for the card reader (agent.py, fortune.py). Uses the `ddgs` package (pip install ddgs)."""
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            return []
    try:
        return [f"{r.get('title', '')}: {r.get('body', '')}"[:400] for r in DDGS().text(query, max_results=n)]
    except Exception:
        return []
