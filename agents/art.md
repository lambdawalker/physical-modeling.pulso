# Art, 3D motion and picking

[Pulso guide](../AGENTS.md) · [Art gallery](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/README.md#gallery) · [UI](ui.md) · [Dependency updates](common.md)

## Follow a model from source to screen

[Art](https://github.com/lambdawalker/physical-modeling.pulso.art/tree/main/include/pulso/art) stores procedural C++ geometry. The instrument translates its profiles and performed hits into a `Pose`. The model builds a projected `Mesh`. Both renderers and hit testing use that geometry. Profiles, tuning, MIDI routing and audio state stay in the product.

1. Start a family header under `Art/include/pulso/art/` in its own `pulso::art` namespace. Reuse [geometry](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/geometry.hpp), [rack](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/rack.hpp) or [hand-drum primitives](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/hand_drum.hpp). Compare [cowbells](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/cowbells.hpp), [blocks](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/blocks.hpp), [congas](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/congas.hpp), [bongos](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/bongos.hpp) and [timbales](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/timbales.hpp).
2. Give the pose explicit units, valid defaults, bounded counts and a defined selection. Keep borrowed arrays alive through `build(pose)`. Register the header in [the umbrella include](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art.hpp) and add [model tests](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/tests/models.cpp).
3. Use [Cuero's adapter](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Art.hpp) as a pattern. Include the family header from `vendor/pulso/art/include/pulso/art/` and alias only needed types. [Scene.hpp](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Scene.hpp) connects the renderer. Portable targets include the same adapter. Advance the Art pin once the header is available remotely.
4. Keep a reusable mesh per editor on the UI thread. Cache static work. The model compiles into the product. No runtime model download or generated `mesh.inc` is needed.

## Make every visible region pickable as intended

`mesh.triangles` contains triples of projected vertices with depth and packed ABGR color. `mesh.articulation(firstVertex)` receives the **first vertex index** of a face. Define a stable mapping from each playable region to its slot and stroke. For example, Cuero uses `100 + slot` for microphone selection. Route that to a mic gesture and keep it out of the note path.

For a [playable surface](../docs/modeling.md#one-cowbell-three-working-areas), retain the hit's coordinates inside the visible triangle. [Foundry's adapter](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/Art.hpp) maps the triangle to a bell, area and local X/Y. It also maps a MIDI point back to the shell for the stick and marker. Test both directions as the camera turns. Check every curved strip, shared edge and exclusion. The next target and the last impact can be different.

After the [canvas conversion](ui.md), reject clicks outside the stage. For the 604 × 376 stage with top-left `(left, top)` and positive size, use this transform to the centered, y-up model coordinates.

```text
modelX = ((pointerX - left) / width  - 0.5) * 604
modelY = (0.5 - (pointerY - top) / height) * 376
```

[Chispa’s scene](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Scene.hpp) uses a 604 × 240 viewport. In logical canvas coordinates its 3D origin is (520, 230), so the model point is `(x - 520, 230 - y)`. The flat view uses `(x - 520, 217 - y)`. Its CPU depth buffer and picking code use the same projected mesh.

[Semilla’s shaker model](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/shakers.hpp) also uses (520, 230) in 3D. Its pose receives the actual push or pull, speed and duration of each stroke. Its flat mode uses two [playable rectangles](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Scene.hpp) and skips mesh generation.

[Surco’s scraper](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/scrapers.hpp) uses a 604 × 240 stage centered at (330, 286). The audio engine reports position and contact pressure. Tag 0 starts a scrape, tag 1 knocks on the rim and tag 2 grabs the tool. Right-drag orbits the camera. With 3D off, a [playable strip](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Panel.hpp) still sends position gestures.

Use [`pm::ui::pick`](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/triangles.hpp) on the displayed pose. It selects the nearest visible face and returns −1 for a miss. The center maps to (0, 0). Test edges, occlusion, maximum slot count, camera changes and focus. Recheck mic and instrument IDs after changing draw order.

## Animate the performed sound

- Drive size, material, mount and microphone aim from the model. Rotate hardware around its physical pivot. Check clearances at both ends of every travel range.
- Use the resolved slot, position, angle, velocity, variation and elapsed time. Move a hand or stick to the actual contact point and rebound along the appropriate path. For a live event received at impact, start at contact. Keep audio on time.
- Align the contact ring and spreading wave with the struck surface. Tie deformation to energy and damping. Choke should stop the motion quickly while the stand remains stable. Keep visualization modes and slow motion independent of audio.
- [Common's bgfx renderer](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/bgfx_renderer.hpp) requests Vulkan. Pair `open()` with `close(&surface)` for each client, handle a false `draw` result and verify the [portable canvas](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/portable_canvas.inc) separately.

Run `make -C Art test check` from the [workspace parent](../docs/workspace.md). Inspect the [gallery example](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/examples/gallery.cpp) and a running product. Verify geometry and color, interaction, animation, multi-window lifetime and the disabled path.
