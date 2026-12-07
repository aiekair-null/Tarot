"""Where a finished video goes: YouTube, a Facebook Page, both, or neither.

You choose the destinations once -- "Where uploads go" in the PROMOS menu -- and every upload after
that offers them in order. Choosing nothing means Veyra asks each time.

YouTube signs in the way a TV does: Veyra shows a short code, you type it into google.com/device on
your phone, and the refresh token lives in ~/.config/veyra/uploads.json with mode 600. It is kept
OUT of the repo on purpose -- sessions/ is committed, and a token pushed to a public repo is a
token somebody else owns.

Facebook needs a Page; Meta has never let apps post to personal profiles. Vertical videos go through
the Reels flow in share.py so they land as Reels instead of feed videos.

Nothing here needs a package: urllib does the whole job, the same way share.py talks to Facebook."""
import json, os, subprocess, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

DEVICE_URL = "https://oauth2.googleapis.com/device/code"
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
THUMB_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
SCOPE = "https://www.googleapis.com/auth/youtube.upload"      # on the device flow's allowed list
CATEGORY = os.environ.get("YT_CATEGORY_ID", "24")             # 24 = Entertainment
PRIVACIES = ("public", "unlisted", "private")
NAMES = {"youtube": "YouTube", "facebook": "Facebook"}


# ------------------------------------------------------------------ the saved choice (and the token)

def config_path():
    base = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
    return Path(os.environ.get("VEYRA_UPLOAD_CONFIG") or base / "veyra" / "uploads.json")


def _load():
    try:
        return json.loads(config_path().read_text())
    except Exception:
        return {}


def _save(data):
    p = config_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=1))
        os.chmod(p, 0o600)                              # a refresh token is a password
        return True
    except Exception:
        return False


def targets():
    """Where uploads go, in order. An empty list means ask every time."""
    want = _load().get("targets")
    if not isinstance(want, list):
        return []
    return [t for t in want if t in NAMES]


def set_targets(names):
    d = _load()
    d["targets"] = [n for n in names if n in NAMES]
    _save(d)
    return d["targets"]


def privacy():
    """public, unlisted or private. YT_PRIVACY wins if it is set, so a scheduled run can override the
    menu; otherwise it is whatever was chosen in "Where uploads go"."""
    want = (os.environ.get("YT_PRIVACY") or _load().get("privacy") or "public").lower()
    return want if want in PRIVACIES else "public"


def set_privacy(name):
    d = _load()
    d["privacy"] = name if name in PRIVACIES else "public"
    _save(d)
    return d["privacy"]


def label(names=None):
    names = targets() if names is None else names
    return " and ".join(NAMES[n] for n in names) if names else "ask me each time"


# ------------------------------------------------------------------ what to say about the video

def meta(path):
    """Title, description, tags and cover for one video. The sidecar <video>.txt that the promo
    writes is the real answer: its first line is the hook, which is also the best title there is."""
    path = Path(path)
    side = path.with_suffix(".txt")
    title, body = "", ""
    if side.exists():
        try:
            text = side.read_text().strip()
            title, _, body = text.partition("\n")
        except Exception:
            pass
    if not title:
        title = path.stem.replace("_", " ").replace("-", " ").strip().capitalize() or "A reading from Veyra"
    tags = [w.lstrip("#") for w in (body or "").split() if w.startswith("#")][:15]
    thumb = path.with_suffix(".thumb.png")
    return title[:100], (body.strip() or title), tags, (thumb if thumb.exists() else None)


def _ffprobe():
    """ffprobe ships with ffmpeg, which the videos already need. Only the file name is swapped, never
    the folder -- a path like /opt/ffmpeg/bin/ffmpeg would otherwise be mangled."""
    import shutil
    found = shutil.which("ffprobe")
    if found:
        return found
    try:
        import deps
        p = Path(deps.ffmpeg())
        return str(p.with_name(p.name.replace("ffmpeg", "ffprobe")))
    except Exception:
        return "ffprobe"


def probe(path):
    """Width, height and seconds, so we can warn before an upload lands in the wrong place."""
    try:
        out = subprocess.run([_ffprobe(), "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=width,height:format=duration", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=30).stdout
        d = json.loads(out)
        s = (d.get("streams") or [{}])[0]
        return int(s.get("width") or 0), int(s.get("height") or 0), float((d.get("format") or {}).get("duration") or 0)
    except Exception:
        return 0, 0, 0.0


def warnings(path):
    """Plain cautions, never blockers: the platforms keep moving these lines and a stale rule in here
    should not stop an upload the platform would have taken."""
    w, h, secs = probe(path)
    out = []
    if w and h:
        if h < w:
            out.append("This is wider than it is tall, so Facebook posts it as a feed video, not a Reel.")
        elif min(w, h) < 540:
            out.append(f"It is {w}x{h}; Facebook wants Reels at least 540x960.")
    if secs > 180:
        out.append(f"It runs {int(secs // 60)}:{int(secs % 60):02d}, past the 3 minutes YouTube counts as a Short.")
    return out


# ------------------------------------------------------------------ YouTube: sign in like a TV

def youtube_client():
    cid = os.environ.get("YT_CLIENT_ID") or _load().get("client_id")
    secret = os.environ.get("YT_CLIENT_SECRET") or _load().get("client_secret")
    return (cid.strip(), secret.strip()) if cid and secret else None


def set_youtube_client(cid, secret):
    d = _load()
    d["client_id"], d["client_secret"] = cid.strip(), secret.strip()
    return _save(d)


def youtube_ready():
    return bool(youtube_client() and (os.environ.get("YT_REFRESH_TOKEN") or _load().get("refresh_token")))


def _post(url, fields, timeout=30):
    data = urllib.parse.urlencode(fields).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            raise RuntimeError(str(e))


def start_device_auth():
    """Ask Google for the code you type into your phone. Raises with Google's own words if refused."""
    cl = youtube_client()
    if not cl:
        raise RuntimeError("No YouTube app yet. Add YT_CLIENT_ID and YT_CLIENT_SECRET first.")
    d = _post(DEVICE_URL, {"client_id": cl[0], "scope": SCOPE})
    if "device_code" not in d:
        raise RuntimeError(_g_error(d))
    return d


def finish_device_auth(dev, say=None, patience=None):
    """Poll until you have said yes on your phone. Keeps the refresh token; returns the channel name."""
    cl = youtube_client()
    wait = max(5, int(dev.get("interval") or 5))
    deadline = time.time() + min(int(dev.get("expires_in") or 600), patience or 600)
    while time.time() < deadline:
        time.sleep(wait)
        d = _post(TOKEN_URL, {"client_id": cl[0], "client_secret": cl[1], "device_code": dev["device_code"],
                              "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
        err = d.get("error")
        if err == "authorization_pending":
            continue
        if err == "slow_down":
            wait += 5
            continue
        if err:
            raise RuntimeError({
                "access_denied":
                    "Google refused it. If you did not press Deny yourself, the app is in Testing "
                    "and your account is not on its test-user list: go to "
                    "console.cloud.google.com/auth/audience, add your Gmail under Test users, and "
                    "sign in again.",
                "expired_token": "The code ran out. Start again.",
            }.get(err, _g_error(d)))
        if not d.get("refresh_token"):              # approved, but nothing to keep: say so instead of waiting
            raise RuntimeError("Google approved it but sent no refresh token. Remove Veyra at "
                               "myaccount.google.com/permissions and sign in again.")
        cfg = _load()
        cfg["refresh_token"] = d["refresh_token"]
        if not _save(cfg):
            raise RuntimeError(f"Signed in, but I could not write {config_path()}")
        return True
    raise RuntimeError("Nobody entered the code in time.")


def _g_error(d):
    e = d.get("error")
    if isinstance(e, dict):
        return e.get("message") or str(e)
    return d.get("error_description") or str(e or d)[:200]


def _access_token():
    cl, refresh = youtube_client(), (os.environ.get("YT_REFRESH_TOKEN") or _load().get("refresh_token"))
    if not (cl and refresh):
        raise RuntimeError("Not signed in to YouTube yet.")
    d = _post(TOKEN_URL, {"client_id": cl[0], "client_secret": cl[1],
                          "refresh_token": refresh.strip(), "grant_type": "refresh_token"})
    if not d.get("access_token"):
        raise RuntimeError(_g_error(d) + "  (If it says the grant is invalid, sign in again.)")
    return d["access_token"]


def _json_request(url, token, body=None, method="POST", extra=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    head = {"Authorization": f"Bearer {token}", "Content-Type": ctype}
    head.update(extra or {})
    req = urllib.request.Request(url, data=data, headers=head, method=method)
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            return r.headers, (json.load(r) if (r.headers.get("Content-Type") or "").startswith("application/json") else {})
    except urllib.error.HTTPError as e:
        try:
            raise RuntimeError(_g_error(json.loads(e.read().decode())))
        except RuntimeError:
            raise
        except Exception:
            raise RuntimeError(str(e))


def upload_youtube(path, title, description, tags=(), thumb=None, visibility=None, notes=None):
    """Resumable upload: open a session, send the bytes, set the cover. Returns the watch URL."""
    path = Path(path)
    token = _access_token()
    body = {"snippet": {"title": title[:100], "description": description[:4900],
                        "tags": list(tags), "categoryId": CATEGORY},
            "status": {"privacyStatus": visibility or privacy(), "selfDeclaredMadeForKids": False},
            "paidProductPlacementDetails": {"hasPaidProductPlacement": False}}
    parts = "snippet,status,paidProductPlacementDetails"      # since Nov 2026 this no longer defaults
    extra = {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(path.stat().st_size)}
    try:
        head, _ = _json_request(f"{UPLOAD_URL}?uploadType=resumable&part={parts}", token, body, extra=extra)
    except RuntimeError as e:
        if "paidProductPlacement" not in str(e):             # a declaration is not worth a failed upload
            raise
        body.pop("paidProductPlacementDetails", None)
        head, _ = _json_request(f"{UPLOAD_URL}?uploadType=resumable&part=snippet,status", token, body, extra=extra)
    session = head.get("Location") or head.get("location")
    if not session:
        raise RuntimeError("YouTube did not open an upload session.")
    _, done = _json_request(session, token, raw=path.read_bytes(), method="PUT", ctype="video/mp4")
    vid = done.get("id")
    if not vid:
        raise RuntimeError("The upload finished but YouTube returned no video id.")
    if thumb and Path(thumb).exists() and not set_thumbnail(vid, thumb, token) and notes is not None:
        notes.append("YouTube would not take the cover yet -- a Short only accepts one after it has "
                     "finished processing. Set it in Studio, or upload it again in a few minutes.")
    return f"https://youtu.be/{vid}"


def set_thumbnail(vid, thumb, token=None, tries=3):
    """A Short only takes a custom cover once YouTube has finished processing it, so the first try
    usually fails on a Reel. Returns True if it stuck -- the caller says so rather than pretending."""
    data = Path(thumb).read_bytes()
    token = token or _access_token()
    for n in range(tries):
        try:
            _json_request(f"{THUMB_URL}?videoId={vid}", token, raw=data, ctype="image/png")
            return True
        except Exception:
            if n < tries - 1:
                time.sleep(20 * (n + 1))                 # processing, not a refusal: give it a moment
    return False


YOUTUBE_SETUP = """To let Veyra post straight to YouTube:
  1. console.cloud.google.com -> new project -> APIs & Services -> Library -> enable "YouTube Data API v3".
  2. OAuth consent screen (Audience): External, and add your own Gmail under "Test users".
     Without that you get "Error 403: access_denied -- has not completed the Google verification
     process" the moment you enter the code, because a Testing app only admits listed testers.
     The cost of Testing is that Google expires the token after 7 days, so you sign in again weekly.
     Publishing the app removes the 7-day limit, but youtube.upload is a sensitive scope, so an
     unverified published app can be refused outright on this flow with no way to click past it.
     For one person on their own channel, Test user is the route that works.
  3. Credentials -> Create credentials -> OAuth client ID -> application type "TVs and Limited Input
     devices". Copy the client ID and client secret.
  4. Paste them into "Where uploads go" in the PROMOS menu, or export YT_CLIENT_ID and
     YT_CLIENT_SECRET. Then sign in there: Veyra shows a code for google.com/device.
The default is 100 uploads a day, far more than a daily Reel needs. Uploads can be public: the old
rule that forced API uploads to private ended in November 2026.
The token is kept in ~/.config/veyra/uploads.json, never in this repo."""
