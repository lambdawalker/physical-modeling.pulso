"""Exercise workspace checks with temporary Git repositories, without network access."""
import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import workspace


def git(directory, *args):
    return subprocess.check_output(["git", "-C", str(directory), *args], text=True).strip()


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        env = patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull,
                         GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file")
        env.start()
        self.addCleanup(env.stop)

    def fixture(self, name):
        path = self.base / name
        path.mkdir()
        git(path, "init", "-q", "-b", "main")
        git(path, "remote", "add", "origin", workspace.url(name))
        git(path, "-c", "user.name=Test", "-c", "user.email=test@example.org",
            "commit", "-qm", "Initial fixture", "--allow-empty")
        return path

    def test_existing_directory_untouched(self):
        path = self.base / "Cuero"
        path.mkdir()
        marker = path / "unsaved.txt"
        marker.write_text("local")
        with contextlib.redirect_stdout(io.StringIO()):
            workspace.clone(path, "Cuero", False)
        self.assertEqual(list(path.iterdir()), [marker])
        self.assertEqual(marker.read_text(), "local")
        self.assertFalse(workspace.inspect(path, "Cuero")[1])

    def test_origin_and_local_edits(self):
        path = self.fixture("Art")
        (path / "sketch").touch()
        detail, ok = workspace.inspect(path, "Art")
        self.assertTrue(ok)
        self.assertIn("local changes", detail)
        git(path, "remote", "set-url", "origin", workspace.url("Art", ssh=True))
        self.assertTrue(workspace.inspect(path, "Art")[1])
        git(path, "remote", "set-url", "--push", "origin", workspace.url("Common"))
        self.assertFalse(workspace.inspect(path, "Art")[1])

    def test_consumer_and_workflow_pins(self):
        for name in ("Common", "Art"):
            self.fixture(name)
        for product in ("Cuero", "Dueto", "Foundry", "Madera", "Chispa", "Semilla", "Surco"):
            with self.subTest(product=product):
                self.check_consumer(product)

    def check_consumer(self, product):
        path = self.fixture(product)
        for name in ("Common", "Art"):
            lib = self.base / name
            sub = "Source/vendor/pulso/" + name.lower()
            git(path, "submodule", "add", "-q", str(lib), sub)
            git(path, "config", "-f", ".gitmodules", f"submodule.{sub}.url", workspace.url(name))
        workflow = path / ".github/workflows/release.yml"
        workflow.parent.mkdir(parents=True)
        ref = f"    uses: {workspace.OWNER}/{workspace.PROJECTS['Common']}/.github/workflows/build-vst.yml@"
        workflow.write_text(ref + git(self.base / "Common", "rev-parse", "HEAD") + "\n")
        self.assertTrue(workspace.inspect(path, product)[1])
        workflow.write_text(ref + "main\n")
        detail, ok = workspace.inspect(path, product)
        self.assertFalse(ok)
        self.assertIn("workflow and Common pin differ", detail)

    def test_clone_uses_expected_repository_and_submodules(self):
        dest = self.base / "Madera"
        with patch("workspace.subprocess.run") as run:
            workspace.clone(dest, "Madera", ssh=True)
        args = run.call_args.args[0]
        self.assertIn("--recurse-submodules", args)
        self.assertIn("--shallow-submodules", args)
        self.assertEqual(args[-2:], ["git@github.com:lambdawalker/physical-modeling.pulso.clave.git", str(dest)])
        self.assertFalse(dest.exists())


if __name__ == "__main__":
    unittest.main()
