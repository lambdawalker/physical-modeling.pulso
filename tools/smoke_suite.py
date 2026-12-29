#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise the final installer on disposable GitHub-hosted runners only."""
import json
import os
import plistlib
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def run(*args):
    subprocess.run(args, check=True, timeout=120)


def smoke(root):
    manifest = json.loads(Path("build/pulso-suite.json").read_text())
    names = [item["name"] for item in manifest["instruments"]]
    stems = {p["name"] + mode: p["name"] + mode + p.get("bundleSuffix", "")
             for p in manifest["instruments"] for mode in ("", "Multi")}
    first = names[0]
    product = manifest["instruments"][0]
    folder = root / "Música DAW plug-ins"
    folder.mkdir()
    sentinel = folder / "Other.vst3"
    sentinel.write_text("unrelated")
    asset = next(Path("dist").glob("Pulso-*")).resolve()
    mount = root / "mounted"
    if sys.platform == "win32":
        command = [asset]
        def app(name):
            return Path(os.environ["LOCALAPPDATA"]) / "Programs" / name / (name + ".exe")
        def plugin(name):
            name = stems[name]
            return folder / (name + ".vst3") / "Contents/x86_64-win" / (name + ".vst3")
    elif sys.platform == "darwin":
        run("hdiutil", "attach", "-quiet", "-nobrowse", "-mountpoint", mount, asset)
        command = [mount / "Install Pulso.app/Contents/MacOS/Setup"]
        def app(name):
            return Path.home() / "Applications" / (name + ".app") / "Contents/MacOS" / name
        def plugin(name):
            name = stems[name]
            return folder / (name + ".vst3") / "Contents/MacOS" / name
    else:
        command = ["sudo", "/usr/bin/python3", "-I", asset]
        def app(name):
            return Path("/usr/bin") / name.lower()
        def plugin(name):
            name = stems[name]
            return folder / (name + ".vst3") / "Contents/x86_64-linux" / (name + ".so")

    def install(*args):
        run(*command, "--yes", *args)

    def snapshot():
        return {p: p.stat().st_mtime_ns for name in names
                for p in [app(name), plugin(name), plugin(name + "Multi")]}

    def set_version(version):
        """Simulate another individually installed release on this throwaway machine."""
        if sys.platform == "win32":
            import winreg
            key = "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + product["windowsKey"]
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0,
                                winreg.KEY_SET_VALUE | winreg.KEY_WOW64_32KEY) as handle:
                winreg.SetValueEx(handle, "DisplayVersion", 0, winreg.REG_SZ, version)
        elif sys.platform == "darwin":
            for binary in [app(first), plugin(first), plugin(first + "Multi")]:
                plist = binary.parents[1] / "Info.plist"
                info = plistlib.loads(plist.read_bytes())
                info["CFBundleVersion"] = version
                plist.write_bytes(plistlib.dumps(info))
        else:
            package = root / ("fixture-" + version)
            deb = Path("build/linux") / product["assets"]["linux"]["file"]
            run("dpkg-deb", "-R", deb, package)
            control = package / "DEBIAN/control"
            control.write_text(re.sub("^Version: .*", "Version: " + version, control.read_text(), flags=re.M))
            run("dpkg-deb", "--root-owner-group", "--build", package, root / "fixture.deb")
            run("sudo", "env", "DEBIAN_FRONTEND=noninteractive", "dpkg", "-i", root / "fixture.deb")

    def installed_version():
        if sys.platform == "win32":
            import winreg
            key = "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\" + product["windowsKey"]
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0,
                                winreg.KEY_READ | winreg.KEY_WOW64_32KEY) as handle:
                return winreg.QueryValueEx(handle, "DisplayVersion")[0]
        if sys.platform == "darwin":
            return plistlib.loads((app(first).parents[1] / "Info.plist").read_bytes())["CFBundleVersion"]
        return subprocess.check_output(["dpkg-query", "-W", "-f=${Version}", product["debian"]], text=True)

    try:
        install("--only", first, "--vst3-dir", folder)
        assert plugin(first).is_file()
        install()
        assert all(not app(name).exists() for name in names[1:]), "Lost opt-outs"
        install("--only", ",".join(names), "--vst3-dir", folder)
        set_version("0.0.0")
        assert installed_version() == "0.0.0"
        for name in names[1:]:
            if sys.platform.startswith("linux"):
                run("sudo", "touch", "-d", "@1700000000", plugin(name))
            else:
                os.utime(plugin(name), (1700000000, 1700000000))
        other = {name: plugin(name).stat().st_mtime_ns for name in names[1:]}
        install()
        assert installed_version() == product["version"], "Missed an update"
        assert all(plugin(name).stat().st_mtime_ns == timestamp for name, timestamp in other.items())
        before = snapshot()
        install("--vst3-dir", root / "Unused")
        assert snapshot() == before, "Touched an up-to-date installation"
        # A missing variant must be repaired without changing other products.
        missing = plugin(first + "Multi")
        if sys.platform.startswith("linux"):
            run("sudo", "rm", missing)
        else:
            missing.unlink()
        install()
        assert missing.is_file()
        run(sys.executable, "build/common/tools/check_vst3.py", "--load",
            *(folder / (stem + ".vst3") for stem in stems.values()))
        for name in names:
            if name != first:
                assert plugin(name).stat().st_mtime_ns == before[plugin(name)]
            for variant in [name, name + "Multi"]:
                assert plugin(variant).stat().st_size > 0
                if sys.platform == "darwin":
                    run("codesign", "--verify", "--strict", folder / (stems[variant] + ".vst3"))
            run(app(name), "--test")
        set_version("999.0.0")
        install("--repair")
        assert installed_version() == "999.0.0", "Downgraded a newer installation"
        if sys.platform.startswith("linux"):
            run("sudo", "env", "DEBIAN_FRONTEND=noninteractive", "dpkg", "--purge",
                *(p["debian"] for p in manifest["instruments"]))
        elif sys.platform == "win32":
            for name in names:
                run(app(name).parent / "Uninstall.exe", "/S")
                # NSIS uninstalls from a temporary child after the original process exits.
                deadline = time.monotonic() + 30
                while (app(name).exists() or plugin(name).exists() or plugin(name + "Multi").exists()):
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Uninstall did not finish for " + name)
                    time.sleep(0.2)
        if sys.platform != "darwin":
            assert not any(plugin(name).exists() or plugin(name + "Multi").exists() for name in names)
        assert sentinel.read_text() == "unrelated"
    finally:
        if sys.platform == "darwin":
            run("hdiutil", "detach", mount)


if __name__ == "__main__":
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        sys.exit("Use only in a disposable GitHub-hosted runner.")
    os.environ.update(SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy")
    with tempfile.TemporaryDirectory() as temp:
        smoke(Path(temp))
