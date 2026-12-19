# Common and dependency management

[Pulso guide](../AGENTS.md) · [Common README](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/README.md) · [Art](art.md) · [GitHub Actions](release.md)

## Choose the owner

Common holds reusable C++20 algorithms and tooling. Art owns procedural surfaces, motion and region IDs. The instrument owns voicing, parameter meanings, slot counts, controller maps, presets, palette, branding and product tests. Read the [adapter example](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/examples/adapter.cpp) before adding an abstraction. Move repeated behavior into one tested implementation and keep product policy in a small adapter.

| Task | Start here |
| --- | --- |
| Transfer editor gestures to the audio thread | [EventQueue](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/audio/event_queue.hpp) carries a product-defined event type in bounded snapshots |
| Encode a strike or apply a contact pulse | [Points and strikes](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/engines/strike/surface.hpp) and [excitation](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/engines/strike/excitation.hpp) |
| Order incoming events or export a phrase | [EventOrder](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/midi/order.hpp), [MIDI encoder](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/midi/file.hpp) |
| Route dry voices and room returns | [Outputs](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/audio/outputs.hpp) |
| Model contact, resonance and space | [Resonators](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/resonators.hpp), [radial modes](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/radial_modes.hpp), [room](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/room.hpp) |
| Reuse variable damping and double contact | [Rack gestures](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/rack_gestures.inc) needs the product's gesture indices and `modeOrder` in scope. See [Foundry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/Engine.hpp). |
| Lay out, draw and pick | [Geometry](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/geometry.hpp), [painter](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/painter.hpp), [triangles](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/triangles.hpp) |
| Render or drag files | [bgfx](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/bgfx_renderer.hpp), [portable canvas](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/portable_canvas.inc), [file drag](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/file_drag.hpp) and [implementation](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/src/file_drag.cpp) |

## Choose what to share

Use the [engine guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/docs/Engines.md) to choose components by their inputs and lifetime. Audio, MIDI and DSP helpers work across families. The strike directory handles discrete contacts. An instrument can send motion events through the same queue without adopting a point, a note or a strike voice. Keep grain flight and scraper travel in their respective instruments until another model can share the same behavior.

[Foundry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/Surface.hpp) supplies its area identities, CC bands and lip dimensions. [Semilla](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Rattle.hpp) supplies its own collision timing. [Surco](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Scrape.hpp) tracks tool travel and ridge crossings. Check the product pin before using any of these headers.

## Build against the intended revision

Use `Common/` and `Art/` at the workspace root to develop shared code. All seven instruments compile their **pinned submodules** in `Source/vendor/pulso/`. Editing a sibling library alone leaves the product unchanged. Check the product’s `.gitmodules` and `Source/Makefile` for the exact inputs. [Chispa](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Makefile), [Semilla](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Makefile) and [Surco](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Makefile) set `PULSO_BGFX := 0` and use the [software surface](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/software_surface.inc) to draw their portable editors.

For an **existing checkout**, check for edits in the product and its submodules before initializing missing dependencies. Run from the [workspace parent](../docs/workspace.md) with `product` set to the intended folder.

```bash
git -C "${product:?Set product to the instrument folder}" status --short
git -C "$product" submodule status --recursive
git -C "$product" submodule update --init --recursive
```

For a **new Git repository** with no dependencies yet, this example adopts the [six dependency URLs](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/.gitmodules) and exact revisions from Cuero's committed tree. Use it only for a product with the same stack. Review the URLs first. Run from the [workspace parent](../docs/workspace.md).

```bash
(
  set -eu
  : "${product:?Set product to the new repository}"
  for path in Source/DPF Source/vendor/{bgfx,bimg,bx,pulso/common,pulso/art}
  do
    url=$(git -C Cuero config --blob HEAD:.gitmodules --get "submodule.$path.url")
    pin=$(git -C Cuero rev-parse "HEAD:$path")
    git -C "$product" submodule add "$url" "$path"
    git -C "$product/$path" checkout --detach "$pin"
    git -C "$product" add "$path"
  done
  git -C "$product" submodule update --init --recursive
  git -C "$product" diff --cached --submodule=short
)
```

Commit `.gitmodules` and the recorded submodule revisions. For the shared Makefile, set `PRODUCT` and `PRODUCT_MACRO` as in [Cuero](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Makefile) before `include vendor/pulso/common/mk/plugin.mk`. [plugin.mk](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/mk/plugin.mk) provides the plug-in include path and file-drag source. Match its headers when building the standalone and offline tools. Keep [shared build scripts](https://github.com/lambdawalker/physical-modeling.pulso.common/tree/main/tools/build) in Common.

## Upgrade without surprising other instruments

1. Add a focused library test. Run `make -C Common test` or `make -C Art test check`. Confirm the change in a disposable product checkout. Respect unrelated changes in the shared working tree.
2. For a published update, make the tested library commit available from its public remote first. Fetch it in the target submodule and check out that exact revision. Stage the submodule path in the product.
3. For Common, update the [workflow reference](release.md) in the same product commit. Art can advance separately. Review `git diff --cached --submodule=log` inside the product.
4. [Test](verification.md) the consumer from a clean recursive checkout. Advance only the intended products. To roll back, restore the previous dependency reference and corresponding workflow revision together.
