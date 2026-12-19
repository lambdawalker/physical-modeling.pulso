#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check Pulso Markdown and optionally resolve cross-repository links from Git."""
import argparse
from collections import Counter
from functools import lru_cache
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from workspace import HUB, OWNER, PROJECTS

FOLDERS = {repo: folder for folder, repo in PROJECTS.items()}
LINK = re.compile(r"\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)


def check_fragment(text, fragment):
    if not fragment:
        return
    lines = re.fullmatch(r"L(\d+)(?:-L(\d+))?", fragment)
    if lines:
        start, end = lines.groups()
        if 1 <= int(start) <= int(end or start) <= len(text.splitlines()):
            return
    for heading in HEADING.findall(text):
        slug = re.sub(r"[^\w -]", "", heading.lower()).replace(" ", "-")
        if slug == fragment:
            return
    raise ValueError(f"missing anchor #{fragment}")


@lru_cache(maxsize=None)
def source(folder, ref, path, need_text):
    checkout = HUB if folder == "Pulso" else HUB.parent / folder
    if not (checkout / ".git").exists():
        raise ValueError(f"missing checkout {folder}")
    # Use committed objects, never untracked files from a sibling's working tree.
    spec = f"{ref}:{path}" if path else ref
    args = ["show", spec] if need_text else ["cat-file", "-e", spec]
    result = subprocess.run(["git", "-C", str(checkout), *args], capture_output=True)
    if result.returncode:
        raise ValueError(f"missing {folder} object {spec}")
    return result.stdout.decode("utf-8") if need_text else ""


def check_remote(link, with_sources):
    parts = link.path.strip("/").split("/")
    if link.hostname not in ("github.com", "raw.githubusercontent.com"):
        return "other"
    if len(parts) < 2 or parts[0] != OWNER or not parts[1].startswith("physical-modeling."):
        return "other"
    folder = FOLDERS.get(parts[1].removesuffix(".git"))
    if not folder:
        raise ValueError("unknown repository name")
    rest = parts[2:]
    if rest[:2] == ["actions", "workflows"]:
        rest = ["blob", "main", ".github", "workflows", *rest[2:]]
    if link.hostname == "raw.githubusercontent.com":
        rest = ["blob", *rest]
    if not rest or rest[0] in {"releases", "actions", "issues", "pulls", "pull"}:
        return "repository"
    if len(rest) < 2 or rest[0] not in ("blob", "tree"):
        raise ValueError("unrecognized source link")
    ref = rest[1]
    if not re.fullmatch(r"main|[0-9a-f]{40}", ref):
        raise ValueError("use main or a full commit SHA")
    if with_sources:
        text = source(folder, ref, unquote("/".join(rest[2:])), bool(link.fragment))
        check_fragment(text, unquote(link.fragment))
    return "source"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", action="store_true", help="Check sibling Git histories offline")
    args = parser.parse_args()
    counts, errors, reached = Counter(), [], set()
    pages = sorted(HUB.glob("*.md")) + sorted(HUB.glob("*/*.md"))
    for page in pages:
        name = page.relative_to(HUB)
        body = page.read_text(encoding="utf-8")
        if not body.startswith("# ") or body.count("```") % 2:
            errors.append(f"{name}: check title or code fences")
        for block in re.finditer(r"^```(bash|sh)\n(.*?)^```", body, re.MULTILINE | re.DOTALL):
            result = subprocess.run([block[1], "-n"], text=True, input=block[2], capture_output=True)
            if result.returncode:
                errors.append(f"{name}: {result.stderr.strip()}")
            counts["shell"] += 1
        for match in LINK.finditer(body):
            target = match[1]
            try:
                link = urlsplit(target)
                if link.scheme == "https":
                    counts[check_remote(link, args.sources)] += 1
                    continue
                path = (page.parent / unquote(link.path)).resolve() if link.path else page
                if not path.is_relative_to(HUB) or not path.exists():
                    raise ValueError("missing or outside the documentation repository")
                if link.fragment:
                    check_fragment(path.read_text(encoding="utf-8"), unquote(link.fragment))
                if page.name == "AGENTS.md":
                    reached.add(path)
                counts["local"] += 1
            except (ValueError, OSError) as error:
                line = body.count("\n", 0, match.start()) + 1
                errors.append(f"{name}:{line}: {target} ({error})")
    for path in (HUB / "agents").glob("*.md"):
        if path not in reached:
            errors.append(f"Link agents/{path.name} from AGENTS.md")
    for error in errors:
        print(error, file=sys.stderr)
    mode = "resolved" if args.sources else "names checked"
    print(f"{len(pages)} documents, {counts['local']} local links, "
          f"{counts['source']} source links ({mode}), {counts['shell']} shell examples")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
