"""Fail-safe non-blocking hook for tarot.py -> vr_bridge.py."""
import json
import os
import threading
import urllib.request

VR_URL = os.environ.get("VR_BRIDGE_URL", "http://127.0.0.1:8080/emit")


def vr_emit(pose=None, env=None, mood=None):
    payload = {k: v for k, v in (("pose", pose), ("env", env), ("mood", mood)) if v}
    if not payload:
        return

    def _send():
        try:
            req = urllib.request.Request(
                VR_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=0.3):
                pass
        except Exception:
            pass

    threading.Thread(target=_send, daemon=True).start()
