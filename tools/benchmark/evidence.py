"""Signed, level-matched diagnostics for individual strikes. No waveform storage."""

from itertools import combinations, pairwise, permutations, product

import acoustics
import bench
import numpy as np

# Time bins retain the 10 ms grid at the attack and widen in the tail.
TIME_EDGES = [
    *range(0, 100, 10),
    *range(100, 200, 20),
    *range(200, 500, 50),
    *range(500, 1501, 100),
]
BAND_CENTERS = np.round((10 ** (np.arange(1, 42) / 21.4) - 1) / 0.00437).astype(int)
# Compact, ASCII-safe dB codes. The first code is below the display gate.
CODES = ".0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
TRACK_TIMES = (0, 20, 40, 60, 80, 110, 150, 220, 320, 480)
BOOTSTRAPS = 2000


def energy_map(group):
    # 'evolution' holds the square root of normalized band power, including
    # the padded final frame. Average frames within each display interval.
    grid = np.median([detail["evolution"] ** 2 for _, detail in group], axis=0)
    edges = [ms // 10 for ms in TIME_EDGES]
    edges[-1] = len(grid)
    return np.array([grid[i:j].mean(axis=0) for i, j in pairwise(edges)])


def difference_map(reference, vst):
    ref, synth = energy_map(reference), energy_map(vst)
    maximum = max(ref.max(), synth.max(), 1e-20)
    visible = np.maximum(ref, synth) >= maximum * 1e-6
    floor = maximum * 1e-8
    delta = acoustics.db(np.maximum(synth, floor) / np.maximum(ref, floor))
    colors = np.where(visible, 31 + np.clip(np.rint(delta), -30, 30), 0).astype(int)
    # Select the cell explaining the most energy-shape error, so a nearly
    # silent tail with a huge dB ratio cannot dominate the recommendation.
    weights = (np.sqrt(synth) - np.sqrt(ref)) ** 2
    peak = int(np.argmax(weights))
    return {
        "grid": "".join(CODES[t] for t in colors.ravel()),
        "peak": peak,
        "db": round(float(delta.ravel()[peak]), 1),
    }


def replicates(refs, synths):
    """Distance replicates for the three-term score.

    Resample takes, not the nine dependent pairs. The loudest resampled
    velocity anchors the level differences within each bootstrap replicate.
    """
    rng = np.random.default_rng(7301)
    shapes, levels = [], []
    for ref, synth in zip(refs, synths, strict=True):
        a = rng.integers(len(ref), size=(BOOTSTRAPS, len(ref)))
        b = rng.integers(len(synth), size=(BOOTSTRAPS, len(synth)))

        def level(group, indices):
            return np.median(np.array([s["db"] for s, _ in group])[indices], axis=1)

        levels.append(level(synth, b) - level(ref, a))
        shape = np.zeros(BOOTSTRAPS)
        for key, weight in [("spectrum", 0.5), ("envelope", 0.35)]:
            distances = np.array(
                [[bench.hellinger(r[key], v[key]) for v, _ in synth] for r, _ in ref]
            )
            shape += weight * np.median(
                distances[a[:, :, None], b[:, None, :]], axis=(1, 2)
            )
        shapes.append(shape)
    samples = np.array(shapes) + 0.15 * np.minimum(
        1, np.abs(np.array(levels) - levels[-1]) / 18
    )

    return samples


def interval(values):
    return np.round(np.percentile(values, [2.5, 97.5]), 5).tolist()


def bootstrap(refs, synths):
    samples = replicates(refs, synths)
    return interval(samples.mean(axis=0)), [interval(row) for row in samples]


def paired_change(before, after):
    """Pair the same reference and strike indices in every resample.

    Each render starts from the same patch, sequence and seeded player.
    Intervals refer to this finite set of takes. They cannot measure variation
    between recording sessions or independent sets of performers.
    """
    if before.shape != after.shape:
        raise ValueError("The comparison needs the same velocity and take grid")
    return interval((after - before).mean(axis=0))


def reference_gap(a, b):
    """Excess spectral and envelope separation above the larger within-take spread."""

    def distance(x, y):
        return 0.5 * bench.hellinger(
            x["spectrum"], y["spectrum"]
        ) + 0.35 * bench.hellinger(x["envelope"], y["envelope"])

    def spread(group):
        return bench.median(
            [distance(x, y) for (x, _), (y, _) in combinations(group, 2)]
        )

    gap = bench.median([distance(x, y) for (x, _), (y, _) in product(a, b)])
    return gap - max(spread(a), spread(b))


def conflicts(indices, refs):
    results = [[] for _ in indices]
    for a, b in combinations(range(len(indices)), 2):
        gaps = [reference_gap(x, y) for x, y in zip(refs[a], refs[b], strict=True)]
        # A review flag, not a statistical hypothesis test. Require the
        # discrepancy to recur at multiple velocities.
        gap = round(bench.median(gaps), 4)
        for source, peer in ((a, b), (b, a)):
            results[source].append(
                {
                    "peer": indices[peer],
                    "excess": gap,
                    "conflict": sum(g > 0.035 for g in gaps) >= 2,
                }
            )
    return results


def tracks(audio, onset, modes):
    """Track local maxima of each prominent onset mode in stereo power.

    Ignore bins that fall below the late noise estimate or lose their
    prominence. A missing bin is not evidence for a very fast decay.
    """
    if not modes:
        return []
    start = (100 + onset) * 48
    x = audio[start : start + 72000]
    width = 1920
    window = np.hanning(width)
    windows = [x[ms * 48 : ms * 48 + width] for ms in TRACK_TIMES]
    windows.extend([x[-k * width : (1 - k) * width] for k in range(2, 6)])
    size = 8192
    spec = np.fft.rfft(np.array(windows) * window[None, :, None], size, axis=1)
    power = (abs(spec) ** 2).sum(axis=2)
    floor = np.median(power[len(TRACK_TIMES) :], axis=0)
    power = power[: len(TRACK_TIMES)]
    limit = power.max() * 1e-6
    scale = bench.RATE / size
    result = []
    for hz, _, amplitude in modes:
        tolerance = max(22, min(75, hz * 0.028))
        path = []
        initial = None
        for row in power:
            center = round(hz / scale)
            radius = int(np.ceil(tolerance / scale))
            lo, hi = max(1, center - radius), min(len(row) - 1, center + radius + 1)
            k = lo + int(np.argmax(row[lo:hi]))
            peak = row[k]
            background = np.median(row[max(0, k - 14) : k + 15])
            if peak < max(limit, floor[k] * 10, 3 * background) or peak <= max(
                row[k - 1], row[k + 1]
            ):
                path.append(None)
                continue
            if initial is None:
                initial = peak
            # Parabolic interpolation of log power reduces bin quantization.
            left, mid, right = np.log(np.maximum(1e-30, row[k - 1 : k + 2]))
            offset = 0.5 * (left - right) / (left - 2 * mid + right)
            path.append(((k + offset) * scale, float(acoustics.db(peak / initial))))
        if path[0] is not None:
            result.append((hz, float(acoustics.db(amplitude / modes[0][2])), path))
    return result


def consensus(takes):
    """One observation per take per cluster. Require repeatable peaks."""
    clusters = []
    for take, modes in enumerate(takes):
        for mode in modes:
            hz = mode[0]
            choices = [
                (abs(hz - group[0][0]), i)
                for i, (group, ids) in enumerate(clusters)
                if take not in ids and abs(hz - group[0][0]) <= max(18, 0.018 * hz)
            ]
            if choices:
                group, ids = clusters[min(choices)[1]]
                group.append(mode)
                ids.add(take)
            else:
                clusters.append(([mode], {take}))
    output = []
    for group, ids in clusters:
        if len(ids) < 2:
            continue
        trajectory = []
        for frame in zip(*(m[2] for m in group), strict=True):
            points = [v for v in frame if v is not None]
            trajectory.append(
                np.round(np.median(points, axis=0), 1).tolist()
                if len(points) >= 2
                else None
            )
        output.append(
            {
                "hz": round(bench.median([v[0] for v in group]), 1),
                "db": round(bench.median([v[1] for v in group]), 1),
                "points": trajectory,
                "takes": len(ids),
            }
        )
    return sorted(output, key=lambda v: -v["db"])[:3]


def match_modes(ref, vst):
    """Small one-to-one assignment with an explicit unmatched option."""

    def cost(a, b):
        return abs(a["hz"] - b["hz"]) / max(45, a["hz"] * 0.18)

    def pairing(order):
        return sum(
            cost(ref[i], vst[j]) if j < len(vst) else 1 for i, j in enumerate(order)
        )

    order = min(permutations(range(len(ref) + len(vst)), len(ref)), key=pairing)
    pairs = [
        [a, vst[j] if j < len(vst) else None] for a, j in zip(ref, order, strict=True)
    ]
    pairs.extend([None, b] for j, b in enumerate(vst) if j not in order)
    return pairs
