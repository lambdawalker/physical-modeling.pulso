# Working on Pulso

Use this repository for [Pulso Suite](docs/suite.md), shared documentation, prompts and workspace tools. Work on instrument behavior in the named product repository. Read the guide for the task and the target's own instructions. A short, focused fix rarely needs every document here.

## Locate the target first

1. The documented layout has sibling checkouts, for example `~/music/Pulso/Pulso` for this repository and `~/music/Pulso/Cuero` for the conga VST. Run `uv run tools/workspace.py status` **from this repository** to see the actual local state. [Workspace setup](docs/workspace.md) covers partial checkouts, remotes and pinned dependencies.
2. From the **parent of this checkout**, set `product=Cuero` or the requested folder before following the product command examples. Inspect `git -C "$product" status --short --branch`, its README and its submodules. Preserve unrelated edits, personal kits and installed binaries.
3. Identify the player action, expected result, target adapter, relevant version and delivery scope. Capture a baseline before changing an existing instrument. Start a new instrument with one dry gesture and a contrasting performance. Use the [modeling guide](docs/modeling.md) to identify the inputs at contact and the motion or damping that continues afterward.
4. Follow [the instrument map](docs/instruments.md) for direct links and test entry points. Source links targeting `main` are navigation aids. The target's recorded dependency commits determine the build. Inspect those exact versions for reproduction.

## Find the right guide

| Work | Pulso implementation | Detailed instructions |
| --- | --- | --- |
| New instrument or new family | [Project setup](agents/project.md) | [Create](prompts/create-instrument.md) and [research technique](prompts/instrument-research.md) |
| Existing product or regression | [Find the instrument](docs/instruments.md) | [Audit or repair](prompts/improve-instrument.md) |
| Shared logic, dependencies and build rules | [Common](agents/common.md) | [Coordinate changes](docs/workspace.md#change-a-shared-library) |
| Controls, typography, resizing and piano | [UI](agents/ui.md) | [Editor checklist](prompts/editor.md) |
| Geometry, hand and mallet animation, picking | [Art](agents/art.md) | [3D interaction](prompts/editor.md#make-3d-explain-the-sound) |
| Sound, damping, coupling and profiles | [Physical modeling](agents/sound.md) | [Engine](prompts/audio-engine.md) and [reference fitting](prompts/reference-fitting.md) |
| Variation, automation, kits and compatibility | [Parameters](agents/parameters.md) | [State checklist](prompts/parameters-and-state.md) |
| Computer keys, CC, articulation or patterns | [MIDI](agents/midi.md) | [Performance and export](prompts/midi-and-performance.md) |
| DPF, real-time behavior and outputs | [Host integration](agents/host.md) | [Verification](prompts/verification.md) |
| Local builds and testing | [Build commands](agents/verification.md) | [Verification record](templates/verification-record.md) |
| Actions, installers, releases and documentation | [Release workflow](agents/release.md) | [Distribution](prompts/distribution.md) and [player guide](prompts/player-guide.md) |

## Choose the owner

- [Common](https://github.com/lambdawalker/physical-modeling.pulso.common) owns shared algorithms, renderer support and tooling. [Art](https://github.com/lambdawalker/physical-modeling.pulso.art) owns geometry, animation and region IDs. Keep product voicing, profile data, mappings, state, tests and branding with each instrument.
- All seven instruments pin Common and Art under `Source/vendor/pulso/`. The Common commit must match the reusable workflow reference. Run `uv run tools/workspace.py check` here to verify the pins. Chispa, Semilla and Surco use the shared build with CPU rendering.
- Apply the [shared principles](prompts/shared.md) within the user's scope. Preserve plug-in identities, parameter indices, MIDI maps, saved sessions and bus order. Keep the audio thread bounded and independent of graphics. Keep private media and credentials outside repositories.
- Record what changed, how to hear or reproduce it, checks actually run, remaining gaps and artifact locations. Respect the requested scope for installs, pushes, tags and publication.

## Python tools

Run Python scripts with `uv run` and test modules with `uv run -m unittest discover -s tests`. Declare the Python requirement and dependencies in each standalone script using PEP 723 so it also works outside a full workspace.

## Maintain this repository

Keep operational details in `agents/`, reusable assignments in `prompts/`, blank records in `templates/` and revision-specific examples in `studies/`. Link between them. Update [the workspace map](tools/workspace.py), [installer catalog](installer/catalog.json) and [instrument notes](docs/instruments.md) when adding a product. Run `uv run tools/check_docs.py` here. With all sibling checkouts available, also run `uv run tools/check_docs.py --sources` and `uv run tools/workspace.py check`.
