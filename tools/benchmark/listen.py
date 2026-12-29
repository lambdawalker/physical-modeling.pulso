#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy==2.5.5", "imageio-ffmpeg==0.8.2"]
# ///
"""Render only the current report's stereo VST3 output. No reference audio is read."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
import numpy as np

from bench import Host, PARTS, RATE, ROOT, TAKES, build_host, digest, dump, features, median
from report import generate
from summary import published


def clip(takes, row):
    # Check the actual, untrimmed signal against the recorded VST statistics.
    hits = [features(take) for take in takes]
    for key in ("db", "peak", "centroid", "tail", "onset"):
        value = median([hit[key] for hit in hits])
        if not np.isclose(value, row[key], rtol=1e-6, atol=1e-7):
            raise ValueError(f"Render mismatch at velocity {row['velocity']}: {key} {value} vs {row[key]}")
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


def encode(path, audio):
    # A seekable output lets LAME record encoder delay and padding.
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y",
        "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "pipe:0",
        "-map_metadata", "-1", "-c:a", "libmp3lame", "-q:a", "3", path,
    ], input=audio.tobytes(), check=True)


def render(name, host):
    repo = ROOT / name
    folder = repo / "benchmark"
    run = published(folder)
    binary = repo / f"bin/{name}.vst3/Contents/x86_64-linux/{name}.so"
    if not run or digest(binary.read_bytes()) != run["binary"]:
        raise ValueError(f"{name}: use the exact VST3 from the latest workspace report")
    dest = folder / "audio"
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp)
        files = []
        for index, case in enumerate(run["cases"], 1):
            tracks = {}
            for pool in ["values", *run["validation"]]:
                # Match the benchmark's fresh instance per case and velocity set,
                # including all earlier takes that advance the player's state.
                player = Host(host, binary)
                try:
                    for key, value in case["parameters"].items():
                        player.set(key, value)
                    for row in case[pool]:
                        v = row["velocity"]
                        takes = [player.play(case["note"], v) for _ in TAKES]
                        path = stage / "clip.mp3"
                        encode(path, clip(takes, row))
                        filename = f"{index:02d}-{v}-{digest(path.read_bytes())[:12]}.mp3"
                        if v in tracks and tracks[v] != filename:
                            raise ValueError(f"Different renders for the same stroke at {v}")
                        path.replace(stage / filename)
                        tracks[v] = filename
                finally:
                    player.close()
            files.append(tracks)
        if digest(binary.read_bytes()) != run["binary"]:
            raise ValueError("VST3 changed while rendering")
        manifest = {"binary": run["binary"], "protocol": run["protocol"], "clips": files}
        (stage / "index.json").write_text(dump(manifest))
        dest.mkdir(exist_ok=True)
        previous = dest / "index.json"
        old = json.loads(previous.read_text())["clips"] if previous.exists() else []
        for path in stage.glob("*.mp3"):
            path.replace(dest / path.name)
        (stage / "index.json").replace(dest / "index.json")
        generate(folder)
        # Keep only this run's managed clips, never user files or references.
        active = {filename for tracks in files for filename in tracks.values()}
        retired = {filename for tracks in old for filename in tracks.values()} - active
        for path in dest.glob("*.mp3"):
            if path.name in retired and digest(path.read_bytes())[:12] == path.stem.split("-")[-1]:
                path.unlink()
        size = sum((dest / f).stat().st_size for f in active)
        print(f"{name}: {len(active)} clips, {size / 1024:.0f} KiB", flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("instruments", nargs="*", help="Default to all seven instruments")
    names = cli.parse_args().instruments or PARTS
    if not set(names) <= set(PARTS):
        cli.error("Unknown instrument")
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp) / "host"
        build_host(host, names[0])
        for name in names:
            render(name, host)


if __name__ == "__main__":
    main()
