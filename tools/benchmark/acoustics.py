"""Pulso acoustic profile. The original acoustic distance remains a separate metric."""

import itertools
from functools import lru_cache

import numpy as np

RATE = 48000
GAPS = ("evolution", "attack", "auditory", "mode_hz", "loss_db", "variation")
PAIRS = ("dominant", "loss", "rise", "spread", "balance", "side", "correlation")


def distribution(power):
    return np.sqrt(power / max(power.sum(), 1e-30))


def gap(a, b):
    return float(np.sqrt(np.sum((a - b) ** 2) * 0.5))


def db(ratio):
    return 10 * np.log10(np.maximum(ratio, 1e-12))


@lru_cache(None)
def banks(size):
    f = np.fft.rfftfreq(size, 1 / RATE)
    # Constant ERB-rate spacing approximates auditory frequency resolution.
    z = 21.4 * np.log10(1 + 0.00437 * f)
    weights = np.maximum(0.0, 1 - abs(z[:, None] - np.arange(1, 42)))
    weights[(f < 45) | (f > 18000)] = 0
    return weights


def frames(x, size, hop):
    padded = np.pad(x, ((size // 2, size // 2), (0, 0)))
    windows = np.lib.stride_tricks.sliding_window_view(padded, size, axis=0)[::hop]
    return (abs(np.fft.rfft(windows * np.hanning(size))) ** 2).sum(axis=1)


def peaks(x):
    # 80 ms with a short fade-in to retain short percussion resonances.
    window = np.hanning(2 * 3840)[3840:].copy()
    window[:96] *= np.linspace(0, 1, 96)
    power = (abs(np.fft.rfft(x[:3840] * window[:, None], 16384, axis=0)) ** 2).sum(1)
    ids = np.where((power[1:-1] > power[:-2]) & (power[1:-1] >= power[2:]))[0] + 1
    ids = ids[(ids >= 16) & (ids <= 4096)]
    if not len(ids):
        return []
    selected = []
    for i in ids[np.argsort(-power[ids])]:
        if power[i] < 0.01 * power[ids].max() or len(selected) == 3:
            break
        hz = float(i * RATE / 16384)
        if any(abs(hz - p[0]) < 40 for p in selected):
            continue
        # Measure loss at the SAME frequency, avoiding a switch of dominant mode.
        kernel = np.hanning(1920) * np.exp(-2j * np.pi * hz * np.arange(1920) / RATE)
        energy = (abs(kernel @ x[:5760].reshape(3, 1920, 2)) ** 2).sum(1)
        ratios = energy / max(energy.max(), 1e-30)
        loss = db(np.maximum(ratios[0], 1e-6)) - db(np.maximum(ratios[2], 1e-6))
        selected.append((hz, float(loss), float(power[i])))
    return selected


def extract(x, onset):
    start = (100 + onset) * 48
    x = x[start : start + 72000]
    p = frames(x, 2048, 480)
    bands = p @ banks(2048)
    # Compress relative band power after a 60 dB gate. Independent of gain.
    relative = bands / max(bands.max(), 1e-30)
    compressed = np.where(relative >= 1e-6, relative**0.3, 0.0)
    attack = frames(x[:960], 192, 48) @ banks(192)
    env = (x[:960] ** 2).reshape(20, -1).sum(1)
    modes = peaks(x)
    l, r = (x * x).sum(0)
    cross = np.sum(x[:, 0] * x[:, 1])
    return {
        "evolution": distribution(bands),
        "auditory": distribution(compressed),
        "attack": distribution(attack),
        "modes": modes,
        "dominant": modes[0][0] if modes else None,
        "loss": modes[0][1] if modes else None,
        "rise": float(env.argmax()) + 0.5,
        "balance": float(db(r / (l + r)) - db(l / (l + r))),
        "side": float(np.clip(0.5 - cross / (l + r), 0, 1)),
        "correlation": float(np.clip(cross / max(np.sqrt(l * r), 1e-30), -1, 1)),
    }


def modal_gap(a, b):
    # Symmetric nearest-peak matching penalizes both missing and extra partials.
    def directional(x, y):
        costs = []
        for f, loss, power in x:
            other, decay, _ = min(y, key=lambda p: abs(p[0] - f))
            costs.append(
                [
                    abs(f - other),
                    abs(loss - decay),
                    abs(f - other) / max(f, other),
                    power,
                ]
            )
        vals = np.array(costs)
        return np.average(vals[:, :3], weights=vals[:, 3], axis=0)

    return 0.5 * (directional(a, b) + directional(b, a))


def median(values):
    a = [v for v in values if v is not None]
    return float(np.median(a)) if a else None


def compare(ref, vst):
    pairs = list(itertools.product(ref, vst))
    out = {k: median(gap(a[k], b[k]) for a, b in pairs) for k in GAPS[:3]}
    modes = [
        modal_gap(a["modes"], b["modes"]) for a, b in pairs if a["modes"] and b["modes"]
    ]
    for i, key in enumerate(("mode_hz", "loss_db", "relative_peak")):
        out[key] = median(m[i] for m in modes)
    for prefix, group in (("ref_", ref), ("", vst)):
        for key in PAIRS:
            if key == "spread":
                out[prefix + key] = median(
                    gap(a["evolution"], b["evolution"])
                    for a, b in itertools.combinations(group, 2)
                )
            else:
                out[prefix + key] = median(a[key] for a in group)
    out["variation"] = abs(out["ref_spread"] - out["spread"])
    return out


def means(rows):
    result = {}
    for key in GAPS:
        values = [v[key] for v in rows if v[key] is not None]
        result[key] = float(np.mean(values)) if values else None
    return result


def profiles(rows):
    """Nine independent errors on [0,1]. Dynamics needs the whole velocity curve."""
    loud = rows[-1]
    offset = loud["db"] - loud["ref_db"]
    dynamics = np.mean(
        [min(1.0, abs(r["db"] - r["ref_db"] - offset) / 18) for r in rows[:-1]]
    )
    for r in rows:
        a = r["acoustic"]
        r["radar"] = {
            "spectrum": r["spectrum"],
            "envelope": r["envelope"],
            "attack": a["attack"],
            "evolution": a["evolution"],
            "auditory": a["auditory"],
            "peaks": a["relative_peak"],
            "decay": None if a["loss_db"] is None else min(1.0, a["loss_db"] / 60),
            "dynamics": float(dynamics),
            "variation": a["variation"],
        }
