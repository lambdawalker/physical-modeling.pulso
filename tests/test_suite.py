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


class ReleaseTests(unittest.TestCase):
    def test_catalog_and_all_platforms(self):
        catalog = json.loads((suite.SOURCE / "catalog.json").read_text())
        self.assertEqual(set(catalog), suite.SHARED_BUILD)
        for key in ["windowsKey", "debian"]:
            self.assertEqual(len({p[key] for p in catalog.values()}), len(catalog))
        for name, settings in catalog.items():
            item = suite.resolve(name, settings, [release("1.0.0", name)])
            self.assertEqual(set(item["assets"]), set(suite.OUTPUTS))
            self.assertEqual(item["repo"], f"{suite.OWNER}/{suite.PROJECTS[name]}")
            self.assertEqual(item["bundleSuffix"], "")
            for version in (settings["versionedSince"], "10.1.2"):
                item = suite.resolve(name, settings, [release(version, name)])
                self.assertEqual(item["bundleSuffix"], "-" + version)
                self.assertEqual(linux.stems(item), [name + "-" + version, name + "Multi-" + version])

    def test_mac_disks_pair_with_their_own_bundle_suffix(self):
        catalog = json.loads((suite.SOURCE / "catalog.json").read_text())
        instruments = [suite.resolve(name, catalog[name], [release(version, name)])
                       for name, version in [("Foundry", "3.6.0"), ("Cuero", "2.0.0")]]
        with tempfile.TemporaryDirectory() as work, patch.object(suite, "fetch"), \
                patch.object(suite, "BUILD", Path(work)), patch.object(suite, "DIST", Path(work) / "dist"), \
                patch.object(suite.subprocess, "run") as run:
            manifest = {"version": "2026.12.3", "instruments": instruments}
            (suite.BUILD / suite.MANIFEST).write_text(json.dumps(manifest))
            suite.build(manifest, "macos")
            root = suite.BUILD / "macos"
            self.assertEqual(run.call_args.args[0][-4:], [
                root / "Foundry-3.6.0-macOS-universal.dmg", "",
                root / "Cuero-2.0.0-macOS-universal.dmg", "-2.0.0"])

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

    def test_identity_ignores_edition_order_and_checksum_file_reformatting(self):
        products = [product("1.0.0"), product("1.1.0", "Foundry")]
        first, _ = suite.plan(products, {}, "2026.12", "installer")
        reordered = copy.deepcopy(products[::-1])
        reordered[0]["checksums"]["sha256"] = "c" * 64
        self.assertEqual(suite.plan(reordered, first, "2027.01", "installer"), (first, False))
        self.assertEqual(suite.fingerprint(first), suite.fingerprint(dict(first, version="2027.01.1")))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            suite.fingerprint(dict(first, instruments=products * 2))

    def test_mismatched_dispatch_inputs_stop_before_build(self):
        manifest, _ = suite.plan([product("1.0.0")], {}, "2026.12", "installer")
        with patch.object(suite, "discover", return_value=(manifest, True)), \
                patch.dict(os.environ, PULSO_EXPECTED_FINGERPRINT="0" * 64), \
                patch.object(sys, "argv", ["suite.py", "plan"]):
            with self.assertRaisesRegex(ValueError, "inputs changed"):
                suite.main()

    def test_publish_rechecks_for_duplicate_or_stale_edition(self):
        manifest, _ = suite.plan([product("1.0.0")], {}, "2026.12", "a")
        last = {"tag_name": "suite-2026.12.2", "draft": False, "prerelease": False,
                "html_url": "published", "assets": [asset(suite.MANIFEST)]}
        with tempfile.TemporaryDirectory() as temp, patch.object(suite, "DIST", Path(temp)), \
                patch.object(suite, "releases", return_value=[last]), \
                patch.object(suite, "download") as get, patch.object(subprocess, "run") as gh:
            for name in [suite.MANIFEST, *(suite.filename(manifest, p) for p in suite.OUTPUTS)]:
                (suite.DIST / name).write_bytes(b"binary")
            get.return_value = json.dumps(dict(manifest, version="2026.12.2"))
            suite.publish(manifest)
            with self.assertRaisesRegex(ValueError, "Stale"):
                suite.publish(dict(manifest, recipe="new"))
            gh.assert_not_called()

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
        history = []
        calls = []
        stale = []

        def gh(args, check):
            self.assertTrue(check)
            self.assertEqual(args[:2], ["gh", "release"])
            action = args[2]
            calls.append(action)
            stale.append(copy.deepcopy(history))
            if action == "create":
                self.assertIn("--draft", args)
                history.append({"tag_name": args[3], "draft": True, "prerelease": False, "assets": []})
            elif action == "upload":
                for file in args[4:args.index("--repo")]:
                    history[0]["assets"].append(asset(file.name, file.read_bytes()))
            elif action == "edit":
                self.assertEqual(len(history[0]["assets"]), 5)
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
            # Simulate stale release listings just after creation, upload and publication.
            suite.releases.side_effect = lambda repo: stale.pop() if stale else history
            with patch.object(suite.time, "sleep") as sleep:
                suite.publish(manifest)
                self.assertEqual(sleep.call_count, 3)
            suite.releases.side_effect = None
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

    def test_versioned_preflight_leaves_legacy_and_other_versions_alone(self):
        self.p["bundleSuffix"] = "-1.10.0"
        for name in ["Cuero.vst3", "CueroMulti-1.9.0.vst3"]:
            (self.folder / name).write_text("keep")
        linux.preflight(self.p, self.folder)
        target = self.folder / "CueroMulti-1.10.0.vst3"
        target.write_text("unrelated")
        with self.assertRaises(ValueError):
            linux.preflight(self.p, self.folder)
        self.assertEqual(target.read_text(), "unrelated")

    def test_previous_version_removal_requires_opt_in(self):
        self.p["bundleSuffix"] = "-1.10.0"
        with zipfile.ZipFile(io.BytesIO(), "w") as archive:
            archive.writestr(self.p["assets"]["linux"]["file"], b"binary")
            for options, expected in [({}, "true"), ({"remove_previous": True}, "false")]:
                with patch.object(linux.subprocess, "run") as run, \
                     patch.object(linux.subprocess, "check_output", return_value=""), \
                     patch.object(linux, "inspect", return_value=("1.10.0", "Current", self.folder)):
                    linux.install(archive, [(self.p, self.folder)], self.folder, **options)
                    selection = run.call_args_list[0].kwargs["input"]
                    self.assertIn("cuero-congas/keep-previous boolean " + expected, selection)
