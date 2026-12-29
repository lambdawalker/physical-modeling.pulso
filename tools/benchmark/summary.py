#!/usr/bin/env python3
"""Summarize local Pulso scores without loading any instrument or recording."""

import argparse
import json
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pages.scores import measurements
from workspace import SHARED_BUILD


def compare(base, run):
    if base["plugin"] != run["plugin"] or run["protocol"] != base["protocol"]:
        raise ValueError("Incompatible results")
    if len(run["cases"]) != len(base["cases"]):
        raise ValueError("Incomplete result")
    for x, y in zip(run["cases"], base["cases"], strict=True):
        if any(
            x[k] != y[k] for k in ("preset", "source", "note", "parameters", "verified")
        ):
            raise ValueError("Comparisons must use identical profiles and strokes")
    for k, verified in (("verified", True), ("provisional", False)):
        if k not in base:
            continue
        cases = []
        for x, y in zip(run["cases"], base["cases"], strict=True):
            if x["verified"] == verified:
                cases.append((x["distance"] - y["distance"], x))
        diff = run[k]["distance"] - base[k]["distance"]
        if abs(diff - mean(change for change, _ in cases)) > 1e-9:
            raise ValueError("Summary disagrees with individual results")
        yield k, diff, cases


def published(folder):
    """Recover the reviewed build from a checkout without private run files."""
    page = folder / "index.html"
    if not page.exists():
        return None
    saved = measurements(page.read_text())["current"]
    base = json.loads((folder / "baseline.json").read_text())
    if saved["protocol"] != base["protocol"] or saved["external"]:
        return None
    list(compare(base, saved))
    return saved


def velocity_changes(base, run, verified):
    """Use after compare() has checked the profile and note mapping."""
    for before, after in zip(base["cases"], run["cases"], strict=True):
        if after["verified"] != verified:
            continue
        for a, b in zip(before["values"], after["values"], strict=True):
            if a["velocity"] != b["velocity"]:
                raise ValueError("Different velocities in the main comparison")
            yield b["distance"] - a["distance"], after, b["velocity"]


def summarize(folder, tolerance, history, against=None, per_velocity=False):
    base = json.loads((folder / "baseline.json").read_text())
    paths = sorted((folder / "runs").glob("*.json"))
    if against:
        older = json.loads(against.read_text())
        if older["protocol"] != base["protocol"] or older["plugin"] != base["plugin"]:
            raise ValueError(
                "Comparison target belongs to another instrument or protocol"
            )
        base = older
    failures = []
    current = []
    for path in paths:
        run = json.loads(path.read_text())
        if run["protocol"] != base["protocol"]:
            raise ValueError(f"Incompatible run {path.name}")
        if run["external"]:
            continue
        current.append((path, run))
    if not current and (saved := published(folder)):
        current.append((folder / "index.html", saved))
    if not current and against:
        current.append(
            (
                folder / "baseline.json",
                json.loads((folder / "baseline.json").read_text()),
            )
        )
    if not current:
        current.append((folder / "baseline.json", base))
    if not history:
        current = current[-1:]
    for path, run in current:
        for k, delta, cases in compare(base, run):
            stats = run[k]
            verdict = (
                "worse"
                if delta > tolerance
                else "better"
                if delta < -tolerance
                else "stable"
            )
            regressions = [(v, c) for v, c in cases if v > tolerance]
            gains = sum(v < -tolerance for v, _ in cases)
            if path.name == "baseline.json" and not against:
                verdict = "baseline"
            print(
                f"{run['plugin']:8} {run['revision'][:8]} {k:11} {stats['distance']:.5f} "
                f"{delta:+.5f} {verdict:8} {gains:2} improved {len(regressions):2} worse"
            )
            for change, c in sorted(regressions, key=lambda item: -item[0]):
                print(
                    f"  +{change:.5f} {c['preset']} / {c['source']} · {c['reference']} / {c['gesture']}"
                )
            if regressions:
                failures.append(k)
            if per_velocity:
                steps = list(velocity_changes(base, run, k == "verified"))
                rises = [hit for hit in steps if hit[0] > tolerance]
                closer = sum(diff < 0 for diff, _, _ in steps)
                print(
                    f"  {closer}/{len(steps)} steps closer, {len(rises)} above +{tolerance:g}"
                )
                for diff, c, velocity in sorted(rises, key=lambda row: -row[0]):
                    print(
                        f"  +{diff:.5f} {c['preset']} / {c['source']} · {c['reference']} · velocity {velocity}"
                    )
                if rises:
                    failures.append(f"{k} velocities")
    return failures


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("instruments", nargs="*")
    cli.add_argument("--history", action="store_true", help="List every workspace run")
    cli.add_argument(
        "--tolerance",
        type=float,
        default=0.005,
        help="Absolute distance change per stroke (default .005)",
    )
    cli.add_argument(
        "--fail-on-regression", action="store_true", help="Return 1 for a worse stroke"
    )
    cli.add_argument(
        "--per-velocity",
        action="store_true",
        help="Also check every main velocity for regressions",
    )
    cli.add_argument(
        "--against", type=Path, help="Compare one product to a saved JSON run"
    )
    args = cli.parse_args()
    if args.against and len(args.instruments) != 1:
        cli.error("Use --against with one instrument")
    if not 0 <= args.tolerance <= 1:
        cli.error("tolerance must be between zero and one")
    failed = False
    for name in args.instruments or sorted(SHARED_BUILD):
        if name not in SHARED_BUILD:
            cli.error(f"Unknown instrument {name}")
        try:
            failures = summarize(
                ROOT / name / "benchmark",
                args.tolerance,
                args.history,
                args.against,
                args.per_velocity,
            )
            failed |= bool(failures)
        except (OSError, KeyError, ValueError) as exc:
            cli.error(f"{name}: {exc}")
    return int(args.fail_on_regression and failed)


if __name__ == "__main__":
    sys.exit(main())
