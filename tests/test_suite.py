"""Exercise release policy and installer decisions without GitHub or an installation."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import suite
from installer import linux


def asset(name, data=b"binary"):
    return {"name": name, "size": len(data), "state": "uploaded",
            "digest": "sha256:" + hashlib.sha256(data).hexdigest()}


def release(version, name="Cuero", **flags):
    files = [asset(f"{name}-{version}-{suffix}") for suffix in suite.PLATFORMS.values()]
    return {"tag_name": "v" + version, "draft": False, "prerelease": False,
            "assets": files + [asset("SHA256SUMS")], **flags}


def product(version, name="Cuero"):
    return suite.resolve(name, {}, [release(version, name)])


def record(version="1.0.0"):
    return {"version": version, "commit": "a" * 40,
            "common": {"version": "1.1.0", "commit": "b" * 40},
            "art": {"version": None, "commit": "c" * 40}}


class ReleaseTests(unittest.TestCase):
    def test_matrix_reads_exact_release_and_rejects_retargeting(self):
        item = product("1.0.0")
        with patch.object(suite, "library_tags", return_value={}), \
                patch.object(suite, "checkout") as checkout, \
                patch.object(suite, "inspect", return_value=record()) as inspect:
            rows = suite.snapshot([item], {})
            self.assertEqual(checkout.call_args.args[1:], ("Cuero", "1.0.0"))
            self.assertEqual(inspect.call_args.kwargs, {"release": True})
            self.assertIn("untagged", suite.matrix(rows))
            self.assertEqual(rows["Cuero"]["common"]["version"], "1.1.0")
            previous = {"dependencies": copy.deepcopy(rows)}
            previous["dependencies"]["Cuero"]["commit"] = "d" * 40
            with self.assertRaisesRegex(ValueError, "Source changed"):
                suite.snapshot([item], previous)

    def test_catalog_and_all_platforms(self):
        catalog = json.loads((suite.SOURCE / "catalog.json").read_text())
        self.assertEqual(set(catalog), suite.SHARED_BUILD)
        for key in ["windowsKey", "debian"]:
            self.assertEqual(len({p[key] for p in catalog.values()}), len(catalog))
        for name, settings in catalog.items():
            item = suite.resolve(name, settings, [release("1.0.0", name)])
            self.assertEqual(set(item["assets"]), set(suite.OUTPUTS))
            self.assertEqual(item["repo"], f"{suite.OWNER}/{suite.PROJECTS[name]}")

    def test_numeric_versions_unreleased_preview_and_drafts(self):
        items = [release("2.0.0", draft=True), release("4.0.0", prerelease=True), release("2.5.0-rc1")]
        self.assertIsNone(suite.resolve("Cuero", {}, items))
        items += [release("1.9.9"), release("1.10.0"), release("1.2.3")]
        self.assertEqual(suite.resolve("Cuero", {}, items)["version"], "1.10.0")

    def test_incomplete_latest_never_falls_back(self):
        for changes in [{"size": 0}, {"digest": None}, {"state": "new"}, {"name": "unexpected"}]:
            bad = release("1.3.0")
            bad["assets"][0].update(changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                suite.resolve("Cuero", {}, [release("1.0.0"), bad])

    def test_no_op_update_first_release_and_calendar_rollover(self):
        one = [product("1.0.0")]
        two = one + [product("3.3.0", "Foundry")]
        start, changed = suite.plan(one, {}, "2026.12", "a")
        self.assertTrue(changed)
        self.assertEqual(start["version"], "2026.12.1")
        self.assertEqual(suite.plan(one, start, "2027.01", "a"), (start, False))
        plus, changed = suite.plan(two, start, "2026.12", "a")
        self.assertTrue(changed)
        self.assertEqual(plus["version"], "2026.12.2")
        newer, changed = suite.plan([product("1.0.1"), two[1]], plus, "2027.01", "a")
        self.assertTrue(changed)
        self.assertEqual(newer["version"], "2027.01.1")
        self.assertEqual(newer["instruments"][1], plus["instruments"][1])
        self.assertTrue(suite.plan(two, plus, "2026.12", "b")[1])

    def test_reject_replaced_removed_and_downgraded_binaries(self):
        previous = [product("1.1.0"), product("3.0.0", "Foundry")]
        old, _ = suite.plan(previous, {}, "2026.12", "a")
        mutated = copy.deepcopy(previous)
        mutated[0]["assets"]["linux"]["sha256"] = "e" * 64
        for batch in [[], previous[:1], [product("1.0.0"), previous[1]], mutated]:
            with self.assertRaises(ValueError):
                suite.plan(batch, old, "2026.12", "a")

    def test_transient_download_retries_and_permanent_failure(self):
        with patch.object(suite.time, "sleep") as pause, patch.object(suite, "urlopen") as read:
            read.side_effect = [suite.URLError(TimeoutError()), io.BytesIO(b"recovered")]
            self.assertEqual(suite.read_url("unused"), b"recovered")
            pause.assert_called_once()
            read.side_effect = suite.HTTPError("unused", 404, "missing", {}, None)
            with self.assertRaises(suite.HTTPError):
                suite.read_url("unused")
            self.assertEqual(read.call_count, 3)

    def test_checksum_mismatch(self):
        item = product("1.0.0")
        with patch.object(suite, "download", return_value=b"bad checksum") as get:
            with self.assertRaisesRegex(ValueError, "checksum file"):
                suite.fetch(item, "linux", Path("unreachable"))
            self.assertEqual(get.call_count, 1)
        with patch.object(suite, "urlopen", return_value=io.BytesIO(b"broken")):
            with self.assertRaisesRegex(ValueError, "Digest"):
                suite.download(item["repo"], "v1.0.0", item["assets"]["linux"])

    def test_draft_upload_preflight(self):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp) / "setup"
            file.write_bytes(b"binary")
            files = {"setup": file, "manifest": file}
            self.assertEqual(suite.pending({"assets": []}, files), [file, file])
            self.assertEqual(suite.pending({"assets": [asset("setup")]}, files), [file])
            self.assertEqual(suite.pending({"assets": [asset(f) for f in files]}, files), [])
            for bad in [asset("setup", b"changed"), asset("other"), dict(asset("setup"), digest=None)]:
                with self.assertRaises(ValueError):
                    suite.pending({"assets": [bad]}, files)


    def test_publish_only_after_verification_and_idempotent_retry(self):
        manifest, _ = suite.plan([product("1.0.0")], {}, "2026.12", "a")
        manifest["dependencies"] = {"Cuero": record()}
        history = []
        calls = []

        def gh(args, check):
            self.assertTrue(check)
            self.assertEqual(args[:2], ["gh", "release"])
            action = args[2]
            calls.append(action)
            if action == "create":
                self.assertIn("--draft", args)
                self.assertIn("untagged", args[args.index("--notes") + 1])
                history.append({"tag_name": args[3], "draft": True, "prerelease": False, "assets": []})
            elif action == "upload":
                for file in args[4:args.index("--repo")]:
                    history[0]["assets"].append(asset(file.name, file.read_bytes()))
            elif action == "edit":
                self.assertEqual({a["name"] for a in history[0]["assets"]}, {
                    suite.MANIFEST, suite.MATRIX, "SHA256SUMS",
                    *(suite.filename(manifest, key) for key in suite.OUTPUTS)})
                self.assertIn("--draft=false", args)
                history[0]["draft"] = False
            else:
                self.fail("Unexpected operation")

        with tempfile.TemporaryDirectory() as temp, patch.object(suite, "DIST", Path(temp)), \
                patch.object(suite, "releases", return_value=history), \
                patch.dict(os.environ, GITHUB_SHA="123"), patch.object(subprocess, "run", side_effect=gh):
            (suite.DIST / suite.MANIFEST).write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                suite.publish(manifest)
            self.assertFalse(calls)
            for platform in suite.OUTPUTS:
                (suite.DIST / suite.filename(manifest, platform)).write_bytes(b"binary")
            with self.assertRaisesRegex(ValueError, "inventory differ"):
                suite.publish(dict(manifest, dependencies={}))
            suite.publish(manifest)
            self.assertIn("untagged", (suite.DIST / suite.MATRIX).read_text())
            self.assertIn(suite.MATRIX, (suite.DIST / "SHA256SUMS").read_text())
            suite.publish(manifest)
            self.assertEqual(calls, ["create", "upload", "edit"])
            history[0]["assets"].pop()
            suite.publish(manifest)
            self.assertEqual(calls[-1], "upload")
            history[0]["assets"][0]["digest"] = "sha256:" + "0" * 64
            with self.assertRaisesRegex(ValueError, "Conflicting"):
                suite.publish(manifest)
            self.assertEqual(len(calls), 4)


class LinuxTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "Música and VSTs"
        self.folder.mkdir()
        self.p = dict(product("1.10.0"), debian="cuero-congas")

    def test_version_plan_and_damaged_installation(self):
        real = subprocess.run
        for current, expected in [("1.9.0", "Update"), ("1.10.0", "Repair"), ("1.11.0", "Newer")]:
            def run(args, **kwargs):
                if args[0] == "dpkg-query":
                    return subprocess.CompletedProcess(args, 0, "installed " + current, "")
                return real(args, **kwargs)
            with patch.object(linux.subprocess, "run", side_effect=run):
                self.assertEqual(linux.inspect(self.p, self.folder, False)[1], expected)

    def test_refuse_unowned_item_and_broken_symlink(self):
        plugin = self.folder / "Cuero.vst3"
        plugin.write_text("keep me")
        with self.assertRaises(ValueError):
            linux.preflight(self.p, self.folder)
        self.assertEqual(plugin.read_text(), "keep me")
        plugin.unlink()
        plugin.symlink_to(self.folder / "missing")
        with self.assertRaises(ValueError):
            linux.preflight(self.p, self.folder)
        self.assertTrue(plugin.is_symlink())

    def test_corrupt_payload_precedes_system_changes(self):
        with zipfile.ZipFile(io.BytesIO(), "w") as archive, patch.object(linux.subprocess, "run") as run:
            archive.writestr(self.p["assets"]["linux"]["file"], b"broken")
            with self.assertRaisesRegex(ValueError, "Damaged"):
                linux.install(archive, [(self.p, self.folder)], self.folder)
            run.assert_not_called()
