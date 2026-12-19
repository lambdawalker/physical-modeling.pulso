#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Inspect the Pulso workspace or clone missing sibling repositories."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HUB = Path(__file__).resolve().parents[1]
OWNER = "lambdawalker"
PROJECTS = {
    "Pulso": "physical-modeling.pulso",
    "Common": "physical-modeling.pulso.common",
    "Art": "physical-modeling.pulso.art",
    "Cuero": "physical-modeling.pulso.congas",
    "Dueto": "physical-modeling.pulso.bongos",
    "Foundry": "physical-modeling.pulso.cowbell",
    "Madera": "physical-modeling.pulso.clave",
    "Chispa": "physical-modeling.pulso.timbales",
    "Semilla": "physical-modeling.pulso.shakers",
    "Surco": "physical-modeling.pulso.scrapers",
}
SHARED_BUILD = PROJECTS.keys() - {"Pulso", "Common", "Art"}


def url(name, ssh=False):
    prefix = "git@github.com:" if ssh else "https://github.com/"
    return f"{prefix}{OWNER}/{PROJECTS[name]}.git"


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], text=True).strip()


def inspect(path, name):
    if not (path / ".git").exists():
        return "missing checkout" if not path.exists() else "no Git checkout here", False
    if Path(git(path, "rev-parse", "--show-toplevel")).resolve() != path.resolve():
        return "unexpected Git root", False

    issues = []
    head = git(path, "rev-parse", "--short", "HEAD")
    version = path / "VERSION"
    label = "v" + version.read_text().strip() if version.is_file() else ""
    valid = {url(name), url(name, True), url(name, True).replace("git@github.com:", "ssh://git@github.com/")}
    if "origin" not in git(path, "remote").splitlines():
        issues.append("missing origin")
    else:
        for flag in ([], ["--push"]):
            remote = git(path, "remote", "get-url", *flag, "origin")
            if remote.removesuffix(".git") not in {s.removesuffix(".git") for s in valid}:
                issues.append("unexpected origin")
                break
    if (path / ".gitmodules").exists():
        # Keep leading status markers. A normal, initialized submodule begins with a space.
        lines = subprocess.check_output(
            ["git", "-C", str(path), "submodule", "status", "--recursive"], text=True
        )
        if any(line.startswith(("-", "+", "U")) for line in lines.splitlines()):
            issues.append("check submodule status")
    if name in SHARED_BUILD:
        workflow = (path / ".github/workflows/release.yml").read_text()
        for library in ("Common", "Art"):
            sub = "Source/vendor/pulso/" + library.lower()
            entry = git(path, "ls-files", "--stage", "--", sub).split()
            if not entry or entry[0] != "160000":
                issues.append(f"missing {library} pin")
                continue
            actual = git(path, "config", "-f", ".gitmodules", "--get", f"submodule.{sub}.url")
            if actual != url(library):
                issues.append(f"check {library} URL")
            if library == "Common":
                ref = f"{OWNER}/{PROJECTS[library]}/.github/workflows/build-vst.yml@{entry[1]}"
                if not any(line.strip() == "uses: " + ref for line in workflow.splitlines()):
                    issues.append("workflow and Common pin differ")
    dirty = "local changes" if git(path, "status", "--porcelain") else "clean"
    detail = ", ".join(issues) if issues else "OK"
    return f"{head:<10} {label:<10} {dirty:<14} {detail}", not issues


def clone(path, name, ssh):
    if os.path.lexists(path):
        print(f"{name:<9} already exists, left untouched")
        return
    args = ["git"]
    if ssh:
        args += ["-c", "url.git@github.com:.insteadOf=https://github.com/"]
    # Keep the product history for regression fixtures without downloading the
    # full upstream graphics SDK histories in every instrument checkout.
    args += ["clone", "--recurse-submodules", "--shallow-submodules", "--jobs", "3",
             url(name, ssh), str(path)]
    subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("status", "check", "clone"))
    parser.add_argument("projects", nargs="*", help="Folder names. Default is all projects.")
    parser.add_argument("--ssh", action="store_true", help="Use SSH for new clones and their submodules")
    args = parser.parse_args()
    if args.ssh and args.command != "clone":
        parser.error("--ssh applies to clone")
    selected = args.projects or list(PROJECTS)
    if any(name not in PROJECTS for name in selected):
        parser.error("Choose from " + ", ".join(PROJECTS))

    failed = False
    for name in selected:
        path = HUB if name == "Pulso" else HUB.parent / name
        try:
            if args.command == "clone" and name != "Pulso":
                clone(path, name, args.ssh)
            detail, ok = inspect(path, name)
            print(f"{name:<9} {detail}")
            failed |= not ok and args.command != "status"
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"{name}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
