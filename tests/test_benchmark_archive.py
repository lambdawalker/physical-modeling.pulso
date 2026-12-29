"""Exercise the portable public report without audio tools or private recordings."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/pages"))
import overview


class PublicBenchmarkTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        override = patch.object(overview, "HERE", self.root)
        override.start()
        self.addCleanup(override.stop)
        self.catalog = {"Cuero": {"art": "congas"}}
        self.target = self.root / "dist/public.zip"
        self.home = self.root / "benchmark/index.html"
        self.report = self.home.parent / "cuero/index.html"
        self.media = self.report.parent / "audio"
        self.media.mkdir(parents=True)
        for name in ("pulso.css", "pulso.js", "congas.png"):
            (self.root / name).write_bytes(b"visual")
        self.home.write_text(f'<span id="edition">{overview.edition(False)}</span>')
        digest = hashlib.sha256(b"synth").hexdigest()[:12]
        self.clip = self.media / f"01-85-{digest}.mp3"
        self.clip.write_bytes(b"synth")
        payload = {
            "current": {"cases": [{"values": [{"velocity": 85}]}], "validation": {}},
            "clips": [{"85": self.clip.name}],
        }
        (self.root / "scores.json").write_text(json.dumps({"Cuero": payload}))
        self.report.write_text(
            '<script id="measurements" type="application/json">'
            + json.dumps(payload)
            + "</script>"
        )

    def test_excludes_unlisted_files_and_rejects_substituted_clip(self):
        (self.media / "reference.mp3").write_bytes(b"recorded")
        (self.media / "original.wav").write_bytes(b"recorded")
        overview.public_archive(self.root, self.catalog, self.target)
        with ZipFile(self.target) as archive:
            self.assertEqual(
                set(archive.namelist()),
                {
                    "index.html",
                    "pulso.css",
                    "pulso.js",
                    "congas.png",
                    "cuero/index.html",
                    "cuero/audio/" + self.clip.name,
                },
            )
        saved = self.target.read_bytes()
        self.clip.write_bytes(b"recorded")
        with self.assertRaisesRegex(ValueError, "Incorrect clip"):
            overview.public_archive(self.root, self.catalog, self.target)
        self.assertEqual(saved, self.target.read_bytes())

    def test_rejects_private_edition_and_mixed_report(self):
        self.report.write_text(
            self.report.read_text().replace('{"current"', '{"paired": true, "current"')
        )
        with self.assertRaisesRegex(ValueError, "public previews"):
            overview.public_archive(self.root, self.catalog, self.target)
        self.home.write_text(f'<span id="edition">{overview.edition(True)}</span>')
        with self.assertRaisesRegex(ValueError, "public benchmark"):
            overview.public_archive(self.root, self.catalog, self.target)
        self.assertFalse(self.target.exists())
