"""Exercise the suite publisher without network calls, real tokens or actual releases."""
import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import release_vsts as r

HEAD, OLD, COMMON, ART = (c * 40 for c in "abcd")
TAG = "v2.10.3"


class Publisher(unittest.TestCase):
    def setUp(self):
        self.version = "2.10.3\n"
        self.player = "Cuero 2.10.3   /   Tumbadoras"
        self.target = None
        self.release = None
        self.run = None
        self.writes = []
        self.downloads = []
        self.files = r.packages("Cuero", TAG)
        self.pins = {"common": COMMON, "art": ART}
        self.addCleanup(patch.stopall)
        patch.object(r, "api", self.api).start()
        patch.object(r.time, "sleep").start()
        patch.object(r.shutil, "which", return_value="/fake/gh").start()
        patch.object(r.subprocess, "run", self.cli).start()
        patch("sys.stdout", new_callable=io.StringIO).start()

    def api(self, product, path, *, body=None, optional=False):
        if body is not None:
            self.writes.append((product, path, body))
        if path == "git/ref/heads/main":
            return {"object": {"sha": HEAD}}
        if path.startswith("contents/"):
            file = path[9:].split("?")[0]
            contents = {
                "VERSION": self.version,
                "Source/Cuero.cpp": "return d_version(2,10,3);",
                "Source/standalone/PLAY.txt": self.player,
                r.deps.LOCK: json.dumps({k: {"version": "1.2.0", "commit": v}
                                         for k, v in self.pins.items()}),
                r.deps.WORKFLOW: "    uses: " + r.deps.CALLER + COMMON,
            }[file]
            return {"type": "file", "encoding": "base64",
                    "content": base64.b64encode(contents.encode()).decode()}
        if path.startswith("git/trees/"):
            return {"truncated": False, "tree": [
                {"path": r.deps.module(k), "mode": "160000", "sha": v}
                for k, v in self.pins.items()]}
        if path == "git/ref/tags/v1.2.0":
            return {"object": {"type": "commit", "sha": {"Common": COMMON, "Art": ART}[product]}}
        if path == f"git/ref/tags/{TAG}" and optional:
            if self.target:
                return {"object": {"type": "tag", "sha": OLD}}
            return None
        if path == "git/tags/" + OLD:
            return {"object": {"type": "commit", "sha": self.target}}
        if path == f"compare/{OLD}...{HEAD}":
            return {"status": "ahead"}
        if path == "releases?per_page=100&page=1":
            return [self.release] if self.release else []
        if path == "releases/tags/" + TAG and optional:
            return self.release
        if path == "git/refs":
            self.target = body["sha"]
            self.publish()
            return {}
        if path.startswith(r.WORKFLOW + "/runs?"):
            return {"workflow_runs": [self.run] if self.run else []}
        if path == r.WORKFLOW + "/dispatches":
            return {"workflow_run_id": 82, "html_url": "build-url"}
        if path == "actions/runs/82":
            return self.workflow("workflow_dispatch", "completed")
        if path == "actions/runs/42":
            self.publish()
            return self.workflow("push", "completed")
        self.fail(f"Unexpected API call {product} {path}")

    def workflow(self, event, status):
        return {"head_sha": self.target, "head_branch": TAG, "id": 42, "status": status,
                "event": event, "conclusion": "success", "html_url": "url"}

    def publish(self):
        self.release = {"tag_name": TAG, "draft": False, "html_url": "release-url",
                        "assets": [{"name": f, "size": 1} for f in self.files + ["SHA256SUMS"]]}

    def cli(self, args, **kwargs):
        self.assertTrue(kwargs["check"])
        if args[:3] == ["gh", "run", "download"]:
            self.assertEqual(args[3], "82")
            name = args[args.index("--name") + 1]
            self.downloads.append(name)
            for f in self.files:
                if f.endswith(".dmg") == name.endswith("-macos-installer"):
                    (Path(args[-1]) / f).write_bytes(b"sample")
            return
        self.assertEqual(args[:4], ["gh", "release", "create", TAG])
        self.assertIn("--verify-tag", args)
        self.assertEqual(args[-8:], self.files + ["SHA256SUMS"])
        expected = "".join(f"{hashlib.sha256(b'sample').hexdigest()}  {f}\n" for f in self.files)
        self.assertEqual((Path(kwargs["cwd"]) / "SHA256SUMS").read_text(), expected)
        self.publish()

    def test_preview_then_publish_then_skip(self):
        self.assertIn("CREATE", r.process("Cuero", False, 60))
        self.assertEqual(self.writes, [])
        self.assertIn("RELEASED", r.process("Cuero", True, 60))
        self.assertEqual(self.writes, [("Cuero", "git/refs", {"ref": "refs/tags/" + TAG,
                                                            "sha": HEAD})])
        self.assertIn("SKIP", r.process("Cuero", True, 60))
        self.assertEqual(len(self.writes), 1)

    def test_skip_completed_tag_even_after_main_advances(self):
        self.target = OLD
        self.publish()
        self.assertIn("SKIP", r.process("Cuero", True, 60))
        self.release["draft"] = True
        self.assertIn("draft preserved", r.process("Cuero", True, 60))
        self.assertEqual(self.writes, [])

    def test_existing_tag_in_flight_joins_push(self):
        self.target = HEAD
        self.run = self.workflow("push", "in_progress")
        self.assertIn("RELEASED", r.process("Cuero", True, 60))
        self.assertEqual(self.writes, [])
        self.assertEqual(self.downloads, [])

    def test_recover_old_tag_with_failed_publication(self):
        self.target = OLD
        self.run = dict(self.workflow("push", "completed"), conclusion="failure")
        self.assertIn("FINISH", r.process("Cuero", False, 60))
        self.assertFalse(self.writes)
        self.assertIn("RELEASED", r.process("Cuero", True, 60))
        self.assertEqual(self.writes, [("Cuero", r.WORKFLOW + "/dispatches", {"ref": TAG})])
        self.assertEqual(self.downloads, ["cuero-packages", "cuero-macos-installer"])

    def test_orphan_tag_without_run_waits_then_dispatches(self):
        self.target = HEAD
        with patch.object(r.time, "monotonic", side_effect=[0, 61, 61, 81, 101]):
            self.assertIn("RELEASED", r.process("Cuero", True, 120))
        self.assertEqual(self.writes, [("Cuero", r.WORKFLOW + "/dispatches", {"ref": TAG})])

    def test_missing_asset_or_moved_tag_blocks_recovery(self):
        self.target = HEAD
        with patch.object(r.subprocess, "run"):
            with self.assertRaisesRegex(ValueError, "Missing or empty"):
                r.publish_recovery("Cuero", TAG, HEAD, 82)
        with self.assertRaisesRegex(ValueError, "changed"):
            r.publish_recovery("Cuero", TAG, OLD, 82)
        self.assertIsNone(self.release)

    def test_never_retag_release_without_ref(self):
        self.publish()
        with self.assertRaisesRegex(ValueError, "without a tag"):
            r.process("Cuero", True, 60)
        self.assertFalse(self.writes)

    def test_bad_version_or_unreleased_dependency_blocks_tag(self):
        for version in ("v1.2.3", "1.2.3-beta", "1.02.3", "1.2", "1.2.3\n4.5.6"):
            self.version = version
            with self.assertRaises(ValueError):
                r.process("Cuero", True, 60)
        self.version = TAG[1:]
        self.pins["art"] = OLD
        with self.assertRaisesRegex(ValueError, "does not resolve"):
            r.process("Cuero", True, 60)
        self.assertEqual(self.writes, [])

    def test_mismatched_build_metadata_does_not_reserve_a_tag(self):
        self.player = "Cuero 2.10.2   /   Tumbadoras"
        with self.assertRaisesRegex(ValueError, "Standalone version"):
            r.process("Cuero", True, 60)
        with patch.object(r, "file_at", side_effect=[self.version, "return d_version(2,10,2);"]):
            with self.assertRaisesRegex(ValueError, "Plug-in version"):
                r.process("Cuero", True, 60)
        self.assertEqual(self.writes, [])

    def test_wait_failure_is_not_a_published_release(self):
        self.target = HEAD
        self.run = self.workflow("push", "in_progress")
        with patch.object(r, "api", side_effect=[None, {"workflow_runs": [self.run]}, None,
                                                dict(self.run, status="completed", conclusion="failure")]):
            with self.assertRaisesRegex(RuntimeError, "Build failure"):
                r.await_release("Cuero", TAG, HEAD, True, 60)
        with self.assertRaises(TimeoutError):
            r.await_release("Cuero", TAG, HEAD, True, 0)
        self.assertFalse(self.writes)

    def test_one_error_does_not_stop_other_instruments(self):
        seen = set()

        def worker(name, apply, timeout):
            seen.add(name)
            if name == "Dueto":
                raise RuntimeError("request failed supersecret")
            return "done"

        with patch.dict(os.environ, {"GH_TOKEN": "", "GITHUB_TOKEN": "supersecret"}), \
             patch.object(r, "process", side_effect=worker), patch.object(r, "release_suite") as suite, \
             contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(r.main(["--apply"]), 1)
            suite.assert_not_called()
        self.assertEqual(seen, {"Foundry", "Madera", "Dueto", "Cuero", "Chispa", "Surco", "Semilla"})
        self.assertNotIn("supersecret", err.getvalue())


class SuiteBatch(unittest.TestCase):
    def setUp(self):
        self.addCleanup(patch.stopall)
        self.suite = r.suite
        self.hub = self.suite.REPO
        self.history = {self.hub: []}
        self.payloads = {}
        self.dispatches = []
        self.products = []
        self.run = {"event": "workflow_dispatch", "head_branch": "main", "status": "completed",
                    "conclusion": "success"}
        for name in sorted(r.SHARED_BUILD):
            repo = f"{r.OWNER}/{r.PROJECTS[name]}"
            self.release(repo, TAG, {file: b"binary" for file in r.packages(name, TAG)})
            self.products.append(self.suite.resolve(name, {}, self.history[repo]))
        self.manifest, _ = self.suite.plan(self.products, {}, "2026.12", HEAD)
        patch.object(r, "api", self.api).start()
        patch.object(r, "file_at", return_value=TAG[1:]).start()
        patch.object(self.suite, "releases", side_effect=self.history.__getitem__).start()
        patch.object(self.suite, "download", side_effect=lambda repo, tag, a:
                     self.payloads[repo, tag, a["file"]]).start()
        patch.object(r.time, "sleep").start()
        patch.dict(os.environ, GH_TOKEN="test").start()
        self.out = patch("sys.stdout", new_callable=io.StringIO).start()

    def release(self, repo, tag, files):
        files["SHA256SUMS"] = "".join(f"{hashlib.sha256(content).hexdigest()}  {file}\n"
                                    for file, content in files.items()).encode()
        assets = []
        for file, data in files.items():
            self.payloads[repo, tag, file] = data
            assets.append({"name": file, "size": len(data), "state": "uploaded",
                           "digest": "sha256:" + hashlib.sha256(data).hexdigest()})
        self.history[repo] = [{"tag_name": tag, "assets": assets, "draft": False, "prerelease": False,
                               "html_url": "download/" + tag}]

    def publish_suite(self):
        files = {self.suite.filename(self.manifest, p): b"installer" for p in self.suite.OUTPUTS}
        files[self.suite.MANIFEST] = json.dumps(self.manifest).encode()
        self.release(self.hub, "suite-" + self.manifest["version"], files)

    def api(self, name, path, *, body=None):
        self.assertEqual(name, "Pulso")
        if path == "git/trees/main":
            return {"truncated": False, "tree": [{"type": "tree", "path": "installer", "sha": HEAD}]}
        if path == r.SUITE_WORKFLOW + "/dispatches":
            self.dispatches.append(body)
            return {"workflow_run_id": 82, "html_url": "run-url"}
        self.assertEqual(path, "actions/runs/82")
        if self.run["conclusion"] == "success":
            self.publish_suite()
        return self.run

    def test_preview_then_dispatch_once_then_reuse_verified_release(self):
        with patch.object(r, "process", return_value="SKIP existing") as worker:
            self.assertEqual(r.main([]), 0)
            self.assertFalse(self.dispatches)
            self.assertEqual(r.main(["--apply"]), 0)
            self.assertEqual(r.main(["--apply"]), 0)
            self.assertEqual(worker.call_count, 3 * len(r.SHARED_BUILD))
        self.assertEqual(self.dispatches, [{"ref": "main", "inputs": {
            "expected_fingerprint": self.suite.fingerprint(self.manifest)}}])
        self.assertIn("READY download/suite-2026.12.1", self.out.getvalue())
        self.assertIn("SKIP unchanged download/suite-2026.12.1", self.out.getvalue())

    def test_draft_prerelease_stale_or_damaged_instrument_blocks_suite(self):
        repo = self.products[0]["repo"]
        item = self.history[repo][0]
        for flag in ("draft", "prerelease"):
            with patch.dict(item, {flag: True}), self.assertRaisesRegex(ValueError, "latest stable"):
                r.release_suite(60)
        with patch.object(r, "file_at", return_value="9.0.0"), self.assertRaisesRegex(ValueError, "latest stable"):
            r.release_suite(60)
        with patch.dict(item["assets"][0], size=0), self.assertRaisesRegex(ValueError, "incomplete"):
            r.release_suite(60)
        self.payloads[repo, TAG, "SHA256SUMS"] = b"incorrect"
        with self.assertRaisesRegex(ValueError, "checksums"):
            r.release_suite(60)
        self.assertFalse(self.dispatches)

    def test_missing_installer_blocks_success_even_for_unchanged_inputs(self):
        self.publish_suite()
        self.history[self.hub][0]["assets"].pop(0)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            r.release_suite(60)
        self.assertFalse(self.dispatches)

    def test_workflow_failures_and_other_content_never_report_ready(self):
        self.run["conclusion"] = "failure"
        with self.assertRaisesRegex(RuntimeError, "failure at run-url"):
            r.release_suite(60)
        self.run["conclusion"] = "success"
        self.manifest["recipe"] = OLD
        with self.assertRaisesRegex(RuntimeError, "No matching"):
            r.release_suite(60)
        self.assertNotIn("READY", self.out.getvalue())


class Transport(unittest.TestCase):
    def test_only_an_optional_404_means_absent(self):
        with patch.dict(os.environ, GH_TOKEN="demo"), patch("http.client.HTTPSConnection") as conn:
            response = conn.return_value.getresponse.return_value
            for status in (301, 401, 403, 429, 500):
                response.status = status
                with self.assertRaises(RuntimeError):
                    r.api("Cuero", "git/ref/tags/v1.0.0", optional=True)
            response.status = 404
            self.assertIsNone(r.api("Cuero", "git/ref/tags/v1.0.0", optional=True))
            with self.assertRaises(RuntimeError):
                r.api("Cuero", "git/ref/heads/main")
            self.assertEqual(conn.return_value.request.call_args.args[3]["Authorization"], "Bearer demo")
