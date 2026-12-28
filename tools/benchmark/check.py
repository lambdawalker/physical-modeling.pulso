"""Offline checks. Run with the same interpreter as bench.py."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bench
import numpy as np
import summary
import limit


def signal(frequency=880, delay=0, stretch=1):
    sample = np.arange(96000) - 4800 - delay * 48
    seconds = np.maximum(sample, 0) / 48000
    mono = np.sin(2 * np.pi * frequency * seconds) * np.exp(-seconds * 25 / stretch)
    return np.column_stack([mono, -mono])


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
        case = dict(preset="pair", source=48, note=48, parameters={}, verified=True,
                    gesture="low", reference="open", distance=0.1,
                    values=[dict(velocity=43, distance=0.05), dict(velocity=85, distance=0.15)])
        run = dict(plugin="Dueto", revision="test", protocol="fixed",
                   verified={"distance": 0.1}, cases=[case])
        with TemporaryDirectory() as tmp, patch.object(limit, "measurements", return_value={"current": run}):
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
