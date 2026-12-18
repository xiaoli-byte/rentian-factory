"""Read-only recorder access for the desktop and same-origin website."""
from __future__ import annotations

import io
import json
from pathlib import Path
import threading
import time
import urllib.error
import urllib.request
from urllib.parse import quote
import xml.etree.ElementTree as ET

CHANNELS = range(1, 41)


class DirectOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Recorder:
    def __init__(self, directory: Path):
        # Browsing the model and exporting points require neither video package.
        import av
        from PIL import Image  # Required by VideoFrame.to_image().
        # libavformat diagnostics can contain an authenticated URL. Never forward them.
        av.logging.set_level(av.logging.PANIC)
        self.av = av
        self.directory = directory
        self.lock = threading.Lock()
        self.status = (0., {})

    def config(self):
        data = json.loads((self.directory / "nvr.json").read_text(encoding="utf-8-sig"))
        data["password"] = (self.directory / data["passwordFile"]).read_text(encoding="utf-8").strip()
        return data

    def online(self):
        with self.lock:
            if time.monotonic() - self.status[0] < 6 and self.status[0]:
                return self.status[1]
            cfg = self.config()
            base = f"http://{cfg['host']}:{int(cfg['httpPort'])}/"
            pm = urllib.request.HTTPPasswordMgrWithDefaultRealm()
            pm.add_password(None, base, cfg["username"], cfg["password"])
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), DirectOnly(),
                                                 urllib.request.HTTPDigestAuthHandler(pm))
            try:
                with opener.open(base + "ISAPI/ContentMgmt/InputProxy/channels/status", timeout=4) as r:
                    root = ET.fromstring(r.read(1024 * 1024))
                result = {}
                for item in root.findall(".//{*}InputProxyChannelStatus"):
                    channel = int(item.findtext("{*}id", "0"))
                    flag = item.findtext("{*}online")
                    if channel in CHANNELS and flag in ("true", "false"):
                        result[channel] = flag == "true"
            except (OSError, ValueError, ET.ParseError, urllib.error.URLError):
                result = {}
            self.status = (time.monotonic(), result)
            return result

    def frames(self, channel, hd):
        if type(channel) is not int or channel not in CHANNELS:
            raise ValueError("Unknown channel")
        cfg = self.config()
        user = quote(cfg["username"], safe="")
        password = quote(cfg["password"], safe="")
        track = channel * 100 + (1 if hd else 2)
        url = f"rtsp://{user}:{password}@{cfg['host']}:{int(cfg['rtspPort'])}/Streaming/Channels/{track}"
        opts = {"rtsp_transport": "tcp", "analyzeduration": "450000", "probesize": "350000"}
        with self.av.open(url, options=opts, timeout=(7., 5.)) as container:
            video = container.streams.video[0]
            video.thread_count = 4 if hd else 2
            deadline = 0.
            for frame in container.decode(video):
                now = time.monotonic()
                if now < deadline:
                    continue
                deadline = now + (0.115 if hd else 0.074)
                width = min(frame.width, 1920 if hd else 800)
                height = round(width * frame.height / frame.width)
                image = frame.reformat(width=width, height=height, format="rgb24").to_image()
                buf = io.BytesIO()
                image.save(buf, "JPEG", quality=84 if hd else 81)
                yield buf.getvalue()
