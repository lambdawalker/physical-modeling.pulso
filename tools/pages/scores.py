"""Capture numerical report data from the seven sibling repos for a reviewed Pages build."""

import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent


def radar_widget():
    directory = HERE.parent / "benchmark"
    return (
        (directory / "radar.html")
        .read_text()
        .replace("@@PLAYER@@", (directory / "player.html").read_text())
    )


def lab_widget():
    directory = HERE.parent / "benchmark"
    return (
        (directory / "lab.html")
        .read_text()
        .replace("@@BLIND_JS@@", (directory / "blind.js").read_text())
        .replace("@@LAB_JS@@", (directory / "lab.js").read_text())
    )


def edition(private, *, listen=False):
    if listen:
        return "Listening edition · Recorded comparisons"
    return "Private edition · Includes recordings" if private else "Public edition · Synthesized previews"


def playback_description(data):
    if data.get("solos"):
        return "Play the three VST3 or reference takes separately. Compare alternates one VST3 hit and one recorded hit twice."
    if data.get("paired"):
        return "Each round plays one VST3 hit followed by the matching recorded sample. Round two uses the second take from each source."
    return "Playback uses three takes from the current VST3. Open a local MP3 to compare by ear. The file stays in this tab and does not affect the measurements."


def copy_checked(source, dest, name):
    path = source / name
    if (
        path.is_symlink()
        or hashlib.sha256(path.read_bytes()).hexdigest()[:12]
        != path.stem.split("-")[-1]
    ):
        raise ValueError(f"Incorrect clip {path}")
    if dest:
        shutil.copyfile(path, dest / name)


def track_key(dataset, velocity, paired):
    # A second recording session can have the same velocities as the main set.
    # Public VST playback is identical for both. Private anchors must stay distinct.
    return f"session-{velocity}" if paired and dataset == "session" else str(velocity)


def stage_clips(data, source, dest=None, *, private=False):
    """Verify every clip against the report and require opt-in for recordings."""
    if bool(data.get("paired")) != private:
        raise ValueError(
            "Playback mode does not match the public or private destination"
        )
    if "solos" in data and (not private or not data.get("clips")):
        raise ValueError("Recorded previews require a private comparison")
    if not data.get("clips"):
        if data.get("blind"):
            raise ValueError("Blind comparison has no matching preview")
        return set()
    if dest:
        dest.mkdir(parents=True, exist_ok=True)
    staged = set()

    def stage(name):
        copy_checked(source, dest, name)
        staged.add(name)

    # Before separate source buttons, local pairs used the plain numeric name.
    prefix = "compare-" if private and "solos" in data else ""
    for i, (case, tracks) in enumerate(
        zip(data["current"]["cases"], data["clips"], strict=True), 1
    ):
        keys = {
            track_key(key, row["velocity"], private)
            for key in ["values", *data["current"]["validation"]]
            for row in case[key]
        }
        if set(tracks) != keys:
            raise ValueError(f"Preview velocities differ from case {i}")
        for v, name in tracks.items():
            if not re.fullmatch(r"(?:session-)?[0-9]{1,3}", v) or not re.fullmatch(
                rf"{prefix}{i:02d}-{v}-[0-9a-f]{{12}}[.]mp3", name
            ):
                raise ValueError(f"Unexpected clip name {name}")
            stage(name)
    if "solos" in data:
        for i, (tracks, solos) in enumerate(
            zip(data["clips"], data["solos"], strict=True), 1
        ):
            if solos.keys() != tracks.keys():
                raise ValueError(f"Missing preview velocity for case {i}")
            for v, sides in solos.items():
                if sides.keys() != {"vst", "reference"}:
                    raise ValueError(f"Missing preview side for case {i}")
                for side, name in sides.items():
                    if not re.fullmatch(rf"{side}-{i:02d}-{v}-[0-9a-f]{{12}}[.]mp3", name):
                        raise ValueError(f"Unexpected preview name {name}")
                    stage(name)
    if blind := data.get("blind"):
        if (
            blind["previous"] != data["lab"]["previous"]["binary"]
            or blind["previous"] == data["current"]["binary"]
        ):
            raise ValueError("Blind comparison revision mismatch")
        roles = ["a", "b", "ref"] if data.get("paired") else ["a", "b"]
        for i, (tracks, tests) in enumerate(
            zip(data["clips"], blind["tracks"], strict=True), 1
        ):
            if tests.keys() != tracks.keys():
                raise ValueError(f"Missing blind velocity for case {i}")
            for v, files in tests.items():
                for role, name in zip(roles, files, strict=True):
                    if not re.fullmatch(
                        rf"trial-{i:02d}-{v}-{role}-[0-9a-f]{{12}}[.]mp3", name
                    ):
                        raise ValueError(f"Unexpected blind clip name {name}")
                    stage(name)
    # A local Pages rebuild can reuse an existing output tree. Retire only
    # intact, content-addressed previews in that generated directory.
    if dest and dest.resolve() != source.resolve():
        for path in dest.glob("*.mp3"):
            if path.name in staged or path.is_symlink():
                continue
            if (
                re.fullmatch(
                    r"(?:trial-|reference-|vst-|compare-)?[0-9]{2}-(?:session-)?[0-9]{1,3}-(?:(?:a|b|ref)-)?[0-9a-f]{12}\.mp3",
                    path.name,
                )
                and hashlib.sha256(path.read_bytes()).hexdigest()[:12]
                == path.stem.split("-")[-1]
            ):
                path.unlink()
    return staged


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
        if data.get("paired"):
            raise ValueError("Private comparisons cannot enter Pages")
        stage_clips(data, page.parent / "audio")
        scores[name] = data
    (HERE / "scores.json").write_text(
        json.dumps(scores, indent=1, allow_nan=False) + "\n"
    )
