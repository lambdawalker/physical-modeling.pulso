# Playable, resizable editors

[Pulso guide](../AGENTS.md) · [Art and animation](art.md) · [Parameters](parameters.md) · [MIDI](midi.md)

## Make the first screen playable

Use [Cuero's editor](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Editor.cpp) as a working example. Check [Dueto's profile picker](https://raw.githubusercontent.com/lambdawalker/physical-modeling.pulso.bongos/main/Screenshots/Profiles.png) and [Cuero's step editor](https://raw.githubusercontent.com/lambdawalker/physical-modeling.pulso.congas/main/Screenshots/Steps.png) for secondary views. Adapt the layout to the instrument.

![Cuero with the selected drum, 3D stage, Play controls and slim keyboard](https://raw.githubusercontent.com/lambdawalker/physical-modeling.pulso.congas/main/Screenshots/Viewport.png)

| Region | What the player should be able to do |
| --- | --- |
| Top strip | Identify the active profile and numbered slot, step through profiles, open a name-sorted picker and change the count where supported. Keep the full name in the picker and an abbreviated preset name under each slot number. When slots overflow, support arrows and wheel scrolling and reveal the selected slot. |
| Stage | Strike a visible part, orbit, zoom, reset, focus and choke. Keep separate 3D and vibration switches over the view. Give mode icons a readable name and selected state. |
| Control bank | Read name, value, unit and CC together. Put variation beside its parameter with the vertical switch between the knobs. Up enables variation and down bypasses it. Show dependent controls as unavailable when their source is inactive. |
| Navigation | Keep frequent playing controls one click away. Group detailed body, performer, microphone, space, groove and library settings by task. Keep a visible way back. |
| Lower strip | Keep the selected articulation, its arrows, the clickable stroke name and the piano together. Show the articulation knob where the part has an adjustable default stroke. Label both key colors with note names and octaves (MIDI 60 is C4). Keep typing shortcuts and articulation symbols clear. |

Use the [shared controls](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/3ed49056daca6a571d5228c0834165e9beddcb73/include/pm/ui/controls.hpp), the product's [layout](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/EditorLayout.hpp) and [shared painter](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/painter.hpp). Keep the dark background, clear type and distinct accents for selection and editable values. Pair color with a label, icon, outline or shape. Reserve space for the longest profile name, largest signed value and learned CC.

## Make one interaction work everywhere

- Put interaction state in the [panel](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Panel.hpp), drawing in the [view](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Draw.hpp), and platform events in the [DPF](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Editor.cpp) and [SDL](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/standalone/main.cpp) adapters. Share the same layout for drawing and hit tests.
- Use amber for base values and teal for variation. Drag a knob vertically or click its readout once to type the displayed unit. Enter commits, Escape cancels and editing takes priority over performance shortcuts. End a host edit gesture after a typed commit.
- Show a dim `CC --` for an unassigned target. Keep both empty and assigned badges clickable. Accept CC 0–119 and support Delete to restore the factory route. Verify controller collisions, MIDI Learn where available and kit or session recall.
- Preview the stroke the engine actually played, including slot and articulation. Fade the caption above the camera instructions. Clear stale captions on view changes. MIDI, typing, clicks and pattern playback should agree.
- Use the [Cuero keyboard](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/3ed49056daca6a571d5228c0834165e9beddcb73/include/pm/ui/piano.hpp) for both drawing and picking. Keep the 800 × 130 key area and fixed key widths. Supply the product's actual MIDI pitches, shortcuts, stroke symbols and hit feedback. Reserve + for keys that can add a part. Leave other inactive keys dim.
- Distinguish a tap from a drag before firing a note. Let the piano scroll horizontally without sounding keys. Check black keys before the white regions beneath them. Clamp both ends, expose the selected range and keep choke reachable.
- Keep orbit, microphone drag and strike mutually exclusive. When a picker is open, consume its clicks. End captured drags and [host edit gestures](host.md) on release, cancellation or lost focus.
- Provide playable pads or the piano when 3D is off or the GPU fails. Preserve selection, settings, sound and the ability to stop a note.

## Resize once, pick in the same coordinates

All seven editors use a **1120 × 800** logical canvas. Cuero, Dueto, Foundry and Madera reserve **604 × 376** for the stage. [Chispa](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Panel.hpp) and [Semilla](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Panel.hpp) use a **604 × 240** stage and two rows of stroke pads. [Surco](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Panel.hpp) uses that stage with three rows for strokes and grooves. Pixel resolution depends on window size and display density.

1. Identify the units of the host event, window and drawable. Convert coordinates into the same units as the [Canvas](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/geometry.hpp) exactly once. Guard zero-size windows.
2. Scale uniformly by the smaller width or height ratio. Use `Canvas::x()` and `y()` for the rounded letterbox origin and `localX()` and `localY()` for input. Ignore presses in the margins. Use the same `Dial` rectangles for painting, controller entry and numeric editing.
3. Allocate the render target at the stage's **current physical pixel size**. Refresh text, projection, depth and picking when size or monitor scale changes. Use the [Art transform](art.md) only after converting the pointer to logical coordinates.
4. Redraw on change and while visible motion decays. Stop idle work while hidden. Keep allocation, rendering and readback off the audio thread.

## Verify the running editor

At minimum, default, high-DPI and awkward aspect ratios, try the outermost slots, both knob endpoints, picker corners, both key colors, a full-range scroll and a drag beyond the window. Confirm that on-screen feedback follows host automation. Open two instances, close one, toggle graphics and reopen. Compare the same audio with the editor closed. Save screenshots from running builds with the platform, size and scale.
