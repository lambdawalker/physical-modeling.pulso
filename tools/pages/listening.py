"""Use the explicitly reviewed MP3 set for the hosted listening player."""

import json
import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

from scores import stage_clips

BUNDLES = Path(__file__).resolve().parent / "listening"


def listening_page(report, dest):
    """Bind the report to its approved MP3s. Never discover media in a worktree."""
    current = report["current"]
    slug = current["plugin"].lower()
    if not slug.isascii() or not slug.isalpha() or report.get("paired") or "solos" in report:
        raise ValueError("Expected the synthesized report for a named instrument")
    # A new build or case inventory always needs a new explicit review.
    with ZipFile(BUNDLES / f"{slug}.zip") as bundle:
        index = json.loads(bundle.read("index.json"))
        identity = {key: current[key] for key in ("binary", "protocol", "validation")}
        if index.pop("build") != identity:
            raise ValueError(f"Listening preview build mismatch for {slug}")
        if set(index) != {"blind", "clips", "solos"}:
            raise ValueError("Unexpected listening preview fields")
        data = dict(report, **index, paired=True)
        if len(bundle.namelist()) != len(set(bundle.namelist())):
            raise ValueError("Duplicate listening archive entry")
        # Read only strict content-addressed MP3 names. A temporary extraction
        # also lets stage_clips check the take, velocity and A/B role of each file.
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            for item in bundle.infolist():
                if item.filename == "index.json":
                    continue
                if not re.fullmatch(r"[a-z0-9-]{1,85}[.]mp3", item.filename) or item.file_size > 1_000_000:
                    raise ValueError(f"Unexpected listening archive member {item.filename}")
                (source / item.filename).write_bytes(bundle.read(item))
            names = stage_clips(data, source, private=True)
            if names | {"index.json"} != set(bundle.namelist()):
                raise ValueError("Unlisted listening preview")
            if dest:
                stage_clips(data, source, dest, private=True)
    return data
