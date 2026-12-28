"""Offline checks. Run with the same interpreter as bench.py."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import acoustics
import bench
import limit
import numpy as np
import summary


def signal(frequency=880, delay=0, stretch=1):
    sample = np.arange(96000) - 4800 - delay * 48
    seconds = np.maximum(sample, 0) / 48000
    mono = np.sin(2 * np.pi * frequency * seconds) * np.exp(-seconds * 25 / stretch)
    return np.column_stack([mono, -mono])


class AcousticDetail(unittest.TestCase):
    def hit(self, x):
        return acoustics.extract(x, bench.features(x)["onset"])

    def test_gain_stereo_and_alignment(self):
        a = self.hit(signal())
        mono = signal(delay=17) / 4
        mono[:, 1] *= -1
        b = self.hit(mono)
        report = acoustics.compare([a] * 3, [b] * 3)
        for k in acoustics.GAPS:
            self.assertAlmostEqual(report[k], 0)
        self.assertAlmostEqual(report["ref_side"], 1)
        self.assertAlmostEqual(report["side"], 0)
        self.assertAlmostEqual(report["ref_correlation"], -1)
        self.assertAlmostEqual(report["correlation"], 1)
        mono[:, 1] *= 2
        self.assertAlmostEqual(self.hit(mono)["balance"], 6.0206, places=3)

    def test_modes_decay_and_spread(self):
        a, b, c = [self.hit(x) for x in (signal(), signal(1760), signal(stretch=2))]
        self.assertAlmostEqual(a["dominant"], 880, delta=2)
        self.assertAlmostEqual(a["loss"], 20 * 25 * 0.08 / np.log(10), delta=0.15)
        scores = acoustics.compare([a, b, c], [a] * 3)
        self.assertGreater(scores["variation"], 0.1)
        self.assertGreater(acoustics.compare([a] * 3, [c] * 3)["loss_db"], 8)
        self.assertGreater(acoustics.compare([a] * 3, [b] * 3)["mode_hz"], 860)

    def test_reordered_bands_and_impact(self):
        # Same bursts in opposite order. The time-integrated spectra agree.
        x, y = signal(), signal(2200)
        a, b = np.zeros_like(x), np.zeros_like(x)
        for k, start in enumerate((4800, 24000)):
            a[start : start + 4800] = (x, y)[k][4800:9600]
            b[start : start + 4800] = (y, x)[k][4800:9600]
        first, second = self.hit(a), self.hit(b)
        for key in ("evolution", "auditory", "attack"):
            self.assertGreater(acoustics.gap(first[key], second[key]), 0.4)
        b[:14400] = a[:14400]
        self.assertEqual(acoustics.gap(first["attack"], self.hit(b)["attack"]), 0)

    def test_radar_axes(self):
        a, b = self.hit(signal()), self.hit(signal(1760))
        acoustic = acoustics.compare([a] * 3, [b] * 3)
        self.assertAlmostEqual(acoustic["relative_peak"], 0.5, delta=0.005)
        rows = [
            {
                "spectrum": 0.2,
                "envelope": 0.1,
                "acoustic": acoustic,
                "db": v,
                "ref_db": v + gain,
            }
            for v, gain in [(-30, 27), (-18, 9), (-10, 0)]
        ]
        acoustics.profiles(rows)
        for row in rows:
            axes = row["radar"]
            self.assertEqual(len(axes), 9)
            self.assertTrue(all(0 <= val <= 1 for val in axes.values()))
            self.assertAlmostEqual(axes["dynamics"], 0.75)
            self.assertNotIn("side", axes)
        acoustic.update(relative_peak=None, loss_db=None)
        acoustics.profiles(rows)
        self.assertIsNone(rows[0]["radar"]["peaks"])
        self.assertIsNone(rows[0]["radar"]["decay"])

    def test_separate_validation_inventory(self):
        with (
            TemporaryDirectory() as tmp,
            patch.object(bench, "TAKES", [1]),
            patch.object(bench, "VELOCITIES", [85]),
            patch.object(bench, "wav", return_value=signal()),
        ):
            folder = Path(tmp)
            p = folder / "private/session/a_60_85_1.wav"
            p.parent.mkdir(parents=True)
            cases = [{"preset": "a", "source": 60}]
            p.write_bytes(b"old")
            hashes = {"original": bench.digest(b"old")}
            with self.assertRaisesRegex(ValueError, "Reused"):
                bench.checks(folder, cases, hashes, None)
            p.write_bytes(b"fresh")
            _, inventory = bench.checks(folder, cases, hashes, None)["session"]
            (folder / "session.json").write_text(json.dumps(inventory))
            p.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed"):
                bench.checks(folder, cases, hashes, None)


class Metrics(unittest.TestCase):
    def test_phase_gain_onset(self):
        a = bench.features(signal())
        b = bench.features(signal(delay=12) / 2)
        self.assertAlmostEqual(b["db"] - a["db"], -6.0206, places=3)
        self.assertEqual(b["onset"] - a["onset"], 12)
        for key in ("spectrum", "envelope"):
            self.assertAlmostEqual(bench.hellinger(a[key], b[key]), 0)

    def test_regressions(self):
        a = bench.features(signal())
        b = bench.features(signal(1760, stretch=3))
        self.assertGreater(bench.hellinger(a["spectrum"], b["spectrum"]), 0.75)
        self.assertGreater(bench.hellinger(a["envelope"], b["envelope"]), 0.25)
        rows = [
            {"spectrum": 0, "envelope": 0, "db": v, "ref_db": v - 8}
            for v in (-36, -24, -12)
        ]
        self.assertEqual(bench.score(rows)["distance"], 0)
        rows[0]["db"] += 9
        self.assertAlmostEqual(bench.score(rows)["distance"], 0.025)

    def test_unusable_audio(self):
        for audio in (np.zeros((96000, 2)), signal(delay=510), signal()[800:]):
            with self.assertRaises(ValueError):
                bench.features(audio)
        for value in [np.inf, 1.0]:
            a = signal()
            a[102] = value
            with self.assertRaises(ValueError):
                bench.features(a)

    def test_checksum(self):
        case = {"preset": "shaker", "source": 36}
        with (
            TemporaryDirectory() as tmp,
            patch.object(bench, "VELOCITIES", [43]),
            patch.object(bench, "TAKES", [1]),
        ):
            repo = Path(tmp)
            path = repo / "benchmark/private/shaker_36_43_1.wav"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"changed")
            (repo / "benchmark/references.json").write_text(
                json.dumps({path.name: bench.digest(b"original")})
            )
            with self.assertRaisesRegex(ValueError, "checksum"):
                bench.acquire(repo, [case], None)

    def test_velocity_limit(self):
        case = {
            "preset": "pair",
            "source": 48,
            "note": 48,
            "parameters": {},
            "verified": True,
            "gesture": "low",
            "reference": "open",
            "distance": 0.1,
            "values": [
                {"velocity": 43, "distance": 0.05},
                {"velocity": 85, "distance": 0.15},
            ],
        }
        run = {
            "plugin": "Dueto",
            "revision": "test",
            "protocol": "fixed",
            "verified": {"distance": 0.1},
            "cases": [case],
        }
        with (
            TemporaryDirectory() as tmp,
            patch.object(limit, "measurements", return_value={"current": run}),
        ):
            folder = Path(tmp)
            (folder / "baseline.json").write_text(json.dumps(run))
            (folder / "index.html").touch()
            self.assertEqual(limit.check(folder, 0.15), [])
            errors = limit.check(folder, 0.13)
            self.assertEqual(len(errors), 1)
            self.assertIn("85", errors[0])
            case["values"].pop()
            with self.assertRaisesRegex(ValueError, "coverage"):
                limit.check(folder, 0.13)

    def test_regression_survives_averaging(self):
        base = {"plugin": "x", "protocol": "a", "verified": {"distance": 0.4}}
        case = {
            "preset": "x",
            "source": 36,
            "note": 36,
            "parameters": {},
            "verified": True,
        }
        base["cases"] = [dict(**case, distance=0.4) for _ in range(2)]
        trial = dict(base, cases=[dict(**case, distance=x) for x in (0.35, 0.45)])
        ((_, delta, cases),) = summary.compare(base, trial)
        self.assertAlmostEqual(delta, 0)
        self.assertGreater(max(x[0] for x in cases), 0.04)
        trial["protocol"] = "different"
        with self.assertRaises(ValueError):
            list(summary.compare(base, trial))


if __name__ == "__main__":
    unittest.main()
