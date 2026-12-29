#!/usr/bin/env python3
"""Build offline reports from saved benchmark data. No recordings or VST3s needed."""

import argparse
import base64
import json
import os
import tempfile
from pathlib import Path

from summary import compare, published
from pages.scores import radar_widget, stage_clips, playback_description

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


def generate(folder, output_folder=None):
    output_folder = output_folder or folder
    base = read(folder / "baseline.json")
    name = base["plugin"]
    family = INSTRUMENTS[name]
    # Archived external binaries do not replace the latest workspace result.
    paths = sorted((folder / "runs").glob("*.json"), reverse=True)
    records = [read(path) for path in paths]
    if not any(not r["external"] for r in records) and (cached := published(folder)):
        records.append(cached)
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
    manifest = output_folder / "audio/index.json"
    if manifest.is_file():
        media = read(manifest)
        if all(media[k] == payload["current"][k] for k in ("binary", "protocol")):
            payload["clips"] = media["clips"]
            if media.get("paired"):
                payload["paired"] = True
            stage_clips(payload, manifest.parent)
    image = (ROOT / "Art/docs" / (family.lower() + ".png")).read_bytes()
    page = (
        (HERE / "template.html")
        .read_text(encoding="utf-8")
        .replace("@@RADAR@@", radar_widget())
    )
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )
    page = (
        page.replace("@@PLAYBACK@@", playback_description(payload))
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
