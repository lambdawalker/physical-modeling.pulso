"""Controlled interventions on a real stereo VST3 using the protocol 3 host."""

import itertools
from contextlib import contextmanager

import acoustics
import bench
import evidence
import numpy as np


# Each trial changes one active host parameter, in plain host units. Test the
# vibrating body as well as contact and damping. Never change the note map.
def controls(product, case):
    note = case["note"]
    if product == "Chispa":
        side = "Hembra" if note < 44 else "Macho"
        return {
            side + " tuning": 5,
            side + " decay": 0.06,
            "Stick hardness": 10,
            "Stick mass": 8,
            "Shell pickup": 15,
        }
    if product in ("Cuero", "Dueto"):
        part = (
            f"Drum {1 + (note - 48) // 12}"
            if product == "Cuero"
            else ("Macho" if note == 48 else "Hembra")
        )
        return {
            part + " " + key: step
            for key, step in {
                "Tuning": 0.35,
                "Decay": 10,
                "Skin mass": 6,
                "Bending stiffness": 8,
                "Bottom opening": 10,
                "Lug imbalance": 5,
            }.items()
        }
    if product in ("Foundry", "Madera"):
        metal = product == "Foundry"
        return {
            "Tuning": 10 if metal else 4,
            "Bell decay" if metal else "Decay": 0.08 if metal else 15,
            "Stick hardness": 10,
            "Mallet mass" if metal else "Weight": 8,
            "Stiffness": 6,
            "Thickness scale": 0.06,
        }
    if product == "Semilla":
        return {
            "Left pitch": 1,
            "Left fill": 10,
            "Hardness": 10,
            "Rebound": 10,
            "Material friction": 8,
        }
    if product == "Surco":
        return {
            "Pitch": 1,
            "Ridges": 10,
            "Body level": 15,
            "Scraper level": 15,
            "Scraper type": 1,
        }
    raise ValueError(f"Unknown instrument {product}")


@contextmanager
def configured(host, binary, case):
    player = bench.Host(host, binary)
    try:
        for name, value in case["parameters"].items():
            player.set(name, value)
        yield player
    finally:
        player.close()


def parameter(player, name):
    entries = player.ids[name]
    if name == "Decay" and len(entries) > 1:
        # Madera also exposes the room's decay in seconds. Select the body's
        # percentage control, and fail a changed or ambiguous mapping.
        entries = [p for p in entries if p[1:3] == (20, 360)]
    (entry,) = entries
    return entry


def trial(host, binary, case, name, value):
    with configured(host, binary, case) as player:
        idx, lo, hi, _ = parameter(player, name)
        if not lo <= value <= hi:
            raise ValueError(f"{name} outside host range")
        player.p.stdin.write(f"-1 {idx} {value}\n".encode())
        return render(player, case["note"])


def hit(audio, *, track=False):
    shape = bench.features(audio)
    detail = acoustics.extract(audio, shape["onset"])
    if track:
        detail["paths"] = evidence.tracks(audio, shape["onset"], detail["modes"])
    return shape, detail


def render(player, note, *, velocities=bench.VELOCITIES, track=False):
    return [
        [hit(player.play(note, velocity), track=track) for _ in bench.TAKES]
        for velocity in velocities
    ]


def reference(folder, case, hashes, velocities=bench.VELOCITIES):
    def read(velocity, take):
        file = f"{case['preset']}_{case['source']}_{velocity}_{take}.wav"
        raw = (folder / file).read_bytes()
        if bench.digest(raw) != hashes[file]:
            raise ValueError(f"Reference changed: {file}")
        return hit(bench.wav(raw), track=True)

    return [[read(v, t) for t in bench.TAKES] for v in velocities]


def measures(ref, vst):
    rows = []
    for refs, synths in zip(ref, vst, strict=True):
        shapes, details = zip(*refs)
        generated, analysis = zip(*synths)
        row = bench.compare(shapes, generated)
        row["acoustic"] = acoustics.compare(details, analysis)
        rows.append(row)
    score = bench.score(rows)
    acoustics.profiles(rows)
    return score, rows


def sensitivity(host, binary, product, cases, references, actual=None):
    """Replay the nine-hit protocol from a fresh instance per intervention.

    Shared note/settings produce the same VST audio against several recordings.
    Score each separately to surface side effects from a shared control.
    """
    first = cases[0]
    with configured(host, binary, first) as player:
        grid = []
        for name, step in controls(product, first).items():
            _, lo, hi, default = parameter(player, name)
            value = first["parameters"].get(name, default)
            candidates = (value - step, value + step)
            if name == "Scraper type":
                # This is a selector, not a continuous scale.
                candidates = (1, 2, 3, 4)
            for candidate in candidates:
                if lo <= candidate <= hi:
                    grid.append((name, round(value, 6), round(candidate, 6)))
    results = [[] for _ in cases]
    if actual is None:
        with configured(host, binary, first) as player:
            actual = render(player, first["note"])
    baselines = [evidence.replicates(ref, actual) for ref in references]
    for name, initial, value in grid:
        tracks = trial(host, binary, first, name, value)
        for case, ref, changes, original in zip(
            cases, references, results, baselines, strict=True
        ):
            total, rows = measures(ref, tracks)
            delta = {}
            for key in rows[0]["radar"]:
                values = [
                    new["radar"][key] - old["radar"][key]
                    for new, old in zip(rows, case["values"], strict=True)
                    if new["radar"][key] is not None and old["radar"][key] is not None
                ]
                delta[key] = round(float(np.mean(values)), 6) if values else None
            changes.append(
                {
                    "control": name,
                    "from": initial,
                    "to": value,
                    "delta": round(total["distance"] - case["distance"], 6),
                    "interval": evidence.paired_change(
                        original, evidence.replicates(ref, tracks)
                    ),
                    "velocity": [
                        round(new["distance"] - old["distance"], 6)
                        for new, old in zip(rows, case["values"], strict=True)
                    ],
                    "axes": delta,
                }
            )
    return results


# Include all three anchors and cover both ends of the MIDI range.
SWEEP = [1, 9, 17, 25, 34, 43, 51, 59, 68, 77, 85, 94, 103, 113, 120, 127]
REPEATS = 30


def describe(takes):
    def quantiles(values):
        if not values:
            return None
        return np.round(np.percentile(values, [10, 50, 90]), 3).tolist()

    features, analyses = zip(*takes)
    pairs = itertools.combinations(analyses, 2)
    return {
        "count": len(takes),
        "level": quantiles([f["db"] for f in features]),
        "brightness": quantiles([f["centroid"] for f in features]),
        "tail": quantiles([float(f["tail"]) for f in features]),
        "attack": quantiles([a["rise"] for a in analyses]),
        "peakHz": quantiles([a["dominant"] for a in analyses if a["dominant"]]),
        "spread": round(
            bench.median(
                [acoustics.gap(a["evolution"], b["evolution"]) for a, b in pairs]
            ),
            5,
        ),
    }


MATCHED_HITS = 24


def check_transitions(host, binary, case, sweep):
    """Replay suspicious adjacent steps from identical player state.

    The ordinary sweep advances the player's variation between velocities.
    Compare the same strike indices before treating a dip as a velocity defect.
    """
    levels = {}

    def fresh(velocity):
        if velocity not in levels:
            with configured(host, binary, case) as player:
                rows = []
                for _ in range(MATCHED_HITS):
                    audio = player.play(case["note"], velocity)
                    if not np.isfinite(audio).all():
                        raise ValueError("Invalid audio in matched velocity test")
                    if abs(audio).max() <= 1e-6:
                        rows.append(None)
                        continue
                    f = bench.features(audio)
                    rows.append((f["db"], f["centroid"]))
                levels[velocity] = rows
        return levels[velocity]

    results = []
    for a, b in itertools.pairwise(sweep):
        if not a["count"] or not b["count"]:
            continue
        drop = b["level"] < a["level"] - 1
        jump = abs(np.log2(b["brightness"] / a["brightness"])) > 0.6
        if not drop and not jump:
            continue
        lower, upper = a["velocity"], b["velocity"]
        pairs = [
            (y[0] - x[0], np.log2(y[1] / x[1]))
            for x, y in zip(fresh(lower), fresh(upper), strict=True)
            if x and y
        ]
        transition = {
            "lower": lower,
            "upper": upper,
            "pairs": len(pairs),
            "attempts": MATCHED_HITS,
            "drop": bool(drop),
            "jump": bool(jump),
        }
        if pairs:
            gains, octaves = np.array(pairs).T
            transition.update(
                db=round(bench.median(gains), 3),
                octaves=round(bench.median(octaves), 3),
                quieter=int(np.sum(gains < 0)),
                jumps=int(np.sum(abs(octaves) > 0.6)),
            )
        results.append(transition)
    return results


def expression(host, binary, case):
    note = case["note"]
    with configured(host, binary, case) as player:
        repeated = describe([hit(player.play(note, 85)) for _ in range(REPEATS)])
    sweep = []
    with configured(host, binary, case) as player:
        for v in SWEEP:
            hits = []
            for _ in bench.TAKES:
                audio = player.play(note, v)
                if not np.isfinite(audio).all():
                    raise ValueError("Invalid audio during velocity sweep")
                if abs(audio).max() > 1e-6:
                    hits.append(hit(audio))
            if not hits:
                sweep.append({"velocity": v, "count": 0})
                continue
            shape, detail = zip(*hits)
            sweep.append(
                {
                    "velocity": v,
                    "count": len(hits),
                    "level": round(bench.median([s["db"] for s in shape]), 2),
                    "brightness": round(bench.median([s["centroid"] for s in shape])),
                    "tail": round(bench.median([s["tail"] for s in shape])),
                    "attack": bench.median([d["rise"] for d in detail]),
                    "peak": round(max(s["peak"] for s in shape), 5),
                }
            )
    return {
        "sweep": sweep,
        "repeated": repeated,
        "transitions": check_transitions(host, binary, case, sweep),
    }
