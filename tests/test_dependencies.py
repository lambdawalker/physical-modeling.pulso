"""Work against local Git remotes and fake gh responses, without publishing."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import dependencies as deps
import dependency_updates as bot

git = deps.git
A, B, C, D = [c * 40 for c in "abcd"]


class Dependencies(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = p = self.root / "Cuero"
        p.mkdir()
        env = patch.dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull,
                         GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file")
        env.start()
        self.addCleanup(env.stop)
        git(p, "init", "-qb", "main")
        (p / "VERSION").write_text("1.0.0\n")
        (p / deps.WORKFLOW).parent.mkdir(parents=True)
        (p / deps.WORKFLOW).write_text("    uses: " + deps.CALLER + A + "\n")
        self.tags = {"common": {"1.9.0": A, "1.10.0": C}, "art": {"1.0.0": B}}
        for lib, sha in (("common", A), ("art", B)):
            path = deps.module(lib)
            for key, value in (("path", path), ("url", deps.url(lib.title()))):
                git(p, "config", "-f", ".gitmodules", f"submodule.{path}.{key}", value)
            git(p, "update-index", "--add", "--cacheinfo", "160000", sha, path)
        self.lock = deps.sync(p, self.tags)
        git(p, "add", ".github", ".gitmodules", "VERSION", deps.LOCK)
        git(p, "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "Test")
        git(p, "tag", "v1.0.0")

    def test_commit_only_pipeline_is_offline_and_exact(self):
        with patch.object(deps, "catalog", side_effect=AssertionError("unexpected tag lookup")):
            lock = deps.pin(self.folder, {})
            self.assertEqual(lock["common"], {"version": None, "commit": A})
            self.assertIsNone(lock["art"]["version"])
            self.assertEqual(deps.check(self.folder, expected={"common": A.upper(), "art": B}), lock)
            with self.assertRaisesRegex(ValueError, "art expected"):
                deps.check(self.folder, expected={"art": D})
            with self.assertRaisesRegex(ValueError, "Release requires"):
                deps.check(self.folder, release=True)
            for bad in ("v1.2.0", "abc", "0"*40, "x"*40, "--help"):
                with self.assertRaisesRegex(ValueError, "40-character"):
                    deps.pin(self.folder, {"common": bad})
            workflow = self.folder / deps.WORKFLOW
            workflow.write_text(workflow.read_text().replace(A, D))
            with self.assertRaisesRegex(ValueError, "workflow"):
                deps.check(self.folder)
            deps.pin(self.folder, {})
            self.assertEqual(deps.check(self.folder), lock)

    def test_explicit_local_commit_keeps_other_version_and_worktree(self):
        path = self.folder / deps.module("common")
        path.mkdir(parents=True, exist_ok=True)
        git(path, "init", "-q")
        def commit():
            git(path, "-c", "user.name=Test", "-c", "user.email=test@example.org",
                "commit", "--allow-empty", "-qm", "model")
            return git(path, "rev-parse", "HEAD")
        target, tip = commit(), commit()
        before = git(self.folder, "write-tree")
        with self.assertRaisesRegex(ValueError, "Fetch"):
            deps.pin(self.folder, {"common": target, "art": D})
        self.assertEqual(git(self.folder, "write-tree"), before)
        with self.assertRaisesRegex(ValueError, "not a commit"):
            deps.pin(self.folder, {"common": git(path, "rev-parse", "HEAD^{tree}")})
        with patch.object(deps, "catalog", return_value=self.tags) as lookup:
            lock = deps.pin(self.folder, {"common": target})
            lookup.assert_called_once_with(["art"])
            self.assertEqual(deps.check(self.folder), lock)
        self.assertEqual(lock["art"], self.lock["art"])
        self.assertEqual(lock["common"], {"version": None, "commit": target})
        self.assertEqual(git(path, "rev-parse", "HEAD"), tip)
        self.assertEqual(deps.pins(self.folder)[1], target)

    def test_peel_annotated_tags_ignore_prereleases_and_sort_numerically(self):
        result = deps.parse_tags(f"{A} refs/tags/v1.9.0\n{D} refs/tags/v1.10.0\n"
                                 f"{C} refs/tags/v1.10.0^{{}}\n{A} refs/tags/v01.99.0\n"
                                 f"{D} refs/tags/v2.0.0-rc.1\n{B} refs/tags/latest")
        self.assertEqual(result, self.tags["common"])
        self.assertEqual(bot.upgrade(self.lock, self.tags)["common"]["version"], "1.10.0")

    def test_gate_moved_missing_and_mismatched_pins(self):
        self.assertEqual(deps.check(self.folder, self.tags, release=True), self.lock)
        for sha in (D, None):
            self.tags["common"]["1.9.0"] = sha
            with self.assertRaises(ValueError):
                deps.check(self.folder, self.tags, release=True)
        self.tags["common"]["1.9.0"] = A
        path = self.folder / deps.WORKFLOW
        path.write_text(path.read_text().replace(A, B))
        with self.assertRaisesRegex(ValueError, "workflow"):
            deps.check(self.folder, self.tags)
        self.assertEqual(deps.sync(self.folder, self.tags), self.lock)
        git(self.folder, "update-index", "--cacheinfo", "160000", C, deps.module("common"))
        with self.assertRaisesRegex(ValueError, "workflow"):
            deps.check(self.folder, self.tags)
        self.assertEqual(deps.sync(self.folder, self.tags)["common"]["commit"], C)
        git(self.folder, "update-index", "--cacheinfo", "160000", D, deps.module("art"))
        with self.assertRaisesRegex(ValueError, "gitlink"):
            deps.check(self.folder, self.tags)

    def test_bootstrap_labels_never_count_as_published_tags(self):
        for lib in deps.LIBRARIES:
            git(self.folder, "update-index", "--cacheinfo", "160000",
                deps.BASELINES[lib]["1.0.0"], deps.module(lib))
        empty = {lib: {} for lib in deps.LIBRARIES}
        with contextlib.redirect_stderr(io.StringIO()):
            lock = deps.sync(self.folder, empty)
            self.assertEqual(lock["art"]["version"], "1.0.0")
            self.assertIsNone(bot.inspect(self.folder, empty)["common"]["version"])
        with self.assertRaisesRegex(ValueError, "Release requires"):
            deps.check(self.folder, empty, release=True)
        deps.check(self.folder, deps.BASELINES, release=True)
        with patch.object(deps, "git", return_value=f"{D} refs/tags/v1.0.0"):
            with self.assertRaisesRegex(ValueError, "original Pulso pin"):
                deps.catalog()

    def test_modeling_release_can_be_tagged_after_the_instruments_are_pinned(self):
        pending = {lib: {} for lib in deps.LIBRARIES}
        for lib in deps.LIBRARIES:
            sha = deps.BASELINES[lib]["1.2.0"]
            git(self.folder, "update-index", "--cacheinfo", "160000", sha, deps.module(lib))
        with contextlib.redirect_stderr(io.StringIO()):
            lock = deps.sync(self.folder, pending)
        self.assertTrue(all(item["version"] == "1.2.0" for item in lock.values()))
        for lib in deps.LIBRARIES:
            with self.assertRaisesRegex(ValueError, "Release requires"):
                deps.check(self.folder, pending, release=True)
            pending[lib]["1.2.0"] = lock[lib]["commit"]
        self.assertEqual(deps.check(self.folder, pending, release=True), lock)
        pending["art"]["1.2.0"] = D
        with self.assertRaisesRegex(ValueError, "does not resolve"):
            deps.check(self.folder, pending, release=True)

    def test_no_downgrade_or_development_replacement(self):
        newer = bot.upgrade(self.lock, self.tags)
        self.assertEqual(bot.upgrade(newer, self.tags), newer)
        dev = dict(newer, common={"version": None, "commit": D})
        self.assertEqual(bot.upgrade(dev, self.tags), dev)
        self.tags["common"]["1.3.0"] = D
        self.assertEqual(bot.upgrade(dev, self.tags)["common"], {"version": "1.3.0", "commit": D})

    def test_old_instrument_tag_is_independent_of_main(self):
        git(self.folder, "rm", "-q", deps.LOCK)
        git(self.folder, "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-qm", "Legacy")
        with patch.object(bot, "url", return_value=str(self.folder)):
            main, old = self.root / "main", self.root / "old"
            bot.checkout(main, "Cuero")
            bot.checkout(old, "Cuero", "1.0.0")
        self.assertEqual(bot.inspect(main, self.tags, release=True)["art"]["commit"], B)
        self.assertNotEqual(bot.inspect(main, self.tags)["commit"], bot.inspect(old, self.tags)["commit"])
        with self.assertRaises(FileNotFoundError):
            deps.check(main, self.tags)

    def test_complete_local_proposal_and_retry(self):
        # A real sparse worktree and push to a local repository. Only gh is doubled.
        work = self.root / "bot"
        with patch.object(bot, "url", return_value=str(self.folder)):
            bot.checkout(work, "Cuero")
        target = bot.upgrade(self.lock, self.tags)
        self.tags["art"]["1.0.1"] = D
        target = bot.upgrade(target, self.tags)
        real = subprocess.check_output
        calls = []
        def fake_gh(args, **kwargs):
            if args[0] != "gh":
                return real(args, **kwargs)
            calls.append(args)
            return "[]" if args[2] == "list" else "https://example.org/pull/1"
        with patch.object(bot.subprocess, "check_output", side_effect=fake_gh):
            bot.propose(work, "Cuero", self.tags, self.lock, target)
            fresh = self.root / "fresh"
            with patch.object(bot, "url", return_value=str(self.folder)):
                bot.checkout(fresh, "Cuero")
            bot.propose(fresh, "Cuero", self.tags, self.lock, target)
        self.assertEqual(calls[-1][1:3], ["pr", "create"])
        self.assertEqual(deps.check(work, self.tags, release=True), target)
        self.assertEqual(git(self.folder, "rev-parse", "HEAD"), git(self.folder, "rev-parse", "v1.0.0"))
        self.assertEqual(git(work, "show", "HEAD:VERSION"), "1.0.0")
        self.assertIn(C, git(work, "show", "HEAD:" + deps.WORKFLOW))
        self.assertIn(D, git(work, "ls-tree", "HEAD", deps.module("art")))
        with patch.object(bot.subprocess, "check_output", return_value='[{"url":"review"}]') as gh:
            self.assertIn("review", bot.propose(work, "Cuero", self.tags, self.lock, target))
            self.assertEqual(gh.call_count, 1)

    def test_wrong_remote_and_invalid_versions(self):
        for v in ("v1.2.0", "1.01.0", "beta", "2.0.0-rc1"):
            with self.assertRaises(ValueError):
                deps.number(v)
        key = "submodule." + deps.module("common") + ".url"
        git(self.folder, "config", "-f", ".gitmodules", key, "unexpected")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            deps.check(self.folder, self.tags)
