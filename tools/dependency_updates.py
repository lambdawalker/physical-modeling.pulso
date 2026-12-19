#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Report Pulso versions and optionally open a tested update PR for each instrument."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from dependencies import (LIBRARIES, LOCK, WORKFLOW, catalog, check, git, module,
                          number, pins, resolve, write)
from workspace import OWNER, PROJECTS, SHARED_BUILD, url


def checkout(folder, product, version=None):
    """Always fetch a specific ref. Never run code from a consumer in the bot job."""
    if product not in SHARED_BUILD:
        raise ValueError("Unknown instrument")
    ref = "refs/heads/main"
    if version is not None:
        number(version)
        ref = "refs/tags/v" + version
    folder.mkdir()
    git(folder, "init", "-q")
    git(folder, "remote", "add", "origin", url(product))
    git(folder, "fetch", "-q", "--depth=1", "--no-tags", "--filter=blob:none", "origin", ref)
    git(folder, "sparse-checkout", "set", ".github/workflows")
    git(folder, "checkout", "-q", "--detach", "FETCH_HEAD")
    for path in (LOCK, ".gitmodules", "VERSION", ".github", ".github/workflows", WORKFLOW):
        if (folder / path).is_symlink():
            raise ValueError(f"Unexpected symlink in {product}: {path}")
    if version and (folder / "VERSION").read_text().strip() != version:
        raise ValueError(f"{product} tag and VERSION differ")


def inspect(folder, tags, *, release=False):
    """Version labels in reports must come from real, peeled tags."""
    lock = check(folder, tags, release=release, legacy=True)
    version = (folder / "VERSION").read_text().strip()
    number(version)
    commits = {key: value["commit"] for key, value in lock.items()}
    published = resolve(commits, tags)
    for lib, value in lock.items():
        if value["version"] in tags[lib]:
            published[lib] = value
    return {"version": version, "commit": git(folder, "rev-parse", "HEAD"), **published}


def matrix(products):
    def cell(name, item):
        sha = item["commit"]
        version = "v" + item["version"] if item["version"] else "untagged"
        return f"[{version} · {sha[:8]}](https://github.com/{OWNER}/{PROJECTS[name]}/commit/{sha})"

    lines = ["| Instrument | Version and source | Common | Art |", "| --- | --- | --- | --- |"]
    for name, item in sorted(products.items()):
        lines.append(f"| {name} | {cell(name, item)} | {cell('Common', item['common'])} "
                     f"| {cell('Art', item['art'])} |")
    return "\n".join(lines) + "\n"


def upgrade(lock, tags):
    """An untagged development pin must never be replaced by an older release."""
    result = lock.copy()
    for lib, value in lock.items():
        current = value["version"]
        if current is None:
            # Record a new tag on the exact development pin before advancing it.
            matched = resolve({lib: value["commit"]}, tags)[lib]
            if matched["version"]:
                result[lib] = matched
        elif tags[lib].get(current) == value["commit"]:
            latest = max(tags[lib], key=number)
            if number(latest) > number(current):
                result[lib] = {"version": latest, "commit": tags[lib][latest]}
    return result


def stage(folder, tags, target):
    commits, caller = pins(folder)
    for lib in LIBRARIES:
        sha = target[lib]["commit"]
        if commits[lib] != sha:
            git(folder, "update-index", "--add", "--cacheinfo", "160000", sha, module(lib))
    write(folder, target, caller)
    git(folder, "add", "--", LOCK, WORKFLOW)
    git(folder, "diff", "--cached", "--check")
    check(folder, tags)
    paths = set(git(folder, "diff", "--cached", "--name-only").splitlines())
    if not paths <= {LOCK, WORKFLOW, module("art"), module("common")}:
        raise ValueError(f"Unexpected changes: {paths}")


def propose(folder, product, tags, current, target):
    repo = f"{OWNER}/{PROJECTS[product]}"
    digest = hashlib.sha256(json.dumps(target, sort_keys=True).encode()).hexdigest()[:16]
    branch = "pulso/dependencies-" + digest
    # Keep closed, declined proposals closed. An open update should finish first.
    past = json.loads(subprocess.check_output([
        "gh", "pr", "list", "--repo", repo, "--base", "main", "--head", branch,
        "--state", "all", "--json", "url"], text=True))
    if past:
        return "Already proposed at " + past[0]["url"]
    active = json.loads(subprocess.check_output([
        "gh", "pr", "list", "--repo", repo, "--base", "main", "--state", "open",
        "--limit", "100", "--json", "headRefName,url"], text=True))
    for pr in active:
        if pr["headRefName"].startswith("pulso/dependencies-"):
            return "Waiting for " + pr["url"]

    changes = [f"{lib.title()} v{target[lib]['version']}" for lib in LIBRARIES
               if target[lib] != current[lib]]
    title = f"Update {product} to " + " and ".join(changes)
    stage(folder, tags, target)
    git(folder, "-c", "user.name=Pulso dependency automation", "-c",
        "user.email=41898282+github-actions[bot]@users.noreply.github.com", "commit", "-qm", title)
    ref = "refs/heads/" + branch
    if git(folder, "ls-remote", "origin", ref):
        # A prior run can fail between pushing the branch and opening the PR.
        git(folder, "fetch", "--depth=1", "origin", ref)
        if git(folder, "rev-parse", "FETCH_HEAD^{tree}") != git(folder, "rev-parse", "HEAD^{tree}"):
            raise ValueError(f"Existing branch {branch} differs. Leaving it untouched.")
    else:
        # An empty lease requires a new branch, even if another job races this push.
        git(folder, "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
            "push", f"--force-with-lease={ref}:", "origin", f"HEAD:{ref}")
    body = "Review the native builds and audition the affected controls before merging.\n\n"
    for lib in LIBRARIES:
        if current[lib] != target[lib]:
            link = url(lib.title()).removesuffix(".git") + "/compare/"
            body += (f"- [{lib.title()} changes]({link}{current[lib]['commit']}..."
                     f"{target[lib]['commit']}) → v{target[lib]['version']}\n")
    return subprocess.check_output(["gh", "pr", "create", "--repo", repo, "--base", "main",
                                    "--head", branch, "--title", title, "--body", body],
                                   text=True).strip()


def run(apply=False):
    if apply and not os.getenv("GH_TOKEN"):
        raise ValueError("Set PULSO_DEPENDENCY_TOKEN in Pulso before requesting update PRs")
    tags = catalog()
    products, messages, failures = {}, [], []
    with tempfile.TemporaryDirectory() as root:
        for name in sorted(SHARED_BUILD):
            folder = Path(root) / name
            try:
                checkout(folder, name)
                products[name] = inspect(folder, tags)
                if not (folder / LOCK).exists():
                    messages.append(f"{name} has not adopted {LOCK} yet.")
                    continue
                current = check(folder, tags)
                target = upgrade(current, tags)
                if current != target:
                    result = (propose(folder, name, tags, current, target) if apply else
                              "Update available for " + ", ".join(
                                  k + " v" + target[k]["version"] for k in LIBRARIES
                                  if current[k] != target[k]))
                    messages.append(f"{name} — {result}")
            except (ValueError, OSError, subprocess.CalledProcessError) as exc:
                failures.append(name)
                print(name, exc, file=sys.stderr)
    report = "# Pulso dependency matrix\n\n" + matrix(products)
    report += "\n" + "\n".join("- " + msg for msg in messages)
    if failures:
        report += "\n\nFailed checks for " + ", ".join(failures)
    print(report)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            print(report, file=f)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--propose", action="store_true", help="create update branches and PRs")
    run(parser.parse_args().propose)
