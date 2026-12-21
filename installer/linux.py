"""Offline Debian/Ubuntu amd64 setup. Only system tools and the Python standard library."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

STATE = Path("/var/lib/pulso-suite/excluded.json")
DEFAULT = Path("/usr/lib/vst3")


def stems(product):
    return [product["name"] + mode + product.get("bundleSuffix", "") for mode in ("", "Multi")]


def inspect(p, destination, repair):
    package = p["debian"]
    result = subprocess.run(["dpkg-query", "-W", "-f=${db:Status-Status} ${Version}", package],
                            text=True, capture_output=True, env=dict(os.environ, LC_ALL="C"))
    if result.returncode and "no packages found matching" not in result.stderr:
        raise RuntimeError(result.stderr)
    status, _, version = result.stdout.partition(" ")
    record = Path("/var/lib") / package / "vst3-dir"
    if status in ("", "config-files", "not-installed"):
        return "-", "Install", destination
    folder = Path(record.read_text().rstrip("\n")) if record.exists() else destination
    compare = subprocess.run(["dpkg", "--compare-versions", version, "gt", p["version"]])
    if compare.returncode == 0:
        return version, "Newer", folder
    if compare.returncode != 1:
        raise RuntimeError("Cannot compare versions for " + package)
    if version != p["version"]:
        return version, "Update", folder
    name = p["name"]
    base = Path("/usr/lib") / package
    binaries = [base / name, base / "libSDL2-2.0.so.0"]
    for variant in stems(p):
        bundle = folder / (variant + ".vst3")
        if not bundle.is_symlink() or bundle.readlink() != base / "vst3" / bundle.name:
            repair = True
        binaries.append(bundle / "Contents/x86_64-linux" / (variant + ".so"))
    if status != "installed" or any(not f.is_file() or not f.stat().st_size for f in binaries):
        repair = True
    return version, "Repair" if repair else "Current", folder


def preflight(product, folder):
    source = Path("/usr/lib") / product["debian"] / "vst3"
    if (not folder.is_absolute() or folder.resolve() == Path("/") or
            folder.resolve().is_relative_to(source) or any(c in str(folder) for c in "\r\n")):
        raise ValueError(f"Invalid VST3 destination {folder}")
    for stem in stems(product):
        target = folder / (stem + ".vst3")
        if os.path.lexists(target) and not (target.is_symlink() and target.readlink() == source / target.name):
            raise ValueError(f"Refusing to replace {target}")


def install(archive, selected, temp, remove_previous=False):
    packages = []
    selections = []
    for p, folder in selected:
        preflight(p, folder)
        asset = p["assets"]["linux"]
        data = archive.read(asset["file"])
        if hashlib.sha256(data).hexdigest() != asset["sha256"]:
            raise ValueError("Damaged installer for " + p["name"])
        file = temp / asset["file"]
        file.write_bytes(data)
        packages.append(file)
        key = p["debian"]
        selections.append(f"{key} {key}/vst3-dir string {folder}\n")
        if p.get("bundleSuffix"):
            keep = "false" if remove_previous else "true"
            selections.append(f"{key} {key}/keep-previous boolean {keep}\n")
    if not packages:
        return
    # Resolve dependencies without changing the system or downloading packages.
    simulation = subprocess.check_output(
        ["apt-get", "--simulate", "--no-download", "--no-remove", "--no-install-recommends",
         "install", *packages], text=True, env=dict(os.environ, LC_ALL="C"))
    required = {line.split()[1].split(":")[0] for line in simulation.splitlines() if line.startswith("Inst ")}
    missing = required - {p["debian"] for p, _ in selected}
    if missing:
        raise RuntimeError("Install these system dependencies first: " + ", ".join(sorted(missing)))
    for _, folder in selected:
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder):
            pass
    subprocess.run(["debconf-set-selections"], input="".join(selections), text=True, check=True)
    subprocess.run(["dpkg", "--refuse-downgrade", "-i", *packages], check=True,
                   env=dict(os.environ, DEBIAN_FRONTEND="noninteractive"))
    for p, folder in selected:
        if inspect(p, folder, False)[1:] != ("Current", folder):
            raise RuntimeError("Installation check failed for " + p["name"])


def main(archive):
    manifest = json.loads(archive.read("pulso-suite.json"))
    products = manifest["instruments"]
    parser = argparse.ArgumentParser(description="Pulso Suite " + manifest["version"])
    parser.add_argument("--yes", action="store_true", help="Apply the displayed changes without prompting")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--vst3-dir", type=Path, help="Absolute folder for new instruments")
    parser.add_argument("--only", help="Comma-separated instruments to include, remembered on future runs")
    parser.add_argument("--repair", action="store_true", help="Reinstall selected matching versions")
    parser.add_argument("--remove-previous", action="store_true",
                        help="Remove the previous VST3 pair on selected versioned updates")
    args = parser.parse_args()
    names = {p["name"] for p in products}
    excluded = set(json.loads(STATE.read_text())) if STATE.exists() else set()
    if args.only is not None:
        chosen = set(args.only.split(","))
        if chosen - names:
            parser.error("Choose from " + ", ".join(sorted(names)))
        excluded = (excluded - names) | (names - chosen)
    interactive = not (args.yes or args.dry_run)
    print(f"Pulso Suite {manifest['version']}  ·  Stereo + Multi VST3, CLAP when included, and standalone apps")
    folder = args.vst3_dir or DEFAULT
    if interactive and not args.vst3_dir:
        folder = Path(input(f"New VST3 directory [{folder}] ").strip() or folder)
    selected = []
    updating = False
    for p in products:
        name = p["name"]
        current, action, path = inspect(p, folder, args.repair)
        enabled = name not in excluded
        print(f"{name:10} {current:10} → {p['version']:10} {action:9} {path}"
              + ("" if enabled else " (excluded)"))
        if interactive and args.only is None and action in ("Install", "Update", "Repair"):
            answer = input("Include? " + ("[Y/n] " if enabled else "[y/N] ")).lower()
            if answer:
                enabled = answer in {"y", "yes"}
            if enabled:
                excluded.discard(name)
            else:
                excluded.add(name)
        if enabled and action in ("Install", "Update", "Repair"):
            preflight(p, path)
            selected.append((p, path))
            if action == "Update" and p.get("bundleSuffix"):
                updating = True
    if args.dry_run:
        return
    if os.geteuid() != 0:
        parser.error("Run with sudo to install, or use --dry-run to inspect.")
    if interactive and updating and not args.remove_previous:
        args.remove_previous = input("Remove previous VST3s for selected updates? "
                                     "Older projects may need them. [y/N] ").lower() in {"yes", "y"}
    if interactive and input(f"Apply {len(selected)} changes and save selection? [y/N] ").lower() not in {"y", "yes"}:
        return
    with tempfile.TemporaryDirectory() as temp:
        install(archive, selected, Path(temp), updating and args.remove_previous)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(sorted(excluded)))
    print("Done. Rescan VST3 and CLAP plug-ins in your DAW.")


if __name__ == "__main__":
    try:
        with zipfile.ZipFile(sys.argv[0]) as package:
            main(package)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
