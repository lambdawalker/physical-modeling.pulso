#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check verified stroke and velocity distances in saved Pulso reports."""
import argparse
import json
from pathlib import Path

from summary import ROOT, SHARED_BUILD, compare
from pages.scores import measurements


def check(folder: Path, limit: float):
    baseline = json.loads((folder / "baseline.json").read_text())
    report = measurements((folder / "index.html").read_text())["current"]
    # Validate protocol, case mapping and the aggregate against the baseline.
    list(compare(baseline, report))
    worst = {}
    errors = []
    for base, case in zip(baseline["cases"], report["cases"], strict=True):
        if not case["verified"]:
            continue
        label = f"{case['gesture']} / {case['reference']}"
        velocities = [v["velocity"] for v in case["values"]]
        if not velocities or velocities != [v["velocity"] for v in base["values"]]:
            raise ValueError(f"Incomplete velocity coverage for {label}")
        for row in [case, *case["values"]]:
            kind = "velocity" if "velocity" in row else "stroke"
            value = row["distance"]
            worst[kind] = max(worst.get(kind, 0), value)
            if not 0 <= value <= limit:
                errors.append(f"{label} {row.get('velocity', 'mean')} scored {value:.5f}")
    if not worst:
        raise ValueError("No verified measurements in this report")
    print(f"{report['plugin']} {report['revision'][:12]} · worst stroke "
          f"{worst['stroke']:.5f} · worst velocity {worst['velocity']:.5f}")
    return errors


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("instruments", nargs="+", choices=sorted(SHARED_BUILD))
    cli.add_argument("--limit", required=True, type=float)
    args = cli.parse_args()
    if not 0 <= args.limit <= 1:
        cli.error("The distance limit must be between zero and one")
    errors = []
    for name in args.instruments:
        try:
            errors.extend(check(ROOT / name / "benchmark", args.limit))
        except (OSError, ValueError, KeyError, IndexError) as exc:
            cli.error(f"{name} {exc}")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
