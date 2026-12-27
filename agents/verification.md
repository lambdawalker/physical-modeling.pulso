# Build and verify a change

[Pulso guide](../AGENTS.md) · [Dependencies](common.md) · [Delivery](release.md)

Choose checks that exercise the requested change. Documentation edits need link and example checks. DSP edits need rendered audio. Editor changes need a running editor. Use a disposable checkout and isolated test settings when an installed build, personal kit or demo could be overwritten.

For reference matching, use the [seven-instrument benchmark](../docs/benchmark.md) to compare a freshly built stereo plug-in against the locked recordings. Inspect per-stroke changes and report verified and provisional mappings separately.

## Establish the target

Use the [workspace parent](../docs/workspace.md) as the working directory. The example path is `~/music/Pulso`. Set `product` to the intended folder. The shared commands apply to all seven instruments.

```bash
cd ~/music/Pulso
product=Cuero
git -C "$product" status --short --branch
git -C "$product" submodule status --recursive
```

Initialize missing [dependencies](common.md) before building. Use GNU Make, C++20 and `uv`. Check [Linux prerequisites](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/README.md#build-and-verify) and the [runner setup](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/.github/workflows/build-vst.yml). Keep machine-specific paths out of committed files.

## Test the right library

```bash
make -C "$product/Source/vendor/pulso/common" test
make -C "$product/Source/vendor/pulso/art" test check
uv run Common/tools/audit.py "$product"
```

For shared development use `make -C Common test audit` and `make -C Art test check` at the workspace root. Audit assumes the current two-variant DPF convention. Review findings for other layouts. Optional `make -C Common compare` compiles trusted comparison fixtures using instrument history. A skipped fixture gives no coverage of a new engine.

## Build and load VST3 on Linux

```bash
make -C "$product/Source" -j2 vst3
make -C "$product/Source" -j2 MULTI=1 vst3
checker="$product/Source/vendor/pulso/common/tools/check_vst3.py"
uv run "$checker" "$product/bin/$product.vst3" "$product/bin/${product}Multi.vst3"
uv run "$checker" --load "$product/bin/$product.vst3" "$product/bin/${product}Multi.vst3"
```

Use `--load` only for trusted native modules. Inspect factory classes and confirm the editor opens in a host. A structurally valid bundle can still have a missing editor or a silent processor.

## Build portable targets and test sound

For the shared Linux cross-build setup use a fresh external `DEPS` folder and `uv`. Setup downloads toolchains and libraries. Choose a filesystem with room for the toolchains, especially if `/tmp` has a quota. Run setup once per dependency directory and keep that same path for later builds.

```bash
mkdir -p "$HOME/.cache"
export DEPS="$(mktemp -d "$HOME/.cache/pulso-build.XXXXXXXX")"
"$product/Source/standalone/setup.sh"
"$product/Source/standalone/build.sh" linux
"$product/scripts/test.sh"
```

The portable build writes the app under `Source/standalone/out/` and generates `font.inc`. Chispa, Semilla and Surco include their engines directly and use `--fonts-only`. The other four also generate `voice.inc`. Build the portable app before running [Chispa’s resize and picking checks](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/tests/portable.cpp). [Semilla’s checks](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/tests/portable.cpp) also cover releasing a held roll, dragging the piano and closing the picker. With `DEPS` unset, these products build the system SDL/Cairo standalone.

[Surco’s host test](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/tests/host.py) checks the mod wheel, timing, note-off and profile recall. [Semilla’s host test](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/tests/host.py) checks note-off and profile recall. [Chispa’s host test](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/tests/host.py) accepts the stereo VST3 path. Use [Cuero's host test](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/tests/host.py) or [Dueto's](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/Source/tests/host.py) with Pedalboard, mido and NumPy, for example `uv run --with pedalboard,mido,numpy Cuero/Source/tests/host.py Cuero/bin/Cuero.vst3`. For [Madera](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/tools/verify-vst3.py) build its comparison renderer first. [Foundry's test](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/tests/test.py) runs inside `Source/` and writes a demo.

## Collect evidence

| Area | Exercise and record |
| --- | --- |
| Timing | Schedule an offset hit, simultaneous CC and note, choke and panic. Check pre-hit silence, onset and finite tails at 44.1, 48 and 96 kHz and several block sizes including an irregular one. |
| Sound | Match the seed, rate, gain, inputs and transport across renders. Compare peak and RMS, partials and decay. For a behavior-preserving extraction compare samples against the previous build. |
| Gesture | For surfaces, compare adjacent points, shared joins, the [lip transition](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/tests/surface-test.cpp) and [recorded coordinates](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/tests/panel-test.cpp). For motion, replay a reversal and release at different block sizes. Compare editor input with the same MIDI gesture where supported. |
| State | Test all controls under enabling conditions, saved projects, old kits, automation with the UI closed, slot count changes and output isolation. |
| UI and cost | Check [resize and input](ui.md), hidden and visible instances, 3D off and on, multiple instances, idle and peak CPU and memory. |
| Host | Scan and open both variants, send notes, compare a bounce, reopen the session and launch the standalone. Record the host and platform. |

Report the checks actually run, measured results, warnings and remaining gaps. Distinguish compilation, factory load, hosted playback, visual inspection and listening.
