#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Resolve published Pulso packages once, then build and publish offline installers."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from http.client import IncompleteRead
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import zipapp

from workspace import HUB, OWNER, PROJECTS, SHARED_BUILD

REPO = f"{OWNER}/{PROJECTS['Pulso']}"
SOURCE = HUB / "installer"
BUILD = HUB / "build"
DIST = HUB / "dist"
MANIFEST = "pulso-suite.json"
PLATFORMS = {"windows": "Windows-x64-Setup.exe", "macos": "macOS-universal.dmg",
             "linux": "Linux-amd64.deb"}
OUTPUTS = {**PLATFORMS, "linux": "Linux-amd64.pyz"}
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
SUITE = r"suite-([0-9]{4}\.(?:0[1-9]|1[012])\.[1-9][0-9]*)"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def numbers(version):
    return tuple(map(int, version.split(".")))


def read_url(request, limit=None):
    """Retry transient reads only. Verification happens outside the retry loop."""
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                return response.read(limit)
        except (HTTPError, URLError, ConnectionError, TimeoutError, IncompleteRead) as error:
            if isinstance(error, HTTPError) and error.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt == 2 or isinstance(getattr(error, "reason", None), ssl.SSLCertVerificationError):
                raise
            print(f"Transient download failure ({type(error).__name__}), retrying", flush=True)
            time.sleep(2 ** (attempt + 1))


def releases(repo):
    """Include every page. An API failure is never an empty catalog."""
    result = []
    page = 1
    while True:
        req = Request(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}")
        token = os.environ.get("GH_TOKEN")
        if token:
            req.add_header("Authorization", "Bearer " + token)
        batch = json.loads(read_url(req))
        if not isinstance(batch, list):
            raise ValueError(f"Invalid release list for {repo}")
        result.extend(batch)
        if len(batch) < 100:
            return result
        page += 1


def metadata(release, name):
    matches = [a for a in release["assets"] if a["name"] == name]
    if len(matches) != 1 or matches[0]["state"] != "uploaded" or matches[0]["size"] <= 0:
        raise ValueError(f"Missing or incomplete {release['tag_name']} asset {name}")
    digest = matches[0].get("digest") or ""
    if not re.fullmatch("sha256:[a-f0-9]{64}", digest):
        raise ValueError(f"No SHA-256 digest for {name}")
    return {"file": name, "sha256": digest[7:], "size": matches[0]["size"]}


def download(repo, tag, asset):
    # Release assets are public. Never forward an API credential to a CDN.
    url = f"https://github.com/{repo}/releases/download/{tag}/{asset['file']}"
    data = read_url(url, asset["size"] + 1)
    if len(data) != asset["size"] or sha(data) != asset["sha256"]:
        raise ValueError("Digest or size mismatch for " + url)
    return data


def stable(items):
    return [r for r in items if not r["draft"] and not r["prerelease"]]


def resolve(name, settings, items):
    candidates = [r for r in stable(items) if re.fullmatch("v" + VERSION, r["tag_name"])]
    if not candidates:
        return None
    release = max(candidates, key=lambda r: numbers(r["tag_name"][1:]))
    version = release["tag_name"][1:]
    first = settings.get("versionedSince")
    suffix = "-" + version if first and numbers(version) >= numbers(first) else ""
    assets = {os_name: metadata(release, f"{name}-{version}-{suffix}")
              for os_name, suffix in PLATFORMS.items()}
    return {"name": name, **settings, "repo": f"{OWNER}/{PROJECTS[name]}",
            "bundleSuffix": suffix,
            "version": version, "assets": assets, "checksums": metadata(release, "SHA256SUMS")}


def fingerprint(manifest):
    """Identify the installer sources and native payloads, independent of edition and upload order."""
    products = {p["name"]: [p["version"], p["assets"]] for p in manifest["instruments"]}
    if len(products) != len(manifest["instruments"]):
        raise ValueError("Duplicate instrument in suite")
    return sha(json.dumps([manifest["recipe"], products], sort_keys=True, separators=(",", ":")).encode())


def latest_suite(items):
    history = [r for r in stable(items) if re.fullmatch(SUITE, r["tag_name"])]
    if not history:
        return None, {}
    last = max(history, key=lambda r: numbers(r["tag_name"][6:]))
    previous = json.loads(download(REPO, last["tag_name"], metadata(last, MANIFEST)))
    if previous["schema"] != 1 or last["tag_name"] != "suite-" + previous["version"]:
        raise ValueError("Unexpected previous manifest")
    return last, previous


def plan(products, previous, month, recipe):
    if not products:
        raise ValueError("No published instruments")
    current = {p["name"]: p for p in products}
    for old in previous.get("instruments", []):
        item = current.get(old["name"])
        if not item or numbers(item["version"]) < numbers(old["version"]):
            raise ValueError("Missing release or downgrade for " + old["name"])
        if item["version"] == old["version"] and item["assets"] != old["assets"]:
            raise ValueError("Published binaries changed in place for " + item["name"])
    manifest = {"schema": 1, "recipe": recipe, "version": "", "instruments": products}
    if previous and fingerprint(previous) == fingerprint(manifest):
        return previous, False
    version = previous.get("version", "")
    prefix, _, serial = version.rpartition(".")
    month = max(month, prefix)
    version = f"{month}.{int(serial) + 1 if prefix == month else 1}"
    return {**manifest, "version": version}, True


def discover():
    catalog = json.loads((SOURCE / "catalog.json").read_text())
    if set(catalog) != SHARED_BUILD:
        raise ValueError("Synchronize installer/catalog.json and tools/workspace.py")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {name: pool.submit(releases, f"{OWNER}/{PROJECTS[name]}") for name in catalog}
        _, previous = latest_suite(releases(REPO))
        products = []
        for name, settings in catalog.items():
            product = resolve(name, settings, futures[name].result())
            if product:
                products.append(product)
                print(name, product["version"])
            else:
                print(name, "waiting for first stable release")
    recipe = subprocess.check_output(["git", "rev-parse", "HEAD:installer"], cwd=HUB, text=True).strip()
    return plan(products, previous, datetime.now(timezone.utc).strftime("%Y.%m"), recipe)


def fetch(product, platform, root):
    repo, tag = product["repo"], "v" + product["version"]
    asset = product["assets"][platform]
    sums = download(repo, tag, product["checksums"]).decode("ascii").splitlines()
    if sums.count(asset["sha256"] + "  " + asset["file"]) != 1:
        raise ValueError(f"{repo} {tag} checksum file does not match {asset['file']}")
    (root / asset["file"]).write_bytes(download(repo, tag, asset))


def filename(manifest, platform):
    return f"Pulso-{manifest['version']}-{OUTPUTS[platform]}"


def build(manifest, platform):
    root = BUILD / platform
    root.mkdir(parents=True, exist_ok=False)
    DIST.mkdir(exist_ok=True)
    (root / MANIFEST).write_bytes((BUILD / MANIFEST).read_bytes())
    products = manifest["instruments"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda p: fetch(p, platform, root), products))
    output = DIST / filename(manifest, platform)
    if platform == "linux":
        for p in products:
            path = root / p["assets"][platform]["file"]
            for field, expected in [("Package", p["debian"]), ("Version", p["version"]),
                                    ("Architecture", "amd64")]:
                if subprocess.check_output(["dpkg-deb", "-f", path, field], text=True).strip() != expected:
                    raise ValueError(f"{path} has incorrect {field}")
        (root / "__main__.py").write_bytes((SOURCE / "linux.py").read_bytes())
        zipapp.create_archive(root, output, interpreter="/usr/bin/python3 -I")
    elif platform == "windows":
        csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        resources = [f"/resource:{p},{p.name}" for p in sorted(root.iterdir())]
        subprocess.run([csc, "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                        "/reference:System.Windows.Forms.dll", "/reference:System.Drawing.dll",
                        "/reference:System.Web.Extensions.dll", f"/out:{output}", *resources,
                        SOURCE / "Windows.cs"], check=True)
    else:
        disks = [value for p in products for value in
                 (root / p["assets"]["macos"]["file"], p.get("bundleSuffix", ""))]
        subprocess.run(["bash", SOURCE / "macos.sh", root, output, manifest["version"], *disks], check=True)
    print(output)


def pending(release, files):
    """Preflight the complete upload before touching any existing asset."""
    existing = {a["name"] for a in release["assets"]}
    if existing - files.keys():
        raise ValueError("Unexpected files in suite release")
    for name in existing:
        if metadata(release, name)["sha256"] != sha(files[name].read_bytes()):
            raise ValueError("Conflicting release asset " + name)
    return [file for name, file in files.items() if name not in existing]


def publish(manifest):
    version = manifest["version"]
    tag = "suite-" + version
    files = {name: DIST / name for name in [MANIFEST, *(filename(manifest, p) for p in OUTPUTS)]}
    if any(not f.is_file() or not f.stat().st_size for f in files.values()):
        raise ValueError("Incomplete suite")
    checksums = DIST / "SHA256SUMS"
    checksums.write_text("".join(f"{sha(f.read_bytes())}  {name}\n" for name, f in files.items()))
    files[checksums.name] = checksums
    # Only the publication job gets write access. Never execute downloaded installers here.
    def gh(*args):
        subprocess.run(["gh", "release", *args, "--repo", REPO], check=True)

    def find(items):
        return next((r for r in items if r["tag_name"] == tag), None)

    def refresh(*, uploaded=False, published=False):
        # GitHub can briefly return the release list from before a successful write.
        for delay in (0, 1, 2, 4, 8, 16):
            if delay:
                time.sleep(delay)
            item = find(releases(REPO))
            if item and not item["prerelease"] and (not published or not item["draft"]) and (
                    not uploaded or not pending(item, files)):
                return item
        raise RuntimeError(f"Cannot confirm {tag} on GitHub. Retry the publish job with the same artifacts.")

    items = releases(REPO)
    release = find(items)
    if not release or release["draft"]:
        # A retry of an old publish job may have missed a later successful run.
        last, previous = latest_suite(items)
        if last:
            expected, changed = plan(manifest["instruments"], previous, version.rsplit(".", 1)[0],
                                     manifest["recipe"])
            if not changed:
                print("Suite already published", last["html_url"])
                return
            if expected["version"] != version:
                raise ValueError("Stale suite plan. Run the workflow again.")
    if release is None:
        notes = [f"- {p['name']} {p['version']}" for p in manifest["instruments"]]
        gh("create", tag, "--draft", "--target", os.environ["GITHUB_SHA"],
           "--title", "Pulso Suite " + version, "--notes",
           "Offline installers for Windows x64, universal macOS and Debian/Ubuntu amd64. "
           "Windows is unsigned. macOS is ad hoc signed and unnotarized.\n\n"
           + "\n".join(notes) + f"\n\n[Installation guide](https://github.com/{REPO}/blob/{tag}/docs/suite.md)")
        release = refresh()
    if release["prerelease"]:
        raise ValueError("Unexpected suite release state")
    missing = pending(release, files)
    if missing:
        gh("upload", tag, *missing)
        release = refresh(uploaded=True)
    if release["draft"]:
        gh("edit", tag, "--draft=false")
        refresh(uploaded=True, published=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "publish", *PLATFORMS])
    command = parser.parse_args().command
    if command == "plan":
        manifest, changed = discover()
        expected = os.environ.get("PULSO_EXPECTED_FINGERPRINT")
        if expected and fingerprint(manifest) != expected:
            raise ValueError("Suite inputs changed since dispatch. Run the release command again.")
        BUILD.mkdir(exist_ok=True)
        (BUILD / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n")
        print("Suite", manifest["version"], "changed" if changed else "unchanged")
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a") as output:
                print("changed=" + str(changed).lower(), file=output)
    elif command == "publish":
        publish(json.loads((DIST / MANIFEST).read_bytes()))
    else:
        build(json.loads((BUILD / MANIFEST).read_bytes()), command)


if __name__ == "__main__":
    main()
