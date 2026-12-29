"""Offline checks. Run with the same interpreter as bench.py."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import acoustics
import bench
import evidence
import lab
import limit
import listen
import numpy as np
import performance
import probes
import report
import summary
from pages.scores import stage_clips, track_key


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


class DiagnosticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.low = [probes.hit(signal(), track=True)] * 3
        cls.high = [probes.hit(signal(1760, stretch=2), track=True)] * 3

    def test_signed_map_time_major_alignment_and_silence_gate(self):
        grid = evidence.difference_map(self.low, self.low)["grid"]
        self.assertEqual(set(grid), {".", evidence.CODES[31]})
        self.assertEqual(
            len(grid), (len(evidence.TIME_EDGES) - 1) * len(evidence.BAND_CENTERS)
        )
        forward = evidence.difference_map(self.low, self.high)
        reverse = evidence.difference_map(self.high, self.low)
        self.assertEqual(forward["peak"], reverse["peak"])
        self.assertAlmostEqual(forward["db"], -reverse["db"])
        a = np.array([evidence.CODES.index(c) for c in forward["grid"]])
        b = np.array([evidence.CODES.index(c) for c in reverse["grid"]])
        self.assertTrue(np.all(a + b == np.where(a > 0, 62, 0)))
        frame = a.reshape(-1, len(evidence.BAND_CENTERS))[1]
        low = np.abs(evidence.BAND_CENTERS - 880).argmin()
        high = np.abs(evidence.BAND_CENTERS - 1760).argmin()
        self.assertLess(frame[low], 31)
        self.assertGreater(frame[high], 31)

    def test_frequency_drift_decay_and_unmatched_modes(self):
        paths = self.low[0][1]["paths"]
        (tone,) = evidence.consensus([paths, paths, []])
        self.assertEqual(tone["takes"], 2)
        self.assertAlmostEqual(tone["points"][0][0], 880, delta=0.5)
        self.assertAlmostEqual(tone["points"][4][1], -17.37, delta=0.2)
        self.assertIsNone(tone["points"][-1])
        self.assertEqual(evidence.consensus([paths + paths, [], []]), [])
        # Two nearby targets cannot both claim the same measured resonance.
        refs = [{"hz": 872}, {"hz": 880}]
        peaks = [{"hz": 879}, {"hz": 1760}]
        self.assertEqual(
            evidence.match_modes(refs, peaks),
            [
                [refs[0], None],
                [refs[1], peaks[0]],
                [None, peaks[1]],
            ],
        )
        self.assertEqual(evidence.match_modes([], []), [])
        time = np.maximum(np.arange(96000) - 4800, 0) / 48000
        y = np.sin(2 * np.pi * (880 + 22 * time) * time) * np.exp(-15 * time)
        path = probes.hit(np.column_stack([y, y]), track=True)[1]["paths"][0][2]
        self.assertAlmostEqual(path[6][0] - path[0][0], 44 * 0.15, delta=0.5)

    def test_bootstrap_reproduces_three_term_distance(self):
        # A gain difference only at the quiet velocity exercises dynamics.
        quiet = [probes.hit(signal() / 2)] * 3
        ref = [self.low] * 3
        synth = [quiet, self.high, self.low]
        point, rows = probes.measures(ref, synth)
        interval, hits = evidence.bootstrap(ref, synth)
        self.assertEqual(interval, [round(point["distance"], 5)] * 2)
        for hit, row in zip(hits, rows, strict=True):
            self.assertEqual(hit, [round(row["distance"], 5)] * 2)
        a = evidence.replicates(ref, synth)
        b = evidence.replicates(ref, ref)
        self.assertLess(evidence.paired_change(a, b)[1], 0)
        self.assertEqual(evidence.paired_change(a, a), [0, 0])
        with self.assertRaises(ValueError):
            evidence.paired_change(a, a[1:])

    def test_pair_indices_are_repeatable_with_take_variation(self):
        mixed = [self.high[:1] + self.low[:2]] * 3
        first = evidence.replicates(mixed, [self.high] * 3)
        again = evidence.replicates(mixed, [self.high] * 3)
        self.assertGreater(np.ptp(first), 0)
        self.assertEqual(evidence.paired_change(first, again), [0, 0])

    def test_conflict_requires_two_velocities_on_same_settings(self):
        references = [
            [self.low] * 3,
            [self.high, self.low, self.low],
            [self.high, self.high, self.low],
        ]
        a, b, c = evidence.conflicts([4, 7, 9], references)
        self.assertFalse(a[0]["conflict"])
        self.assertTrue(a[1]["conflict"])
        self.assertEqual(c[0]["peer"], 4)
        self.assertEqual(c[0]["excess"], a[1]["excess"])
        self.assertFalse(b[1]["conflict"])
        self.assertEqual(
            lab.groups(
                [
                    {"note": 42, "parameters": {"kit": 3}},
                    {"note": 44, "parameters": {"kit": 3}},
                    {"note": 42, "parameters": {"kit": 2}},
                    {"note": 42, "parameters": {"kit": 3}},
                ]
            ),
            [[0, 3], [1], [2]],
        )

    def test_prioritize_safe_changes_and_flag_repeated_sources(self):
        def trial(value, change):
            return {
                "control": "Tuning",
                "to": value,
                "delta": change,
                "interval": [change - 0.001, change + 0.001],
                "velocity": [change] * 3,
            }

        def case(kit, unique):
            return {
                "verified": True,
                "parameters": {"kit": kit},
                "values": [{"unique_reference_files": unique}],
            }

        tests = [
            {"peers": [], "trials": [trial(101, -0.05), trial(99, -0.02)]},
            {"peers": [], "trials": [trial(101, 0.009), trial(99, 0.002)]},
            {"peers": [], "trials": [trial(99, 0.1)]},
        ]
        lab.next_steps([case(1, 3), case(1, 2), case(2, 3)], tests)
        self.assertEqual(tests[0]["best"], 1)
        self.assertEqual(tests[0]["trials"][0]["risks"], [1])
        self.assertEqual(tests[0]["trials"][1]["sharedDelta"], -0.009)
        self.assertEqual(tests[0]["evidence"], "Consistent")
        self.assertIsNone(tests[1]["best"])
        self.assertEqual(tests[1]["evidence"], "Repeated source")

    def test_transition_replay_detects_variation_and_a_real_drop(self):
        # The sequential sweep flags both steps. Matching the strike order
        # reveals a gain increase on the first one and a drop on the second.
        levels = {43: 0.5, 51: 0.75, 59: 0.25}
        sweep = [
            {"velocity": v, "level": -10 - i * 2, "brightness": 880, "count": 3}
            for i, v in enumerate(levels)
        ]
        wave = signal()

        class Processor:
            def play(self, note, velocity):
                return wave * levels[velocity]

        from contextlib import nullcontext

        with (
            patch.object(
                probes, "configured", side_effect=lambda *args: nullcontext(Processor())
            ) as setup,
            patch.object(probes, "MATCHED_HITS", 3),
        ):
            up, down = probes.check_transitions(None, None, {"note": 60}, sweep)
            self.assertEqual(setup.call_count, 3)
            self.assertEqual(up["quieter"], 0)
            self.assertEqual(down["quieter"], 3)
            self.assertGreater(up["db"], 0)
            self.assertLess(down["db"], -1)
            self.assertEqual(down["octaves"], 0)

    def test_cpu_units_routing_and_stop(self):
        ns = performance.FRAMES * 1e9 / performance.RATE
        stats = performance.cpu_stats(
            [np.array([v, v]) * ns for v in (0.01, 0.02, 0.9)]
        )
        self.assertEqual(stats["mean"], 2.0)
        self.assertEqual(stats["p95"], 2.0)
        self.assertEqual(performance.routing("Cuero", 60), (48, -1))
        self.assertEqual(performance.routing("Foundry", 62), (60, 64))
        self.assertIsNone(performance.relative(np.ones(4), np.zeros(4)))
        self.assertEqual(performance.relative(np.ones(4) * 0.1, np.ones(4)), -20.0)
        self.assertEqual(len(probes.SWEEP), 16)
        self.assertTrue({1, 43, 85, 113, 127}.issubset(probes.SWEEP))
        self.assertEqual(probes.REPEATS, 30)


class ListeningAndReplayTests(unittest.TestCase):
    def test_blind_gain_delay_and_duration(self):
        signals = [signal() / 2, signal(delay=17) / 8, signal(1270, stretch=2)]
        a, b, reference = listen.trial_audio(signals)
        np.testing.assert_allclose(a, b, atol=1e-7)
        self.assertEqual(a.shape, reference.shape)
        self.assertLessEqual(np.max(np.abs([a, b, reference])), 0.80001)
        self.assertAlmostEqual(
            float(np.linalg.norm(a) / np.linalg.norm(reference)), 1, places=5
        )
        self.assertTrue(np.all(a[:1920] == 0))

    def test_decoded_level_correction_and_silence(self):
        samples = signal() / 2
        audio = samples.astype("<f4")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "trial.mp3"

            def encode(destination, data, quality):
                self.assertEqual(destination, path)
                destination.write_bytes((data * 0.985).astype("<f4").tobytes())

            def decode(source):
                return np.frombuffer(source.read_bytes(), "<f4").reshape(audio.shape)

            with (
                patch.object(listen, "encode", encode),
                patch.object(listen, "decode", decode),
            ):
                listen.matched_encode(path, audio)
                np.testing.assert_allclose(decode(path), audio, atol=1e-6)
                with self.assertRaisesRegex(ValueError, "Empty blind trial"):
                    listen.matched_encode(path, np.zeros_like(audio))

    def test_quantized_blind_trial_retries_and_rejects_excess_error(self):
        audio = np.full((1024, 2), 0.5, "<f4")
        attempts = []

        def quantized(destination, data, quality):
            attempts.append(quality)
            # A coarse quantizer can jump past the target on every correction.
            if quality != 1:
                data = audio * (1.01 if data[0, 0] >= 0.5 else 0.99)
            destination.write_bytes(data.astype("<f4").tobytes())

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "trial.mp3"

            def decode(source):
                return np.frombuffer(source.read_bytes(), "<f4").reshape(audio.shape)

            with patch.object(listen, "encode", quantized):
                with patch.object(listen, "decode", decode):
                    listen.matched_encode(path, audio)
                    self.assertIn(1, attempts)
                    np.testing.assert_array_equal(decode(path), audio)
                with (
                    patch.object(listen, "decode", return_value=audio * 0.99),
                    self.assertRaisesRegex(ValueError, "Could not match"),
                ):
                    listen.matched_encode(path, audio)

    def test_comparison_plays_both_sources_twice(self):
        a = signal()
        combined = listen.comparison([a, a / 2, a], [a / 3, a / 4])
        takes = combined.reshape(4, -1, 2)
        peaks = np.abs(takes).max(axis=(1, 2))
        np.testing.assert_allclose(peaks / peaks[0], [1, 1 / 3, 0.5, 0.25], atol=1e-6)

    def test_solo_reference_preserves_three_takes_and_their_relative_levels(self):
        a = signal()
        takes = [a / 2, a / 3, a / 4]
        hit = bench.features(takes[1])
        row = {"velocity": 85} | {
            "ref_" + k: hit[k] for k in ("db", "peak", "centroid", "tail", "onset")
        }
        clip = listen.clip(takes, row, reference=True)
        peaks = np.abs(clip.reshape(3, -1, 2)).max(axis=(1, 2))
        np.testing.assert_allclose(peaks / peaks[0], [1, 2 / 3, .5], atol=1e-6)
        with self.assertRaisesRegex(ValueError, "ref_peak"):
            listen.clip(takes, row | {"ref_peak": 0.0}, reference=True)
        combined = listen.comparison([a] * 3, takes)
        np.testing.assert_array_equal(combined, listen.comparison([a] * 3, takes[:2]))

    def test_reference_preview_checks_the_third_recording(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "private").mkdir()
            hashes = {}
            for t in bench.TAKES:
                name = f"bell_60_85_{t}.wav"
                (folder / "private" / name).write_bytes(bytes([t]))
                hashes[name] = bench.digest(bytes([t]))
            case = {"preset": "bell", "source": 60}
            with patch.object(listen, "wav", side_effect=lambda raw: raw):
                def load():
                    return list(listen.sample_takes(folder, case, "values", 85, hashes))

                self.assertEqual(load(), [bytes([t]) for t in bench.TAKES])
                (folder / "private" / name).write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "Reference digest mismatch"):
                    load()

    def test_secondary_session_keeps_separate_private_takes(self):
        self.assertEqual(track_key("values", 43, True), "43")
        self.assertEqual(track_key("check", 57, True), "57")
        self.assertEqual(track_key("session", 43, True), "session-43")
        self.assertEqual(track_key("session", 43, False), "43")

    def test_publication_boundary_and_integrity(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dest = folder / "output"

            def sound(name):
                path = folder / f"{name}-{bench.digest(name.encode())[:12]}.mp3"
                path.write_bytes(name.encode())
                return path.name

            clip = sound("01-85")
            a, b, ref = [sound("trial-01-85-" + slot) for slot in ("a", "b", "ref")]
            payload = {
                "current": {
                    "binary": "new",
                    "validation": {},
                    "cases": [{"values": [{"velocity": 85}]}],
                },
                "lab": {"previous": {"binary": "old"}},
                "clips": [{"85": clip}],
                "blind": {"previous": "old", "tracks": [{"85": [a, b]}]},
            }
            old = sound("01-43")
            dest.mkdir()
            (dest / old).write_bytes((folder / old).read_bytes())
            (dest / "mine.mp3").write_bytes(b"personal")
            stage_clips(payload, folder, dest)
            self.assertEqual({p.name for p in dest.iterdir()}, {a, b, clip, "mine.mp3"})
            payload["blind"]["tracks"][0]["85"].append(ref)
            with self.assertRaises(ValueError):
                stage_clips(payload, folder)
            solo = {"vst": sound("vst-01-85"), "reference": sound("reference-01-85")}
            payload["solos"] = [{"85": solo}]
            public = {k: v for k, v in payload.items() if k != "blind"}
            with self.assertRaisesRegex(ValueError, "private"):
                stage_clips(public, folder, dest)
            self.assertFalse((dest / solo["reference"]).exists())
            payload["paired"] = True
            with self.assertRaisesRegex(ValueError, "Playback mode"):
                stage_clips(payload, folder, dest)
            self.assertFalse((dest / ref).exists())
            both = sound("compare-01-85")
            with self.assertRaisesRegex(ValueError, "Unexpected clip"):
                stage_clips({"clips": [{"85": both}], "current": payload["current"]}, folder)
            payload["clips"] = [{"85": both}]
            stage_clips(payload, folder, private=True)
            self.assertTrue(set(solo.values()) <= listen.managed_files(payload))
            with self.assertRaises(ValueError):
                stage_clips(payload | {"solos": [{"43": solo}]}, folder, private=True)
            with self.assertRaises(ValueError):
                swapped = {"vst": solo["reference"], "reference": solo["vst"]}
                stage_clips(payload | {"solos": [{"85": swapped}]}, folder, private=True)
            payload["blind"]["previous"] = "other"
            with self.assertRaisesRegex(ValueError, "revision mismatch"):
                stage_clips(payload, folder, private=True)
            payload["blind"]["previous"] = "old"
            (folder / ref).write_bytes(b"wrong file")
            with self.assertRaisesRegex(ValueError, "Incorrect clip"):
                stage_clips(payload, folder, private=True)

    def test_checkout_index_follows_private_render_only(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "private/comparison/audio"
            folder.mkdir(parents=True)
            index = folder / "checkout.js"
            run = {"binary": "vst", "protocol": "map", "validation": {"check": "extra"}}
            payload = {
                "current": run,
                "clips": [{"85": "pair.mp3"}],
                "paired": True,
                "solos": [{"85": {"vst": "synth.mp3", "reference": "sample.mp3"}}],
            }
            report.write_checkout_audio(folder, payload)
            content = index.read_text()
            self.assertTrue(content.startswith("loadLocalComparison("))
            media = json.loads(content.split("(", 1)[1].removesuffix(");\n"))
            for field, value in run.items():
                self.assertEqual(media[field], value)
            self.assertEqual(media["solos"], payload["solos"])
            self.assertEqual(media["clips"], payload["clips"])
            self.assertFalse((Path(tmp) / "audio/checkout.js").exists())
            report.write_checkout_audio(folder, {"current": run})
            self.assertFalse(index.exists())

    def test_incompatible_diagnostics_are_hidden(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = {
                "binary": "a",
                "protocol": "frozen",
                "cases": [{}],
                "validation": {"check": "v1"},
            }
            stored = dict(run, version=1)
            archive = root / "runs/lab/run.json"
            bench.write(archive, bench.dump(stored).encode())
            self.assertEqual(report.load_lab(root, run), stored)
            for change in (
                {"binary": "b"},
                {"protocol": "old"},
                {"cases": []},
                {"validation": {"check": "v2"}},
            ):
                self.assertIsNone(report.load_lab(root, run | change))

    def test_history_needs_a_distinct_unchanged_binary(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            earlier = {
                "binary": bench.digest(b"earlier"),
                "protocol": "v3",
                "method": "algorithm",
                "version": lab.VERSION,
            }
            newest = earlier | {"binary": "new"}
            for i, run in enumerate((earlier, newest)):
                bench.write(folder / f"runs/lab/{i}.json", bench.dump(run).encode())
            self.assertIsNone(lab.previous_build(folder, newest, "algorithm"))
            path = folder / "private/builds" / (earlier["binary"] + ".so")
            bench.write(path, b"earlier")
            self.assertEqual(lab.previous_build(folder, newest, "algorithm"), earlier)
            self.assertIsNone(lab.previous_build(folder, newest, "new algorithm"))
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                lab.previous_build(folder, newest, "algorithm")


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

    def test_velocity_change_can_be_hidden_by_the_stroke_mean(self):
        def result(light, hard):
            values = [
                {"velocity": 43, "distance": light},
                {"velocity": 113, "distance": hard},
            ]
            return {"cases": [{"verified": True, "values": values}]}

        a, b = result(0.03, 0.12), result(0.06, 0.07)
        steps = list(summary.velocity_changes(a, b, True))
        self.assertEqual([v for diff, _, v in steps if diff > 0.005], [43])
        self.assertLess(sum(diff for diff, _, _ in steps), 0)
        self.assertEqual(list(summary.velocity_changes(a, b, False)), [])
        a["cases"][0]["values"][0]["velocity"] = 57
        with self.assertRaisesRegex(ValueError, "Different velocities"):
            list(summary.velocity_changes(a, b, True))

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
