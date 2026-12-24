"""Package a --site-monitor build, without any per-recorder configuration."""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent

ASSET = re.compile(r"(?:data/[a-z0-9_.-]+\.(?:bin|jpg)|(?:img|layout2)/[a-z0-9_.-]+\.jpg)", re.I)

# /en/ and /zh/ are the links other sites use to open one language. Each hands over to the home page
# with #en or #zh, which is what the home page reads to set the language and remember it.
LANGUAGES = {"en": ("en", "Rentian site in 3D"), "zh": ("zh-CN", "稔田厂区三维")}
ENTRY = (
    '<!doctype html><html lang="{tag}"><head><meta charset="utf-8"><title>{title}</title>'
    '<meta name="robots" content="noindex">'
    "<script>location.replace('../'+location.search+'#{lang}')</script></head>"
    '<body><a href="../#{lang}">{title}</a></body></html>\n'
)


def language_entries():
    return {
        f"www/{lang}/index.html": ENTRY.format(lang=lang, tag=tag, title=title).encode()
        for lang, (tag, title) in LANGUAGES.items()
    }


def site_files(site):
    """Only the files that already belong in the public web root."""
    site = site.resolve(strict=True)
    if (site / "index.html").is_symlink():
        raise ValueError("Expected a generated static page")
    page = (site / "index.html").read_bytes()
    text = page.decode("utf-8")
    if (
        not text.startswith("<!doctype html>")
        or "tour-live" not in text
        or "/campus-live/" not in text
        or any(
            token in text
            for token in (
                "127.0.0.1:8796",
                "localhost:8776",
                "__CAMPUS_KEY__",
                "rtsp://",
                "X-Campus-Key",
                "nvr.json",
            )
        )
    ):
        raise RuntimeError("Expected the read-only --site-monitor build")
    files = {"www/index.html": page}
    for folder in ("data", "img", "layout2"):
        for path in sorted((site / folder).iterdir()):
            name = path.relative_to(site).as_posix()
            if not ASSET.fullmatch(name) or path.resolve() != path or not path.is_file():
                raise RuntimeError("Unexpected asset " + name)
            data = path.read_bytes()
            if not data.startswith(b"\xff\xd8\xff" if name.endswith(".jpg") else b"\x1f\x8b\x08"):
                raise RuntimeError("Unreadable asset " + name)
            files["www/" + name] = data
    if len(files) < 61:
        raise ValueError("Missing model assets")
    if 'name="rentian-revision" content="20261221-05-review"' in text:
        check_floors(files, text)
    if "rt-lang-pick" not in text:
        raise RuntimeError("Expected the bilingual home page: /en/ and /zh/ rely on its #en and #zh links")
    files.update(language_entries())
    return files


def check_floors(files, text):
    # Check the GLB bytes behind the cache keys, including the actual first-floor soffit.
    for building in (26, 28):
        for floor in (1, 2, 3):
            key = f"{building}-{floor}F"
            blob = gzip.decompress(files[f"www/data/floors-{key}.json.bin"])
            digest = sha256(blob).hexdigest()[:16]
            if blob[:4] != b"glTF" or len(blob) != int.from_bytes(blob[8:12], "little") or digest not in text:
                raise ValueError("Unexpected model version: " + key)
            doc = json.loads(blob[20 : 20 + int.from_bytes(blob[12:16], "little")])
            props = [n.get("extras", {}) for n in doc["nodes"]]
            if key == "26-2F":
                ids = sorted(p.get("code", "") for p in props if p.get("layer") == "proposal")
                if ids != ["GC-01", "GC-02", "GC-03"]:
                    raise ValueError("Sewing windows are missing from GLB")
            if key == "26-1F":
                layers = {p.get("layer") for p in props}
                if "ceiling" in layers or not {"beams", "top"} <= layers:
                    raise ValueError("Expected exposed beams without a suspended ceiling")


def package(site, db, dest):
    files = site_files(site)
    if db is not None:
        add_service(files, db)
    archive_files(files, dest)


def add_service(files, db):
    sys.path.insert(0, str(HERE.parent))
    from site_server import export_points

    with TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "points.json"
        export_points(db, snapshot)
        points = snapshot.read_bytes()
        if set(json.loads(points)["points"]) != set(map(str, range(1, 41))):
            raise ValueError("Incomplete camera map")
        files["service/points.json"] = points
    for name in ("site_server.py", "recorder.py"):
        files["service/" + name] = (HERE.parent / name).read_bytes()
    for name in (
        "rentian-live.service",
        "rentian-live.nginx.conf",
        "requirements.txt",
        "README.md",
        "verify.py",
    ):
        files[name] = (HERE / name).read_bytes()


def archive_files(files, dest):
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
    parser.add_argument(
        "--static-only", action="store_true", help="Only www/ and SHA256SUMS, without point or server data"
    )
    parser.add_argument("db", type=Path, nargs="?")
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if args.static_only != (args.db is None):
        parser.error("Provide a point database for a full package, or omit it with --static-only")
    package(args.site, args.db, args.archive)
