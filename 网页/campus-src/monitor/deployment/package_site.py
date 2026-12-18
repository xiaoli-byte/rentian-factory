"""Package a --site-monitor build, without any per-recorder configuration."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from site_server import export_points

ASSET = re.compile(r"(?:data/[a-z0-9_.-]+\.(?:bin|jpg)|(?:img|layout2)/[a-z0-9_.-]+\.jpg)", re.I)


def package(site, db, dest):
    site = site.resolve(strict=True)
    page = (site / "index.html").read_bytes()
    text = page.decode("utf-8")
    if (not text.startswith("<!doctype html>") or "tour-live" not in text or "/campus-live/" not in text or
            any(token in text for token in ("127.0.0.1:8796", "localhost:8776", "__CAMPUS_KEY__",
                                            "rtsp://", "X-Campus-Key", "nvr.json"))):
        raise RuntimeError("Expected the read-only --site-monitor build")
    files = {"www/index.html": page}
    for folder in ("data", "img", "layout2"):
        for path in sorted((site / folder).iterdir()):
            name = path.relative_to(site).as_posix()
            if not ASSET.fullmatch(name) or path.resolve().parent.parent != site or not path.is_file():
                raise RuntimeError("Unexpected asset " + name)
            data = path.read_bytes()
            if not data.startswith(b"\xff\xd8\xff" if name.endswith(".jpg") else b"\x1f\x8b\x08"):
                raise RuntimeError("Unreadable asset " + name)
            files["www/" + name] = data
    if len(files) < 61:
        raise ValueError("Missing model assets")
    with TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "points.json"
        export_points(db, snapshot)
        points = snapshot.read_bytes()
        if set(json.loads(points)["points"]) != set(map(str, range(1, 41))):
            raise ValueError("Incomplete camera map")
        files["service/points.json"] = points
    for name in ("site_server.py", "recorder.py"):
        files["service/" + name] = (HERE.parent / name).read_bytes()
    for name in ("rentian-live.service", "rentian-live.nginx.conf", "requirements.txt", "README.md", "verify.py"):
        files[name] = (HERE / name).read_bytes()
    for name, body in files.items():
        if not body or body.startswith(b"%TSD"):
            raise ValueError("Check document access for " + name)
        if not name.startswith("www/") or name.endswith(".html"):
            body.decode("utf8")
    checksums = "".join(f"{sha256(body).hexdigest()}  {name}\n" for name, body in sorted(files.items()))
    files["SHA256SUMS"] = checksums.encode()
    with ZipFile(dest, "x", ZIP_DEFLATED, compresslevel=4) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    with ZipFile(dest) as archive:
        if archive.testzip() is not None or set(archive.namelist()) != set(files):
            raise RuntimeError("Archive self-test failed")
    print("Files:", len(files), "SHA-256:", sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    parser.add_argument("db", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    package(args.site, args.db, args.archive)
