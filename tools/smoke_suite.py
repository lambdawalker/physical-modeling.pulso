"""Exercise the final installer on disposable GitHub-hosted runners only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(*args):
    subprocess.run(args, check=True, timeout=120)


def smoke(root):
    manifest = json.loads(Path("build/pulso-suite.json").read_text())
    names = [item["name"] for item in manifest["instruments"]]
    first = names[0]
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
            return folder / (name + ".vst3") / "Contents/x86_64-win" / (name + ".vst3")
    elif sys.platform == "darwin":
        run("hdiutil", "attach", "-quiet", "-nobrowse", "-mountpoint", mount, asset)
        command = [mount / "Install Pulso.app/Contents/MacOS/Setup"]
        def app(name):
            return Path.home() / "Applications" / (name + ".app") / "Contents/MacOS" / name
        def plugin(name):
            return folder / (name + ".vst3") / "Contents/MacOS" / name
    else:
        command = ["sudo", "/usr/bin/python3", "-I", asset]
        def app(name):
            return Path("/usr/bin") / name.lower()
        def plugin(name):
            return folder / (name + ".vst3") / "Contents/x86_64-linux" / (name + ".so")

    def install(*args):
        run(*command, "--yes", *args)

    def snapshot():
        return {p: p.stat().st_mtime_ns for name in names
                for p in [app(name), plugin(name), plugin(name + "Multi")]}

    try:
        install("--only", first, "--vst3-dir", folder)
        assert plugin(first).is_file()
        install()
        assert all(not app(name).exists() for name in names[1:]), "Lost opt-outs"
        install("--only", ",".join(names), "--vst3-dir", folder)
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
        for name in names:
            if name != first:
                assert plugin(name).stat().st_mtime_ns == before[plugin(name)]
            for variant in [name, name + "Multi"]:
                assert plugin(variant).stat().st_size > 0
                if sys.platform == "darwin":
                    run("codesign", "--verify", "--strict", folder / (variant + ".vst3"))
            run(app(name), "--test")
        if sys.platform.startswith("linux"):
            run("sudo", "env", "DEBIAN_FRONTEND=noninteractive", "dpkg", "--purge",
                *(p["debian"] for p in manifest["instruments"]))
        elif sys.platform == "win32":
            for name in names:
                run(app(name).parent / "Uninstall.exe", "/S")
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
