#!/usr/bin/env python3
"""Build offline reports from saved benchmark data. No recordings or VST3s needed."""

import argparse
import base64
import json
import os
import tempfile
from pathlib import Path

from summary import compare, published

# summary adds the shared tools directory when run from a product checkout.
# isort: split
from pages.scores import (
    edition,
    lab_widget,
    measurements,
    playback_description,
    radar_widget,
    stage_clips,
)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INSTRUMENTS = {
    "Chispa": "Timbales",
    "Cuero": "Congas",
    "Dueto": "Bongos",
    "Foundry": "Cowbells",
    "Madera": "Blocks",
    "Semilla": "Shakers",
    "Surco": "Scrapers",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_checkout_audio(folder, payload):
    """Write a local playback index after stage_clips has checked the private media."""
    index = folder / "checkout.js"
    if not payload.get("paired") or not payload.get("solos"):
        index.unlink(missing_ok=True)
        return
    run = payload["current"]
    media = {key: run[key] for key in ("binary", "protocol")}
    media["validation"] = run.get("validation", {})
    media["edition"] = edition(True)
    media["help"] = playback_description(payload)
    media.update({key: payload[key] for key in ("solos", "clips", "blind") if key in payload})
    # Browsers restrict fetch() for file: documents. A classic script also
    # works when the musician opens the offline report by double-clicking it.
    body = json.dumps(media, allow_nan=False, separators=(",", ":"))
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temp:
        temp.write(f"loadLocalComparison({body});\n".encode())
    os.replace(temp.name, index)


def load_lab(folder, run):
    """Resolve the supplemental data by binary, scoring protocol and validation set."""

    def matches(data):
        return (
            data
            and data.get("version") == 1
            and all(data.get(key) == run[key] for key in ("binary", "protocol"))
            and data.get("validation") == run.get("validation", {})
            and len(data.get("cases", [])) == len(run["cases"])
        )

    for path in sorted((folder / "runs/lab").glob("*.json"), reverse=True):
        data = read(path)
        if matches(data):
            return data
    page = folder / "index.html"
    if page.is_file():
        data = measurements(page.read_text()).get("lab")
        if matches(data):
            return data
    return None


def generate(folder, output_folder=None):
    output_folder = output_folder or folder
    base = read(folder / "baseline.json")
    name = base["plugin"]
    family = INSTRUMENTS[name]
    # Archived external binaries do not replace the latest workspace result.
    paths = sorted((folder / "runs").glob("*.json"), reverse=True)
    records = [read(path) for path in paths]
    published_targets = []
    if not any(not r["external"] for r in records) and (cached := published(folder)):
        records.append(cached)
        published_targets = measurements((folder / "index.html").read_text())["targets"]
    records.append(base)
    records.extend(map(read, sorted(folder.glob("previous-*.json"))))
    distinct = {}
    for result in records:
        list(compare(base, result))
        identity = (result["binary"], result["external"])
        # A v1 baseline can have a second measurement with v2 detail.
        previous = distinct.get(identity)
        if previous is None or (
            result.get("diagnostics") and not previous.get("diagnostics")
        ):
            distinct[identity] = result
    builds = list(distinct.values())
    current = next(i for i, r in enumerate(builds) if not r["external"])
    # Keep the latest detailed run and each distinct build as a comparison
    # target. The full per-hit history remains available separately on disk.
    comparisons = [base]
    known = {base["binary"], builds[current]["binary"]}
    for run in builds:
        if run["binary"] not in known:
            comparisons.append(run)
            known.add(run["binary"])

    def diagnostics(target):
        latest = builds[current]
        method = latest.get("diagnostics")
        if not method or target["binary"] == latest["binary"]:
            return {}
        match = next(
            (
                r
                for r in builds
                if r["binary"] == target["binary"] and r.get("diagnostics") == method
            ),
            None,
        )
        if not match:
            return {}
        result = {}
        for key in ["values", *latest["validation"]]:
            if (
                key != "values"
                and match["validation"].get(key) != latest["validation"][key]
            ):
                continue
            result[key] = [
                [
                    {
                        k: row["acoustic"][k]
                        for k in (
                            "evolution",
                            "attack",
                            "auditory",
                            "mode_hz",
                            "loss_db",
                            "variation",
                        )
                    }
                    | {"radar": row["radar"]}
                    | ({"distance": row["distance"]} if key == "values" else {})
                    for row in c[key]
                ]
                for c in match["cases"]
            ]
        return result

    payload = {
        "current": builds[current],
        "baseline": base["binary"],
        "targets": [
            {
                key: b[key]
                for key in ("revision", "binary", "measured", "dirty", "external")
            }
            | {
                "isBaseline": b["binary"] == base["binary"],
                "diagnostics": diagnostics(b),
                "scores": [case["distance"] for case in b["cases"]],
            }
            for b in comparisons
        ],
    }
    # A fresh checkout has report summaries but no private run archive.
    # Keep its selectable comparisons when regenerating just the interface.
    if published_targets:
        by_binary = {item["binary"]: item for item in published_targets}
        for item in payload["targets"]:
            if item["diagnostics"] or item["binary"] not in by_binary:
                by_binary[item["binary"]] = item
        payload["targets"] = list(by_binary.values())
    lab = load_lab(folder, payload["current"])
    if lab:
        payload["lab"] = lab
    manifest = output_folder / "audio/index.json"
    if manifest.is_file():
        media = read(manifest)
        run = payload["current"]
        if all(media[k] == run[k] for k in ("binary", "protocol")) and media.get(
            "validation", {}
        ) == run.get("validation", {}):
            payload["clips"] = media["clips"]
            if media.get("paired"):
                payload["paired"] = True
            if "solos" in media:
                payload["solos"] = media["solos"]
            if (
                lab
                and media.get("blind")
                and media["blind"]["previous"] == lab.get("previous", {}).get("binary")
            ):
                payload["blind"] = media["blind"]
            stage_clips(
                payload,
                manifest.parent,
                private=output_folder == folder / "private/comparison",
            )
    image = (ROOT / "Art/docs" / (family.lower() + ".png")).read_bytes()
    page = (
        (HERE / "template.html")
        .read_text(encoding="utf-8")
        .replace("@@RADAR@@", radar_widget())
        .replace("@@LAB@@", lab_widget())
    )
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )
    checkout = ""
    if output_folder == folder and payload.get("clips"):
        loader = (HERE / "checkout.js").read_text(encoding="utf-8")
        checkout = f'<script id="checkoutAudio">\n{loader}</script>'
    page = (
        page.replace("@@PLAYBACK@@", playback_description(payload))
        .replace("@@CHECKOUT@@", checkout)
        .replace("@@EDITION@@", edition(payload.get("paired")))
        .replace("@@NAME@@", name)
        .replace("@@FAMILY@@", family)
        .replace("@@MODEL@@", base64.b64encode(image).decode())
        .replace("@@DATA@@", data)
    )
    if output_folder != folder:
        for file in ("baseline.json", "cases.json"):
            (output_folder / file).write_bytes((folder / file).read_bytes())
    output = output_folder / "index.html"
    with tempfile.NamedTemporaryFile(dir=output_folder, delete=False) as temp:
        temp.write(page.encode())
    os.chmod(temp.name, 0o644)
    os.replace(temp.name, output)
    if output_folder == folder / "private/comparison" and manifest.parent.is_dir():
        write_checkout_audio(manifest.parent, payload)
    return output


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("instruments", nargs="*", help="Default to all instruments")
    args = cli.parse_args()
    for name in args.instruments or INSTRUMENTS:
        if name not in INSTRUMENTS:
            cli.error(f"Unknown instrument {name}")
        print(generate(ROOT / name / "benchmark"))


if __name__ == "__main__":
    main()
