#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.52.0"]
# ///
"""Exercise the built guide with the runner's Chrome before deploying."""
import shutil
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

name = sys.argv[1]
site = Path("_site").resolve()
url = (site / "index.html").as_uri()
bookmarks = {"Cuero": "hands", "Dueto": "hands", "Foundry": "midi", "Madera": "play"}
errors = []


def check_downloads(page):
    # Exercise the real redirect script without fetching a binary or depending on live API quotas.
    for product, tag, version in (("Pulso", "suite-2026.12.10", "2026.12.10"), ("Cuero", "v1.2.10", "1.2.10")):
        def release(number, **flags):
            prefix = product + "-" + version.replace(".10", "." + str(number)) + "-"
            files = [prefix + suffix for suffix in (
                "Windows-x64-Setup.exe", "macOS-universal.dmg",
                "Linux-amd64.pyz" if product == "Pulso" else "Linux-amd64.deb")]
            files.extend(["SHA256SUMS", "pulso-suite.json"])
            return dict(tag_name=tag.replace(".10", "." + str(number)), draft=False, prerelease=False,
                        assets=[dict(name=f, state="uploaded", size=100) for f in files]) | flags

        response = [release(12, draft=True), release(9), release(11, prerelease=True),
                    release(13, assets=[]), release(10), release(99, tag_name="v9.9.9-rc1")]
        if product == "Pulso":
            response.append(release(99, tag_name="v9.9.9"))
        page.route("https://api.github.com/**", lambda route: route.fulfill(json=response))
        page.route("https://github.com/**", lambda route: route.fulfill(body="installer"))
        page.goto((site / "download" / product / "windows" / "index.html").as_uri())
        page.wait_for_url(f"**/releases/download/{tag}/{product}-{version}-Windows-x64-Setup.exe")
        page.unroute("https://api.github.com/**")
        page.unroute("https://github.com/**")
    page.route("https://api.github.com/**", lambda route: route.fulfill(status=403))
    page.goto((site / "download/Pulso/linux/index.html").as_uri())
    page.get_by_text("Couldn’t check", exact=False).wait_for()
    assert page.locator("#releases").is_visible()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
    page = browser.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    assert page.locator("h1").inner_text() == name
    if name not in ("Art", "Common"):
        buttons = page.locator(".downloads a").evaluate_all("links => links.map(link => link.href)")
        assert len(set(buttons)) == (24 if name == "Pulso" else 3)
        readme = Path("README.md").read_text()
        for href in buttons:
            assert href in readme, href
            if name == "Pulso":
                assert (site / urlsplit(href).path.split(".pulso/")[1] / "index.html").is_file()
    for width in (1280, 390, 320):
        page.set_viewport_size({"width": width, "height": 850})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (name, width)
        page.screenshot(path=f"preview/{name}-{width}.png", full_page=True)
    if name == "Art":
        for i in range(4):
            page.locator("button").nth(i).click()
            assert page.locator("#lobes path").count() == 2
    elif name == "Common":
        for mode, value in [(1, "—"), (2, "9–15"), (0, "—")]:
            page.locator("button").nth(mode).click()
            assert page.locator("#routes tbody tr").nth(1).locator("td").last.inner_text() == value
    elif name == "Pulso":
        assert page.locator(".gallery .guide").count() == 7
        check_downloads(page)
    else:
        assert page.locator("audio").evaluate("async a => {await a.play(); a.pause(); return a.duration > 0}")
        assert (site / "example.mid").read_bytes().startswith(b"MThd")
        assert b"One mix" in (site / "controls.txt").read_bytes()
        if name in bookmarks:
            anchor = "#" + bookmarks[name]
            page.goto("about:blank")
            page.goto(url + anchor)
            page.wait_for_url("**/listening.html" + anchor, timeout=10000)
            assert page.locator(anchor).count() == 1
    assert not errors, errors
    browser.close()
print(f"{name} browser checks passed")
