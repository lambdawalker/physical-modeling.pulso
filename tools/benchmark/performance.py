"""Play timed onsets and measure processor work separately from host and file I/O."""

import os
import platform
import subprocess
from pathlib import Path

import bench
import numpy as np
import probes

FRAMES = 256
RATE = bench.RATE
START = 52800  # Protocol 3 warms for 1 s, then captures 100 ms of silence.
ROLL = 16
GAP_MS = 64
DOUBLE_MS = 18


def build(exe, product):
    sdk = bench.ROOT / product / "Source/DPF/distrho/src"
    subprocess.run(
        [
            os.getenv("CXX", "c++"),
            "-std=c++20",
            "-O2",
            "-I" + str(sdk),
            Path(__file__).with_suffix(".cpp"),
            "-ldl",
            "-o",
            exe,
        ],
        check=True,
    )


def machine():
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            return line.partition(":")[2].strip()
    return platform.machine()


def routing(product, note):
    """Second hand, body or stroke, and the real stop event on the factory map."""
    if product == "Chispa":
        return (44 if note == 36 else 36), note + 7
    if product == "Cuero":
        return (60 if note // 12 != 5 else 48), -1
    if product == "Dueto":
        return (48 if note == 36 else 36), note + 9
    if product in ("Foundry", "Madera"):
        return (62 if note == 60 else 60), 64
    if product == "Semilla":
        return note + 8, 43
    if product == "Surco":
        return 37, 35
    raise ValueError(product)


def scheduled(exe, binary, setting, notes, length_ms):
    # Same warm-up for each test. Note-offs are always present, including
    # during rolls. A velocity of zero denotes an explicit note-off.
    idx, normalized = setting
    events = []
    for ms, note, velocity in notes:
        frame = START + ms * 48
        events.append((frame, note, velocity))
        if note >= 0:
            events.append((frame + 12000, note, 0))
    samples = START + 48 * length_ms
    header = f"{samples} {idx} {normalized} {len(events)}\n"
    schedule = "".join(f"{t} {n} {v}\n" for t, n, v in sorted(events))
    raw = subprocess.check_output(
        [exe, binary], input=(header + schedule).encode(), timeout=40
    )
    blocks = (samples + FRAMES - 1) // FRAMES
    if len(raw) != blocks * 8 + samples * 8:
        raise ValueError("Short performance capture")
    costs = np.frombuffer(raw, "<i8", blocks)
    audio = np.frombuffer(raw, "<f4", offset=blocks * 8).reshape(-1, 2)
    if not np.isfinite(audio).all() or np.max(abs(audio[:START])) > 1e-6:
        raise ValueError("Non-finite or early output from performance test")
    return audio[START:].astype(float), costs


def db(energy):
    return 10 * np.log10(max(1e-12, float(energy)))


def energy(x):
    return float(np.square(x).sum())


def windows(x, start, stop):
    return x[start * 48 : stop * 48]


def relative(a, b):
    reference = energy(b)
    if reference < 1e-12:
        return None
    return round(db(energy(a) / reference), 2)


def cost(ns):
    return np.asarray(ns) * 100 * RATE / (FRAMES * 1e9)


def cpu_stats(runs):
    # Report median load and the median of the three 95th percentiles.
    # The last partial block and startup blocks are never timed here.
    samples = [cost(r) for r in runs]
    return {
        "mean": round(bench.median([np.mean(v) for v in samples]), 3),
        "p95": round(bench.median([np.percentile(v, 95) for v in samples]), 3),
        "runs": [round(float(np.mean(v)), 3) for v in samples],
        "blocks": len(samples[0]),
    }


def perform(exe, host, binary, product, case):
    note = case["note"]
    other, stop = routing(product, note)
    # The frozen cases each select a single patch using a linear DPF range.
    ((param, value),) = case["parameters"].items()
    with probes.configured(host, binary, case) as player:
        idx, lo, hi, _ = probes.parameter(player, param)
        original = player.play(note, 85)
    setting = (idx, (value - lo) / (hi - lo))

    def play(notes, ms=1100):
        return scheduled(exe, binary, setting, notes, ms)

    strike = (0, note, 85)
    single, _ = play([strike])
    # Match the primary host even with a different block boundary at note-on.
    if not np.allclose(
        single, original[4800 : 4800 + len(single)], atol=2e-5, rtol=1e-4
    ):
        raise ValueError(
            f"{product} note {note}: scheduled strike differs from the scoring host"
        )
    onset = bench.features(original)["onset"]
    # Stop after the first energy, including delayed maraca and scraper attacks.
    stop_ms = int(onset) + 12
    damped, _ = play([strike, (stop_ms, stop, 108)])
    overlap, _ = play([strike, (DOUBLE_MS, note, 85)])
    linear = single.copy()
    offset = DOUBLE_MS * 48
    linear[offset:] += single[:-offset]
    # Contact variation, damping and limiting all contribute to this residual.
    roll = [(i * GAP_MS, note, 85) for i in range(ROLL)]
    alternating = [
        (ms, other if i % 2 else note, v) for i, (ms, _, v) in enumerate(roll)
    ]
    hands, _ = play(alternating, 2100)
    idle, busy = [], []
    for _ in range(3):
        sequence, times = play(roll, 2100)
        idle.append(times[START // (2 * FRAMES) : START // FRAMES])
        busy.append(
            times[
                (START + FRAMES - 1) // FRAMES : (START + ROLL * GAP_MS * 48) // FRAMES
            ]
        )

    def levels(x):
        return [
            round(db(np.mean(windows(x, ms, ms + GAP_MS) ** 2)), 2) for ms, _, _ in roll
        ]

    last = roll[-1][0]
    quiet = windows(sequence, last + 400, last + 1000)
    steady = windows(sequence, 0, last + GAP_MS)
    after = windows(single, stop_ms + 15, stop_ms + 200)
    early = windows(single, 0, stop_ms + 15)
    peak = max(float(np.max(abs(a))) for a in (hands, damped, sequence, overlap))
    return {
        "note": note,
        "alternate": other,
        "stop": stop,
        "stopMs": stop_ms,
        "stopDb": relative(windows(damped, stop_ms + 15, stop_ms + 200), after)
        if energy(after) > energy(early) * 1e-6
        else None,
        "doubleMs": DOUBLE_MS,
        "overlapDb": relative(overlap - linear, linear),
        "residualDb": round(db(np.mean(quiet**2) / max(np.mean(steady**2), 1e-12)), 2),
        "peak": round(peak, 5),
        "gapMs": GAP_MS,
        "roll": levels(sequence),
        "alternating": levels(hands),
        "cpu": {"idle": cpu_stats(idle), "roll": cpu_stats(busy)},
    }
