"""Static model release tests. No point database, network or service configuration."""

import gzip
import json
import struct
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import package_site


class StaticSiteTest(unittest.TestCase):
    def models(self, missing=False, ceiling=False):
        assets = {}
        versions = []
        for k in ("26-1F", "26-2F", "26-3F", "28-1F", "28-2F", "28-3F"):
            props = []
            if k == "26-1F":
                props = [{"layer": "top"}, {"layer": "beams"}]
                if ceiling:
                    props.append({"layer": "ceiling"})
            if k == "26-2F":
                props = [{"layer": "proposal", "code": f"GC-{j:02}"} for j in range(1, 3 if missing else 4)]
            data = json.dumps({"nodes": [{"extras": p} for p in props]}).encode()
            data += b" " * (-len(data) % 4)
            blob = struct.pack("<4sIII4s", b"glTF", 2, len(data) + 20, len(data), b"JSON") + data
            assets[f"www/data/floors-{k}.json.bin"] = gzip.compress(blob)
            versions.append(sha256(blob).hexdigest()[:16])
        return assets, " ".join(versions)

    def test_hash_and_model_revision(self):
        files, text = self.models()
        package_site.check_floors(files, text)
        for bad in [self.models(missing=True), self.models(ceiling=True), (files, "outdated page")]:
            with self.assertRaises(ValueError):
                package_site.check_floors(*bad)

    def test_static_archive_omits_service_and_database(self):
        files = {"www/index.html": b"test", "www/data/a.bin": b"sample"}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "static.zip"
            with (
                patch.object(package_site, "site_files", return_value=dict(files)),
                patch.object(package_site, "add_service") as service,
            ):
                package_site.package(Path(tmp), None, out)
                service.assert_not_called()
            with ZipFile(out) as z:
                self.assertEqual(set(z.namelist()), set(files) | {"SHA256SUMS"})
                for key, data in files.items():
                    self.assertIn(sha256(data).hexdigest(), z.read("SHA256SUMS").decode())


if __name__ == "__main__":
    unittest.main()
