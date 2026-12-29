#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.52.0"]
# ///
"""Exercise the built guide with the runner's Chrome before deploying."""
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

name = sys.argv[1]
compare = "--compare" in sys.argv[2:]
listening = "--listening" in sys.argv[2:]
has_reference = compare or listening
site = Path.cwd().parent / "Comparisons" if compare else Path("_site").resolve()
url = (site / "index.html").as_uri()
bookmarks = {"Cuero": "hands", "Dueto": "hands", "Foundry": "midi", "Madera": "play"}
errors = []

def check_audio(page):
    player = page.locator("#vstPlayer audio")
    if not player.is_visible():
        return  # Some historical reports have no matching render bundle.
    edition = "Private" if compare else "Listening" if listening else "Public"
    assert page.locator("#edition").inner_text().lower().startswith(edition.lower())
    page.locator("#clipVelocities button").first.click()
    assert page.locator("#radarVelocity").input_value() == "43"
    assert "-43-" in player.get_attribute("src")
    if not player.get_attribute("src").startswith("https://"):
        # A collection-only checkout points to the separate instrument sites.
        # Each of those deployments tests its own local media before publishing.
        assert player.evaluate("async a => {await a.play(); a.pause(); return a.duration > 1}")
    if has_reference:
        assert page.locator("#chooseMp3").is_hidden()
        assert page.locator("#clipOrder").is_visible()
        steps = page.locator("#clipOrder span")
        assert steps.all_text_contents() == ["VST3", "Sample", "VST3", "Sample"]
        for index in range(4):
            player.evaluate("(a, i) => a.currentTime = a.duration * (i + 0.25) / 4", index)
            page.wait_for_function(
                "i => document.querySelector('#clipOrder').children[i].ariaCurrent === 'step'",
                arg=index, timeout=3000,
            )
        modes = page.locator("#clipSources button")
        assert modes.all_text_contents() == ["VST3", "Reference", "Compare"]
        paired = player.get_attribute("src")
        for side in ("reference", "vst", "compare"):
            button = page.locator(f'#clipSources [data-source="{side}"]')
            button.click()
            page.wait_for_function("""() => {
                const a=document.querySelector('#vstPlayer audio');
                return a.duration>1 && !a.paused;
            }""")
            assert button.get_attribute("aria-pressed") == "true"
            assert page.locator("#clipOrder").is_visible() == (side == "compare")
            if side == "compare":
                assert player.get_attribute("src") == paired
            else:
                assert player.get_attribute("src").split("/")[-1].startswith(side + "-")
        page.locator('#clipSources [data-source="reference"]').click()
    else:
        check_local_mp3(page, player)
    page.locator("#clipVelocities button").last.click()
    assert "-113-" in player.get_attribute("src")
    assert player.evaluate("a => a.paused")
    if has_reference:
        assert "/reference-" in player.get_attribute("src")
        page.locator('#clipSources [data-source="compare"]').click()
        player.evaluate("a => a.pause()")
    else:
        assert page.locator("#chooseMp3").is_visible()
        assert page.locator('#clipSources [data-source="reference"]').is_hidden()
    assert page.locator("#clipAlert").inner_text() == ""


def check_local_mp3(page, player):
    # Use an existing synthesized preview as a visitor's file. A fresh Pulso
    # checkout has only links to the individual instruments' hosted audio.
    original = player.get_attribute("src")
    assert page.locator("#chooseMp3").is_visible()
    assert page.locator('#clipSources [data-source="compare"]').is_hidden()
    if original.startswith("https:"):
        return
    path = Path(unquote(urlsplit(page.url).path)).parent / original
    for round_number in range(2):
        if round_number == 0:
            # A file dialog may outlast permission to start playback automatically.
            player.evaluate("""a => {
              a.play=()=>Promise.reject(new DOMException("Autoplay blocked","NotAllowedError"));
            }""")
        with page.expect_file_chooser() as chooser:
            page.locator("#chooseMp3").click()
        chooser.value.set_files(path)
        if round_number == 0:
            page.wait_for_function("document.querySelector('#clipAlert').textContent.includes('Press play')")
            assert player.get_attribute("src").startswith("blob:")
            player.evaluate("a => {delete a.play}")
            page.locator('#clipSources [data-source="reference"]').click()
        page.wait_for_function("""() => {
          const a=document.querySelector('#vstPlayer audio');
          return a.src.startsWith('blob:') && a.duration>0 && !a.paused;
        }""")
        assert page.locator("#localName").inner_text() == path.name
        assert page.locator("#clipOrder").is_hidden()
        page.locator('#clipSources [data-source="vst"]').click()
        assert player.get_attribute("src") == original
        page.locator('#clipSources [data-source="reference"]').click()
        assert player.get_attribute("src").startswith("blob:")
        if round_number == 0:
            page.locator("#removeMp3").click()
            assert player.get_attribute("src") == original
            assert page.locator("#chooseMp3").is_visible()


def check_lab(page):
    """Exercise the embedded measurements, including keyboard access to the map."""
    if not page.locator("#lab").is_visible():
        return  # Support historical reports without supplemental data.
    tabs = page.locator("#labTabs button")
    assert tabs.count() == 8
    assert page.locator("#showGuidance").is_visible()
    assert page.locator("#labVelocity").input_value() == page.locator("#radarVelocity").input_value()
    page.select_option("#labCase", index=0)
    page.select_option("#labVelocity", "85")
    assert page.locator("#radarCase").input_value() == "0"
    assert page.locator("#radarVelocity").input_value() == "85"
    priorities = page.locator(".lab-priority:not(#changeSummary)")
    priorities.locator("summary").click()
    assert priorities.locator("button[data-priority]").count() == page.locator("#list tr").count()
    change = page.locator("#changeSummary")
    if change.count():
        change.locator("summary").click()
        assert change.locator("tbody tr").count() == page.locator("#list tr").count()
        steps = change.locator("button[data-priority]")
        if steps.count():
            assert steps.count() == 3 * page.locator("#list tr").count()
            index = steps.first.get_attribute("data-priority")
            velocity = steps.first.get_attribute("data-v")
            steps.first.locator("span").click()
            assert page.locator("#labCase").input_value() == index
            assert page.locator("#labVelocity").input_value() == velocity
            page.select_option("#labCase", index=0)
            page.select_option("#labVelocity", "85")
    for i, label in enumerate(tabs.all_text_contents()):
        # No pointer movement on the heatmap before reading its initial cell.
        tabs.nth(i).focus()
        tabs.nth(i).press("Enter")
        assert tabs.nth(i).get_attribute("aria-pressed") == "true"
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), label
        assert "NaN" not in page.locator("#labView").inner_text()
        if label == "Difference map":
            expected = page.evaluate("""() => {
              const d = JSON.parse(document.getElementById('measurements').textContent).lab;
              const id = d.cases[0].values.hits.find(h => h.velocity === 85).map.peak;
              const row = id % d.hz.length, col = Math.floor(id / d.hz.length);
              return [d.time[col]+'–'+d.time[col+1]+' ms · '+d.hz[row]+' Hz', col];
            }""")
            output = page.locator("#labView output")
            assert output.inner_text().startswith(expected[0])
            canvas = page.locator("#labView canvas")
            canvas.press("ArrowLeft" if expected[1] else "ArrowRight")
            assert not output.inner_text().startswith(expected[0])
        elif label == "Sensitivity":
            page.select_option("#rankControl", label="Attack")
            assert page.locator("#trialTable thead th").nth(2).inner_text().lower() == "attack"
            assert page.locator("#trialTable tbody tr").count() >= 5
        elif label == "Velocity":
            assert page.locator("#labView tbody").last.locator("tr").count() == 16
        elif label == "30 hits":
            assert page.locator("#labView tbody tr").count() == 5
        elif label == "Performance & CPU":
            assert page.locator("#labView tbody tr").count() == 2
        elif label == "Blind test" and page.locator("#showBlind").is_visible():
            assert page.locator("[data-listen]").count() == (3 if has_reference else 2)
            assert page.locator("[data-vote]").first.is_disabled()
            assert page.locator("#voteDownload").is_disabled()
            if not page.locator("#vstPlayer audio").get_attribute("src").startswith("https:"):
                listeners = page.locator("[data-listen]")
                for j in range(listeners.count()):
                    assert page.locator("[data-vote]").first.is_disabled()
                    listeners.nth(j).click()
                    page.wait_for_function(
                        "n => document.querySelectorAll('[data-listen].heard').length === n",
                        arg=j + 1, timeout=8000,
                    )
                page.locator("[data-vote]").first.click()
                assert page.locator("[data-vote]").first.is_disabled()
                assert "current" in page.locator("#trialStatus").inner_text()
                assert "earlier" in page.locator("#trialStatus").inner_text()
                assert page.locator("#voteDownload").is_enabled()
    tabs.first.click()
    page.select_option("#labVelocity", "113")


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
    def serve_releases(data):
        return lambda route: route.fulfill(json=data)

    for product, tag, version in (("Pulso", "suite-2026.12.10", "2026.12.10"), ("Cuero", "v1.2.10", "1.2.10")):
        def release(number, product=product, tag=tag, version=version, **flags):
            prefix = product + "-" + version.replace(".10", "." + str(number)) + "-"
            files = [prefix + suffix for suffix in (
                "Windows-x64-Setup.exe", "macOS-universal.dmg",
                "Linux-amd64.pyz" if product == "Pulso" else "Linux-amd64.deb")]
            files.extend(["SHA256SUMS", "pulso-suite.json"])
            return {
                "tag_name": tag.replace(".10", "." + str(number)),
                "draft": False, "prerelease": False,
                "assets": [{"name": f, "state": "uploaded", "size": 100} for f in files],
            } | flags

        response = [release(12, draft=True), release(9), release(11, prerelease=True),
                    release(13, assets=[]), release(10), release(99, tag_name="v9.9.9-rc1")]
        if product == "Pulso":
            response.append(release(99, tag_name="v9.9.9"))
        page.route("https://api.github.com/**", serve_releases(response))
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
        if page.locator("#compareBuild").is_visible():
            selected_build = page.locator("#radar .rad-key")
            assert "Previous" in selected_build.inner_text()
            page.select_option("#compareBuild", "baseline")
            assert "Baseline" in selected_build.inner_text()
            check_comparison(page)
            page.select_option("#compareBuild", "previous")
            assert page.locator(".score-change").count() > 0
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
            if compare:
                # Opening the instrument checkout directly should offer the
                # same recorded takes as the assembled local comparison.
                report = Path.cwd().parent / product / "benchmark/index.html"
                checkout = browser.new_page()
                checkout.goto(report.as_uri())
                check_audio(checkout)
                checkout.close()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), product
            assert page.locator("#radar .rad-axes b").count() == 9
            check_comparison(page)
            assert page.locator('#checkoutAudio').count() == 0
            check_audio(page)
            check_lab(page)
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
                    if page.locator("#changeSummary").count():
                        assert "Extra velocities" in page.locator("#changeSummary summary").inner_text()
                    check_comparison(page)
                    assert page.locator('#gaps tbody tr').count() == 6
                assert page.locator('#reading tbody tr').count() == 7
            page.go_back()


        # The overview should open the chosen stroke, even in a mixed cohort.
        options = page.locator("#radarCase option").all_text_contents()
        provisional = next(i for i, label in enumerate(options) if "Madera" in label and "provisional" in label)
        page.select_option("#radarCase", index=provisional)
        page.select_option("#clipStroke", index=1)
        page.select_option("#radarVelocity", "43")
        expected = page.evaluate("JSON.parse(document.querySelector('#profiles').textContent)[document.querySelector('#radarCase').selectedIndex].strokes[1].index")
        if page.locator("#openTrial").is_visible():
            trial = browser.new_page()
            trial.goto(page.locator("#openTrial").evaluate("e => e.href"))
            assert trial.locator('#labTabs [aria-pressed="true"]').inner_text() == "Blind test"
            assert trial.locator("#labCase").input_value() == str(expected)
            assert trial.locator("#labVelocity").input_value() == "43"
            trial.close()
        if page.locator("#compareBuild").is_visible():
            page.select_option("#compareBuild", "baseline")
        page.locator("#openProfile").click()
        if "compare=baseline" in page.url:
            assert "Baseline" in page.locator("#target option:checked").inner_text()
        assert page.locator("#radarCase").input_value() == str(expected)
        assert page.locator("#radarVelocity").input_value() == "43"
        if page.locator("#lab").is_visible():
            assert page.locator("#labCase").input_value() == str(expected)
            assert page.locator("#labVelocity").input_value() == "43"
        assert "provisional" in page.locator("#subset").inner_text().lower()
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
                check_lab(page)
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
