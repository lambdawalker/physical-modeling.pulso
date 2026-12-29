"""Enforce the opt-in boundary for published recordings using fake media."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/pages"))
import listening
from scores import stage_clips


class ListeningPageTests(unittest.TestCase):
    def setUp(self):
        sandbox = tempfile.TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.out = self.root / "site"
        override = patch.object(listening, "BUNDLES", self.root)
        override.start()
        self.addCleanup(override.stop)
        self.identity = {"binary": "release", "protocol": "strokes", "validation": {}}
        self.report = {
            "current": self.identity
            | {"plugin": "Chispa", "cases": [{"values": [{"velocity": 85}]}]},
            "lab": {"previous": {"binary": "earlier"}},
        }
        self.media = {}

        def hit(stem):
            raw = stem.encode()
            suffix = hashlib.sha256(raw).hexdigest()[:12]
            name = f"{stem}-{suffix}.mp3"
            self.media[name] = raw
            return name

        self.preview = {
            "build": self.identity.copy(),
            "clips": [{"85": hit("compare-01-85")}],
            "solos": [
                {"85": {"vst": hit("vst-01-85"), "reference": hit("reference-01-85")}}
            ],
            "blind": {
                "previous": "earlier",
                "tracks": [
                    {"85": [hit("trial-01-85-" + who) for who in ("a", "b", "ref")]}
                ],
            },
        }

    def bundle(self):
        with ZipFile(self.root / "chispa.zip", "w") as archive:
            archive.writestr("index.json", json.dumps(self.preview))
            for name, data in self.media.items():
                archive.writestr(name, data)

    def test_explicit_listening_build_with_matching_source_and_build(self):
        self.bundle()
        data = listening.listening_page(self.report, self.out)
        self.assertTrue(data["paired"])
        self.assertEqual({f.name for f in self.out.iterdir()}, self.media.keys())
        self.assertNotIn("paired", self.report)
        with self.assertRaises(ValueError):
            stage_clips(data, self.out)

    def test_refuse_unreviewed_build_or_incorrect_file(self):
        for key in self.identity:
            with self.subTest(key=key):
                self.preview["build"][key] = "other"
                self.bundle()
                with self.assertRaisesRegex(ValueError, "build mismatch"):
                    listening.listening_page(self.report, self.out)
                self.preview["build"][key] = self.identity[key]
        self.media[self.preview["solos"][0]["85"]["reference"]] = b"other"
        self.bundle()
        with self.assertRaisesRegex(ValueError, "Incorrect clip"):
            listening.listening_page(self.report, self.out)
        self.assertFalse(self.out.exists())

    def test_exclude_unlisted_clips_source_files_and_unsafe_paths(self):
        for name in ("raw.wav", "../take.mp3", "extra.mp3"):
            with self.subTest(name=name):
                self.media[name] = b"private"
                self.bundle()
                with self.assertRaisesRegex(
                    ValueError, "Unexpected listening|Unlisted listening"
                ):
                    listening.listening_page(self.report, self.out)
                self.assertFalse(self.out.exists())
                del self.media[name]
