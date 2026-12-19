"use strict";

// The suite repository also publishes ordinary vX.Y.Z tags with no installers.
// Match the numeric release policy in tools/suite.py, even for late backports.
async function findInstaller(repo, name, platform) {
  const suite = name === "Pulso";
  const pattern = suite ? /^suite-([0-9]{4}\.(?:0[1-9]|1[012])\.[1-9]\d*)$/ :
    /^v((?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*))$/;
  const suffixes = {windows: "Windows-x64-Setup.exe", macos: "macOS-universal.dmg",
    linux: suite ? "Linux-amd64.pyz" : "Linux-amd64.deb"};
  let latest;
  const signal = AbortSignal.timeout(20000);
  for (let page = 1; ; page++) {
    const response = await fetch("https://api.github.com/repos/" + repo +
      "/releases?per_page=100&page=" + page, {cache: "no-store", signal});
    if (!response.ok) throw new Error("Release list unavailable");
    const releases = await response.json();
    for (const release of releases) {
      const match = pattern.exec(release.tag_name);
      if (!match || release.draft || release.prerelease) continue;
      const version = match[1];
      const prefix = name + "-" + version + "-";
      const required = Object.values(suffixes).map(s => prefix + s);
      required.push("SHA256SUMS");
      if (suite) required.push("pulso-suite.json");
      const uploaded = new Set(release.assets.filter(a => a.state === "uploaded" && a.size > 0).map(a => a.name));
      if (!required.every(file => uploaded.has(file))) continue;
      const parts = version.split(".").map(Number);
      const diff = latest && parts.findIndex((value, i) => value !== latest.parts[i]);
      if (!latest || (diff >= 0 && parts[diff] > latest.parts[diff])) {
        latest = {parts, tag: release.tag_name, file: prefix + suffixes[platform]};
      }
    }
    if (releases.length < 100) return latest;
  }
}

async function startDownload() {
  const {repo, name, platform} = document.body.dataset;
  const status = document.querySelector("#status");
  try {
    const item = await findInstaller(repo, name, platform);
    if (!item) {
      status.textContent = "No complete stable installer was found. Check GitHub Releases for available packages.";
      return;
    }
    const link = document.querySelector("#file");
    link.href = "https://github.com/" + repo + "/releases/download/" + item.tag + "/" + item.file;
    link.hidden = false;
    status.textContent = "Your download should start shortly. " + item.file;
    location.replace(link.href);
  } catch {
    status.textContent = "Couldn’t check the latest version. Retry in a moment or choose an installer from GitHub Releases.";
  }
}

startDownload();
