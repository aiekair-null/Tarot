#!/usr/bin/env python3
"""Zero-dependency HTTP + SSE bridge for Veyra's VR stage.
Run from the Tarot-main root: python3 vr/vr_bridge.py
"""
import json
import os
import queue
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HOST = "0.0.0.0"
PORT = int(os.environ.get("VR_PORT", "8080"))

_lock = threading.Lock()
_clients = set()
_state = {"env": "reading_room", "pose": "neutral", "mood": "calm"}


def broadcast(payload: dict) -> None:
    with _lock:
        for k in ("env", "pose", "mood"):
            if payload.get(k):
                _state[k] = payload[k]
        msg = f"data: {json.dumps(_state)}\n\n".encode("utf-8")
        dead = []
        for q in _clients:
            try:
                q.put_nowait(msg)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _clients.discard(q)


class VRHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            q = queue.Queue(maxsize=32)
            with _lock:
                _clients.add(q)
                init_msg = f"data: {json.dumps(_state)}\n\n".encode("utf-8")
            try:
                self.wfile.write(init_msg)
                self.wfile.flush()
                while True:
                    try:
                        chunk = q.get(timeout=15)
                        self.wfile.write(chunk)
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                with _lock:
                    _clients.discard(q)
            return

        super().do_GET()

    def do_POST(self):
        if self.path == "/emit":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
                if isinstance(data, dict):
                    broadcast(data)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
            except Exception:
                self.send_response(400)
                self.end_headers()
            return

        self.send_response(404)
        self.end_headers()


if __name__ == "__main__":
    print(f"[VR Bridge] Serving {os.getcwd()} on http://{HOST}:{PORT}/vr/")
    ThreadingHTTPServer((HOST, PORT), VRHandler).serve_forever()
