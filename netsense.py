"""Veyra's senses for the internet (read-only): search the web, read a page or file, and "watch" a YouTube
video through its captions. She asks for these with one line in her reply:

    SEARCH: <words>      READ: <url>      YOUTUBE: <url or video id>

Nothing here posts, logs in, downloads to disk or runs anything; it only reads and hands her plain text."""
import base64
import html
import io
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser

LIMIT = 2500                                           # characters of each result she gets to read
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Veyra/1.0"}
TOOLS = ("SEARCH:", "READ:", "YOUTUBE:")
LABEL = {"SEARCH": "search the web for", "READ": "read the page", "YOUTUBE": "read the captions of"}
BLUE, WHITE, DIM, RESET = "\x1b[38;5;117m", "\x1b[38;5;231m", "\x1b[38;5;245m", "\x1b[0m"

HOW = ("\nYOU CAN REACH THE INTERNET (read-only). When you need something current, a page, a file or a "
       "video, write ONE line on its own and then stop and wait:\n"
       "SEARCH: <words>        (web search)\n"
       "READ: <url>            (read a web page, text file or PDF)\n"
       "YOUTUBE: <url>         (read a YouTube video's captions; you see what is said, not the picture)\n"
       "The person approves each one before it happens. The result comes back to you as RESULT. Then answer "
       "from it and name where it came from. Never invent results; if a result is empty or an error, say what "
       "went wrong and suggest how to fix it.")


def _rl_safe(s):
    """Mark colour codes as zero-width for readline, so editing a long line doesn't garble the prompt."""
    return re.sub(r"(\x1b\[[0-9;]*m)", "\001\\1\002", s) if "readline" in sys.modules else s


AUTO = False                                           # True during /autowork: she goes online without asking


def approve(tool, arg):
    """Ask before going online. Returns the argument (maybe edited) or None if refused. During /autowork
    (AUTO) she goes without asking -- read-only searches, pages and captions -- and says where she went."""
    if AUTO:
        print(f"\n{BLUE}  ┌ she goes online to {LABEL[tool]} (autowork: no need to ask):{RESET}\n{WHITE}  └ {arg}{RESET}")
        return arg
    print(f"\n{BLUE}  ┌ she wants to go online to {LABEL[tool]}:{RESET}\n{WHITE}  │ {arg}{RESET}")
    while True:
        try:
            a = input(_rl_safe(f"{BLUE}  └ allow it? [y]es / [n]o / [e]dit: {RESET}")).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if a in ("e", "edit"):
            try:
                new = input(_rl_safe(f"{DIM}    your version: {RESET}")).strip()
            except (EOFError, KeyboardInterrupt):
                return None
            if new:
                arg = new
            continue
        if a in ("n", "no", ""):
            return None
        if a in ("y", "yes"):
            return arg


class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "button"}

    def __init__(self):
        super().__init__()
        self.out, self.skip, self.title, self._t = [], 0, "", False

    def handle_starttag(self, tag, a):
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "title":
            self._t = True
        elif tag in ("p", "br", "li", "h1", "h2", "h3", "h4", "tr", "div"):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        elif tag == "title":
            self._t = False

    def handle_data(self, d):
        if self._t:
            self.title += d
        elif not self.skip:
            self.out.append(d)


def _clean(s):
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(3_000_000), (r.headers.get("Content-Type") or "").lower()


SEARCH_LIMIT = int(os.environ.get("VEYRA_SEARCH_LIMIT", "4200"))   # a merged search gets a little more room
REDDIT_UA = {"User-Agent": "linux:veyra.research:1.0 (personal research assistant)"}


def _text(s):
    """HTML fragment -> plain text on one line."""
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", s, flags=re.S | re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())


def _real_url(href):
    """Undo the redirect wrappers engines put around result links (DuckDuckGo's uddg=, Bing's ck/a?u=a1...)."""
    href = html.unescape(href or "").strip()
    if href.startswith("//"):
        href = "https:" + href
    q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
    if "uddg" in q:
        return q["uddg"][0]
    if "bing.com/ck/a" in href and q.get("u", [""])[0].startswith("a1"):
        b64 = q["u"][0][2:]
        try:
            return base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4)).decode("utf-8", "replace")
        except Exception:
            return href
    return href


def _anchored(page, cls, via, n):
    """Results from a page where each hit is an <a class="..cls.."> link: its title, real url, and the text up to
    the next hit as the snippet."""
    marks = [m for m in re.finditer(r"<a\b([^>]*)>(.*?)</a>", page, re.S | re.I)
             if re.search(r"""class=["'][^"']*\b%s\b""" % re.escape(cls), m.group(1))]
    out = []
    for i, m in enumerate(marks):
        href = re.search(r"""href=["']([^"']+)["']""", m.group(1))
        if not href:
            continue
        end = marks[i + 1].start() if i + 1 < len(marks) else m.end() + 1500
        out.append({"title": _text(m.group(2)), "url": _real_url(href.group(1)),
                    "body": _text(page[m.end():end])[:260], "via": via})
        if len(out) >= n:
            break
    return out


def _ddgs(q, n):
    try:
        from ddgs import DDGS
    except ImportError:
        from duckduckgo_search import DDGS
    try:
        hits = DDGS().text(q, max_results=n, backend="auto")     # newer ddgs: rotates engines itself
    except TypeError:
        hits = DDGS().text(q, max_results=n)
    return [{"title": h.get("title", ""), "url": h.get("href", ""), "body": h.get("body", ""), "via": "ddgs"}
            for h in (hits or [])]


def _ddg_html(q, n):
    page = _get("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(q), 15)[0].decode("utf-8", "replace")
    return _anchored(page, "result__a", "duckduckgo", n)


def _ddg_lite(q, n):
    page = _get("https://lite.duckduckgo.com/lite/?q=" + urllib.parse.quote_plus(q), 15)[0].decode("utf-8", "replace")
    return _anchored(page, "result-link", "duckduckgo lite", n)


def _mojeek(q, n):
    page = _get("https://www.mojeek.com/search?q=" + urllib.parse.quote_plus(q), 15)[0].decode("utf-8", "replace")
    return _anchored(page, "title", "mojeek", n)


def _bing(q, n):
    page = _get("https://www.bing.com/search?setlang=en&q=" + urllib.parse.quote_plus(q), 15)[0].decode("utf-8", "replace")
    out = []
    for block in re.split(r'<li class="b_algo"', page)[1:]:
        a = re.search(r"<h2[^>]*>.*?<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", block, re.S | re.I)
        if a:
            out.append({"title": _text(a.group(2)), "url": _real_url(a.group(1)),
                        "body": _text(block[a.end():])[:260], "via": "bing"})
        if len(out) >= n:
            break
    return out


def _wikipedia(q, n):
    q = re.sub(r"\bsite:\S+", "", q).strip()
    url = ("https://en.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit=%d&srsearch=%s"
           % (min(n, 3), urllib.parse.quote_plus(q)))
    data = json.loads(_get(url, 15)[0])
    return [{"title": h["title"], "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(h["title"].replace(" ", "_")),
             "body": _text(h.get("snippet", ""))[:260], "via": "wikipedia"}
            for h in data.get("query", {}).get("search", [])]


def _reddit(q, n):
    q = re.sub(r"\bsite:\S+", "", q).strip()
    req = urllib.request.Request("https://www.reddit.com/search.json?sort=relevance&limit=%d&q=%s"
                                 % (min(n, 5), urllib.parse.quote_plus(q)), headers=REDDIT_UA)
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read(2_000_000))
    out = []
    for c in data.get("data", {}).get("children", []):
        d = c.get("data", {})
        out.append({"title": f"r/{d.get('subreddit', '')}: {d.get('title', '')}",
                    "url": "https://www.reddit.com" + d.get("permalink", ""),
                    "body": " ".join((d.get("selftext") or "").split())[:260], "via": "reddit"})
    return out


# every spot she looks, in the order their hits are dealt out when merged
ENGINES = (("ddgs", _ddgs), ("bing", _bing), ("duckduckgo", _ddg_html), ("mojeek", _mojeek),
           ("duckduckgo lite", _ddg_lite), ("reddit", _reddit), ("wikipedia", _wikipedia))


def _key(url):
    u = urllib.parse.urlparse(url.lower())
    return (re.sub(r"^(www\.|old\.)", "", u.netloc), u.path.rstrip("/"))


def search(q, n=8):
    """Web search that looks everywhere at once: several engines and sites in parallel (ddgs, Bing, DuckDuckGo,
    Mojeek, DuckDuckGo lite, Reddit, Wikipedia), their hits dealt out in turn so no single engine crowds the
    rest, the same page found twice kept once. A blank or blocked engine doesn't stop the others; the first
    line says where she looked and what each gave."""
    got, errs = {}, {}

    def one(name, fn):
        try:
            got[name] = [h for h in fn(q, n) if h.get("url", "").startswith("http")]
        except ImportError:
            errs[name] = "not installed"
        except Exception as e:
            errs[name] = str(e)[:60] or type(e).__name__

    threads = [threading.Thread(target=one, args=e, daemon=True) for e in ENGINES]
    for t in threads:
        t.start()
    stop = time.time() + 25
    for t in threads:
        t.join(timeout=max(0.1, stop - time.time()))
    hits, seen = [], set()
    lists = [got.get(name, []) for name, _ in ENGINES]
    for i in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if i < len(x) and _key(x[i]["url"]) not in seen:
                seen.add(_key(x[i]["url"]))
                hits.append(x[i])
    where = ", ".join(f"{name} {len(got[name])}" if name in got else f"{name} -" for name, _ in ENGINES)
    if not hits:
        why = "; ".join(f"{k}: {v}" for k, v in errs.items())
        return f"(no results anywhere for that -- looked in {where}{'; ' + why if why else ''})"
    body = "\n".join(f"- {h['title']}\n  {h['url']}\n  {h['body']}  [{h['via']}]" for h in hits[:max(n, 10)])
    return f"(looked in {where})\n{body}"[:SEARCH_LIMIT]


def blank(result):
    """True when a search (or other lookup) came back with nothing she can use."""
    r = str(result or "").strip()
    return not r or (r.startswith("(") and "\n" not in r)


def read(url):
    url = url.strip().strip("<>\"'")
    if not re.match(r"https?://", url):
        url = "https://" + url
    try:
        data, ctype = _get(url)
    except Exception as e:
        return f"(could not open {url}: {e})"
    if "pdf" in ctype or url.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
            text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages[:15])
            return f"[PDF {url}]\n" + _clean(text)[:LIMIT]
        except ImportError:
            return "(that is a PDF; reading PDFs needs the pypdf package: run  veyra setup)"
        except Exception as e:
            return f"(could not read the PDF: {e})"
    text = data.decode("utf-8", "replace")
    if "html" in ctype or "<html" in text[:2000].lower():
        p = _Text()
        p.feed(text)
        title = _clean(html.unescape(p.title))
        return f"[{title or url}]\n" + _clean(html.unescape("".join(p.out)))[:LIMIT]
    return f"[{url}]\n" + _clean(text)[:LIMIT]


def _video_id(s):
    s = s.strip()
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([A-Za-z0-9_-]{11})", s)
    return m.group(1) if m else (s if re.fullmatch(r"[A-Za-z0-9_-]{11}", s) else None)


def youtube(url):
    vid = _video_id(url)
    if not vid:
        return "(that does not look like a YouTube link)"
    head = ""
    try:
        meta, _ = _get("https://www.youtube.com/oembed?format=json&url="
                       + urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}"))
        m = json.loads(meta)
        head = f"[YouTube: {m.get('title', '')} — by {m.get('author_name', '')}]\n"
    except Exception:
        head = f"[YouTube video {vid}]\n"
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        try:
            parts = YouTubeTranscriptApi().fetch(vid)             # v1.x
            words = " ".join(p.text for p in parts)
        except AttributeError:
            words = " ".join(p["text"] for p in YouTubeTranscriptApi.get_transcript(vid))   # older versions
        return head + _clean(words.replace("\n", " "))[:LIMIT * 2]
    except ImportError:
        return head + "(reading captions needs the youtube-transcript-api package: run  veyra setup)"
    except Exception as e:
        return head + f"(no captions could be read: {str(e).splitlines()[0][:160]})"


def find_call(text):
    """The first tool line in her reply, as (tool, argument), or None."""
    for line in text.splitlines():
        s = line.strip().strip("*`")
        for t in TOOLS:
            if s.upper().startswith(t):
                arg = s[len(t):].strip()
                if arg:
                    return t[:-1].upper(), arg
    return None


def run(call):
    tool, arg = call
    return {"SEARCH": search, "READ": read, "YOUTUBE": youtube}[tool](arg)
