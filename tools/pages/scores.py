"""Capture numerical report data from the seven sibling repos for a reviewed Pages build."""

import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def radar_widget():
    directory = HERE.parent / "benchmark"
    return (directory / "radar.html").read_text().replace(
        "@@PLAYER@@", (directory / "player.html").read_text()
    )


def playback_description(data):
    if data.get("paired"):
        return "Each round plays one VST3 hit followed by the matching recorded sample. Round two uses the second take from each source."
    return "Playback uses three takes from the current VST3."


def stage_clips(data, source, dest=None):
    """Only publish indexed VST renders. Never copy a recording directory."""
    if not data.get("clips"):
        return
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
    for i, (case, tracks) in enumerate(zip(data["current"]["cases"], data["clips"], strict=True), 1):
        rows = (row for key in ["values", *data["current"]["validation"]] for row in case[key])
        if set(tracks) != {str(row["velocity"]) for row in rows}:
            raise ValueError(f"Preview velocities differ from case {i}")
        for v, name in tracks.items():
            if not re.fullmatch(rf"{i:02d}-{int(v)}-[0-9a-f]{{12}}[.]mp3", name):
                raise ValueError(f"Unexpected clip name {name}")
            path = source / name
            if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()[:12] != path.stem.split("-")[-1]:
                raise ValueError(f"Incorrect clip {path}")
            if dest:
                shutil.copyfile(path, dest / name)


def measurements(page):
    start = '<script id="measurements" type="application/json">'
    return json.loads(page.split(start, 1)[1].split("</script>", 1)[0])


if __name__ == "__main__":
    catalog = json.loads((HERE / "catalog.json").read_text())
    scores = {}
    for name in catalog:
        page = HERE.parents[2] / name / "benchmark/index.html"
        data = measurements(page.read_text())
        if data["current"]["plugin"] != name or not data["current"]["cases"]:
            raise ValueError(f"Unexpected report for {name}")
        stage_clips(data, page.parent / "audio")
        scores[name] = data
    (HERE / "scores.json").write_text(
        json.dumps(scores, indent=1, allow_nan=False) + "\n"
    )
