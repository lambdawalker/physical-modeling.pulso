# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Prepare the reviewed listening previews for a single Pages report."""

import argparse
import json
import tempfile
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from listening import BUNDLES
from scores import measurements, stage_clips


def package(name):
    folder = BUNDLES.parents[3] / name / "benchmark"
    local = folder / "private/comparison"
    report = measurements((folder / "index.html").read_text())
    paired = measurements((local / "index.html").read_text())
    if report.get("paired") or not paired.get("solos") or any(
        report[key] != paired[key] for key in ("current", "lab")
    ):
        raise ValueError("Rebuild the public and paired reports for the same revision")
    audio = local / "audio"
    names = stage_clips(paired, audio, private=True)
    index = {key: paired[key] for key in ("clips", "solos", "blind")}
    index["build"] = {key: report["current"][key] for key in ("binary", "protocol", "validation")}
    dest = BUNDLES / f"{name.lower()}.zip"
    with tempfile.TemporaryDirectory(dir=BUNDLES) as staging:
        path = Path(staging) / dest.name
        with ZipFile(path, "w") as bundle:
            bundle.writestr(ZipInfo("index.json"), json.dumps(index, sort_keys=True, separators=(",", ":")))
            for clip in sorted(names):
                entry = audio / clip
                if entry.is_symlink() or entry.suffix != ".mp3":
                    raise ValueError(f"Unexpected preview {clip}")
                media = entry.read_bytes()
                if not (media.startswith(b"ID3") or media.startswith(b"\xff")) or len(media) > 1_000_000:
                    raise ValueError(f"Expected a short MP3 for {clip}")
                bundle.writestr(ZipInfo(clip), media)
        path.replace(dest)
    print(f"{dest.name} · {len(names)} approved MP3s")


if __name__ == "__main__":
    catalog = json.loads((BUNDLES.parent / "catalog.json").read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("instrument", choices=sorted(catalog))
    package(parser.parse_args().instrument)
