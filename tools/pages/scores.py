"""Capture numerical report data from the seven sibling repos for a reviewed Pages build."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def measurements(page):
    start = '<script id="measurements" type="application/json">'
    return json.loads(page.split(start, 1)[1].split("</script>", 1)[0])


if __name__ == "__main__":
    catalog = json.loads((HERE / "catalog.json").read_text())
    scores = {}
    for name in catalog:
        page = HERE.parents[2] / name / "benchmark/index.html"
        data = measurements(page.read_text())
        if data["current"]["plugin"] != name or not data["current"]["cases"]:
            raise ValueError(f"Unexpected report for {name}")
        scores[name] = data
    (HERE / "scores.json").write_text(
        json.dumps(scores, indent=1, allow_nan=False) + "\n"
    )
