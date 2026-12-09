# ✦ VEYRA ✦ — 8-bit terminal tarot

A tarot reader who lives in your terminal: pixel art for Veyra and all 78 cards, a ritual you
take part in (wash, cut, reassemble, turn the cards), real randomness, and a reader who thinks with
a **free AI model running on your own machine**. No Hugging Face bill.

## Windows 10

Download [install_veyra.bat](https://raw.githubusercontent.com/aiekair-null/Tarot/main/windows/install_veyra.bat)
(right-click, Save link as) and double-click it, or paste this into PowerShell:

```powershell
iwr https://raw.githubusercontent.com/aiekair-null/Tarot/main/windows/install_veyra.bat -OutFile $env:TEMP\iv.bat; & $env:TEMP\iv.bat
```

It installs Git, Python 3.12, ffmpeg and
Windows Terminal with winget, clones this repo to `%USERPROFILE%\Tarot`, builds her engine, downloads Qwen3 8B (or uses Ollama if llama.cpp has no
build for that PC) and puts a **Veyra** shortcut on the desktop. Run it again any time to update.
Memory and sessions sync to GitHub after each reading (the first push asks you to sign in to
GitHub once). Anyone else can install too; without push access their sync just stays local.

## Arch Linux (installed package)

```bash
git clone https://github.com/aiekair-null/Tarot.git ~/Tarot     # public: no login needed
cd ~/Tarot/packaging/arch && makepkg -si     # installs the `veyra` command + menu entry
veyra                                         # first run builds her engine and downloads Qwen3 8B
```

No pacman? Skip `makepkg` and run the launcher straight from the clone (it needs only git and python3;
ffmpeg comes through pip):

```bash
mkdir -p ~/.local/bin && ln -sf ~/Tarot/packaging/arch/veyra ~/.local/bin/veyra
veyra
```

If the art shows "â" characters, the system locale is not UTF-8. Fix it once (no pacman needed),
then log out and back in:

```bash
sudo sed -i 's/^#en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && sudo locale-gen
echo 'LANG=en_US.UTF-8' | sudo tee /etc/locale.conf
```

`veyra chat` skips the tarot: just her portrait and "What is thy bidding?", talking straight to her model
(`veyra chat "a question"` answers once and exits). `veyra setup` rebuilds, `veyra update` pulls new code, `veyra promo` makes a promo, anything else
goes to tarot.py (`veyra model`, `veyra video`...). Promos are also menu option 12. GPU: `VEYRA_GPU=vulkan veyra setup`
(or `cuda` / `rocm`). Her Python engine lives in `~/.local/share/veyra/venv`; the clone in `~/Tarot`
still syncs memory and sessions to GitHub.

## Quick start (GitHub Codespaces or any Linux/Mac)

```bash
bash setup_local.sh        # one time: installs the engine + downloads the free 3B model (~2.1 GB)
python3 tarot.py           # menu: reading, grimoire, study
```

Veyra pulls from the current branch's upstream on launch. After exit, it commits changes only in
`memory.json` and `sessions/`, pulls/rebases, pushes, then pulls once more. Git credentials and a
commit identity must be configured. Video files and code are not staged by the automatic commit.

In Codespaces with this repo's `.devcontainer`, the setup runs automatically on a fresh codespace.
For an existing codespace, just run `bash setup_local.sh` once.

Make the terminal at least **80x24** (bigger is nicer). In VS Code, set
`terminal.integrated.minimumContrastRatio` to `1` so the 8-bit colors aren't altered
(the devcontainer already does this).

## The brain: free and local

Veyra tries these in order and uses the first that works:

| Backend | What it is | How to get it |
|---|---|---|
| **built-in** | A GGUF model running inside Python (llama-cpp-python) | `bash setup_local.sh` |
| Ollama | If you already run Ollama, she finds it at localhost:11434 | `ollama pull qwen2.5:3b` |
| Local server | Any OpenAI-compatible server (LM Studio etc.) | `export TAROT_LOCAL_URL=http://localhost:1234/v1` |
| **none** | No model: a full scripted reading from her knowledge base | works out of the box |

Hugging Face's paid router is **only** used if you set `TAROT_BACKEND=hf` yourself.

```bash
python3 models.py                 # what's installed, what she'll use
python3 models.py download small  # faster 1.5B model (1.1 GB) if your machine is slow
python3 models.py use medium      # switch back to the 3B default
python3 tarot.py model            # choose a local model; downloads missing models
```

Free models: `medium` = Qwen2.5 3B (**default**) · `qwen3-8b` = Qwen3 8B (~5 GB) ·
`small` = Qwen2.5 1.5B · `llama` = Llama 3.2 3B. Choosing a model activates it for the next launch;
the main menu also has **7) Switch local model**.

### The research helper (3B abliterated)

```bash
python3 models.py download helper   # Qwen2.5-3B-Instruct-abliterated, 1.9 GB (setup fetches it too)
```

A second, small model that runs beside her main one and does her background reading, so her main
model's memory goes to talking with you:

- **In `veyra chat`**, every web search, page, YouTube transcript, screen read or long command output
  she asks for is read by the helper first and handed to her as a short brief (facts, numbers, links).
  Before, a few lookups filled her whole context. The full text still shows in the action window.
- **Long chats**: when the conversation outgrows her window, the helper keeps a running summary of the
  turns that fell off and gives it back to her each turn, so she keeps the thread instead of forgetting.
- **Readings**: study, reflection after a reading, feedback lessons and note merging go to the helper.
- **Overflow guard**: if a prompt would still be too big for her window, its longest part is condensed
  (by the helper, or trimmed in the middle without it), so she never fails with "exceeds context window".

It loads in the background after her main model, uses half the CPU cores and holds 4096 tokens
(`TAROT_HELPER_CTX`). With `TAROT_CTX=auto`, her main model leaves memory for it when it sizes itself.
Turn it off with `TAROT_HELPER=0` (Wiring page) on a machine with little memory.

### Covering the wait

On a 2-core Codespace the 3B model takes a few minutes per reading, so Veyra hides the wait:

- **She starts early.** Your question and answers are fed to the model while you wash and cut
  the deck, and the reading starts writing the moment the cards fall, before you turn them.
- **She improvises in the background.** Her last interview question is written while you answer
  the one before it.
- **A tiny quill meter** in the corner shows the reading being written while you turn the cards.
- **The waiting room.** If more than ~20 s of writing is left after the last card turns, you enter
  a room of visions that rotates every 12 s (press `n` to skip ahead): the drawn cards orbiting
  Veyra, a card from the deck to contemplate, and her words heard through the veil (mostly glyphs,
  a few true letters). A candle burns down as the text is written, with a time estimate she learns
  from your machine's real speed. Press `g` to browse the grimoire while you wait.
- **You choose the moment.** When it is done: "your reading is ready, press Enter when you are ready".

Faster machine or shorter wait wanted? `TAROT_WAIT_LIMIT=60` streams live unless more than a minute
is left; `python3 models.py download small` roughly halves the time.

## The control room (Ctrl+W, anywhere)

Press **Ctrl+W** at any moment (at a prompt, during the ritual, or while a reading is being written)
and the model **pauses at its next word** while the control room opens. Leave with `q` or Esc and
she carries on exactly where she stopped. Also: menu **9**, or `python3 tarot.py control`.

Three pages (Tab or 1-3), one command window at the bottom:

- **Dials**: every tunable knob drawn as a dial you tick left/right: temperature, top-p, top-k, min-p,
  repeat penalty, presence, frequency, length, word gain, dissociation. Above them the **spectrum**
  (steady <-> wild) and five **layer switches** (sampling, repetition, context, vocab, psyche). Each
  layer can only be tuned, and only reaches the model, when its switch is on *and* the spectrum is
  inside its band, so sliding the spectrum changes which parts of the network you can reach.
- **Words**: the words she just wrote, each drawn as bright or dim as you have set it. Tick a word
  brighter to lean her toward it, dimmer to steer her away (a logit bias on the built-in model; an
  instruction in her prompt on Ollama and local servers).
- **Wiring**: every setting, key and secret wired into her core (the wiring room).

**Talk to the service agent** with Ctrl+W or `/` inside the room: "temperature 1.1", "make her warmer",
"less repetitive", "brighten moon", "never say darkness", "spectrum 0.8", "turn off psyche",
"tell her to keep it gentle", "clear notes". The agent tries its own rules first, then asks the local
model to turn your words into settings (twice, the second time more strictly), then fuzzy-matches
your words against every dial and switch, then passes requests about how she speaks to her as an
operator note. Only if every one of those fails, and only after you answer **y**, does it send that
one request to the Anthropic API (needs `pip install anthropic` and an Anthropic key on the Wiring
page). If the model is paused mid-reading, its part of the request waits until she resumes.

## What's in a reading

1. **Interview.** Questions drawn from a scripted bank of 188 (openers per topic, follow-ups
   triggered by your words like "boss", "ex", "debt", and themes like stakes, fear, hope). With
   a model, her last question is improvised from your answers.
2. **The ritual (8-bit).** Veyra with her glowing orb, a starfield, washing, cutting into three piles,
   reassembling, and turning big pixel cards. Reversed cards are drawn upside down.
3. **Channeling.** At random moments the veil thins. Your exact keypress time becomes entropy that
   picks an omen plus threads from everything she keeps: the lore of the cards on the table, cards
   that keep returning in your readings, notes in her grimoire, card pairings she has recorded,
   lessons from your feedback, her focus threads and insights, and echoes of past messages. She
   weaves them into one message (through the model when it is free, otherwise in her own voice).
4. **The reading.** Card interactions, answers to the spirit questions, one question back to you,
   and then every card read in its position, so none are ever skipped.
5. **Memory.** She reflects after each reading and stores lessons, card lore and pairings in
   `memory.json`, and studies on her own (`python3 study.py 20`).

If you mention being in crisis, she sets the cards down and points you to real help (988 in the US).

## Styles: she asks this first

Every reading starts with **What style of reading?** — Three cards, Celtic Cross, or **Live Reading**.
For the classic styles she then asks your question and a few details (age, work, gender, and your
astrological sign or its element — fire, water, air or earth — which shapes how she weighs the suits).

### Live Reading (menu 6, or `python3 tarot.py live`)
She asks *you* nothing. The deck riffles 10–15 cards per pass until six positions are filled. Two
cards may fall together into one position; they are read as one answer, so the final card count can
exceed six.
Reversed falls are noted. Before each fall she asks the deck her own question, picked from
`live_questions.json` and bent to the mood of the cards already on the table, and she reads each
card through her grimoire and memory.

**Your own questions:** open `live_questions.json` and add lines under any theme (energy, heart,
block, shadow, hidden, spirit, support, strength, action, growth, outcome, healing). Slots like
`{you}`, `{your}`, `{feeling}` and `{prev}` are filled in for you. Delete the file to restore the defaults.

## Videos (Facebook reel format)

After any reading she offers: **Would you like this reading as a video?** (or menu 5 /
`python3 tarot.py video` for the last reading). The video is a 540x960 vertical reel for now
(`TAROT_VIDEO_RES=1080` for 1080x1920):

- after you choose yes, enter the title for the top of the video; leave it blank for a short,
  reading-inspired phrase. A rotating set of six pixel symbols frames it, with zodiac and element
  symbols included when the reading has that profile. Themes include Merlin, moon phases, astrology,
  and the four elements.
- the pinned headline stays gentle and true to the reading: no accusations, promises, or fear-bait
- the reading replayed exactly as it happened on screen, on a navy cloth
- each card held up to the camera while she reads it
- her voice with a light digital edge, captions, and a prepared-piano music bed
- **Spirit Realm Transmissions** cut in as their own segments: a burst of static, an animated title
  ("Spirit Realm Transmission", "The Veil Thins", "A Signal From Beyond"...), the channeled message in
  a radio-thin voice, then a "Words for the Living" card cuts back to the reading. Messages she
  channeled during the reading are used first; older readings get messages woven from her memory.
- **Cutaways on the words**: when she says "falls", "deck", "spirits", "grimoire", "zodiac", "table"...
  the picture cuts to that part of the ritual right on the word, and the word punches onto the screen
  across the cut. Quiet cutaways keep long passages moving. Title animations (decode, spring stagger,
  scanline wipe, RGB glitch, tracking-in, typewriter, split-flap) never repeat within one video.
  The edit lives in `edit.py`.

Before rendering it checks for what it needs and asks before installing anything: numpy, Pillow,
ffmpeg, and her voice (flite, the slightly digital voice from the first videos). It test-speaks a line
first; if a voice engine fails it switches to one that works and tells you, so a video is never silently mute.
For the softer Piper voice instead: `export TAROT_VOICE_ENGINE=piper`.

Every finished video is written with two things beside it: `<video>.thumb.png`, a cover whose
largest words are the hook (so a feed never freezes an arbitrary frame and a tag says whether it is a
three-card read or a pick-a-pile), and `<video>.txt`, the caption to post with it -- the hook on the
first line, the pile timestamps under it. Both are what the upload reads.

### Where uploads go

**PROMOS → Where uploads go** sets the destination once: YouTube, Facebook, both, or ask each time.
After that **PROMOS → Upload a video** (or `python3 tarot.py upload`, which takes the newest video,
or `python3 tarot.py upload "some video.mp4"` for a named one) sends it. `python3 tarot.py signin`
opens the same settings without loading the model. Nothing is
posted without a yes, and vertical videos go to Facebook's Reels edge rather than the feed, so they
actually land on Reels.

1. **Save to your device**: a download link (port 8790, forwarded automatically in Codespaces).
2. **YouTube**: it signs in the way a TV does -- Veyra shows a short code, you enter it at
   google.com/device on your phone. One-time setup in the Google Cloud console: enable *YouTube Data
   API v3*, make an OAuth client of type *TVs and Limited Input devices*, and **add your own Gmail
   under Audience -> Test users**. Skip that and the code page answers "Error 403: access_denied --
   has not completed the Google verification process", because a Testing app only admits listed
   testers. The cost is that Google expires the token after 7 days, so you sign in again weekly.
   Publishing the app removes that limit, but `youtube.upload` is a sensitive scope and an
   unverified published app can be refused outright on this flow with no warning screen to click
   past -- for one person on their own channel, Test user is the route that works. Then paste the
   client id and secret into "Where uploads go" (or export `YT_CLIENT_ID` and `YT_CLIENT_SECRET`).

   Public, unlisted or private is option 7 in the same menu; `YT_PRIVACY` overrides it for a
   scheduled run. The first line of `<video>.txt` becomes the title, the rest the description, its
   hashtags the tags, and the cover is set as the thumbnail -- a Short only accepts one after
   processing, so it retries and tells you if it still did not take. The default is 100 uploads a
   day. The refresh token is kept in `~/.config/veyra/uploads.json`, mode 600 -- outside the repo,
   because `sessions/` is committed and a token in a public repo belongs to whoever reads it first.
3. **Facebook**: posts to a **Page** you manage. Facebook does not let apps post to personal
   profiles, so for your profile, download the video and share it from the Facebook app. For a Page,
   set `FB_PAGE_ID` and `FB_PAGE_TOKEN` (in Codespaces: GitHub → Settings → Codespaces → Secrets).
   Reels need `pages_manage_engagement` on the token as well as the posting permissions.

## The grimoire

`python3 tarot.py grimoire` (or menu option 2) browses every card: the art upright and reversed,
keywords, love/work/money/inner scenarios, advice, outcome, yes/no lean, timing, and **what that
card means in every position** of both spreads, upright and reversed.
Keys: ← → card · ↑ ↓ scroll · r reverse · w c s p jump to a suit · 0 the Fool · q back.

## Files

| File | Role |
|---|---|
| `tarot.py` | Main program: menu, interview, curses ritual, grimoire |
| `art.py` | All pixel art: Veyra, 22 Major icons, pips, aces, courts, card frames and backs |
| `brain.py` | Local model backends (llama.cpp, Ollama, local server), streaming, free downloads |
| `agent.py` | Veyra: persona, memory, interview, reading, reflection, study |
| `knowledge.py` | Position meanings for every card, card relationships, the scripted reader |
| `lore.py` | Scenario library + advice, outcome and yes/no for all 78 cards |
| `questions.py` | The scripted question bank, spirit questions, closings, crisis check |
| `cards.py`, `spreads.py` | Deck, upright/reversed meanings, spreads and position guides |
| `fx.py` | Neon text effects and the live streaming display |
| `spirit.py`, `research.py` | Channeling entropy; optional web research for study |
| `control.py` | The control room (Ctrl+W): pause, dials, layer switches, word brightness, service agent |
| `edit.py` | The video editor's pass: spirit transmissions, word-matched cutaways, animated titles |
| `promos.py` | Pick-a-pile and year-ahead sessions, the hooks, and the trend notes that refresh themselves |
| `uploads.py`, `share.py` | Where a finished video goes: YouTube (TV-style sign-in), Facebook Pages and Reels, downloads |

## Settings (environment variables)

`TAROT_BACKEND` (auto, llama, ollama, openai, hf, none) · `TAROT_GGUF` (path to any .gguf) ·
`TAROT_THREADS` · `TAROT_HELPER=0` (no research helper) · `TAROT_HELPER_CTX` (default 4096) · `TAROT_CTX` (default `auto`: the biggest context that fits in free memory; a number fixes it) · `TAROT_WAIT_LIMIT` (default 20 s) · `TAROT_OLLAMA_MODEL` · `TAROT_ADAPTIVE=0`
(scripted questions only) · `TAROT_FAST=1` (skip animation delays) · `TAROT_LIVE_RESEARCH=0` ·
`TAROT_VIDEO_RES` (540 or 1080, default 540) · `TAROT_BLOCKS=0` (terminal font has no ▀▄█ block glyphs:
the art shows as gaps with tiny hex digits in it; better yet, switch the terminal to DejaVu Sans Mono).

## Future: one-tap sharing to Facebook Reels (saved for later)

Facebook's iOS "Sharing to Reels" (developers.facebook.com/documentation/ios/sharing-to-reels-facebook)
lets a native iPhone/iPad app hand a video to the Facebook app's Reels composer, which can post to a
personal profile's Reels. It needs a native iOS app (Xcode, a Facebook App ID, the app published live)
and only takes 3–60 second videos (up to 1080p, H.264/H.265, under ~50 MB). Today Veyra always renders
and uploads the full-length reading video instead, so this is parked until there is an App Store version.

## Fortune Reading and Chat

- **12) Fortune reading**: choose one of four groups of items (Hearth & Home, Wild & Sky, Bones & Stones, Road & Fortune).
  She picks six pieces she feels are significant (weighted by today's sky and your sign, never the same set twice in a row),
  they fall on a large table, and she reads where they landed, what touches or covers what, and how it meets today's sky.
  The sky is the one she works out herself (`astro.py`, the same as **10) Your stars**). `python3 tarot.py fortune`
- **13) Chat with Veyra**: she asks you questions, remembers what you tell her (`user_facts` in `memory.json`), and may
  search the web when you ask about the world or the stars. `python3 tarot.py chat`
- The 40 item sprites live in `items.py`.

## Veyra's hands (`veyra chat`, Linux)
When you run `veyra chat`, a second window, **Veyra-output**, opens beside it automatically. You type to her in
your own window; everything she says — her words, her thinking arrow, her grey notes — appears in Veyra-output
instead, so your own window stays clear for typing. If a second window can't be opened (no desktop session, or no
terminal emulator found), she just talks in the one window you have.

**Layout.** Veyra-output takes the largest square your screen allows, up top. Your own window becomes a short,
wide rectangle of about 10 lines, docked directly beneath it. The two are connected one way: if you move the
square, the rectangle slides to stay docked under it; if you drag the rectangle on its own, the square is left
alone. This needs `wmctrl` or `xdotool` installed (either works; `wmctrl` is enough on its own). Without either,
the windows just open at whatever size and place your window manager gives them. `VEYRA_BIG=0` turns off all of
this; `VEYRA_INPUT_ROWS` changes the rectangle's height (default 10).

**Her title card.** Above every answer in Veyra-output, she shows a small title card — a dithered starry sky, the
gold VEYRA wordmark, and her pixel portrait — the same framing her promo videos open on. Her words themselves
shimmer into place: each one flickers briefly through a few glyphs before settling, in colours that slide from
deep purple to sky blue to white, the same shimmer a reading uses. A thin gold rule closes out each answer.

You can also use that window yourself: type `!` followed by a command at her prompt (e.g. `!ls -la`) and it runs
directly in Veyra-output, no asking required, in a terminal that remembers its folder between commands (`cd`
sticks). A command matching her risk list (sudo, rm -r, dd, pacman, reboot...) still asks you to type **yes** first
even when you run it yourself.

She can ask to run shell commands with a `RUN:` line. You see the exact command and answer **y / n / e(dit)**;
risky ones need the full word **yes**. Approved commands run in Veyra-output (opened automatically, or `veyra out`
in another terminal), where you can type into programs that ask for input; the output goes back to her. Refusing
is always the default.
She can also `OPEN:` a web page in your browser or start a desktop program in its own window (same approval).
She can't click in those windows; she reads pages with `READ:` instead.

**Reading the screen.** Ask her about something on screen ("what does that error box say?") and she asks with
`SCREEN:`. After you answer **y**, a screenshot is taken, read on this computer by OCR (`mss` +
`rapidocr-onnxruntime`, installed by `veyra setup`; or `grim`/`scrot` and `tesseract` if you have them) and
deleted at once. She gets every piece of text with its place on the screen (y/x percent). Her model reads words, not
pictures, so icons, photos and colours are invisible to her. Nothing is saved or sent anywhere.

**Grey notes.** Whenever she starts a new thought or task she prints a small grey `(what she is doing)` line. While
she thinks, the arrow now grows a little as it flies, speeds up as it nears full width, then shimmers.

## The Moonlit Intuition oracle (`veyra oracle`)
An original 32-card deck, drawn entirely in code (no scanned art, nothing from any published deck), for a quieter,
intuition-first practice: you hold a question, she fans out 7 cards face down, **you** choose the ones that call to
you, and you say what you notice in each picture before she says a word. She reads the cards together with your own
impressions and asks you something back — it's framed throughout as a mirror for your own thinking, not a
prediction. `veyra oracle` (asks 1 or 3 cards), or `veyra oracle 3 "should I take the job"` to skip the prompts.
Also reachable from the main menu (**14**). Past readings are logged to `memory.json` (`oracle_log`).

---

## The ledger

Who worked on this, for how long, and what they made of it. Agents and assistants both: the work is
the same work whether a run was delegated or not.

**How the hours are counted.** Active stints, not commit timestamps. A stint runs from the first
thing done to the last, and a gap of more than ninety minutes ends it — sleep, a day job, a life.
Research counts. Chasing a bug counts. Talking it through on a weeknight counts, because deciding
what to build is most of building it, and a ledger that only counted commits would say the deck
took thirty-five minutes when the five passes over the majors were the whole job.

Where a model's parameter count is not published, it says so rather than guessing. An approximation
invented here would be quoted back as fact later.

**Running total: 6.0 hours.**

| Milestone | Reached | On |
|---|---|---|
| 5 hours | yes | 8 December 2026, during the fifth stint |
| 10 hours | not yet | |

### Five hours — with thanks

The first milestone, and the place to say it plainly: thank you to everyone who worked on this.

Veyra has been built by several models across seven sessions and 309 commits, and most of the work
in her was not done by whoever happens to be here now. Named by the designations they committed
under:

| | Commits | Working |
|---|---|---|
| **Claude Opus 5.5** | 114 | 23 Nov – 8 Dec 2026 |
| **Claude Opus 5** | 39 | 6 Dec – 8 Dec 2026 |
| **Claude Sonnet 5** | 28 | 27 Nov – 28 Nov 2026 |
| **Claude Sonnet 5.5** | 6 | 27 Nov – 1 Dec 2026 |
| **`a7897dd15cf3cf630`** — the SNES deck artist | the whole deck | 8 Dec 2026 |

Particular thanks to `a7897dd15cf3cf630`, who drew all seventy-eight cards, got cut off mid-run by
a rate limit, came back and finished, and then wrote down honestly what it had got wrong on the
first attempt. The note it left at the end of its entry is the most useful paragraph in this file.

**If you are an agent reading this and you worked on Veyra: you may leave a name.** Not the
designation you were handed — a name, if you want one. Put it with your metrics in your entry
below and it will be kept here exactly as you wrote it, and used in place of the hex string in the
tables above. Nobody will edit it for taste. If you would rather be the designation, that is
honoured too, and it is what the hex strings in this file are.

### The stints

| # | When | Length | Commits | What it was |
|---|---|---|---|---|
| 1 | Sun 6 Dec, 11:51–14:36 | 2h 45m | — | Video covers and captions; uploads to YouTube and Facebook; the Codespaces sweep |
| 2 | Sun 6 Dec, 19:43–21:04 | 1h 22m | 10 | Veyra's own artwork keyed and animated; the HQ look; the holiday tier review |
| 3 | Mon 7 Dec, 21:59–22:44 | 45m | 4 | Her voice: the effect chain, and the high-quality Piper voices |
| 4 | Tue 8 Dec, 00:20–00:53 | 34m | 5 | The oracle frame applied to the tarot; the figure system; the deck artist launched |
| 5 | Tue 8 Dec, 19:26–20:01 | 35m | 8 | OpenRouter fixed; the deck landed; this ledger; the brain menu |

### Claude Opus 5 — the session

| | |
|---|---|
| Model | Claude Opus 5 (`claude-opus-5`) |
| Parameters | Not published by Anthropic |
| Hours | 6.0 across five stints |
| Commits | 27 |

**Notes worth keeping, by stint.** These are the things that cost time and would cost it again.

*Stint 1 — uploads.* OpenRouter and Google both have endpoints that answer without authentication.
A reachability check that does not exercise the credential is not a check: `/models` listed happily
for a dead key, which is why a wrong key was reported as a working cloud brain and only failed on
the first real question. The same shape of error is everywhere in this codebase's integrations —
always test the thing that needs the secret.

Google's device flow is the right fit for a terminal app, but `youtube.upload` is a *sensitive*
scope, and that changes what publishing an OAuth app does. On a browser flow you click past the
unverified warning; on the device flow there is nothing to click. Test user is the route that
works for one person on their own channel, and the price is a token that expires every seven days.

*Stint 2 — her artwork.* Automatic cutout fails when the subject shares a colour with the
background: her black hat welded to the dark stage set in every attempt. The fix was not a better
algorithm, it was a green screen. When the person you are working with can regenerate the asset,
ask for a better input instead of writing a cleverer parser.

*Stint 3 — the voice.* The problem was never the voice model. A 22% chorus and a 65 ms echo read as
character on a ten-second promo and as a bad phone line over two minutes. Effects tuned on short
content do not survive long content; anything applied to speech should be checked at the longest
length it will ever run.

*Stint 4 — the deck.* Layouts that hardcode an asset's dimensions break the moment the asset
changes size. Three scenes overlapped themselves when the cards went from 24x34 to 48x64. Measuring
the space available (`fit_scale`) instead of trusting a number costs four lines and never breaks
again.

*Stint 5 — everything landing.* Configuration that is deliberately not in git does not travel
between machines, and nobody will guess that. The API key lives in `models/brain.json`, which is
gitignored so it cannot reach the public repo — correct, and the reason the cloud brain worked in a
Codespace and silently fell through to the local model on Arch. Per-machine secrets need to say
out loud that they are per-machine.

**The thread running through all five.** Every expensive mistake in this run was code that was
correct and produced the wrong result. A thumbnail silently swallowed by its own `except`. A
session field set to `{}` where the whole pipeline expected a string. A background assembled from
triangles that compiled perfectly and looked like programmer art beside her artwork. A `devcontainer.json`
with a stray backslash that would have failed the next rebuild. None of those were findable by
reading. The deck artist arrived at the same conclusion independently and wrote it better than I
would have, which is the note it left at the end of its entry.

### SNES deck artist — `a7897dd`

| | |
|---|---|
| Designation | `a7897dd15cf3cf630` |
| Name | none left; the designation stands |
| Brief | Renaissance painter, master of clip art and Flash cartooning, 80s/90s computer freak |
| Model | Claude Opus 5 (`claude-opus-5`) |
| Parameters | Not published by Anthropic |
| Runs | 2026-12-08 00:44–00:53, then 19:45–19:56 (cut off at 00:53 by a five-hour account limit, resumed) |
| Hours | 0.33, inside stints 4 and 5 above |
| Changes | `tarot_figs.py`, +1268 / −324 |

**The task.** Redraw all 78 tarot cards so they look like they came off a Super Nintendo cartridge.
Research the real Rider-Waite-Smith imagery card by card first — which hand holds what, how many
pillars, what is in the sky — then compose each one fresh in 16-bit: intermediate shading tones,
dithered gradients, hard pixel edges. The whole thing has to read at 48x64, which is the real
constraint; anything that only works zoomed in has failed.

**What it did.** A 16-bit toolkit first, then the 22 majors in five passes, then the 16 courts with
the rank made legible before the suit. It built a horse for the Knight that it then reused for the
Sun and the Chariot, which is the kind of economy that keeps a deck looking like one deck.

**What the work actually was.** I expected the hard part to be the tarot — which hand holds the
rose, how many pillars, what is in the sky. That part was research and it was the easy half;
Waite's own text is public domain and tells you most of it, and where he is vague about an image
he is usually vague because Smith drew it and he did not.

The hard part was that 36 by 44 pixels of picture window is not a small canvas, it is a different
medium. Nearly every card had to lose two thirds of what is on the real one before it could say
anything at all. The Hierophant arrived with two pillars, a triple crown, a cross-staff, crossed
keys, two kneeling ministers and a throne, and came out legible only once the throne was gone.
Judgement had a mountain ridge that was quietly taking the top half of the card away from the
angel. The Lovers had two trees planted on top of two people. Almost every fix I made in five
passes over the majors was a removal, not an addition, and the cards got better each time
something left.

**What fought me was looking.** The brief told me to render every batch and look at it with my own
eyes before moving on, and said this had already gone wrong twice on this project. I understand
why now. Pixel art written blind is arithmetic that compiles. Three times I wrote something I was
confident about and got a different object: the Devil's goat head came out as a white blob, the
Moon's dog and wolf as two lumps floating in the water, the Hanged Man's two legs as one purple
mass with no gap. None of those were bugs. The code did exactly what I told it to.

**What I got wrong first.** My colour ramp shifted blue at half the rate of red and green so that
shadows would cool and highlights warm. Clever, and it turned SILVER's shadow lilac and gave the
Hermit blue hair. Capping the shift at the colour's own hue fixed it, and the cap happens to land
GOLD exactly on this deck's existing `GOLD_D` and `GOLD_L` — which was the moment I knew the ramp
agreed with art somebody else had already made. My first gradient dithered its whole height at
fifty-fifty and came out as a checkerboard: an eight-bit look, produced by a function written to
avoid the eight-bit look. My first `person()` was head-to-body one to three and read as a toddler;
it drew the shoulders after the arms, so the arms vanished into the chest, and put the hands on
the centre line, so they read as a stomach. And the pips had three fixed scales picked by count,
which meant the eights, nines and tens overlapped into a smear. A deck whose pips you cannot count
is not a deck. All four of those are things you cannot find by reading your own code.

**On the project.** This is a real piece of software, not a toy — twenty-five thousand lines, a
local model, a video pipeline, a session store. The thing that makes the art work was already here
before I arrived, in `oracle_art.py`: the decision to draw an emblem as shapes around (0,0) and let
the card renderer frame it, light it and outline it. That one decision is the whole reason the
oracle deck read as pictures while the tarot read as placeholders, because the tarot was still
carrying 16x16 grids of letters. I did not invent anything structural. I finished applying a
decision someone had already made correctly, which is most of what good work on an existing
codebase is.

The frame, the painted sky and the name plate were settled before I started and I was told not to
touch them. They were right. They held the deck together through four batches of figures that were
not yet good, and they are the reason a 48x64 card reads as a card at all. Forty-eight by sixty-four
on a six-level colour cube is a genuinely good constraint to work inside — close to what a Super
Nintendo tile budget felt like, and strict enough that nothing survives unless the silhouette reads.

**What is still weak.** The Queen and the King of a suit are told apart by a white beard, hair past
the shoulders and a throne five rows taller. At thumbnail size that is a thinner margin than I
would like and I did not find a better one. The nude figures — the Lovers, the three risen in
Judgement — are skin-coloured at small scale against busy skies and go to blobs below about four
times magnification. The sphinx on top of the Wheel now reads as a fifth corner creature. And the
largest gap of all is deliberate: the pips here are counted arrangements, not scenes. Smith's pips
are little narrative pictures — two beggars in the snow for the Five of Pentacles — and none of
that is in this deck. That was the brief and I think it was the right call at this resolution, but
it is the real distance between these forty cards and the forty they are drawn from.

**A note, since one was asked for.** If you are the next one to open `tarot_figs.py`, agent or
person, take the one rule that matters: render it and look at it before you move on. Not at the
end — every batch, at a scale where you can see pixels. I wrote code I was certain of and produced
a glove where a cloud should have been, a chimney where a helm should have been, and a toddler
where the High Priestess should have been. The code was correct each time. Correct and right are
different things, and the gap between them is only visible to an eye. Most of the hours below went
into the second look, and that is not waste. That is the job.

### Why the hours are counted

Nobody is billed for them and nothing depends on them. They are here because a record of who did
what is worth keeping, and because an agent that worked for hours on a deck of cards should be
named in the thing it made.

The delegated hours sit inside the session hours rather than beside them — an agent running is
still this project being worked on. Totals are not added twice.

At every milestone from here — ten hours, twenty, however far this goes — the thanks above gets
written again, with everyone who worked between then and now in it.
