"""Read-only viewer backend. Nginx terminates TLS and serves the static tour."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import socket
import sqlite3
import struct
import sys
import threading

# A workstation preview may use its existing local wheels. Production installs
# PyAV and Pillow in its own environment, separate from the public web root.
HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[2] / ".local" / "cameras" if len(HERE.parents) > 2 else None
if LOCAL and (LOCAL / "vendor").is_dir() and sys.platform == "win32":
    sys.path.insert(0, str(LOCAL / "vendor"))
from recorder import CHANNELS, Recorder

PREFIX = "/campus-live/"
ROUTE = re.compile(r"/campus-live/live/([1-9]|[1-3][0-9]|40)/(sd|hd)")


def public_points(document):
    result = {}
    for key, p in document["points"].items():
        channel = int(key)
        if channel not in CHANNELS or not re.fullmatch(r"yard|2[68]-[123]F", p["site"]):
            raise ValueError("Invalid camera")
        # The site never contains the workstation database or field notes.
        projected = {k: p[k] for k in ("name", "site", "x", "y", "angle", "tilt", "pending") if k in p}
        if p.get("basis") or p.get("pending"):
            projected["basis"] = "安装位置与镜头朝向为画面估算，待现场核实。" if p.get("pending") else "安装位置与镜头朝向根据现场画面估算。"
        result[str(channel)] = projected
    return {"revision": int(document["revision"]), "points": result}


def export_points(source, dest):
    with sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("BEGIN")
        rev = db.execute("SELECT n FROM revision").fetchone()[0]
        data = {str(i): json.loads(p) for i, p in db.execute("SELECT id, data FROM points ORDER BY id")}
    payload = public_points({"revision": rev, "points": data})
    with dest.open("x", encoding="utf-8") as out:
        json.dump(payload, out, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    print("Exported", len(data), "points", flush=True)


class Channel:
    """Keep one length-prefixed JPEG. Slow viewers skip obsolete frames."""
    def __init__(self):
        self.changed = threading.Condition()
        self.users = 0
        self.sequence = 0
        self.latest = None
        self.closed = False

    def receive(self, last):
        with self.changed:
            available = self.changed.wait_for(lambda: self.closed or self.sequence != last, timeout=11)
            if self.closed or not available:
                return last, None
            return self.sequence, self.latest


class Feeds:
    def __init__(self, recorder, limit=48):
        self.recorder = recorder
        self.lock = threading.Lock()
        self.by_id = {}
        self.limit = limit

    @contextmanager
    def subscribe(self, channel, hd):
        key = (channel, hd)
        with self.lock:
            feed = self.by_id.get(key)
            if feed is None and len(self.by_id) < self.limit:
                feed = self.by_id[key] = Channel()
                feed.users = 1
                threading.Thread(target=self.produce, args=(key, feed), daemon=True).start()
            elif feed is not None:
                feed.users += 1
        try:
            yield feed
        finally:
            if feed is not None:
                with self.lock:
                    feed.users -= 1

    def produce(self, key, feed):
        try:
            for jpeg in self.recorder.frames(*key):
                with self.lock:
                    if not feed.users:
                        break
                if not 32 <= len(jpeg) <= 5000000:
                    continue
                packet = struct.pack(">I", len(jpeg)) + jpeg
                with feed.changed:
                    feed.latest = packet
                    feed.sequence += 1
                    feed.changed.notify_all()
        except Exception:
            # Never log device URLs, auth data, or decoded frames.
            pass
        finally:
            with self.lock:
                self.by_id.pop(key, None)
            with feed.changed:
                feed.closed = True
                feed.latest = None
                feed.changed.notify_all()


class Viewer(BaseHTTPRequestHandler):
    server_version = "Campus"
    sys_version = ""

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def begin(self, status, mime, size=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store, private")
        self.send_header("X-Accel-Buffering", "no")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if size is not None:
            self.send_header("Content-Length", str(size))
        self.end_headers()

    def reply(self, status, body=None):
        raw = json.dumps(body, ensure_ascii=False, allow_nan=False).encode() if body is not None else b""
        self.begin(status, "application/json; charset=utf-8", len(raw))
        self.wfile.write(raw)

    def do_GET(self):
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.reply(403)
        if self.path == PREFIX + "points":
            return self.reply(200, self.server.points)
        if self.path == PREFIX + "status":
            try:
                online = self.server.recorder.online()
            except (OSError, KeyError, ValueError):
                online = {}
            return self.reply(200, online)
        match = ROUTE.fullmatch(self.path)
        if not match:
            return self.reply(404)
        if not self.server.viewers.acquire(blocking=False):
            return self.reply(503)
        try:
            with self.server.feeds.subscribe(int(match[1]), match[2] == "hd") as feed:
                if feed is None:
                    return self.reply(503)
                seq, data = feed.receive(0)
                if data is None:
                    return self.reply(502)
                self.connection.settimeout(4)
                self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.begin(200, "application/octet-stream")
                while data:
                    self.wfile.write(data)
                    seq, data = feed.receive(seq)
        except OSError:
            pass
        finally:
            self.server.viewers.release()

    def reject(self):
        self.reply(405)

    do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_HEAD = reject


class SiteServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, port, recorder, points):
        self.points = public_points(points)
        self.recorder = recorder
        self.feeds = Feeds(recorder)
        self.viewers = threading.BoundedSemaphore(200)
        super().__init__(("127.0.0.1", port), Viewer)

    def handle_error(self, request, client_address):
        # Broken CDN/proxy connections are normal when switching channels.
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config-dir", type=Path, default=Path("/etc/rentian-live"))
    parser.add_argument("--port", type=int, default=18797)
    parser.add_argument("--points", required=True, type=Path)
    parser.add_argument("--export-from", type=Path, help="Export a snapshot and exit")
    args = parser.parse_args()
    if args.export_from:
        export_points(args.export_from, args.points)
        return
    source = Recorder(args.config_dir.resolve())
    cfg = source.config()
    if not all(cfg.get(field) for field in ("host", "httpPort", "rtspPort", "username", "password")):
        raise ValueError("Invalid local recorder configuration")
    data = json.loads(args.points.read_text("utf-8"))
    with SiteServer(args.port, source, data) as server:
        print("Campus viewer listening on 127.0.0.1", server.server_port, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
