"""Read-only smoke test for the published site. No video is saved or printed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import struct
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def verify(base, all_channels):
    url = urlsplit(base)
    if url.scheme != "https" and url.hostname not in ("127.0.0.1", "localhost"):
        raise ValueError("Public deployments must use HTTPS")
    base = base.rstrip("/") + "/"
    direct = build_opener(ProxyHandler({}), NoRedirect())

    def get(path):
        return direct.open(base + path, timeout=16)

    with get("") as r:
        html = r.read(6 * 1024 * 1024)
        if b"/campus-live/" not in html or b"tour-live" not in html or b"127.0.0.1:8796" in html:
            raise ValueError("Missing same-origin camera UI")
    with get("campus-live/points") as r:
        points = json.load(r)["points"]
        if set(points) != set(map(str, range(1, 41))):
            raise ValueError("Missing camera positions")
    with get("campus-live/status") as r:
        online = json.load(r)
        up = [k for k, value in online.items() if value is True]
    print("Positions", len(points), "pending", sum(bool(p.get("pending")) for p in points.values()),
          "online", len(up), "known", len(online), flush=True)
    for route in ("session", "live/41/sd"):
        try:
            with get("campus-live/" + route):
                raise ValueError("Unexpected live route")
        except HTTPError as e:
            if e.code not in (403, 404, 405):
                raise

    def check_stream(pair):
        channel, quality = pair
        try:
            with get(f"campus-live/live/{channel}/{quality}") as r:
                if r.headers.get_content_type() != "application/octet-stream":
                    return "bad MIME type"
                checks = set()
                for _ in range(3):
                    size = struct.unpack(">I", r.read(4))[0]
                    if not 32 < size <= 5000000:
                        return "bad frame length"
                    data = r.read(size)
                    if not (len(data) == size and data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")):
                        return "bad JPEG"
                    checks.add(sha256(data).digest())
                if len(checks) < 2:
                    return "unchanged frames"
                return ""
        except Exception as e:
            return type(e).__name__

    jobs = [(i, "sd") for i in (range(1, 41) if all_channels else (1, 10, 40))] + [(1, "hd")]
    with ThreadPoolExecutor(max_workers=3) as pool:
        errors = [(key, err) for key, err in zip(jobs, pool.map(check_stream, jobs)) if err]
    print("Live streams", len(jobs) - len(errors), "/", len(jobs), "failed", errors, flush=True)
    if errors or len(up) != 40:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site")
    parser.add_argument("--all", action="store_true", help="test all 40 SD streams plus D01 HD")
    args = parser.parse_args()
    verify(args.site, args.all)
