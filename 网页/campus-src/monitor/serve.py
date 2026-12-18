"""Local-only RTSP viewer for the Rentian campus. No recordings or device changes."""
from __future__ import annotations

import argparse
from contextlib import closing
import hmac
import json
from pathlib import Path
import re
import secrets
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import urllib.request
from urllib.parse import quote
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = Path(__file__).resolve().parent
WEB = HERE.parents[1]
LOCAL = WEB.parent / ".local" / "cameras"
sys.path.insert(0, str(LOCAL / "vendor"))
sys.path.insert(0, str(HERE))
from recorder import CHANNELS, DirectOnly, Recorder

TOKEN = secrets.token_urlsafe(32)
TOUR_TOKEN = secrets.token_urlsafe(32)
TOUR_ORIGINS = frozenset(("http://localhost:8776", "http://127.0.0.1:8776"))
TOUR_API = re.compile(r"/api/(session|status|points|live/([1-9]|[1-3][0-9]|40)/(sd|hd))")
SLOTS = threading.BoundedSemaphore(6)
DB = LOCAL / "campus-points.sqlite3"
SNAPSHOT = WEB.parent / "模型" / "摄像头点位.json"
APP_ID = "rentian-campus-live-1"


def validate_snapshot(document):
    if not isinstance(document, dict) or set(document) != {"revision", "points"}:
        raise ValueError("Invalid point snapshot")
    rev, rows = document["revision"], document["points"]
    if type(rev) is not int or not 1 <= rev < 2**63:
        raise ValueError("Invalid point revision")
    if not isinstance(rows, dict) or set(rows) != {str(i) for i in CHANNELS}:
        raise ValueError("The snapshot must contain all 40 camera positions")
    for channel, point in rows.items():
        if point is None or not valid(point):
            raise ValueError(f"Invalid point for channel {channel}")


def export_points():
    """Export one consistent read, without creating or modifying the local database."""
    with closing(sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True)) as db, db:
        db.execute("BEGIN")
        revision = db.execute("SELECT n FROM revision").fetchone()[0]
        rows = {str(i): json.loads(data) for i, data in db.execute("SELECT id, data FROM points ORDER BY id")}
    document = {"revision": revision, "points": rows}
    validate_snapshot(document)
    payload = json.dumps(document, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with tempfile.TemporaryDirectory(dir=SNAPSHOT.parent) as folder:
        temp = Path(folder) / SNAPSHOT.name
        temp.write_text(payload, encoding="utf-8", newline="\n")
        temp.replace(SNAPSHOT)
    print(f"Exported {len(rows)} camera positions (revision {revision}) to {SNAPSHOT}")


def init_db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS points (id INTEGER PRIMARY KEY, data TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS revision (n INTEGER NOT NULL)")
        db.execute("INSERT INTO revision SELECT 0 WHERE NOT EXISTS (SELECT 1 FROM revision)")
        # A later revision with no rows means the operator deliberately removed all pins.
        if db.execute("SELECT n FROM revision").fetchone()[0] or db.execute("SELECT 1 FROM points LIMIT 1").fetchone():
            return
        document = json.loads(SNAPSHOT.read_text(encoding="utf-8-sig"))
        validate_snapshot(document)
        db.executemany("INSERT INTO points (id, data) VALUES (?, ?)",
                       [(int(i), json.dumps(point)) for i, point in document["points"].items()])
        db.execute("UPDATE revision SET n=?", (document["revision"],))


def valid(point):
    if point is None:
        return True
    required = {"site", "x", "y", "name", "angle"}
    optional = {"pending", "basis", "tilt"}
    if not isinstance(point, dict) or not required <= point.keys() <= required | optional:
        return False
    if type(point.get("pending", False)) is not bool:
        return False
    basis = point.get("basis", "")
    if not isinstance(basis, str) or len(basis) > 120 or any(ord(c) < 32 for c in basis):
        return False
    # Positive angles turn clockwise from model north. Positive tilt points down.
    tilt = point.get("tilt")
    if tilt is not None and (type(tilt) is not int or not -90 <= tilt <= 90):
        return False
    site, x, y, angle, name = (point[k] for k in ("site", "x", "y", "angle", "name"))
    if not isinstance(name, str) or len(name) > 40 or any(ord(c) < 32 for c in name):
        return False
    if angle is not None and (type(angle) not in (int, float) or angle not in range(360)):
        return False
    if any(type(v) not in (int, float) or not -200 <= v <= 200 for v in (x, y)):
        return False
    if site == "yard":
        return -40 <= x <= 65 and -60 <= y <= 110
    if not isinstance(site, str) or not re.fullmatch(r"2[68]-[123]F", site):
        return False
    # Metres, positive y points north. Include entrances and the connecting bridges.
    return -6 <= x <= 34 and (-36 <= y <= 26 if site.startswith("26") else 24 <= y <= 85)


def points(edit=None):
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("BEGIN IMMEDIATE" if edit else "BEGIN")
        rev = db.execute("SELECT n FROM revision").fetchone()[0]
        if edit:
            if edit["revision"] != rev:
                return None
            i, data = edit["id"], edit["point"]
            if type(i) is not int or i not in CHANNELS or not valid(data):
                raise ValueError
            if data is None:
                db.execute("DELETE FROM points WHERE id=?", (i,))
            else:
                db.execute("INSERT OR REPLACE INTO points VALUES (?,?)", (i, json.dumps(data)))
            db.execute("UPDATE revision SET n=n+1")
            rev += 1
        return {"revision": rev, "points": {i: json.loads(s) for i, s in db.execute("SELECT * FROM points")}}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def tour_origin(self):
        origin = self.headers.get("Origin")
        if (self.headers.get("Host") == self.server.address
                and origin in TOUR_ORIGINS and TOUR_API.fullmatch(self.path)):
            return origin
        return None

    def start(self, status, mime, length=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Vary", "Origin")
        origin = self.tour_origin()
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            if self.command == "OPTIONS":
                self.send_header("Access-Control-Allow-Methods", "GET, POST" if self.path == "/api/points" else "GET")
                self.send_header("Access-Control-Allow-Headers", "X-Campus-Key, Content-Type")
                self.send_header("Access-Control-Max-Age", "600")
        # The browser uses authenticated CORS fetch, never a cross-site image.
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                         "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                         "connect-src 'self' blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        if length is not None:
            self.send_header("Content-Length", str(length))
        self.end_headers()

    def reply(self, data=b"", status=200, mime="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, ensure_ascii=False).encode()
        self.start(status, mime, len(data))
        self.wfile.write(data)

    def do_OPTIONS(self):
        method = self.headers.get("Access-Control-Request-Method")
        names = {name.strip().lower() for name in
                 self.headers.get("Access-Control-Request-Headers", "").split(",")}
        if (not self.tour_origin() or (method != "GET" and not (self.path == "/api/points" and method == "POST"))
                or "x-campus-key" not in names or names - {"x-campus-key", "content-type"}):
            return self.reply(status=403)
        return self.reply(status=204)

    def guard(self, api=True):
        if api and self.tour_origin():
            expected = "local-tour" if self.path == "/api/session" else TOUR_TOKEN
            return hmac.compare_digest(self.headers.get("X-Campus-Key", "").encode(), expected.encode())
        host = self.headers.get("Host", "")
        source = self.headers.get("Origin")
        if host != self.server.address or (source and source != "http://" + host):
            return False
        if not api:
            return True
        return (self.headers.get("Sec-Fetch-Site", "same-origin") == "same-origin"
                and hmac.compare_digest(self.headers.get("X-Campus-Key", "").encode(), TOKEN.encode()))

    def do_POST(self):
        if not self.guard() or self.path != "/api/points":
            return self.reply(status=403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size < 2048 or self.headers.get_content_type() != "application/json":
                raise ValueError
            edit = json.loads(self.rfile.read(size))
            if not isinstance(edit, dict) or type(edit.get("revision")) is not int:
                raise ValueError
            result = points(edit)
            if result is None:
                return self.reply(status=409)
            return self.reply(result)
        except (ValueError, TypeError, KeyError):
            return self.reply(status=400)
        except sqlite3.Error:
            return self.reply(status=503)

    def do_GET(self):
        if not self.guard(api=self.path.startswith("/api/")):
            return self.reply(status=403)
        if self.path == "/":
            return self.reply(self.server.html, mime="text/html; charset=utf-8")
        if self.path == "/favicon.ico":
            return self.reply(status=204)
        if self.path == "/health":
            return self.reply({"app": APP_ID})
        if self.path == "/api/session" and self.tour_origin():
            return self.reply({"key": TOUR_TOKEN})
        if self.path == "/api/status":
            try:
                return self.reply(self.server.recorder.online() if self.server.recorder else {})
            except (OSError, ValueError, KeyError):
                return self.reply({})
        if self.path == "/api/points":
            try:
                return self.reply(points())
            except (sqlite3.Error, ValueError):
                return self.reply(status=503)
        match = re.fullmatch(r"/api/live/([1-9]|[1-3][0-9]|40)/(sd|hd)", self.path)
        if match:
            return self.live(int(match[1]), match[2] == "hd")
        # No directory server. Serve only the public assets used by the campus page.
        if re.fullmatch(r"/(model/(eco|asis|s1)|floors/2[68]-[23]F)\.json|/(img/[a-z0-9-]+|layout2/aerial-both)\.jpg", self.path):
            path = WEB / self.path[1:]
            if path.is_file():
                data = path.read_bytes()
                if data.startswith(b"%TSD"):
                    return self.reply(status=503)
                return self.reply(data, mime="image/jpeg" if path.suffix == ".jpg" else "application/json")
        return self.reply(status=404)

    def live(self, channel, hd):
        if self.server.recorder is None:
            return self.reply(status=204)
        if not SLOTS.acquire(timeout=2):
            return self.reply(status=429)
        started = False
        try:
            self.connection.settimeout(3)
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            for jpg in self.server.recorder.frames(channel, hd):
                if not started:
                    self.start(200, "application/octet-stream")
                    started = True
                # Big-endian frame length followed by JPEG, never sent to disk.
                self.wfile.write(struct.pack(">I", len(jpg)) + jpg)
        except Exception:
            if not started:
                self.reply(status=502)
        finally:
            SLOTS.release()


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False
    def handle_error(self, request, client_address):
        # A channel switch normally closes the old TCP socket.
        pass


def prepare_tour():
    """The Node launcher starts or reuses the original campus page first."""
    url = "http://localhost:8776/" + quote("稔田厂区三维.html")
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}), DirectOnly())
    with direct.open(url, timeout=6) as response:
        page = response.read(4 * 1024 * 1024)
        if b"tour-live" not in page or b"cam-panel" not in page:
            raise RuntimeError("Check the local campus HTML and live integration")
    return url + "#live"


def local_recorder():
    try:
        source = Recorder(LOCAL)
        cfg = source.config()
        if all(cfg.get(k) for k in ("host", "httpPort", "rtspPort", "username", "password")):
            return source
    except (ImportError, OSError, ValueError, KeyError, TypeError):
        pass
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8796)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--tour", action="store_true", help="use the original localhost:8776 campus tour")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--test", action="store_true", help="use isolated test database")
    mode.add_argument("--export-points", action="store_true", help="update the Git snapshot from local points and exit")
    args = parser.parse_args()
    global DB
    if args.export_points:
        export_points()
        return
    if args.test:
        DB = LOCAL / "campus-test.sqlite3"
    addr = f"127.0.0.1:{args.port}"
    home = "http://" + addr + "/"
    if args.tour and (args.test or args.port != 8796):
        parser.error("--tour requires the normal live service")
    entry = prepare_tour() if args.tour else home
    try:
        server = LocalServer(("127.0.0.1", args.port), Handler)
    except OSError:
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}), DirectOnly())
        if args.open and not args.test and json.load(direct.open(home + "health", timeout=2)).get("app") == APP_ID:
            webbrowser.open(entry)
            return
        raise
    with server:
        init_db()
        server.recorder = local_recorder()
        if server.recorder is None:
            print("Point map only. Check local NVR configuration, PyAV and Pillow for live video.", flush=True)
        result = subprocess.run(["node", str(HERE / "build.mts")], cwd=WEB.parent, stdout=subprocess.PIPE,
                                check=True, timeout=100)
        if not result.stdout.startswith(b"<!doctype html>") or result.stdout.count(b"__CAMPUS_KEY__") != 1:
            raise ValueError("Campus build failed")
        server.address = addr
        server.html = result.stdout.replace(b"__CAMPUS_KEY__", TOKEN.encode())
        print("Rentian 3D / Live  " + entry + "   Ctrl+C to stop", flush=True)
        if args.open:
            webbrowser.open(entry)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
