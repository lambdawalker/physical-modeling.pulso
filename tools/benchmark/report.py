#!/usr/bin/env python3
"""Build offline reports from saved benchmark data. No recordings or VST3s needed."""

import argparse
import base64
import json
import os
import tempfile
from pathlib import Path

from summary import compare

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


def generate(folder):
    base = read(folder / "baseline.json")
    name = base["plugin"]
    family = INSTRUMENTS[name]
    builds = []
    seen = set()
    # An archived build can be rendered today. Its timestamp does not make it
    # the active workspace build. Keep the newest local measurement first.
    paths = sorted((folder / "runs").glob("*.json"), reverse=True)
    for path in [
        *paths,
        folder / "baseline.json",
        *sorted(folder.glob("previous-*.json")),
    ]:
        result = read(path)
        list(compare(base, result))
        identity = (result["binary"], result["external"])
        if identity in seen:
            continue
        seen.add(identity)
        builds.append(result)
    current = next(i for i, r in enumerate(builds) if not r["external"])
    # Keep the latest detailed run and each distinct build as a comparison
    # target. The full per-hit history remains available separately on disk.
    comparisons = [base]
    known = {base["binary"], builds[current]["binary"]}
    for run in builds:
        if run["binary"] not in known:
            comparisons.append(run)
            known.add(run["binary"])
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
                "scores": [case["distance"] for case in b["cases"]],
            }
            for b in comparisons
        ],
    }
    image = (ROOT / "Art/docs" / (family.lower() + ".png")).read_bytes()
    page = (HERE / "template.html").read_text(encoding="utf-8")
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )
    page = (
        page.replace("@@NAME@@", name)
        .replace("@@FAMILY@@", family)
        .replace("@@MODEL@@", base64.b64encode(image).decode())
        .replace("@@DATA@@", data)
    )
    output = folder / "index.html"
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temp:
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
