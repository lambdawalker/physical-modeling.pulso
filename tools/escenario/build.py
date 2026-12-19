#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Build an offline stage and compare fixed native performances with a local baseline."""
import argparse
import array
import base64
import concurrent.futures
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SOURCES = {
    "Foundry": ("bell", 60), "Cuero": ("conga", 36), "Dueto": ("bongo", 36),
    "Chispa": ("steel", 36), "Madera": ("wood", 60), "Semilla": ("grain", 36),
    "Surco": ("ridge", 36),
}


def performance(workspace, tmp, product):
    family, note = SOURCES[product]
    source = workspace / product / "Source"
    target = tmp / product
    args = [os.getenv("CXX", "c++"), "-std=c++20", "-O2", "-I", str(source),
            "-I", str(source / "vendor/pulso/common/include"),
            "-DFAMILY=" + family, "-DNOTE=" + str(note)]
    if family in ("grain", "ridge", "steel"):
        args += ["-DCOMPACT=" + product.lower()]
    subprocess.run(args + [str(HERE / "performance.cpp"), "-o", str(target)], check=True)
    for route in (1, 2):
        subprocess.run([target, str(route)], stdout=subprocess.DEVNULL, check=True)
    data = subprocess.check_output([target])
    if len(data) != 192000 or data != subprocess.check_output([target]):
        raise RuntimeError(product + " produced an incomplete or non-repeatable performance")
    return data


def windows(data):
    samples = array.array("h", data)
    if sys.byteorder != "little":
        samples.byteswap()
    result = []
    for i in range(0, len(samples), 2400):
        x = samples[i:i+2400]
        # RMS, difference energy and peak in 50 ms windows. The floor
        # prevents inaudible changes in the decay dominating comparisons.
        energy = sum(v*v for v in x) / len(x)
        high = sum((a-b)**2 for a, b in zip(x, x[1:])) / len(x)
        result.append([round(10*math.log10(max(100, v)/32768**2), 3)
                       for v in (energy, high, max(map(abs, x))**2)])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace", type=Path, default=HERE.parents[2])
    p.add_argument("-o", "--output", type=Path, default=Path("Escenario.html"))
    group = p.add_mutually_exclusive_group()
    group.add_argument("--baseline", type=Path, help="create a new local baseline JSON")
    group.add_argument("--check", type=Path, help="fail if a window changes by more than the tolerance")
    p.add_argument("--tolerance", type=float, default=1.0, help="dB, default 1")
    args = p.parse_args()
    if args.tolerance < 0 or not math.isfinite(args.tolerance):
        p.error("Use a finite nonnegative tolerance")
    if args.baseline and args.baseline.exists():
        p.error("Choose a fresh baseline path to keep the previous recording")
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(3) as pool:
        renders = dict(zip(SOURCES, pool.map(lambda name: performance(
            args.workspace.resolve(), Path(tmp), name), SOURCES)))
    measurements = {name: windows(data) for name, data in renders.items()}
    if args.baseline:
        with args.baseline.open("x") as dest:
            json.dump(measurements, dest, indent=2)
    if args.check:
        previous = json.loads(args.check.read_text())
        failed = False
        for name, current in measurements.items():
            old = previous[name]
            delta = max(abs(x-y) for a, b in zip(current, old, strict=True)
                        for x, y in zip(a, b, strict=True))
            print(f"{name:8}  {delta:.3f} dB  {'FAIL' if delta > args.tolerance else 'OK'}")
            failed |= delta > args.tolerance
        if failed:
            return 1
    document = (HERE / "stage.html").read_text()
    for script in ("sound.js", "app.js"):
        document = document.replace('<script src="'+script+'"></script>',
                                    "<script>\n"+(HERE / script).read_text()+"\n</script>")
    encoded = {name: base64.b64encode(data).decode("ascii") for name, data in renders.items()}
    args.output.write_text(document.replace("/* native */ {}", json.dumps(encoded)))
    print(f"Verified {len(renders)} native performances and all three routes. Open {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
