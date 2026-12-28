#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.52.0"]
# ///
"""Exercise the built guide with the runner's Chrome before deploying."""
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

name = sys.argv[1]
site = Path("_site").resolve()
url = (site / "index.html").as_uri()
bookmarks = {"Cuero": "hands", "Dueto": "hands", "Foundry": "midi", "Madera": "play"}
errors = []

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
    page = browser.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    assert page.locator("h1").inner_text() == name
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
        assert page.locator(".gallery a").count() == 7
        page.locator('main a[href="benchmark/index.html"]').first.click()
        assert page.locator(".result").count() == 7
        for width in (1280, 390, 320):
            page.set_viewport_size({"width": width, "height": 850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            page.screenshot(path=f"preview/benchmarks-{width}.png", full_page=True)
        assert page.locator("#radar .rad-axes button").count() == 9
        for index in range(page.locator("#radarCase option").count()):
            page.select_option("#radarCase", index=index)
            name_on_chart = page.locator("#radarCase option:checked").inner_text().split()[0]
            assert name_on_chart in page.locator("#openProfile").inner_text()
            assert page.locator("#radar polygon.rad-target").count() == 1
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
                    assert page.locator('#gaps tbody tr').count() == 6
                assert page.locator('#reading tbody tr').count() == 7
            page.go_back()
    else:
        assert page.locator("audio").evaluate("async a => {await a.play(); a.pause(); return a.duration > 0}")
        assert (site / "example.mid").read_bytes().startswith(b"MThd")
        assert b"One mix" in (site / "controls.txt").read_bytes()
        if (Path("benchmark") / "index.html").is_file():
            page.locator('main a[href="benchmark/index.html"]').first.click()
            assert page.locator("#list button").count() > 0
            assert page.locator("#score").inner_text()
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
