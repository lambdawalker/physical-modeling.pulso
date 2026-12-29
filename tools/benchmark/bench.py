#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.5.5"]
# ///
"""Measure installed or freshly built stereo Pulso VST3 bundles against local references."""

from __future__ import annotations

import argparse
import base64
import http.client
import itertools
import json
import os
import subprocess
import tempfile
import wave
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

import acoustics
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RATE = 48000
VELOCITIES = [43, 85, 113]
TAKES = [1, 2, 3]
VERSION = 3
LABELS = ["spectrum", "envelope", "dynamics"]
METRICS = ["distance", *LABELS]
PARTS = ["Chispa", "Cuero", "Dueto", "Foundry", "Madera", "Semilla", "Surco"]


def digest(data):
    return sha256(data).hexdigest()


def dump(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, indent=2) + "\n"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(data)
    os.replace(out.name, path)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def stereo_module(repo, bin_dir=None):
    """Use the release specified by the product, even if an older build is present."""
    folder = bin_dir or repo / "bin"
    name = repo.name
    version = (repo / "VERSION").read_text().strip()
    current = f"{name}-{version}"
    if (folder / f"{current}.vst3").exists() or (
        not bin_dir and "PULSO_VERSIONED_VST3 := 1" in (repo / "Source/Makefile").read_text()
    ):
        name = current
    return folder / f"{name}.vst3/Contents/x86_64-linux/{name}.so"


class Service:
    """Local Pulso MCP server using Streamable HTTP with JSON responses."""

    def __init__(self):
        url = urlsplit(os.environ["PULSO_RECORDINGS_URL"])
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.query
            or url.fragment
        ):
            raise ValueError("Expected a private Pulso MCP URL")
        self.path = url.path
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        cls = (
            http.client.HTTPSConnection
            if url.scheme == "https"
            else http.client.HTTPConnection
        )
        self.conn = cls(url.hostname, url.port, timeout=40)
        self.rpc(
            "initialize",
            protocolVersion="2025-06-18",
            capabilities={},
            clientInfo={"name": "pulso-benchmark", "version": "1"},
        )
        self.rpc("notifications/initialized")

    def rpc(self, method, **params):
        request = {"jsonrpc": "2.0", "method": method, "params": params}
        if not method.startswith("notifications/"):
            request["id"] = 1
        self.conn.request("POST", self.path, json.dumps(request), self.headers)
        response = self.conn.getresponse()
        if response.getheader("Mcp-Session-Id"):
            self.headers["Mcp-Session-Id"] = response.getheader("Mcp-Session-Id")
        data = response.read()
        if response.status not in (200, 202):
            raise ValueError(f"MCP returned HTTP {response.status}")
        if data:
            return json.loads(data)["result"]

    def fetch(self, case, v, t):
        args = {
            "preset": case["preset"],
            "midi_note": case["source"],
            "velocity": v,
            "take": t,
        }
        result = self.rpc("tools/call", name="read_recording", arguments=args)
        if result.get("isError"):
            raise ValueError(f"Recording unavailable for {args}")
        parts = result["content"]
        meta = json.loads(next(x["text"] for x in parts if x["type"] == "text"))
        if any(meta[k] != value for k, value in args.items()) or meta["silent"]:
            raise ValueError(f"Recording metadata mismatch for {args}")
        return base64.b64decode(
            next(x["data"] for x in parts if x["type"] == "audio"), validate=True
        )


def wav(raw):
    import io

    with wave.open(io.BytesIO(raw)) as w:
        if w.getparams()[:4] != (2, 3, RATE, 96000):
            raise ValueError("Expected stereo 48 kHz 24-bit PCM, two seconds")
        b = (
            np.frombuffer(w.readframes(96000), np.uint8)
            .reshape(96000, 2, 3)
            .astype(np.int32)
        )
        return ((b[:, :, 0] << 8) | (b[:, :, 1] << 16) | (b[:, :, 2] << 24)).astype(
            float
        ) / 2147483648


def acquire(repo, cases, client):
    folder = repo / "benchmark"
    lock = folder / "references.json"
    expected = json.loads(lock.read_text()) if lock.exists() else {}
    hashes = {}
    cache = folder / "private"
    cache.mkdir(mode=0o700, exist_ok=True)
    for c, v, t in itertools.product(cases, VELOCITIES, TAKES):
        name = f"{c['preset']}_{c['source']}_{v}_{t}.wav"
        target = cache / name
        if not target.exists():
            if not client:
                raise ValueError(
                    f"Missing {name}. Run with --fetch and PULSO_RECORDINGS_URL."
                )
            data = client.fetch(c, v, t)
            wav(data)
            if expected and digest(data) != expected.get(name):
                raise ValueError(f"Service reference changed for {name}")
            write(target, data)
        hashes[name] = digest(target.read_bytes())
        if expected and hashes[name] != expected.get(name):
            raise ValueError(f"Reference checksum mismatch for {name}")
    if not expected:
        if not client:
            raise ValueError("Use --fetch to establish the initial reference lock")
        write(lock, dump(hashes).encode())
    if expected and hashes != expected:
        raise ValueError("Reference inventory changed")
    return hashes


class Host:
    def __init__(self, exe, binary):
        self.p = subprocess.Popen(
            [exe, binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        )
        self.ids = {}
        for line in self.p.stdout:
            if line == b"READY\n":
                break
            idx, low, high, initial, name = line.decode().strip("\n").split("\t", 4)
            self.ids.setdefault(name, []).append(
                (int(idx), float(low), float(high), float(initial))
            )
        else:
            raise RuntimeError("VST3 initialization failed")

    def set(self, name, value):
        ((idx, lo, hi, _),) = self.ids[name]
        if not lo <= value <= hi:
            raise ValueError(f"{name} outside host range")
        self.p.stdin.write(f"-1 {idx} {value}\n".encode())

    def play(self, n, v):
        self.p.stdin.write(f"{n} {v}\n".encode())
        self.p.stdin.flush()
        raw = self.p.stdout.read(96000 * 8)
        if len(raw) != 96000 * 8:
            raise RuntimeError("Short VST3 render")
        return np.frombuffer(raw, "<f4").reshape(-1, 2).astype(float)

    def close(self):
        self.p.stdin.close()
        self.p.stdout.close()
        if self.p.wait(timeout=15):
            raise RuntimeError("VST3 host exited abnormally")


def features(x):
    if x.shape != (96000, 2) or not np.isfinite(x).all():
        raise ValueError("Invalid audio")
    # The same 1 ms detector and fixed post-onset window for both signals.
    power = np.mean(x * x, axis=1)
    energy = power.reshape(-1, 48).mean(axis=1)
    top = energy[100:].max()
    if top < 1e-12 or energy[:95].max() > top * 0.002:
        raise ValueError(
            f"Silence or pre-hit contamination ({top:.4g}, {energy[:95].max():.4g})"
        )
    start = 100 + int(np.argmax(energy[100:] > top * 0.001))
    if start > 450:
        raise ValueError(f"Late onset at {start} ms")
    body = x[start * 48 : (start + 1500) * 48]
    env = np.mean((body * body).reshape(-1, 240, 2), axis=(1, 2))
    # Channel powers avoid phase cancellation. Distribute FFT energy between
    # adjacent twelfth-octave centers with a triangular window in log frequency.
    frames = np.lib.stride_tricks.sliding_window_view(body, 2048, axis=0)[::512]
    spectrum = (abs(np.fft.rfft(frames * np.hanning(2048), axis=-1)) ** 2).sum(
        axis=(0, 1)
    )
    f = np.fft.rfftfreq(2048, 1 / RATE)
    mask = (f >= 45) & (f <= 18000)
    bins = 12 * np.log2(f[mask] / 45)
    low = bins.astype(int)
    frac = bins - low
    bands = np.bincount(low, weights=spectrum[mask] * (1 - frac), minlength=106)
    bands += np.bincount(low + 1, weights=spectrum[mask] * frac, minlength=106)

    def norm(a):
        if a.sum() <= 1e-25:
            raise ValueError("Missing energy")
        return a / a.sum()

    return {
        "spectrum": norm(bands),
        "envelope": norm(env),
        "db": 10 * np.log10(env.mean()),
        "centroid": np.average(f[mask], weights=spectrum[mask]),
        "tail": 5 * (1 + np.searchsorted(norm(env).cumsum(), 0.90)),
        "onset": start - 100,
        "peak": float(abs(x).max()),
    }


def hellinger(a, b):
    return float(np.linalg.norm(np.sqrt(a) - np.sqrt(b)) / np.sqrt(2))


def median(values):
    return float(np.median(values))


def compare(refs, synths):
    errors = {}
    for k in LABELS[:2]:
        errors[k] = median(
            [hellinger(a[k], b[k]) for a, b in itertools.product(refs, synths)]
        )
        errors[k + "_floor"] = median(
            [hellinger(a[k], b[k]) for a, b in itertools.combinations(refs, 2)]
        )
    for k in ("db", "centroid", "tail", "onset", "peak"):
        errors[k] = median([x[k] for x in synths])
        errors["ref_" + k] = median([x[k] for x in refs])
    return errors


def score(rows):
    # Compare dynamics within the same articulation to remove recording gain.
    top = rows[-1]
    for r in rows:
        r["dynamics"] = abs((r["db"] - top["db"]) - (r["ref_db"] - top["ref_db"]))
        r["distance"] = (
            0.5 * r["spectrum"]
            + 0.35 * r["envelope"]
            + 0.15 * min(1.0, r["dynamics"] / 18)
        )
    return {k: float(np.mean([r[k] for r in rows])) for k in METRICS}


def product(root, name, args, host, client):
    repo = root / name
    folder = repo / "benchmark"
    spec = json.loads((folder / "cases.json").read_text())
    if not (
        spec["product"] == name
        and spec["velocities"] == VELOCITIES
        and spec["takes"] == TAKES
        and spec["cases"]
    ):
        raise ValueError("Check the reference set and velocities")
    if (spec["rate"], spec["duration"], spec["note_on"], spec["note_off"]) != (
        RATE,
        2,
        0.1,
        0.35,
    ):
        raise ValueError("Wrong MIDI timing or sample rate")
    binary = stereo_module(repo, args.bin_dir)
    hashes = acquire(repo, spec["cases"], client)
    metric = sha_tools()
    if not binary.is_file():
        raise FileNotFoundError(f"Build the stereo VST3 first: {binary}")
    protocol = digest(dump([VERSION, metric, spec, hashes]).encode())
    baseline = folder / "baseline.json"
    base = json.loads(baseline.read_text()) if baseline.exists() else None
    if args.bin_dir and not base:
        raise ValueError("Establish the baseline from the workspace first")
    if base and base["protocol"] != protocol:
        raise ValueError(
            "Benchmark method, references or mapping changed. Preserve the old baseline before starting a new series."
        )
    if not base and not args.initialize:
        raise ValueError("First run requires --initialize")
    revision = git(repo, "rev-parse", "HEAD") if not args.bin_dir else args.revision
    dirty = bool(
        not args.bin_dir and git(repo, "status", "--porcelain", "--", "Source")
    )
    if dirty and not base:
        raise ValueError(
            "Commit the source tree first to identify the measured revision"
        )
    result = {
        "protocol": protocol,
        "method": VERSION,
        "plugin": name,
        "revision": revision,
        "binary": digest(binary.read_bytes()),
        "external": bool(args.bin_dir),
        "dirty": dirty,
        "measured": datetime.now(UTC).isoformat(),
        "numpy": np.__version__,
        "cases": [],
    }
    validation = checks(folder, spec["cases"], hashes, client)
    result["diagnostics"] = digest(
        Path(acoustics.__file__).read_bytes() + diagnostics_code()
    )
    result["validation"] = {}
    for key, (_, inventory) in validation.items():
        result["validation"][key] = digest(dump(inventory).encode())
    settings = []
    for case in spec["cases"]:
        impl = Host(host, binary)
        try:
            if not settings:
                names = sorted({k for c in spec["cases"] for k in c["parameters"]})
                settings = [(k, impl.ids[k]) for k in names]
                result["profile_ranges"] = {
                    k: [round(lo, 4), round(hi, 4)]
                    for k, [(pid, lo, hi, default)] in settings
                }
            for param, value in case["parameters"].items():
                impl.set(param, value)
            rows = measure(impl, folder / "private", case, VELOCITIES)
            item = dict(**case, values=rows, **score(rows))
            result["cases"].append(item)
            for key, (velocities, _) in validation.items():
                # Keep the evaluation separate from the original strike sequence.
                other = Host(host, binary)
                try:
                    for param, value in case["parameters"].items():
                        other.set(param, value)
                    item[key] = measure(
                        other, folder / "private" / key, case, velocities
                    )
                finally:
                    other.close()
        finally:
            impl.close()
    for group in ("verified", "provisional"):
        subset = [x for x in result["cases"] if x["verified"] == (group == "verified")]
        if subset:
            result[group] = {
                key: float(np.mean([x[key] for x in subset])) for key in METRICS
            }
    if digest(binary.read_bytes()) != result["binary"]:
        raise ValueError("The binary changed while measuring")
    if base and result["profile_ranges"] != base["profile_ranges"]:
        raise ValueError(
            "Host profile ranges changed. Confirm the profile mapping first."
        )
    for key, (_, inventory) in validation.items():
        if not (folder / (key + ".json")).exists():
            write(folder / (key + ".json"), dump(inventory).encode())
    if not base:
        write(baseline, dump(result).encode())
        base = result
    stamp = result["measured"].replace(":", "").replace("+0000", "Z")
    output = folder / "runs" / (stamp + ".json")
    write(output, dump(result).encode())
    report(folder, result, base, output)
    from report import generate

    generate(folder)
    for group in ("verified", "provisional"):
        if group in result:
            value = result[group]["distance"]
            print(
                f"{name:9} {group:12} {value:.5f}  delta {value - base[group]['distance']:+.5f}",
                flush=True,
            )
            for pool in ("values", *validation):
                rows = [
                    v["acoustic"]
                    for c in result["cases"]
                    if c["verified"] == (group == "verified")
                    for v in c[pool]
                ]
                print(
                    "  "
                    + pool
                    + "  "
                    + "  ".join(
                        f"{k} {v:.5f}"
                        for k, v in acoustics.means(rows).items()
                        if v is not None
                    )
                )
    return result


def report(folder, result, base, path):
    data = result["cases"]

    def fmt(x):
        return f"{x:.4f}"

    lines = [
        f"# {result['plugin']} · reference comparison",
        "",
        "[Explore the nine-axis radar](index.html) · [Reference mapping](cases.json)",
        "",
        "Each axis measures a separate gap. The center means a match. The distance below summarizes spectrum, envelope and velocity response only. Stereo measurements are descriptive.",
        "",
        f"Measured {result['measured']} · source `{result['revision'][:12]}` · plug-in SHA-256 `{result['binary']}`",
        "",
        "| Reference subset | Cases | Baseline | Current | Change | Spectrum | Envelope | Dynamics (dB) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for k, flag in [("verified", True), ("provisional", False)]:
        if k not in result:
            continue
        r = result[k]
        score0 = base[k]["distance"]
        lines.append(
            f"| {k} | {sum(c['verified'] == flag for c in data)} | {score0:.4f} | {r['distance']:.4f} | {r['distance'] - score0:+.4f} | {r['spectrum']:.4f} | {r['envelope']:.4f} | {r['dynamics']:.2f} |"
        )
    lines.extend(
        [
            "",
            "## Strokes",
            "",
            "Source and VST report MIDI note numbers. Timing and brightness values show reference → VST at velocity 85. The last columns show median differences between reference takes, averaged across velocities. They give context for the mismatch.",
            "",
            "| Preset | Source | Reference | VST | Gesture | Index label | Distance | Change | Centroid Hz | 90% energy ms | Spectral spread | Envelope spread |",
            "|---|---:|---|---:|---|---|---:|---:|---|---|---:|---:|",
        ]
    )
    for c, b in sorted(zip(data, base["cases"]), key=lambda pair: -pair[0]["distance"]):
        mid = c["values"][1]
        floor = [np.mean([r[k + "_floor"] for r in c["values"]]) for k in LABELS[:2]]
        lines.append(
            f"| {c['preset']} | {c['source']} | {c['reference']} | {c['note']} | {c['gesture']} | {'verified' if c['verified'] else 'provisional'} | {fmt(c['distance'])} | {c['distance'] - b['distance']:+.4f} | {mid['ref_centroid']:.0f} → {mid['centroid']:.0f} | {mid['ref_tail']:.0f} → {mid['tail']:.0f} | {fmt(floor[0])} | {fmt(floor[1])} |"
        )
    lines.extend(
        [
            "",
            "## Reproduce",
            "",
            "Run `Pulso/tools/benchmark/run "
            + result["plugin"]
            + "` from the workspace parent with uv and a C++20 compiler available. [Benchmark guide](https://github.com/lambdawalker/physical-modeling.pulso/blob/main/docs/benchmark.md) · [Mapping](cases.json) · [Baseline](baseline.json) · [Checksums](references.json)",
            "",
        ]
    )
    page = "\n".join(lines).encode()
    write(path.with_suffix(".md"), page)
    if result["measured"] == base["measured"]:
        write(folder / "README.md", page)


def sha_tools():
    # Report layout and CLI-only edits can coexist with earlier scores.
    source = Path(__file__).read_bytes()
    scoring = source[source.index(b"def wav(") : source.index(b"def product(")]
    return digest(scoring + (HERE / "host.cpp").read_bytes())


def checks(folder, cases, hashes, client):
    """Pin optional extra velocities or a separately recorded session."""
    result = {}
    used = set(hashes.values())
    for key, velocities in (("check", [57, 99]), ("session", VELOCITIES)):
        path = folder / "private" / key
        lock = folder / (key + ".json")
        if not path.is_dir() and not lock.exists():
            continue
        expected = json.loads(lock.read_text()) if lock.exists() else {}
        inventory = {}
        for c, v, t in itertools.product(cases, velocities, TAKES):
            f = path / f"{c['preset']}_{c['source']}_{v}_{t}.wav"
            if not f.exists() and key == "check" and client and f.name in expected:
                raw = client.fetch(c, v, t)
                if digest(raw) != expected[f.name]:
                    raise ValueError(f"Validation source changed for {f.name}")
                write(f, raw)
            raw = f.read_bytes()
            features(wav(raw))
            inventory[f.name] = digest(raw)
            if inventory[f.name] in used:
                raise ValueError(f"Reused validation recording: {f.name}")
        if lock.exists() and inventory != expected:
            raise ValueError(f"Changed validation inventory: {key}")
        used.update(inventory.values())
        result[key] = (velocities, inventory)
    return result


def measure(impl, folder, case, velocities):
    rows = []
    for v in velocities:
        features_by_side = []
        detailed = []
        recordings = []
        for is_reference in (True, False):
            side, analysis = [], []
            for t in TAKES:
                if is_reference:
                    file = folder / f"{case['preset']}_{case['source']}_{v}_{t}.wav"
                    raw = file.read_bytes()
                    recordings.append(digest(raw))
                    audio = wav(raw)
                else:
                    audio = impl.play(case["note"], v)
                hit = features(audio)
                side.append(hit)
                analysis.append(acoustics.extract(audio, hit["onset"]))
            features_by_side.append(side)
            detailed.append(analysis)
        row = dict(velocity=v, **compare(*features_by_side))
        row["unique_reference_files"] = len(set(recordings))
        row["acoustic"] = acoustics.compare(*detailed)
        rows.append(row)
    acoustics.profiles(rows)
    return rows


def diagnostics_code():
    source = Path(__file__).read_bytes()
    return source[source.index(b"def checks(") : source.index(b"def diagnostics_code(")]


def build_host(host, name):
    sdk = ROOT / name / "Source/DPF/distrho/src"
    subprocess.run(
        [
            os.getenv("CXX", "c++"),
            "-std=c++20",
            "-O2",
            "-I" + str(sdk),
            HERE / "host.cpp",
            "-ldl",
            "-o",
            host,
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "instruments", nargs="*", help="Pulso folders (default all seven)"
    )
    parser.add_argument(
        "--bin-dir", type=Path, help="Alternative directory of trusted builds"
    )
    parser.add_argument(
        "--revision", help="Source commit of a build supplied via --bin-dir"
    )
    parser.add_argument(
        "--history",
        action="store_true",
        help="Show previous local runs without rendering",
    )
    parser.add_argument(
        "--initialize", action="store_true", help="Create missing baselines"
    )
    parser.add_argument(
        "--fetch", action="store_true", help="Fill missing local reference caches"
    )
    parser.add_argument("--full", action="store_true",
                        help="Score, diagnose and render the listening clips")
    parser.add_argument("--compare", action="store_true",
                        help="With --full, also render private recorded comparisons")
    parser.add_argument("--lab", action="store_true",
                        help="Measure the additional diagnostic suite after scoring")
    parser.add_argument("--lab-only", action="store_true",
                        help="Add diagnostics to the latest matching workspace report")
    parser.add_argument("--jobs", type=int, default=3, choices=range(1, 17),
                        help="Parallel patch probes in the diagnostic suite")
    args = parser.parse_args()
    if args.compare and not args.full:
        parser.error("--compare requires --full or use run --listen --compare")
    if args.full and args.lab_only:
        parser.error("--full and --lab-only cannot be combined")
    if (args.lab or args.lab_only or args.full) and (args.history or args.bin_dir):
        parser.error("Diagnostics require a current workspace build")
    names = args.instruments or PARTS
    if not set(names) <= set(PARTS) or len(set(names)) != len(names):
        parser.error("Unknown product")
    if args.bin_dir and len(names) != 1:
        parser.error("--bin-dir takes one instrument")
    if args.bin_dir and not args.revision:
        parser.error("--bin-dir requires --revision")
    if args.bin_dir:
        args.revision = git(
            ROOT / names[0],
            "rev-parse",
            "--verify",
            "--end-of-options",
            args.revision + "^{commit}",
        )
    if args.fetch and not os.environ.get("PULSO_RECORDINGS_URL"):
        parser.error("Supply PULSO_RECORDINGS_URL through the environment")
    if args.history:
        for name in names:
            folder = ROOT / name / "benchmark"
            base = json.loads((folder / "baseline.json").read_text())
            for path in sorted((folder / "runs").glob("*.json")):
                entry = json.loads(path.read_text())
                if entry["protocol"] != base["protocol"]:
                    print(name, path.name, "incompatible")
                    continue
                for k in ("verified", "provisional"):
                    if k in entry:
                        x = entry[k]["distance"]
                        print(
                            f"{name:9} {entry['measured'][:19]} {entry['revision'][:9]} {k:12} {x:.5f} delta {x - base[k]['distance']:+.5f}"
                        )
        return
    if args.lab_only:
        from lab import investigate

        for name in names:
            investigate(name, args.jobs)
        return
    api = Service() if args.fetch else None
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp) / "host"
        build_host(host, names[0])
        for name in names:
            try:
                product(ROOT, name, args, host, api)
                if args.lab or args.full:
                    from lab import investigate

                    investigate(name, args.jobs)
                if args.full:
                    # Use the media script's own dependency set. Keep encoder
                    # packages optional for read-only and measurement commands.
                    renderer = ["uv", "run", "--script", HERE / "listen.py"]
                    subprocess.run([*renderer, name], check=True)
                    if args.compare:
                        subprocess.run([*renderer, "--compare", name], check=True)
            except Exception as exc:
                raise RuntimeError(f"{name}: {exc}") from exc


if __name__ == "__main__":
    main()
