# Publish the Pulso guides

[Collection](https://lambdawalker.github.io/physical-modeling.pulso/) · [Common](https://lambdawalker.github.io/physical-modeling.pulso.common/) · [Art](https://lambdawalker.github.io/physical-modeling.pulso.art/) · [Source](../tools/pages/build.py)

Each repository publishes its own Pages artifact. The [Pulso workflow](../.github/workflows/pages.yml) builds the collection. The other nine workflows check out one reviewed Pulso commit for the shared page layout, styles, controls and [catalog](../tools/pages/catalog.json). Each instrument supplies its own `docs/session.json`, performance, MIDI file, screenshot, standalone guide and pinned Art checkout. Updating the website leaves the audio library pins unchanged.

## Preview a guide

From the [workspace parent](workspace.md) with pinned dependencies initialized, build into a clean `_site` directory. The following commands use the local builder so you can test changes before publishing.

```bash
product=Cuero
(
  set -eu
  cd "$product"
  case "$product" in
    Cuero|Dueto|Foundry|Madera) scripts/site.sh ;;
  esac
  uv run ../Pulso/tools/pages/build.py "$product" --art Source/vendor/pulso/art
  uv run -m http.server 8080 --bind 127.0.0.1 --directory _site
)
```

For a collection or library page, run the following from the workspace parent. Set `product` to Pulso, Common or Art.

```bash
product=Pulso
(
  set -eu
  cd "$product"
  uv run ../Pulso/tools/pages/build.py "$product" --art ../Art
  uv run -m http.server 8080 --bind 127.0.0.1 --directory _site
)
```

On a machine with Chrome or Chromium, run `uv run ../Pulso/tools/pages/check.py Cuero` from the built product directory, substituting the product name. CI saves the 1280, 390 and 320 pixel previews separately from the published files.

Open the loopback address on port 8080. Check keyboard navigation and phone widths. In a player guide play the demo, open its controller list and download the MIDI. For Foundry, Madera, Cuero and Dueto, check `listening.html` and its media as well. Madera needs a C++20 compiler for its sound comparisons. On Common, switch through all three routes. On Art, compare the four pickup shapes.

## Sound benchmarks

[Open the seven-instrument overview](https://lambdawalker.github.io/physical-modeling.pulso/benchmark/) · [Benchmark method](benchmark.md)

Pulso builds the overview and seven interactive reports from a reviewed numerical snapshot in `tools/pages/scores.json`. The collection workflow uses the same pinned Art images as the gallery. After measuring instruments, run `python3 tools/pages/scores.py` from this checkout to capture the seven sibling HTML reports. Review the instrument revisions and case counts before committing the snapshot. Rebuild the collection and run its browser checks. Every detail page shows the build that was measured.

Each instrument also serves its local `benchmark/index.html` on its own Pages site. The workflow watches the HTML, public audio, baseline and case map. The builder checks the clip filenames and hashes against the report. It copies only the public report, baseline, case map and listed synthesized previews, including both builds for blind listening. The collection uses those same previews from each instrument site. Private recordings, paired listening clips, run archives and plug-in binaries stay outside the public Pages artifacts.

When changing the player or media format, push the shared builder commit first. Pin that commit in the seven instrument Pages workflows. Deploy the instrument reports and their audio before updating the collection snapshot. After deployment, open the overview, compare the previous test with the original baseline, follow a stroke into its blind test and check both audio sources.

## Publish and update

Pulso hosts one permanent download page for each product and platform. For example, [Cuero for Windows](https://lambdawalker.github.io/physical-modeling.pulso/download/Cuero/windows/) and [Pulso Suite for Linux](https://lambdawalker.github.io/physical-modeling.pulso/download/Pulso/linux/) resolve the published version when opened. All eight guides and READMEs use these links. Publish the hub first when introducing a route.

The [resolver](../tools/pages/download.js) checks the public GitHub release list, skips drafts, previews and incomplete sets, and selects the highest numeric version. Only `suite-YYYY.MM.N` releases qualify for the suite. A source-only `vX.Y.Z` release cannot displace the installer. Instrument releases use `vX.Y.Z`. The page links to GitHub Releases if JavaScript is disabled, GitHub is unavailable or the browser reaches its public API limit.

Pull requests build the static site with read-only repository access. A matching push to main or a manual run from main deploys it through the `github-pages` environment. Only the deployment job has Pages write and identity token permissions. Choose **GitHub Actions** as the repository's Pages source. Check the deployment URL in the workflow after it finishes.

For a layout change, review the shared source here, then update the Pulso checkout revision in the consumer workflows. Keep the Art revision used for the collection in sync with the intended gallery. For a local example or lesson, update its owning repository. Keep the file names in the catalog and the example paths in the product in agreement.
