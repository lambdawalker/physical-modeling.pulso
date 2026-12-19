#!/usr/bin/env python3
"""Generate and audit Pulso's two library pins without updating a submodule checkout."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from workspace import OWNER, PROJECTS, url

LIBRARIES = ("common", "art")
LOCK = "dependencies.json"
WORKFLOW = ".github/workflows/release.yml"
CALLER = OWNER + "/" + PROJECTS["Common"] + "/.github/workflows/build-vst.yml@"
SEMVER = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
# Historical releases predate library tags. Never treat these suggestions as
# actual tags in a release check, an upgrade proposal or a suite snapshot.
BASELINES = {
    "common": {
        "1.0.0": "a01391b1c4d97d00c44a41f5ddcd12028b552666",
        "1.1.0": "e5dc8e7bfef94a0f2e9fe311969d0f9283dc164f",
    },
    "art": {
        "1.0.0": "5c77963632bfb932cb47a46a8427b4f267616af8",
        "1.1.0": "bf2be3533700ec0c02fe5fc92a7d1429d90b154c",
    },
}


def git(folder, *args):
    return subprocess.check_output(["git", "-C", str(folder), *args], text=True).strip()


def number(version):
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        raise ValueError(f"Expected a stable X.Y.Z version, got {version!r}")
    return tuple(map(int, version.split(".")))


def parse_tags(lines):
    """Annotated tags advertise both the tag object and its peeled commit."""
    refs = {}
    for line in lines.splitlines():
        sha, ref = line.split()
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("Invalid tag object ID")
        refs[ref] = sha
    prefix = "refs/tags/v"
    return {ref[len(prefix):]: refs.get(ref + "^{}", sha)
            for ref, sha in refs.items()
            if ref.startswith(prefix) and SEMVER.fullmatch(ref[len(prefix):])}


def catalog():
    result = {}
    for lib in LIBRARIES:
        refs = git(".", "ls-remote", "--tags", url(lib.title()), "refs/tags/v*")
        result[lib] = parse_tags(refs)
        for version, expected in BASELINES[lib].items():
            if result[lib].get(version, expected) != expected:
                raise ValueError(f"{lib} v{version} disagrees with the original Pulso pin")
    return result


def module(lib):
    return "Source/vendor/pulso/" + lib


def pins(folder, *, repair=False):
    result = {}
    for lib in LIBRARIES:
        path = module(lib)
        entry = git(folder, "ls-files", "--stage", "--", path).split()
        if len(entry) != 4 or entry[0] != "160000" or entry[2:] != ["0", path]:
            raise ValueError(f"Expected one staged gitlink for {path}")
        for field, value in (("path", path), ("url", url(lib.title()))):
            key = f"submodule.{path}.{field}"
            if git(folder, "config", "-f", ".gitmodules", "--get-all", key) != value:
                raise ValueError(f"Unexpected {key}")
        result[lib] = entry[1]
    text = (folder / WORKFLOW).read_text()
    found = re.findall(r"(?m)^\s*uses:\s*" + re.escape(CALLER) + r"([0-9a-f]{40})\s*$", text)
    if len(found) != 1 or (not repair and found[0] != result["common"]):
        raise ValueError("Expected one reusable build workflow at the Common gitlink SHA")
    return result, found[0]


def resolve(commits, tags, *, planned=False):
    result = {}
    for lib, sha in commits.items():
        candidates = {**(BASELINES[lib] if planned else {}), **tags[lib]}
        version = max((v for v, target in candidates.items() if target == sha),
                      key=number, default=None)
        result[lib] = {"version": version, "commit": sha}
    return result


def check(folder, tags, *, release=False, legacy=False):
    commits, _ = pins(folder)
    path = folder / LOCK
    if legacy and not path.exists():
        return resolve(commits, tags)
    lock = json.loads(path.read_text())
    if not isinstance(lock, dict) or set(lock) != set(LIBRARIES):
        raise ValueError(f"Expected common and art in {LOCK}")
    for lib, sha in commits.items():
        value = lock[lib]
        if not isinstance(value, dict) or set(value) != {"version", "commit"} or value["commit"] != sha:
            raise ValueError(f"{lib} gitlink {sha} disagrees with {LOCK}")
        version = value["version"]
        if version is not None:
            number(version)
            target = tags[lib].get(version)
            if target == sha:
                continue
            if target or BASELINES[lib].get(version) != sha:
                raise ValueError(f"{lib} v{version} does not resolve to {sha}")
        if release:
            raise ValueError(f"Release requires a published {lib} tag for {sha}")
        print(f"Warning: {lib} {sha} awaits a stable tag. Release blocked.", file=sys.stderr)
    return lock


def write(folder, lock, old_workflow):
    """Do not modify a contributor's checked-out library files."""
    path = folder / WORKFLOW
    new = lock["common"]["commit"]
    if new != old_workflow:
        path.write_text(path.read_text().replace(CALLER + old_workflow, CALLER + new))
    (folder / LOCK).write_text(json.dumps(lock, indent=2) + "\n")


def sync(folder, tags):
    commits, old = pins(folder, repair=True)
    write(folder, resolve(commits, tags, planned=True), old)
    return check(folder, tags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["sync", "check"])
    parser.add_argument("folder", type=Path, nargs="?", default=Path.cwd())
    parser.add_argument("--release", action="store_true", help="require actual stable tags")
    args = parser.parse_args()
    if args.command == "sync" and args.release:
        parser.error("Use check --release after sync")
    tags = catalog()
    lock = (sync(args.folder, tags) if args.command == "sync" else
            check(args.folder, tags, release=args.release))
    print(json.dumps(lock, indent=2))


if __name__ == "__main__":
    main()
