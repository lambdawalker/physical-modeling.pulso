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
compare = "--compare" in sys.argv[2:]
site = Path.cwd().parent / "Comparisons" if compare else Path("_site").resolve()
url = (site / "index.html").as_uri()
bookmarks = {"Cuero": "hands", "Dueto": "hands", "Foundry": "midi", "Madera": "play"}
errors = []

def check_audio(page):
    player = page.locator("#vstPlayer audio")
    if not player.is_visible():
        return  # Some historical reports have no matching render bundle.
    page.locator("#clipVelocities button").first.click()
    assert page.locator("#radarVelocity").input_value() == "43"
    assert "-43-" in player.get_attribute("src")
    if not player.get_attribute("src").startswith("https://"):
        # A collection-only checkout points to the separate instrument sites.
        # Each of those deployments tests its own local media before publishing.
        assert player.evaluate("async a => {await a.play(); a.pause(); return a.duration > 1}")
    if compare:
        assert page.locator("#clipOrder").is_visible()
        steps = page.locator("#clipOrder span")
        assert steps.all_text_contents() == ["VST3", "Sample", "VST3", "Sample"]
        for index in range(4):
            player.evaluate("(a, i) => a.currentTime = a.duration * (i + 0.25) / 4", index)
            page.wait_for_function(
                "i => document.querySelector('#clipOrder').children[i].ariaCurrent === 'step'",
                arg=index, timeout=3000,
            )
    page.locator("#clipVelocities button").last.click()
    assert "-113-" in player.get_attribute("src")
    assert player.evaluate("a => a.paused")
    assert page.locator("#clipAlert").inner_text() == ""


def check_comparison(page):
    assert page.locator("#radar .rad-key span").count() == 2
    assert page.locator("#radar .rad-comparison").first.is_visible()
    assert page.locator("#radar .rad-comparison-dot").count() > 0
    assert page.evaluate("""() => {
        const now = document.querySelector('#radar .rad-target');
        const prior = document.querySelector('#radar .rad-comparison');
        return (now.compareDocumentPosition(prior) & Node.DOCUMENT_POSITION_FOLLOWING)
            && getComputedStyle(prior).strokeDasharray !== 'none';
    }""")


def check_gap_colors(page):
    # Probe both sides of every threshold, including coincident comparison points.
    page.evaluate("""() => {
        const row = {spectrum:0, envelope:.10, attack:.101, evolution:.199,
                     auditory:.20, peaks:.35, decay:.351, dynamics:.4, variation:.05};
        drawRadar([row,row,row], 'Test', [row,row,row], 'Same profile');
    }""")
    check_comparison(page)
    assert 'overlap' in page.locator('.rad-key').inner_text()
    palette = page.locator(".rad-bands span").evaluate_all(
        "els => els.map(el => getComputedStyle(el, '::before').backgroundColor)"
    )
    assert len(set(palette)) == 4
    expected = [palette[i] for i in (0, 0, 1, 1, 2, 2, 3, 3, 0)]
    for fixed in (False, True):
        page.locator("#unitScale").set_checked(fixed)
        assert page.locator(".rad-dot").evaluate_all(
            "els => els.map(el => getComputedStyle(el).fill)"
        ) == expected
        assert page.locator(".rad-axes b").evaluate_all(
            "els => els.map(el => getComputedStyle(el).color)"
        ) == expected
    page.uncheck("#unitScale")
    page.dispatch_event("#radarCase", "change")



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
        page.locator('main a[href="benchmark/index.html"]').first.click()
        assert page.locator(".result").count() == 7
        for width in (1280, 390, 320):
            page.set_viewport_size({"width": width, "height": 850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            page.screenshot(path=f"preview/benchmarks-{width}.png", full_page=True)
        assert page.locator("#radar .rad-axes button").count() == 9
        check_audio(page)
        page.select_option("#radarVelocity", "all")
        check_gap_colors(page)
        for index in range(page.locator("#radarCase option").count()):
            page.select_option("#radarCase", index=index)
            name_on_chart = page.locator("#radarCase option:checked").inner_text().split()[0]
            assert name_on_chart in page.locator("#openProfile").inner_text()
            assert page.locator("#radar polygon.rad-target").count() == 1
            check_comparison(page)
        page.select_option("#radarVelocity", "43")
        assert page.locator("#radar .rad-key span").count() == 2
        page.check("#unitScale")
        assert page.locator("#radar .rad-range").inner_text().endswith(" / 1")
        for index in range(7):
            card = page.locator(".result").nth(index)
            product = card.locator("h2").inner_text().split()[0]
            expected = card.locator("strong").first.inner_text()
            card.click()
            assert page.locator("h1").inner_text() == product
            assert page.locator("#score").inner_text() == expected
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), product
            assert page.locator("#radar .rad-axes b").count() == 9
            check_comparison(page)
            check_audio(page)
            page.locator("#list button:not(.play-hit)").last.click()
            check_comparison(page)
            page.select_option("#radarCase", index=1)
            assert page.locator("#radar .rad-key span").count() == 2
            page.locator("#radar .rad-list button").first.click()
            assert "Spectrum" in page.locator("#radar .rad-caption").inner_text()
            page.locator("#vel button").last.click()
            assert page.locator('#vel button[aria-pressed=true]').inner_text() == "113"
            if page.locator('#diagnostics').is_visible():
                page.locator('#scope button').last.click()
                assert 'velocity 113' in page.locator('#context').inner_text()
                if product in ('Dueto', 'Cuero'):
                    page.locator('#dataset button').nth(1).click()
                    page.locator('#testVelocity button').last.click()
                    assert 'velocity 99' in page.locator('#context').inner_text()
                    assert page.locator('#radarVelocity').input_value() == "99"
                    check_comparison(page)
                    assert page.locator('#gaps tbody tr').count() == 6
                assert page.locator('#reading tbody tr').count() == 7
            page.go_back()


        check_downloads(page)
    else:
        assert page.locator("audio").evaluate("async a => {await a.play(); a.pause(); return a.duration > 0}")
        assert (site / "example.mid").read_bytes().startswith(b"MThd")
        assert b"One mix" in (site / "controls.txt").read_bytes()
        if (Path("benchmark") / "index.html").is_file():
            page.locator('main a[href="benchmark/index.html"]').first.click()
            assert page.locator("#list button").count() > 0
            assert page.locator("#score").inner_text()
            if page.locator("#vstPlayer").is_visible():
                check_audio(page)
                page.locator(".play-hit").last.click()
                audio = page.locator("#vstPlayer audio")
                assert audio.get_attribute("src") == page.locator(".play-hit").last.get_attribute("data-clip")
                page.wait_for_function("!document.querySelector('#vstPlayer audio').paused", timeout=5000)
            page.goto(url)
        if name in bookmarks:
            anchor = "#" + bookmarks[name]
            page.goto("about:blank")
            page.goto(url + anchor)
            page.wait_for_url("**/listening.html" + anchor, timeout=10000)
            assert page.locator(anchor).count() == 1
    assert not errors, errors
    browser.close()
print(f"{name} browser checks passed")
