"""Regression tests for a clean checkout, with no recorder or local database."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import serve


class CameraPointsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        self.expected = json.loads(serve.SNAPSHOT.read_text(encoding="utf-8-sig"))
        self.snapshot = root / "points.json"
        self.snapshot.write_text(json.dumps(self.expected), encoding="utf-8")
        self.db = root / "new" / "points.sqlite3"
        override = patch.multiple(serve, DB=self.db, SNAPSHOT=self.snapshot, LOCAL=root)
        override.start()
        self.addCleanup(override.stop)

    def test_first_launch_without_video_and_export(self):
        self.assertIsNone(serve.local_recorder())
        serve.init_db()
        self.assertEqual(json.loads(json.dumps(serve.points())), self.expected)
        self.assertEqual(set(serve.points()["points"]), set(range(1, 41)))
        serve.export_points()
        self.assertEqual(json.loads(self.snapshot.read_text(encoding="utf-8")), self.expected)

    def test_old_empty_db_then_local_edits(self):
        self.db.parent.mkdir()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("CREATE TABLE points (id INTEGER PRIMARY KEY, data TEXT)")
            db.execute("CREATE TABLE revision (n INTEGER NOT NULL)")
            db.execute("INSERT INTO revision VALUES (0)")
        serve.init_db()
        first = serve.points()
        changed = dict(first["points"][1], name="本机校准")
        edit = {"revision": first["revision"], "id": 1, "point": changed}
        result = serve.points(edit)
        self.assertIsNone(serve.points(edit))  # A stale tab must not overwrite this edit.
        serve.init_db()
        self.assertEqual(serve.points(), result)
        serve.export_points()
        self.assertEqual(json.loads(self.snapshot.read_text("utf-8"))["points"]["1"], changed)
        before = self.snapshot.read_bytes()
        result = serve.points({"revision": result["revision"], "id": 2, "point": None})
        serve.init_db()
        self.assertEqual(serve.points(), result)
        with self.assertRaises(ValueError):
            serve.export_points()
        self.assertEqual(self.snapshot.read_bytes(), before)

    def test_do_not_restore_deliberately_cleared_points(self):
        serve.init_db()
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("DELETE FROM points")
            db.execute("UPDATE revision SET n=n+40")
        serve.init_db()
        self.assertEqual(serve.points()["points"], {})

    def test_invalid_snapshot_can_be_corrected_without_partial_import(self):
        original = self.snapshot.read_bytes()
        self.expected["points"]["40"]["x"] = 999
        self.snapshot.write_text(json.dumps(self.expected), encoding="utf-8")
        with self.assertRaises(ValueError):
            serve.init_db()
        self.snapshot.write_bytes(original)
        serve.init_db()
        self.assertEqual(json.loads(json.dumps(serve.points())), json.loads(original))


if __name__ == "__main__":
    unittest.main()
