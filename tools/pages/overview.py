"""Build the collection's numerical overview and individual reports offline."""

import base64
import json
import shutil
from html import escape
from pathlib import Path
from string import Template

from scores import measurements, playback_description, radar_widget, stage_clips

HERE = Path(__file__).resolve().parent


def render(out, catalog, header, footer, guide, *, compare=False):
    records = json.loads((HERE / "scores.json").read_text())
    if records.keys() != catalog.keys():
        raise ValueError("Refresh the complete collection with tools/pages/scores.py")
    template = (HERE.parent / "benchmark/template.html").read_text()
    radar = radar_widget()
    template = template.replace("@@RADAR@@", radar)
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
        run = payload["current"]
        if run["plugin"] != name:
            raise ValueError(f"Expected {name}")
        image = instrument["art"] + ".png"
        slug = name.lower()
        # Offline workspaces can stage the sibling files. Pages serves the same
        # content-addressed assets from each instrument without a second Git copy.
        media = source / "audio"
        if payload.get("clips") and (compare or media.is_dir()):
            stage_clips(payload, media, folder / slug / "audio")
        elif payload.get("clips"):
            owner, project = guide(name).split("/")[-2:]
            payload["clipRoot"] = f"https://{owner}.github.io/{project}/benchmark/audio/"
        content = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace(
            "<", r"\u003c"
        )
        detail = (
            template.replace("@@PLAYBACK@@", playback_description(payload))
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
        for key in ("verified", "provisional"):
            if key not in run:
                continue
            subset = [c for c in cases if c["verified"] == (key == "verified")]
            n = len(subset)
            baseline = next(t for t in payload["targets"] if t["isBaseline"])
            prior = baseline["diagnostics"].get("values")
            comparison = [
                dict(old["radar"], velocity=row["velocity"])
                for c, previous in zip(cases, prior, strict=True)
                if c["verified"] == (key == "verified")
                for row, old in zip(c["values"], previous, strict=True)
            ] if prior else []
            profiles.append(
                {
                    "product": name,
                    "clipRoot": payload.get("clipRoot", slug + "/audio/"),
                    "strokes": [
                        {"title": f"{c['gesture']} · {c['reference']}", "tracks": tracks, "paired": payload.get("paired", False)}
                        for c, tracks in zip(cases, payload.get("clips", []))
                        if c["verified"] == (key == "verified")
                    ],
                    "baseline": comparison,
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
            scores.append(
                f'<div class="{key}"><span>{key.capitalize()} · {n}</span>'
                f'<meter min="0" max="1" value="{value}" aria-label="{name} {key}"></meter>'
                f"<strong>{value:.5f}</strong></div>"
            )
        cards.append(
            f'<a class="result" href="{slug}/index.html"><img src="../{image}" alt="" width="604" height="376">'
            f"<div><h2>{name} <span>↗</span></h2><p>{escape(instrument['family'])} · "
            f"<code>{escape(run['revision'][:7])}</code></p></div>"
            f'<div class="scores">{"".join(scores)}</div></a>'
        )
    body = Template((HERE / "overview.html").read_text()).substitute(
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
