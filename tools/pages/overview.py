"""Build the collection's numerical overview and individual reports offline."""

import base64
import json
import shutil
import tempfile
from html import escape
from pathlib import Path
from string import Template
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from listening import listening_page
from scores import (
    edition,
    lab_widget,
    measurements,
    playback_description,
    radar_widget,
    stage_clips,
)

HERE = Path(__file__).resolve().parent


def public_archive(out, catalog, target):
    """Package only generated reports and the reviewed synthetic clips."""
    folder = out / "benchmark"
    home = (folder / "index.html").read_text()
    if f'id="edition">{edition(False)}<' not in home:
        raise ValueError("Expected the public benchmark overview")
    records = json.loads((HERE / "scores.json").read_text())
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        path = Path(tmp) / target.name
        with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
            # Open the benchmark at the archive root.
            home = home.replace('src="../', 'src="').replace('href="../', 'href="')
            archive.writestr("index.html", home)
            for file in ("pulso.js", "pulso.css"):
                archive.write(out / file, file)
            for name, instrument in catalog.items():
                image = instrument["art"] + ".png"
                archive.write(out / image, image)
                report = folder / name.lower() / "index.html"
                data = measurements(report.read_text())
                if data != records[name] or not data.get("clips") or data.get("clipRoot"):
                    raise ValueError(f"Build {name} with its local public previews first")
                files = stage_clips(data, report.parent / "audio")
                archive.write(report, report.relative_to(folder))
                for filename in sorted(files):
                    audio = report.parent / "audio" / filename
                    archive.write(audio, audio.relative_to(folder), compress_type=ZIP_STORED)
        path.replace(target)


def comparison_rows(target, cases, verified):
    prior = target and target["diagnostics"].get("values")
    if not prior:
        return []
    return [
        dict(old["radar"], velocity=row["velocity"])
        for case, earlier in zip(cases, prior, strict=True)
        if case["verified"] == verified
        for row, old in zip(case["values"], earlier, strict=True)
    ]


def render(out, catalog, header, footer, guide, *, compare=False, listen=False):
    records = json.loads((HERE / "scores.json").read_text())
    if records.keys() != catalog.keys():
        raise ValueError("Refresh the complete collection with tools/pages/scores.py")
    template = (HERE.parent / "benchmark/template.html").read_text()
    radar = radar_widget()
    template = template.replace("@@RADAR@@", radar).replace("@@LAB@@", lab_widget())
    template = template.replace("@@CHECKOUT@@", "")
    profiles = []
    folder = out / "benchmark"
    folder.mkdir(exist_ok=True)
    cards = []
    count = verified = recordings = 0
    for name, instrument in catalog.items():
        payload = records[name]
        source = HERE.parents[2] / name / "benchmark"
        if compare:
            source = source / "private/comparison"
            payload = measurements((source / "index.html").read_text())
            if not payload.get("paired") or not payload.get("clips"):
                raise ValueError(f"Render the local comparison for {name} first")
        elif payload.get("paired") or "solos" in payload:
            raise ValueError(f"Private comparison in public scores for {name}")
        run = payload["current"]
        if run["plugin"] != name:
            raise ValueError(f"Expected {name}")
        image = instrument["art"] + ".png"
        slug = name.lower()
        # Offline workspaces can stage the sibling files. Pages serves the same
        # content-addressed assets from each instrument without a second Git copy.
        media = source / "audio"
        if listen:
            payload = listening_page(payload, folder / slug / "audio")
        elif payload.get("clips") and (compare or media.is_dir()):
            stage_clips(payload, media, folder / slug / "audio", private=compare)
        elif payload.get("clips"):
            owner, project = guide(name).split("/")[-2:]
            payload["clipRoot"] = f"https://{owner}.github.io/{project}/benchmark/audio/"
        content = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace(
            "<", r"\u003c"
        )
        detail = (
            template.replace("@@PLAYBACK@@", playback_description(payload))
            .replace("@@EDITION@@", edition(compare, listen=listen))
            .replace("@@NAME@@", name)
            .replace("@@FAMILY@@", instrument["family"])
            .replace("@@MODEL@@", base64.b64encode((out / image).read_bytes()).decode())
            .replace("@@DATA@@", content)
            .replace(
                "<b>PULSO</b>",
                '<a href="../index.html" style="color:var(--mint)">← All seven</a>',
            )
        )
        (folder / slug).mkdir(exist_ok=True)
        if compare:
            for file in ("baseline.json", "cases.json"):
                shutil.copyfile(source / file, folder / slug / file)
        else:
            for file in ("baseline.json", "cases.json"):
                detail = detail.replace(f'href="{file}"', f'href="{guide(name)}/blob/main/benchmark/{file}"')
        (folder / slug / "index.html").write_text(detail)
        cases = run["cases"]
        count += len(cases)
        recordings += sum(len(c["values"]) * 3 for c in cases)
        verified += sum(c["verified"] for c in cases)
        scores = []
        baseline = next(t for t in payload["targets"] if t["isBaseline"])
        lab = payload.get("lab", {})
        previous_id = lab.get("previous", {}).get("binary")
        previous = next((t for t in payload["targets"] if t["binary"] == previous_id), None)
        for key in ("verified", "provisional"):
            if key not in run:
                continue
            subset = [c for c in cases if c["verified"] == (key == "verified")]
            n = len(subset)
            profiles.append(
                {
                    "product": name,
                    "clipRoot": payload.get("clipRoot", slug + "/audio/"),
                    "strokes": [
                        {
                            "index": i,
                            "title": f"{c['gesture']} · {c['reference']}",
                            "tracks": tracks,
                            "paired": payload.get("paired", False),
                            "solos": payload["solos"][i] if "solos" in payload else None,
                        }
                        for i, (c, tracks) in enumerate(zip(cases, payload.get("clips", [])))
                        if c["verified"] == (key == "verified")
                    ],
                    "baseline": comparison_rows(baseline, cases, key == "verified"),
                    "previous": comparison_rows(previous, cases, key == "verified"),
                    "previousRevision": previous["revision"][:8] if previous else "",
                    "trial": bool(payload.get("blind")),
                    "revision": baseline["revision"][:8],
                    "title": name + " · " + instrument["family"] + " · " + key,
                    "velocities": [row["velocity"] for row in subset[0]["values"]],
                    "rows": [
                        dict(row["radar"], velocity=row["velocity"])
                        for c in subset
                        for row in c["values"]
                    ],
                }
            )
            value = run[key]["distance"]
            change = ""
            if previous:
                prior_scores = [
                    value for c, value in zip(cases, previous["scores"], strict=True)
                    if c["verified"] == (key == "verified")
                ]
                before = sum(prior_scores) / n
                closer = sum(c["distance"] < old for c, old in zip(subset, prior_scores, strict=True))
                change = (
                    f'<small class="score-change">Previous {before:.5f} · '
                    f'{value - before:+.5f} · {closer}/{n} closer</small>'
                )
            scores.append(
                f'<div class="{key}"><span>{key.capitalize()} · {n}</span>'
                f'<meter min="0" max="1" value="{value}" aria-label="{name} {key}"></meter>'
                f"<strong>{value:.5f}</strong>{change}</div>"
            )
        cards.append(
            f'<a class="result" href="{slug}/index.html"><img src="../{image}" alt="" width="604" height="376">'
            f"<div><h2>{name} <span>↗</span></h2><p>{escape(instrument['family'])} · "
            f"<code>{escape(run['revision'][:7])}</code></p></div>"
            f'<div class="scores">{"".join(scores)}</div></a>'
        )
    body = Template((HERE / "overview.html").read_text()).substitute(
        edition=edition(compare, listen=listen),
        radar=radar,
        profiles=json.dumps(profiles, allow_nan=False, separators=(",", ":")).replace(
            "<", r"\u003c"
        ),
        count=count,
        verified=verified,
        other=count - verified,
        recordings=recordings,
        cards="".join(cards),
        products=len(catalog),
    )
    (folder / "index.html").write_text(header + body + footer)
