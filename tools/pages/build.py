#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Assemble a static Pulso guide from a local checkout and the Art gallery."""
import argparse
import json
import shutil
import string
import sys
import wave
from html import escape as esc
from html.parser import HTMLParser
from pathlib import Path

from listening import listening_page
from overview import public_archive
from overview import render as overview
from scores import edition, measurements, playback_description, stage_clips

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from workspace import OWNER, PROJECTS, SHARED_BUILD

CATALOG = json.loads((HERE / "catalog.json").read_text())
assert CATALOG.keys() == SHARED_BUILD
LEGACY = {"Foundry", "Madera", "Cuero", "Dueto"}
PLATFORMS = {"windows": ("Windows", "x64 · EXE"), "macos": ("macOS", "Universal · DMG"),
             "linux": ("Linux", "Debian / Ubuntu")}


def repo(name):
    return f"https://github.com/{OWNER}/{PROJECTS[name]}"


def page(name):
    return f"https://{OWNER}.github.io/{PROJECTS[name]}/"


def links(items):
    return "".join(f'<a href="{url}">{esc(title)} <span aria-hidden="true">↗</span></a>'
                   for title, url in items)


def downloads(name, compact=False):
    label = "Pulso Suite" if name == "Pulso" else name
    buttons = []
    for platform, (title, detail) in PLATFORMS.items():
        url = f'{page("Pulso")}download/{name}/{platform}/'
        text = "" if compact else f"<span>{detail}</span>"
        buttons.append(f'<a href="{url}" aria-label="Download {label} for {title}, {detail}">'
                       f'{title} ↓{text}</a>')
    return '<div class="downloads">' + "".join(buttons) + '</div>'


def download_pages(out):
    # One permanent URL per product and OS. Resolve the release only when someone clicks.
    shutil.copyfile(HERE / "download.js", out / "download.js")
    template = string.Template((HERE / "download.html").read_text())
    for name in ["Pulso", *CATALOG]:
        for platform, (title, _) in PLATFORMS.items():
            folder = out / "download" / name / platform
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "index.html").write_text(template.substitute(
                name=name, label="Pulso Suite" if name == "Pulso" else name, platform=platform,
                title=title, repo=f"{OWNER}/{PROJECTS[name]}", guide=page(name)))


def gallery(with_downloads=False):
    cards = []
    for name, d in CATALOG.items():
        extra = downloads(name, compact=True) if with_downloads else ""
        cards.append(f'<div class="instrument"><a class="guide" href="{page(name)}">'
                     f'<img src="{d["art"]}.png" alt="" width="604" height="376" loading="lazy">'
                     f'<p><strong>{name}</strong><span aria-hidden="true">↗</span></p>'
                     f'<small>{esc(d["family"])}</small></a>{extra}</div>')
    return '<div class="gallery">' + "".join(cards) + '</div>'


def hero(kicker, title, description, image, buttons):
    install = ""
    if title == "Pulso" or title in CATALOG:
        label = "Pulso Suite" if title == "Pulso" else title
        install = f'<div id="downloads"><small>Download {label}</small>{downloads(title)}</div>'
    return f"""<section class="hero"><div class="intro"><small>{esc(kicker)}</small>
    <h1>{esc(title)}</h1><p>{esc(description)}</p>{install}<div class="buttons">{links(buttons)}</div></div>
    <div class="visual">{image}</div></section>"""


def art_image(name):
    d = CATALOG[name]
    return f'<img src="{d["art"]}.png" width="604" height="376" alt="{esc(name+" · "+d["family"])}">'


def library(name):
    if name == "Common":
        title = "Common"
        description = "Follow a gesture from MIDI to the microphones. Explore how seven instruments share controls while keeping their own physics."
        symbol = '<div class="scope" aria-hidden="true">' + "".join(
            '<b></b>' for _ in range(51)) + '</div>'
        lead = hero("Developer guide  /  C++20", title, description, symbol,
                    [("Explore outputs", "#outputs"), ("Header reference", repo(name)+"#include-what-you-need")])
        lines = []
        for instrument, d in CATALOG.items():
            n, r = d["parts"], d["room"]
            a = "1–4, 6–14" if r == 5 else f"1–{n}"
            lines.append(f'<tr><th scope="row"><a href="{page(instrument)}">{instrument}</a></th>'
                         f'<td>{a}</td><td>{r}</td><td>{n+2}–{2*n+1}</td></tr>')
        return lead + """<section id="outputs"><small>01 / Multi VST3</small><h2>Trace a signal</h2>
        <p class="lead">Start with a fresh instance. Choose a route under Model + I/O → Outputs to see which stereo pairs carry each source.</p>
        <div class="switch" data-selector="routes" hidden></div><p id="explain" aria-live="polite">One mix sends everything to pair 1. The table shows By mic.</p>
        <div class="scroll"><table id="routes"><thead><tr><th>Instrument</th><th>Mic A</th><th>Room</th><th>Mic B</th></tr></thead>
        <tbody>""" + "".join(lines) + """</tbody></table></div>
        <p>Pair numbers start at 1. Leave Independent outs enabled. Use Live stage to activate B before testing it. A host rescan may be needed to see the additional outputs.</p></section>
        <section><small>02 / Engine integration</small><h2>From gesture to sound</h2>
        <div class="steps"><article><h3>1. Perform</h3><p>Call perform once per played stroke. The player combines an execution profile with hand and timing choices. Let the native voice schedule secondary contacts.</p></article>
        <article><h3>2. Radiate</h3><p>Pass contact, body, shell and port contributions into the studio rack. Each active capsule hears a different balance and arrival time.</p></article>
        <article><h3>3. Capture</h3><p>Keep Room fixed across routes. Call returns and monitor every frame, including silence, so tails and the player clock continue with the editor closed.</p></article></div></section>"""
    if name == "Art":
        lead = hero("Developer guide  /  C++20", "Art",
                    "Explore the geometry behind each playing surface. A single pose drives the triangles you see and the regions you can strike.",
                    art_image("Semilla"), [("Browse models", "#models"), ("Use a model", repo(name)+"#use-a-model-in-an-editor")])
        return lead + """<section id="models"><small>01 / Procedural geometry</small>
        <h2>Seven playable models</h2><p>Each preview opens its instrument guide. These renders come from the C++ gallery example.</p>""" + gallery() + """</section>
        <section><small>02 / Microphone directivity</small><h2>Read the pickup pattern</h2>
        <div class="split"><div><p>Enable Pickup 3D in Model + I/O → Outputs. The diagram looks down on a capsule aimed up. Its radius is relative sensitivity. Lavender shows reversed polarity.</p>
        <div class="switch" data-selector="polar" hidden></div>
        <p id="pattern" aria-live="polite">The rear null of a cardioid faces away from the source.</p>
        <p>Rotate the microphone to change the sound. Orbit the camera to inspect the pose. The translucent lobe leaves the underlying strike region selectable.</p></div>
        <svg id="polar" role="img" aria-label="First-order microphone pattern" viewBox="-114 -114 228 228">
        <g fill="none" stroke="#455058"><circle r="100"/><circle r="50"/><path d="M-110 0H110 M0 -110V110"/></g>
        <g id="lobes"></g><circle r="3" fill="white"/></svg></div></section>"""
    return hero("Physical modeling  /  Percussion", "Pulso",
                "Seven instruments built around the way you play. Strike a bell, catch a shaker or drag a stick across a güiro. Each sound starts with a gesture.",
                art_image("Cuero"), [("Explore instruments", "#collection"), ("Sound benchmarks", "benchmark/index.html"), ("All releases", repo(name)+"/releases")]) + """
        <section id="collection"><small>01 / The collection</small><h2>Find your instrument</h2>
        <p>Open a guide to hear the instrument, or download its latest installer for your platform.</p>""" + gallery(True) + """</section>
        <section><small>02 / From the head to the room</small><h2>Build a performance</h2>
        <div class="steps"><article><h3>Shape a gesture</h3><p>Open the rectangle above a key. Choose the destination, gesture and variation. On a drum, move the strike point directly on the head.</p></article>
        <article><h3>Place the mics</h3><p>Try Close and Overhead in Model + I/O. Choose Live stage for a second capsule and route the two pickups separately in Multi.</p></article>
        <article><h3>Compare a take</h3><p>Load dry stems into Escenario, place the players on a shared stage and export the mic channels. Compare the result with a reference in the modeling lab.</p></article></div></section>"""


def player(name, root, out, *, listen=False):
    d = CATALOG[name]
    session = json.loads((root / "docs/session.json").read_text())
    for key, folder, ext in [("shot", "Screenshots", "png"), ("wav", "Demos", "wav"), ("mid", "Demos", "mid")]:
        shutil.copyfile(root / folder / (d[key]+"."+ext), out / ("example."+ext))
    shutil.copyfile(root / "Source/standalone/PLAY.txt", out / "controls.txt")
    with wave.open(str(out / "example.wav")) as src:
        if not src.getnframes():
            raise ValueError("Empty audio")
        duration = round(src.getnframes()/src.getframerate())
    buttons = [("First phrase", "#perform"), ("All releases", repo(name)+"/releases")]
    extra = links([("Listening guide", "listening.html")]) if name in LEGACY else ""
    report = root / "benchmark" / "index.html"
    if report.is_file():
        location = out / "benchmark"
        location.mkdir(exist_ok=True)
        for filename in ("baseline.json", "cases.json"):
            shutil.copyfile(report.parent / filename, location / filename)
        # The checkout-only script can find local recordings when opened on disk.
        before, marker, rest = report.read_text().partition('<script id="checkoutAudio">')
        if marker:
            _, end, tail = rest.partition("</script>")
            if not end:
                raise ValueError("Incomplete workspace player script")
            before += tail
        public = before.replace(
            "<b>PULSO</b>", '<a href="../index.html" style="color:var(--mint)">← Guide</a>'
        )
        payload = measurements(public)
        if listen:
            preview = listening_page(payload, location / "audio")
            content = json.dumps(preview, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
            marker = '<script id="measurements" type="application/json">'
            top, _, data = public.partition(marker)
            public = (
                top.replace(edition(False), edition(False, listen=True))
                .replace(playback_description(payload), playback_description(preview))
                + marker + content + "</script>" + data.split("</script>", 1)[1]
            )
        else:
            stage_clips(payload, report.parent / "audio", location / "audio")
        (location / "index.html").write_text(public)
        buttons.append(("Sound benchmark", "benchmark/index.html"))
    lead = hero("Player guide  /  "+d["family"], name, d["intro"], art_image(name), buttons)
    rows = "".join(f'<article><h3>{esc(title)}</h3><p>{esc(body)}</p></article>'
                   for title, body in session["steps"])
    n, room = d["parts"], d["room"]
    return lead + f"""<div class="listen"><div><small>Demo  /  {duration} s</small><h3>{esc(d["track"])}</h3></div>
    <audio controls preload="metadata" src="example.wav" aria-label="Listen to {esc(d["track"])}"></audio>
    <div class="links"><a href="example.mid" download="{d["mid"]}.mid">MIDI ↓</a>
    <a href="example.wav" download="{d["wav"]}.wav">WAV ↓</a>{extra}</div></div>
    <section id="perform"><small>01 / First phrase</small><h2>{esc(session["title"])}</h2>
    <div class="split"><div class="exercise"><div class="keys">{"".join("<kbd>"+esc(k)+"</kbd>" for k in session["keys"].split())}</div>
    <p>{esc(session["phrase"])}</p><p>{esc(session["stop"])}</p>
    <a href="controls.txt">Full control map ↗</a></div>
    <a class="shot" href="example.png"><img loading="lazy" src="example.png" alt="{esc(session["alt"])}"></a></div></section>
    <section id="recording"><small>02 / Model + I/O</small><h2>Shape the sound</h2><div class="steps">{rows}</div></section>
    <section><small>03 / Studio</small><h2>Record separate tracks</h2>
    <p class="lead">Open {name} Multi and choose Model + I/O → Outputs. Keep Independent outs enabled. Click the route name to cycle between these modes.</p>
    <dl><dt>One mix</dt><dd>The default sends the whole performance to stereo pair 1. This is also what you hear in the standalone and standard VST3.</dd>
    <dt>By instrument</dt><dd>{esc(session["pairs"])} Connect pair {room} for Room.</dd>
    <dt>By mic</dt><dd>A stays on the part pairs. B uses pairs {n+2}–{2*n+1} in the same order. Apply Live stage to activate B. Room stays on {room}.</dd></dl></section>
    <section><small>04 / Installation</small><h2>Play in your DAW</h2>
    <p class="lead">Use the installer for Windows x64, universal macOS or Debian/Ubuntu amd64. Choose a VST3 folder your host scans, rescan and load {name} on an instrument track. If the host intercepts your typing, play the MIDI notes or click the piano.</p>
    <p>Check the version on the release before installing. The guide follows the source version shown below. Earlier builds may have fewer controls or output pairs.</p>
    <p>Keep older plug-ins if a project uses them. Versioned builds appear separately after a rescan. Choose the matching version of {name} or {name} Multi in your DAW. The standalone app updates in place.</p>
    <div class="links">{links([("Download "+name,"#downloads"),("Suite installer",page("Pulso")+"#downloads"),("Builds",repo(name)+"/actions/workflows/release.yml")])}</div></section>"""


class Check(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        self.urls.extend(attrs[k] for k in ("src", "href") if k in attrs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=PROJECTS)
    parser.add_argument("--art", type=Path, required=True, help="Art repository root")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--compare", action="store_true", help="Assemble the local listening comparison outside Pages")
    modes.add_argument("--public-zip", action="store_true", help="Also write the portable public benchmark to dist/")
    modes.add_argument("--listening", action="store_true", help="Use the reviewed comparison MP3s for the hosted benchmark")
    args = parser.parse_args()
    if (args.compare or args.public_zip) and args.name != "Pulso":
        parser.error("--compare and --public-zip require the Pulso collection")
    if args.listening and args.name not in {*CATALOG, "Pulso"}:
        parser.error("--listening requires an instrument or Pulso")
    name, root = args.name, Path.cwd()
    out = root.parent / "Comparisons" if args.compare else root / "_site"
    out.mkdir(mode=0o700 if args.compare else 0o755, exist_ok=True)
    if name == "Pulso":
        download_pages(out)
    for file in ("pulso.css", "pulso.js"):
        shutil.copyfile(HERE / file, out / file)
    for d in ([CATALOG[name]] if name in CATALOG else CATALOG.values() if name != "Common" else []):
        image = d["art"] + ".png"
        shutil.copyfile(args.art / "docs" / image, out / image)
    if name in LEGACY:
        # Keep the interactive listening guide and original media at the same level.
        original = (out / "index.html").read_text()
        if 'src="pulso.js"' not in original:
            (out / "index.html").replace(out / "listening.html")
    body = player(name, root, out, listen=args.listening) if name in CATALOG else library(name)
    refs = {
        "Pulso": [("Feature guide", "docs/roadmap.md"), ("Escenario & lab", "docs/escenario.md"),
                  ("Installation", "docs/suite.md"), ("Development", "docs/workspace.md")],
        "Art": [("Gallery source", "examples/gallery.cpp"), ("Geometry", "include/pulso/art/geometry.hpp"),
                ("Model tests", "tests/models.cpp")],
        "Common": [("Model + I/O", "docs/Modeling.md"), ("Engine integration", "docs/Engines.md"),
                   ("Model tests", "tests/models.cpp")],
    }
    resources = []
    for label, file in refs.get(name, [("Player manual", "README.md"), ("Engine", "Source/Engine.hpp")]):
        if not (root / file).is_file():
            raise FileNotFoundError(file)
        resources.append((label, repo(name)+"/blob/main/"+file))
    if name in CATALOG:
        resources += [("Escenario & lab", repo("Pulso")+"/blob/main/docs/escenario.md")]
    page_html = (HERE / "layout.html").read_text()
    html = string.Template(page_html).substitute(
        body=body, title=esc(name), version=esc((root / "VERSION").read_text().strip()),
        source=repo(name), home=page("Pulso"), common=page("Common"), art=page("Art"),
        resources=links(resources), legacy=str(int(name in LEGACY)))
    if name == "Pulso":
        html = html.replace(f'href="{page("Pulso")}benchmark/"', 'href="benchmark/index.html"')
        head, tail = html.split('<main id="main">')
        title = "Private comparisons" if args.compare else "Sound benchmarks"
        start = head.replace("<title>Pulso ·", f"<title>{title} ·").replace(
            'href="benchmark/index.html"', 'href="index.html"').replace(
            'href="pulso.css"', 'href="../pulso.css"').replace('src="pulso.js"', 'src="../pulso.js"')
        overview(out, CATALOG, start + '<main id="main">', "</main>" + tail.split("</main>")[-1], repo, compare=args.compare, listen=args.listening)
    check = Check()
    check.feed(html)
    for link in check.urls:
        if link.startswith("https://"):
            continue
        if link.startswith("#") and link[1:] in check.ids:
            continue
        if not (out / link / "index.html" if link.endswith("/") else out / link).is_file():
            raise ValueError(f"Missing page target {link}")
    (out / "index.html").write_text(html)
    if args.public_zip:
        target = root / "dist/Pulso-benchmark-public.zip"
        public_archive(out, CATALOG, target)
        print(f"Portable public benchmark • {target}")
    print(f"{name} • {len(check.urls)} page targets checked")


if __name__ == "__main__":
    main()
