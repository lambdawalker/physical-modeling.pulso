#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Preview or publish the seven Pulso instruments and their offline suite on GitHub."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import getpass
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import dependencies as deps
import suite
from workspace import OWNER, PROJECTS, SHARED_BUILD

WORKFLOW = "actions/workflows/release.yml"
SUITE_WORKFLOW = "actions/workflows/release-suite.yml"
ERRORS = (OSError, http.client.HTTPException, subprocess.SubprocessError,
          RuntimeError, KeyError, TypeError, ValueError)
SUFFIXES = ("Linux-VST3.zip", "Linux-amd64.deb", "Linux-x64.tar.gz",
            "Windows-x64-Setup.exe", "Windows-x64.zip",
            "macOS-universal.dmg", "macOS-universal.zip")


def api(product, path, *, body=None, optional=False):
    """Only an explicit 404 can mean absence. Never follow a token-bearing redirect."""
    method = "GET" if body is None else "POST"
    headers = {"Authorization": "Bearer " + os.environ["GH_TOKEN"],
               "User-Agent": "pulso-release", "Accept": "application/vnd.github+json",
               "Content-Type": "application/json", "X-GitHub-Api-Version": "2026-03-10"}
    conn = http.client.HTTPSConnection("api.github.com", timeout=45)
    try:
        conn.request(method, f"/repos/{OWNER}/{PROJECTS[product]}/{path}",
                     None if body is None else json.dumps(body), headers)
        response = conn.getresponse()
        if optional and response.status == 404:
            return None
        if not 200 <= response.status < 300:
            raise RuntimeError(f"{method} {path} returned HTTP {response.status} {response.reason}")
        return json.load(response)
    finally:
        conn.close()


def file_at(product, sha, path):
    item = api(product, f"contents/{path}?ref={sha}")
    if item["type"] != "file" or item["encoding"] != "base64":
        raise ValueError(f"Expected a file at {path}")
    return base64.b64decode(item["content"]).decode("utf-8")


def tag_commit(product, tag):
    ref = api(product, f"git/ref/tags/{tag}", optional=True)
    if ref is None:
        return None
    obj = ref["object"]
    while obj["type"] == "tag":  # Peel annotated tags as well as lightweight refs.
        obj = api(product, "git/tags/" + deps.commit_id(obj["sha"]))["object"]
    if obj["type"] != "commit":
        raise ValueError(f"{tag} does not point to a commit")
    return deps.commit_id(obj["sha"])


def find_release(product, tag):
    # The tag endpoint alone can miss drafts. Preserve them and their notes too.
    page = 1
    while True:
        releases = api(product, f"releases?per_page=100&page={page}")
        for release in releases:
            if release["tag_name"] == tag:
                return release
        if len(releases) < 100:
            return None
        page += 1


def preflight(product, sha, version):
    """Match the shared build's version checks before reserving a tag."""
    source = file_at(product, sha, f"Source/{product}.cpp")
    if f"d_version({version.replace('.', ',')})" not in source:
        raise ValueError(f"Plug-in version differs from VERSION {version}")
    player = file_at(product, sha, "Source/standalone/PLAY.txt")
    if not player.startswith(f"{product} {version} "):
        raise ValueError(f"Standalone version differs from VERSION {version}")
    tree = api(product, f"git/trees/{sha}?recursive=1")
    if tree["truncated"]:
        raise ValueError("Cannot verify a truncated Git tree")
    links = {entry["path"]: entry["sha"] for entry in tree["tree"] if entry["mode"] == "160000"}
    pins = {lib: links[deps.module(lib)] for lib in deps.LIBRARIES}
    workflow = file_at(product, sha, deps.WORKFLOW)
    if "uses: " + deps.CALLER + pins["common"] not in map(str.strip, workflow.splitlines()):
        raise ValueError("Build workflow and Common gitlink disagree")
    lock = json.loads(file_at(product, sha, deps.LOCK))
    tags = {}
    for lib in deps.LIBRARIES:
        version = lock[lib]["version"]
        deps.number(version)
        tags[lib] = {version: tag_commit(lib.title(), "v" + version)}
    deps.validate(pins, lock, tags, release=True)


def packages(product, tag):
    return [f"{product}-{tag[1:]}-{suffix}" for suffix in SUFFIXES]


def publish_recovery(product, tag, sha, run_id):
    """A workflow_dispatch builds and tests packages but skips the push-only publish job."""
    repo = f"{OWNER}/{PROJECTS[product]}"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for suffix in ("packages", "macos-installer"):
            subprocess.run(["gh", "run", "download", str(run_id), "--repo", repo,
                            "--name", f"{product.lower()}-{suffix}", "--dir", tmp],
                           check=True, timeout=600)
        files = packages(product, tag)
        with (folder / "SHA256SUMS").open("x", encoding="ascii", newline="\n") as sums:
            for name in files:
                path = folder / name
                if path.is_symlink() or not path.is_file() or not path.stat().st_size:
                    raise ValueError(f"Missing or empty package {name}")
                digest = hashlib.sha256()
                with path.open("rb") as source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(chunk)
                sums.write(f"{digest.hexdigest()}  {name}\n")
        if tag_commit(product, tag) != sha:
            raise ValueError(f"{tag} changed during the build")
        if find_release(product, tag) is None:
            subprocess.run(["gh", "release", "create", tag, "--repo", repo, "--verify-tag",
                            "--title", f"{product} {tag}", "--generate-notes",
                            *files, "SHA256SUMS"], cwd=tmp, check=True, timeout=900)


def await_release(product, tag, sha, created, timeout):
    """Follow tag publication, or build the existing tag when its push job is gone."""
    start = time.monotonic()
    deadline = start + timeout
    run_id = None
    while time.monotonic() < deadline:
        release = api(product, "releases/tags/" + tag, optional=True)
        if release is not None:
            assets = {item["name"] for item in release["assets"] if item["size"] > 0}
            missing = set(packages(product, tag) + ["SHA256SUMS"]) - assets
            if missing:
                raise ValueError("Release missing " + ", ".join(sorted(missing)))
            if tag_commit(product, tag) != sha:
                raise ValueError(f"{tag} changed during publication")
            return "RELEASED " + release["html_url"]

        if run_id is None:
            runs = api(product, f"{WORKFLOW}/runs?head_sha={sha}&per_page=100")["workflow_runs"]
            run = next((r for r in runs if r["head_branch"] == tag and r["head_sha"] == sha
                        and r["event"] in ("push", "workflow_dispatch")), None)
            if run and (created or run["status"] != "completed"):
                run_id = run["id"]
            elif run or time.monotonic() - start >= 60:
                # An old tag can outlive its run or an earlier attempt can have failed.
                if not shutil.which("gh"):
                    raise RuntimeError("Install GitHub CLI (gh) to rebuild this tag without moving it")
                if tag_commit(product, tag) != sha:
                    raise ValueError(f"{tag} changed before recovery")
                response = api(product, WORKFLOW + "/dispatches", body={"ref": tag})
                run_id = response["workflow_run_id"]
                print(f"{product} {tag} rebuilding existing tag · {response['html_url']}", flush=True)
        else:
            run = api(product, f"actions/runs/{run_id}")
            if run["head_sha"] != sha or run["head_branch"] != tag:
                raise ValueError("Workflow target changed")
            if run["status"] == "completed":
                if run["conclusion"] != "success":
                    raise RuntimeError(f"Build {run['conclusion']} at {run['html_url']}")
                if run["event"] == "workflow_dispatch":
                    publish_recovery(product, tag, sha, run_id)
                # Allow the normal publisher to finish between the two API requests.
                if api(product, "releases/tags/" + tag, optional=True) is None:
                    raise RuntimeError(f"No published release after {run['html_url']}")
                continue
        time.sleep(20)
    raise TimeoutError(f"Timed out waiting for {tag}. Run again to resume.")


def process(product, apply, timeout):
    sha = deps.commit_id(api(product, "git/ref/heads/main")["object"]["sha"])
    version = file_at(product, sha, "VERSION").strip()
    deps.number(version)
    tag = "v" + version
    target = tag_commit(product, tag)
    release = find_release(product, tag)
    if release is not None:
        if target is None:
            raise ValueError(f"Release {tag} exists without a tag. Inspect it before proceeding.")
        return f"SKIP {tag} " + ("draft preserved" if release["draft"] else release["html_url"])
    if target and target != sha:
        # A README change after a tag is fine. Never move the tag to a later main.
        if file_at(product, target, "VERSION").strip() != version:
            raise ValueError(f"{tag} points to a different VERSION")
        if api(product, f"compare/{target}...{sha}")["status"] != "ahead":
            raise ValueError(f"{tag} is outside main history")
    preflight(product, target or sha, version)
    if not apply:
        action = "FINISH existing tag" if target else "CREATE tag and release"
        return f"{action} {tag} at {(target or sha)[:12]}"
    if not target:
        if api(product, "git/ref/heads/main")["object"]["sha"] != sha:
            raise ValueError("main advanced during preflight. Run again.")
        api(product, "git/refs", body={"ref": "refs/tags/" + tag, "sha": sha})
    print(f"{product} {tag} waiting for packages", flush=True)
    return await_release(product, tag, target or sha, target is None, timeout)


def verify_checksums(repo, release, files):
    """Check the digest of SHA256SUMS, then match each entry to GitHub's uploaded bytes."""
    sums = suite.download(repo, release["tag_name"], suite.metadata(release, "SHA256SUMS"))
    expected = [suite.metadata(release, name)["sha256"] + "  " + name for name in files]
    if sorted(sums.decode("ascii").splitlines()) != sorted(expected):
        raise ValueError(f"{repo} {release['tag_name']} package checksums do not match")


def verified_product(name):
    # Re-read remote main to include skipped releases and catch a version change during a build.
    version = file_at(name, "main", "VERSION").strip()
    deps.number(version)
    repo = f"{OWNER}/{PROJECTS[name]}"
    items = suite.releases(repo)
    product = suite.resolve(name, {}, items)
    if not product or product["version"] != version:
        raise ValueError(f"{name} v{version} must be the latest stable release before building the suite")
    tag = "v" + version
    release = next(r for r in suite.stable(items) if r["tag_name"] == tag)
    verify_checksums(repo, release, packages(name, tag))
    return product


def suite_url(release, manifest):
    files = [suite.MANIFEST, *(suite.filename(manifest, p) for p in suite.OUTPUTS)]
    verify_checksums(suite.REPO, release, files)
    return release["html_url"]


def release_suite(timeout):
    with ThreadPoolExecutor(max_workers=7) as pool:
        products = list(pool.map(verified_product, sorted(SHARED_BUILD)))
    # The runner checks out Pulso main. A local checkout may be older or have uncommitted edits.
    tree = api("Pulso", "git/trees/main")
    installer = [e["sha"] for e in tree["tree"] if e["path"] == "installer" and e["type"] == "tree"]
    if tree["truncated"] or len(installer) != 1:
        raise ValueError("Cannot resolve the installer directory on Pulso main")
    last, previous = suite.latest_suite(suite.releases(suite.REPO))
    manifest, changed = suite.plan(products, previous, datetime.now(timezone.utc).strftime("%Y.%m"),
                                   deps.commit_id(installer[0]))
    if not changed:
        return "SKIP unchanged " + suite_url(last, previous)

    expected = suite.fingerprint(manifest)
    response = api("Pulso", SUITE_WORKFLOW + "/dispatches",
                   body={"ref": "main", "inputs": {"expected_fingerprint": expected}})
    run_id, url = response["workflow_run_id"], response["html_url"]
    print(f"Pulso Suite waiting for {url}", flush=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        run = api("Pulso", f"actions/runs/{run_id}")
        if run["head_branch"] != "main" or run["event"] != "workflow_dispatch":
            raise ValueError(f"Unexpected suite workflow target at {url}")
        if run["status"] == "completed":
            if run["conclusion"] != "success":
                raise RuntimeError(f"Suite {run['conclusion']} at {url}")
            # A scheduled run may have published these inputs while our run was queued.
            for delay in (0, 2, 4, 8, 16):
                if delay:
                    time.sleep(delay)
                release, published = suite.latest_suite(suite.releases(suite.REPO))
                if release and suite.fingerprint(published) == expected:
                    return "READY " + suite_url(release, published)
            raise RuntimeError(f"No matching published suite after {url}. Run again to resume.")
        time.sleep(20)
    raise TimeoutError(f"Timed out waiting for {url}. Run again to resume.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="publish missing VSTs and the suite if changed")
    parser.add_argument("--timeout", type=int, default=90, metavar="MINUTES",
                        help="maximum wait per instrument and for the suite (default 90)")
    args = parser.parse_args(argv)
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token and sys.stdin.isatty():
        token = getpass.getpass("GitHub token: ")
    if not token or not token.strip():
        parser.error("Set GH_TOKEN or GITHUB_TOKEN to a personal access token")
    os.environ.update(GH_TOKEN=token.strip(), GH_HOST="github.com", GH_PROMPT_DISABLED="1")
    if not args.apply:
        print("Preview only. Pass --apply to publish.")
    failed = 0
    with ThreadPoolExecutor(max_workers=7) as pool:
        jobs = {pool.submit(process, name, args.apply, args.timeout * 60): name
                for name in sorted(SHARED_BUILD)}
        for job in as_completed(jobs):
            name = jobs[job]
            try:
                print(f"{name:<10} {job.result()}", flush=True)
            except ERRORS as exc:
                failed += 1
                print(f"{name:<10} ERROR {str(exc).replace(token.strip(), '***')}", file=sys.stderr)
    if failed:
        print("Pulso Suite skipped because an instrument failed.", file=sys.stderr)
        return 1
    if not args.apply:
        print("Pulso Suite will verify all seven releases and publish only if the installer or packages changed.")
        return 0
    try:
        print("Pulso Suite " + release_suite(args.timeout * 60), flush=True)
    except ERRORS as exc:
        print(f"Pulso Suite ERROR {str(exc).replace(token.strip(), '***')}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
