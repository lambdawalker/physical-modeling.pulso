"""Additional measurements on a pinned protocol 3 run, kept outside the headline score."""

import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import bench
import evidence
import numpy as np
import performance
import probes
from summary import published

VERSION = 1


def groups(cases):
    by_patch = {}
    for index, case in enumerate(cases):
        key = case["note"], tuple(sorted(case["parameters"].items()))
        by_patch.setdefault(key, []).append(index)
    return list(by_patch.values())


def analyze_hits(reference, generated, rows):
    _, measured = probes.measures(reference, generated)
    for actual, expected in zip(measured, rows, strict=True):
        for field in ("spectrum", "envelope", "db", "ref_db", "tail", "ref_tail"):
            if not np.isclose(actual[field], expected[field], rtol=1e-6, atol=1e-7):
                raise ValueError(
                    f"Diagnostic replay mismatch at {expected['velocity']}: {field}"
                )
    interval, intervals = evidence.bootstrap(reference, generated)
    velocities = []
    for ref, vst, bounds, row in zip(
        reference, generated, intervals, rows, strict=True
    ):
        left = evidence.consensus([a["paths"] for _, a in ref])
        right = evidence.consensus([a["paths"] for _, a in vst])
        velocities.append(
            {
                "velocity": row["velocity"],
                "interval": bounds,
                "map": evidence.difference_map(ref, vst),
                "modes": evidence.match_modes(left, right),
            }
        )
    return {"interval": interval, "hits": velocities}


def assess_group(context, indices):
    folder, run, binary, host, timer, inventories, prior, old_binary = context
    cases = [run["cases"][i] for i in indices]
    first = cases[0]
    product = run["plugin"]
    rows = [{} for _ in cases]
    for key, inventory in inventories.items():
        directory = folder / "private"
        if key != "values":
            directory /= key
        velocities = [row["velocity"] for row in first[key]]
        refs = [
            probes.reference(directory, case, inventory, velocities) for case in cases
        ]
        with probes.configured(host, binary, first) as player:
            audio = probes.render(
                player, first["note"], velocities=velocities, track=True
            )
        earlier = None
        if old_binary and (
            key == "values" or prior["validation"].get(key) == run["validation"][key]
        ):
            with probes.configured(host, old_binary, first) as player:
                earlier = probes.render(player, first["note"], velocities=velocities)
        for row, case, ref in zip(rows, cases, refs, strict=True):
            row[key] = analyze_hits(ref, audio, case[key])
            if earlier is not None:
                old, _ = probes.measures(ref, earlier)
                new, _ = probes.measures(ref, audio)
                row[key]["change"] = {
                    "delta": round(new["distance"] - old["distance"], 6),
                    "interval": evidence.paired_change(
                        evidence.replicates(ref, earlier),
                        evidence.replicates(ref, audio),
                    ),
                }
        # Only the fitting inventory may inform experiments or suggestions.
        if key == "values":
            shared = evidence.conflicts(indices, refs)
            for row, ref, peers in zip(rows, refs, shared, strict=True):
                row["peers"] = peers
                row["reference"] = probes.describe(ref[velocities.index(85)])
            trials = probes.sensitivity(host, binary, product, cases, refs, audio)
            for row, changes in zip(rows, trials, strict=True):
                row["trials"] = changes
    expression = probes.expression(host, binary, first)
    expression["performance"] = performance.perform(timer, host, binary, product, first)
    return rows, expression


def methods():
    files = [
        Path(__file__),
        *(Path(module.__file__) for module in (probes, evidence, performance)),
    ]
    files.append(Path(performance.__file__).with_suffix(".cpp"))
    return bench.digest(b"".join(file.read_bytes() for file in files))


def previous_build(folder, run, method):
    # Select the most recent distinct measured binary with a compatible method.
    for path in sorted((folder / "runs/lab").glob("*.json"), reverse=True):
        record = json.loads(path.read_text())
        if (
            record["binary"] != run["binary"]
            and record["protocol"] == run["protocol"]
            and record["method"] == method
            and record["version"] == VERSION
        ):
            # Blind comparisons and paired intervals require a replayable,
            # locally archived VST3. Cloned reports may lack those binaries.
            binary = folder / "private/builds" / (record["binary"] + ".so")
            if binary.is_file():
                if bench.digest(binary.read_bytes()) != record["binary"]:
                    raise ValueError("The archived diagnostic VST3 changed")
                return record
    return None


def next_steps(cases, results):
    # A control can improve one gesture and damage another. Only compare
    # settings that expose the same physical control on the same patch.
    linked = {}
    for i, (case, row) in enumerate(zip(cases, results, strict=True)):
        for trial in row["trials"]:
            key = (
                tuple(sorted(case["parameters"].items())),
                trial["control"],
                trial["to"],
            )
            linked.setdefault(key, []).append((i, trial))
    for trials in linked.values():
        for i, trial in trials:
            trial["risks"] = [
                k for k, other in trials if i != k and other["delta"] > 0.005
            ]
            trial["sharedDelta"] = round(
                float(np.mean([t["delta"] for _, t in trials])), 6
            )
    for row, case in zip(results, cases, strict=True):
        # Require directional agreement on two velocities and avoid proposing
        # controls that produced only numerical noise. Keep every trial visible.
        choices = [
            t
            for t in row["trials"]
            if t["delta"] < -0.00025 and sum(v < 0 for v in t["velocity"]) >= 2
        ]
        best = min(
            choices,
            key=lambda t: (bool(t["risks"]), t["interval"][1] >= 0, t["delta"]),
            default=None,
        )
        row["best"] = row["trials"].index(best) if best else None
        recurring = [p["peer"] for p in row["peers"] if p["conflict"]]
        row["review"] = recurring
        distinct = min(r["unique_reference_files"] for r in case["values"])
        if not case["verified"] or distinct < 3:
            row["evidence"] = (
                "Provisional" if not case["verified"] else "Repeated source"
            )
        elif best and best["interval"][1] < 0 and not best["risks"]:
            row["evidence"] = "Consistent"
        else:
            row["evidence"] = "Check by ear"


def assessment(folder, run, binary, host, timer, jobs):
    inventories = {}
    for key in ("values", *run["validation"]):
        lock = "references" if key == "values" else key
        inventory = json.loads((folder / (lock + ".json")).read_text())
        if (
            key != "values"
            and bench.digest(bench.dump(inventory).encode()) != run["validation"][key]
        ):
            raise ValueError(f"Changed {key} inventory")
        inventories[key] = inventory
    spec = json.loads((folder / "cases.json").read_text())
    signature = [bench.VERSION, bench.sha_tools(), spec, inventories["values"]]
    if run["protocol"] != bench.digest(bench.dump(signature).encode()):
        raise ValueError("The reference or scoring protocol changed")
    method = methods()
    prior = previous_build(folder, run, method)
    sets = groups(run["cases"])
    rows = [None] * len(run["cases"])
    patches = []
    old_binary = (
        folder / "private/builds" / (prior["binary"] + ".so") if prior else None
    )
    context = folder, run, binary, host, timer, inventories, prior, old_binary
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        tasks = [executor.submit(assess_group, context, indices) for indices in sets]
        for number, (indices, task) in enumerate(zip(sets, tasks, strict=True)):
            hits, patch = task.result()
            for index, hit in zip(indices, hits, strict=True):
                rows[index] = {**hit, "patch": number}
            patches.append(patch)
            print(f"{run['plugin']} performance {number + 1}/{len(sets)}", flush=True)

    next_steps(run["cases"], rows)
    result = {
        "version": VERSION,
        "method": method,
        "measured": datetime.now(UTC).isoformat(),
        "machine": performance.machine(),
        "frames": performance.FRAMES,
        "rate": bench.RATE,
        "time": evidence.TIME_EDGES,
        "hz": evidence.BAND_CENTERS.tolist(),
        "codes": evidence.CODES,
        "trackTimes": evidence.TRACK_TIMES,
        "samples": evidence.BOOTSTRAPS,
        "cases": rows,
        "patches": patches,
        **{k: run[k] for k in ("binary", "protocol", "revision", "validation")},
    }
    if prior:
        result["previous"] = {
            "revision": prior["revision"],
            "binary": prior["binary"],
            "measured": prior["measured"],
            "machine": prior["machine"],
            "cpu": [patch["performance"]["cpu"] for patch in prior["patches"]],
        }
    return result


def remember(folder, binary, result):
    raw = binary.read_bytes()
    if bench.digest(raw) != result["binary"]:
        raise ValueError("The binary changed during diagnostic playback")
    path = folder / "private/builds" / (result["binary"] + ".so")
    bench.write(path, raw)
    stamp = result["measured"].replace(":", "").replace("+0000", "Z")
    bench.write(folder / "runs/lab" / (stamp + ".json"), bench.dump(result).encode())


def investigate(product, jobs=2):
    from report import generate

    repo = bench.ROOT / product
    folder = repo / "benchmark"
    run = published(folder)
    binary = bench.stereo_module(repo)
    if not run or bench.digest(binary.read_bytes()) != run["binary"]:
        raise ValueError(
            f"Measure the current {product} VST3 before running diagnostics"
        )
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp) / "host"
        timer = Path(tmp) / "performance"
        bench.build_host(host, product)
        performance.build(timer, product)
        result = assessment(folder, run, binary, host, timer, jobs)
    remember(folder, binary, result)
    generate(folder)
