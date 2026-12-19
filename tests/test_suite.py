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


class PublishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.start_patch(patch.object(suite, "DIST", Path(temp.name)))
        self.start_patch(patch.dict(os.environ, GITHUB_SHA="123", GH_TOKEN="test-token"))
        self.pause = self.start_patch(patch.object(suite.time, "sleep"))
        self.http = self.start_patch(patch.object(suite, "urlopen", side_effect=self.respond))
        self.start_patch(patch("builtins.print"))
        self.manifest, _ = suite.plan([product("1.0.0")], {}, "2026.12", "a")
        (suite.DIST / suite.MANIFEST).write_text(json.dumps(self.manifest))
        for platform in suite.OUTPUTS:
            (suite.DIST / suite.filename(self.manifest, platform)).write_bytes(b"binary")
        self.release = {"id": 42, "tag_name": "suite-2026.12.1", "draft": True,
                        "prerelease": False, "assets": [], "body": "Existing notes"}
        self.listed = []
        self.writes = []
        self.reads = []

    def start_patch(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def respond(self, request, timeout):
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
        api = f"https://api.github.com/repos/{suite.REPO}/releases"
        uploads = f"https://uploads.github.com/repos/{suite.REPO}/releases/42/assets?name="
        method, url = request.get_method(), request.full_url
        result = self.release
        if method == "GET" and url == api + "?per_page=100&page=1":
            result = self.listed
        elif method == "POST" and url == api:
            self.writes.append("create")
            self.assertEqual(request.get_header("Content-type"), "application/json")
            data = json.loads(request.data)
            self.assertIs(data["draft"], True)
            self.assertEqual(data["tag_name"], self.release["tag_name"])
            self.assertEqual(data["target_commitish"], "123")
            self.assertIn("Cuero 1.0.0", data["body"])
            self.release.update(data)
            # The catalog still does not list this new draft.
        elif method == "POST" and url.startswith(uploads):
            name = url.removeprefix(uploads)
            self.writes.append(name)
            self.assertEqual(request.get_header("Content-type"), "application/octet-stream")
            self.assertEqual(request.data, (suite.DIST / name).read_bytes())
            result = asset(name, request.data)
            self.release["assets"].append(result)
        elif method == "GET" and url == api + "/42":
            if self.reads:
                result = self.reads.pop(0)
                if isinstance(result, Exception):
                    raise result
        elif method == "PATCH" and url == api + "/42":
            self.writes.append("publish")
            self.assertEqual(json.loads(request.data), {"draft": False})
            self.assertEqual(len(self.release["assets"]), 5)
            self.release["draft"] = False
        else:
            self.fail(f"Unexpected request {method} {url}")
        return io.BytesIO(json.dumps(result).encode())

    def test_new_draft_uses_creation_response_even_when_list_is_stale(self):
        suite.publish(self.manifest)
        self.assertFalse(self.release["draft"])
        self.assertEqual(self.writes.count("create"), 1)
        self.assertEqual(self.writes[-1], "publish")
        self.assertEqual(len(self.writes), 7)

    def test_resume_then_retry_and_repair_without_overwriting(self):
        self.listed = [self.release]
        self.release["assets"].append(asset(suite.MANIFEST, (suite.DIST / suite.MANIFEST).read_bytes()))
        suite.publish(self.manifest)
        self.assertEqual(self.release["body"], "Existing notes")
        self.assertNotIn("create", self.writes)
        self.assertNotIn(suite.MANIFEST, self.writes)
        self.assertEqual(self.writes[-1], "publish")
        self.writes.clear()
        suite.publish(self.manifest)
        self.assertFalse(self.writes)
        missing = self.release["assets"].pop()
        suite.publish(self.manifest)
        self.assertEqual(self.writes, [missing["name"]])
        self.release["assets"][0]["digest"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            suite.publish(self.manifest)
        self.assertEqual(len(self.writes), 1)

    def test_wait_for_uploaded_assets_without_repeating_writes(self):
        self.reads = [suite.HTTPError("unused", 404, "missing", {}, None), copy.deepcopy(self.release)]
        suite.publish(self.manifest)
        self.assertEqual(self.pause.call_count, 2)
        self.assertEqual(len(self.writes), 7)
        self.assertFalse(self.release["draft"])

    def test_incomplete_upload_stays_draft(self):
        self.reads = [copy.deepcopy(self.release)] * 20
        with self.assertRaisesRegex(ValueError, "suite-2026.12.1"):
            suite.publish(self.manifest)
        self.assertTrue(self.release["draft"])
        self.assertEqual(len(self.writes), 6)
        self.assertTrue(self.reads)

    def test_ambiguous_drafts_stop_before_upload(self):
        self.listed = [self.release, dict(self.release, id=43)]
        with self.assertRaisesRegex(ValueError, "Multiple releases"):
            suite.publish(self.manifest)
        self.assertFalse(self.writes)

    def test_forbidden_read_and_uncertain_write_are_not_retried(self):
        self.http.side_effect = suite.HTTPError("unused", 403, "denied", {}, None)
        with self.assertRaises(suite.HTTPError):
            suite.publish(self.manifest)
        self.http.assert_called_once()
        self.http.reset_mock()
        self.http.side_effect = [io.BytesIO(b"[]"), TimeoutError()]
        with self.assertRaises(TimeoutError):
            suite.publish(self.manifest)
        self.assertEqual(self.http.call_count, 2)
        self.pause.assert_not_called()

    def test_reject_wrong_release_or_prerelease(self):
        for changes in [{"id": 43}, {"tag_name": "other"}, {"prerelease": True}]:
            self.reads = [dict(self.release, **changes)]
            self.release["assets"].clear()
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                suite.publish(self.manifest)
            self.assertTrue(self.release["draft"])
            self.pause.assert_not_called()

    def test_incomplete_package_never_contacts_github(self):
        (suite.DIST / suite.filename(self.manifest, "macos")).unlink()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            suite.publish(self.manifest)
        self.http.assert_not_called()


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
