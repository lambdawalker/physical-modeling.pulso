#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.5.5", "imageio-ffmpeg==0.8.2"]
# ///
"""Render measured stereo VST3 clips or local comparisons with verified sample files."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from bench import (
    PARTS,
    RATE,
    ROOT,
    TAKES,
    Host,
    build_host,
    digest,
    dump,
    features,
    median,
    stereo_module,
    wav,
)
from report import generate, load_lab
from summary import published

# isort: split
from pages.scores import track_key


def sample_takes(folder, case, pool, velocity, hashes):
    folder = folder / "private"
    if pool != "values":
        folder = folder / pool
    for take in TAKES:
        name = f"{case['preset']}_{case['source']}_{velocity}_{take}.wav"
        raw = (folder / name).read_bytes()
        if digest(raw) != hashes[name]:
            raise ValueError(f"Reference digest mismatch for {name}")
        yield wav(raw)


def comparison(takes, references):
    # Equal time slots let the same four labels follow an MP3 through seeks.
    parts = []
    for pair in zip(takes[:2], references[:2], strict=True):
        for hit in pair:
            start = (100 + features(hit)["onset"] - 40) * RATE // 1000
            level = np.max(np.abs(hit), axis=1)
            last = np.flatnonzero(level > level.max() * 1e-4)[-1]
            stop = max(start + RATE // 2, last + RATE * 90 // 1000)
            part = hit[start:stop].copy()
            part[-480:] *= np.linspace(1, 0, 480)[:, None]
            parts.append(part)
    width = max(RATE * 4 // 5, max(map(len, parts)) + RATE // 8)
    audio = np.zeros((4, width, 2), dtype="<f4")
    for slot, hit in zip(audio, parts, strict=True):
        slot[: len(hit)] = hit
    return audio.reshape(-1, 2)


def clip(takes, row, *, reference=False):
    # Compare untrimmed takes with the measured side before shortening quiet gaps.
    if len(takes) != len(TAKES):
        raise ValueError("Incomplete preview takes")
    hits = [features(take) for take in takes]
    for key in ("db", "peak", "centroid", "tail", "onset"):
        value = median([hit[key] for hit in hits])
        field = "ref_" + key if reference else key
        if not np.isclose(value, row[field], rtol=1e-6, atol=1e-7):
            raise ValueError(
                f"Render mismatch at velocity {row['velocity']}: {field} {value} vs {row[field]}"
            )
    sequence = []
    for take in takes:
        # Keep 40 ms of pre-roll and at least 500 ms per hit. Only shorten
        # quiet tails, retaining another 90 ms after the last audible sample.
        level = np.max(np.abs(take), axis=1)
        end = np.flatnonzero(level > level.max() * 1e-4)[-1] + RATE * 90 // 1000
        part = take[RATE * 60 // 1000 : max(end, RATE * 56 // 100)].copy()
        part[-480:] *= np.linspace(1, 0, 480)[:, None]
        sequence.append(part)
    return np.concatenate(sequence).astype("<f4")


def encode(path, audio, quality=3):
    import imageio_ffmpeg

    # A seekable output lets LAME record encoder delay and padding.
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-i",
            "pipe:0",
            "-map_metadata",
            "-1",
            "-c:a",
            "libmp3lame",
            "-q:a",
            str(quality),
            path,
        ],
        input=audio.tobytes(),
        check=True,
    )


def trial_audio(sounds):
    """Equal integrated stereo energy, common duration and shared peak headroom."""
    parts = []
    for signal in sounds:
        start = (100 + features(signal)["onset"] - 40) * RATE // 1000
        window = signal[start : start + 74000]
        hit = np.zeros((74000, 2))
        hit[: len(window)] = window
        hit[-480:] *= np.linspace(1, 0, 480)[:, None]
        parts.append(hit / np.linalg.norm(hit))
    gain = 0.8 / max(np.max(abs(part)) for part in parts)
    return [(part * gain).astype("<f4") for part in parts]


def decode(path):
    import imageio_ffmpeg

    raw = subprocess.check_output(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-v",
            "error",
            "-i",
            path,
            "-f",
            "f32le",
            "-ac",
            "2",
            "-ar",
            str(RATE),
            "pipe:1",
        ]
    )
    return np.frombuffer(raw, "<f4").reshape(-1, 2)


def matched_encode(path, audio):
    """Check the actual MP3, including codec loss on bright, short impulses."""
    target = float(np.linalg.norm(audio))
    gain = 1.0
    closest, best = float("inf"), None
    # Short broadband hits may oscillate between two quantization levels.
    # Retry with a fresh gain and another rate curve if both initial passes
    # miss the limit. Always encode from uncompressed samples.
    for attempt, quality in enumerate((3, 3, 3, 0, 0, 0, 1, 1, 1, 2, 2, 2)):
        if attempt in (6, 9):
            if closest <= 0.05:
                break
            gain = 1.0
        encode(path, (audio * gain).astype("<f4"), quality=quality)
        actual = decode(path)
        if actual.shape != audio.shape or not np.isfinite(actual).all():
            raise ValueError("Invalid blind trial length or sample")
        level = float(np.linalg.norm(actual))
        if not level or not target:
            raise ValueError("Empty blind trial")
        error = abs(20 * np.log10(level / target))
        if error < closest and np.max(np.abs(actual)) < 1:
            if error <= 0.012:
                return
            closest, best = error, path.read_bytes()
        gain *= target / level
    if closest > 0.05:
        raise ValueError(f"Could not match the decoded blind trial ({closest:.3f} dB)")
    path.write_bytes(best)


def trial_files(stage, index, velocity, sounds):
    files = []
    for role, audio in zip(("a", "b", "ref"), trial_audio(sounds)):
        path = stage / "trial.mp3"
        matched_encode(path, audio)
        name = (
            f"trial-{index:02d}-{velocity}-{role}-{digest(path.read_bytes())[:12]}.mp3"
        )
        path.replace(stage / name)
        files.append(name)
    return files


def managed_files(index):
    paths = {name for tracks in index.get("clips", []) for name in tracks.values()}
    for row in index.get("solos", []):
        for sides in row.values():
            paths.update(sides.values())
    for row in index.get("blind", {}).get("tracks", []):
        for files in row.values():
            paths.update(files)
    return paths


def preview(stage, name, signal):
    path = stage / "clip.mp3"
    encode(path, signal)
    filename = f"{name}-{digest(path.read_bytes())[:12]}.mp3"
    path.replace(stage / filename)
    return filename


def render(name, host, paired=False):
    repo = ROOT / name
    folder = repo / "benchmark"
    run = published(folder)
    binary = stereo_module(repo)
    if not run or digest(binary.read_bytes()) != run["binary"]:
        raise ValueError(f"{name}: use the exact VST3 from the latest workspace report")
    lab = load_lab(folder, run)
    prior = lab.get("previous") if lab else None
    if prior:
        old_binary = folder / "private/builds" / (prior["binary"] + ".so")
        if (
            not old_binary.is_file()
            or digest(old_binary.read_bytes()) != prior["binary"]
        ):
            raise ValueError(f"{name}: missing or changed previous diagnostic VST3")
    output = folder / "private/comparison" if paired else folder
    output.mkdir(mode=0o700, exist_ok=True, parents=True)
    dest = output / "audio"
    locks = {}
    if paired:
        for pool in ["values", *run["validation"]]:
            lock = "references" if pool == "values" else pool
            locks[pool] = json.loads((folder / f"{lock}.json").read_text())
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        files, trials, solos = [], [], []
        for index, case in enumerate(run["cases"], 1):
            tracks, blind, solo = {}, {}, {}
            for pool in ["values", *run["validation"]]:
                # Match the benchmark's fresh instance per case and velocity set,
                # including all earlier takes that advance the player's state.
                player = Host(host, binary)
                previous = None
                try:
                    if prior:
                        previous = Host(host, old_binary)
                    for key, value in case["parameters"].items():
                        player.set(key, value)
                        if previous:
                            previous.set(key, value)
                    for row in case[pool]:
                        v = row["velocity"]
                        takes = [player.play(case["note"], v) for _ in TAKES]
                        key = track_key(pool, v, paired)
                        stem = f"{index:02d}-{key}"
                        audio = clip(takes, row)
                        if paired:
                            refs = list(sample_takes(folder, case, pool, v, locks[pool]))
                            sample = clip(refs, row, reference=True)
                            solo[key] = {
                                "vst": preview(stage, "vst-" + stem, audio),
                                "reference": preview(stage, "reference-" + stem, sample),
                            }
                            audio = comparison(takes, refs)
                            stem = "compare-" + stem
                        filename = preview(stage, stem, audio)
                        if key in tracks and tracks[key] != filename:
                            raise ValueError(
                                f"Different renders for the same stroke at {v}"
                            )
                        tracks[key] = filename
                        if previous:
                            earlier = [previous.play(case["note"], v) for _ in TAKES]
                            signals = [earlier[0], takes[0]]
                            if paired:
                                signals.append(refs[0])
                            blind[key] = trial_files(stage, index, key, signals)
                finally:
                    player.close()
                    if previous:
                        previous.close()
            files.append(tracks)
            trials.append(blind)
            solos.append(solo)
        if digest(binary.read_bytes()) != run["binary"]:
            raise ValueError("VST3 changed while rendering")
        manifest = {key: run[key] for key in ("binary", "protocol", "validation")}
        manifest["clips"] = files
        if prior:
            manifest["blind"] = {"previous": prior["binary"], "tracks": trials}
        if paired:
            manifest["paired"] = True
            manifest["solos"] = solos
        (stage / "index.json").write_text(dump(manifest))
        dest.mkdir(exist_ok=True)
        previous = dest / "index.json"
        old = json.loads(previous.read_text()) if previous.exists() else {}
        for path in stage.glob("*.mp3"):
            path.replace(dest / path.name)
        (stage / "index.json").replace(dest / "index.json")
        generate(folder, output)
        # Keep only this run's managed clips, never user files or references.
        active = managed_files(manifest)
        retired = managed_files(old) - active
        for path in dest.glob("*.mp3"):
            if (
                path.name in retired
                and digest(path.read_bytes())[:12] == path.stem.split("-")[-1]
            ):
                path.unlink()
        size = sum((dest / f).stat().st_size for f in active)
        print(f"{name} · {len(active)} clips, {size / 1024:.0f} KiB", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("instruments", nargs="*", help="Default to all seven instruments")
    cli.add_argument(
        "--compare",
        action="store_true",
        help="Build separate VST and recorded previews plus alternating pairs in benchmark/private/comparison",
    )
    args = cli.parse_args()
    names = args.instruments or PARTS
    if not set(names) <= set(PARTS):
        cli.error("Unknown instrument")
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp) / "host"
        build_host(host, names[0])
        for name in names:
            render(name, host, args.compare)


if __name__ == "__main__":
    main()
