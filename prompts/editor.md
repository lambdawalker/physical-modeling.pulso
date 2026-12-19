# Design a resizable, playable editor

Read [shared rules](shared.md). Deliver an editor a musician can play immediately and a low-cost path for sessions with several instances. Treat profile selection, feedback and sound as one interaction.

Apply the [Pulso layout and resize guide](../agents/ui.md) and [Art picking contract](../agents/art.md). Reproduce a common failure by resizing, scrolling the keyboard, selecting the last slot, rotating the stage and clicking a partly obscured instrument. Compare the chosen part, performed note and caption in both editor paths.

## First view

- Keep the current instrument, profile and selected part visible. A rack should use stable numbered positions, an explicit count and an obvious way to add, remove and focus a part. Give a large library a direct picker plus previous/next navigation using natural name order.
- Put the instrument or play surface beside the main sound controls. Pair each amber knob with its teal variation control where available. Center the vertical bypass switch between them with the enabled position at the top. Let the player type the displayed unit with one click, confirm with Enter and cancel with Escape. Show an editable dim `CC --` when unassigned. Preserve room for long model names, high values, controller badges, focus indication and labels at minimum size.
- Group secondary surfaces by the player's task. Typical groups are body or material, implement, performer, mount, mics, room, mix, groove, library and system. Show disabled dependencies where they matter. Keep navigation and return paths predictable.
- Use the shared Cuero keyboard for Pulso. Check that the displayed notes, computer shortcuts and pointer hits agree after resizing and scrolling. Highlight the selected range, active note and trigger group. Briefly show the actual part and articulation above the camera instructions. Fade the caption and clear stale state when closing an overlay. Avoid relying on color alone.
- Provide tooltips or accessible names and a visible active state for icons. Use distinct controls over the viewport for 3D on/off, vibration and visualization mode. Offer a clear fallback such as two large strike pads with alternate mute gestures and an accessible choke. Preserve audio and selection when switching views.

## Scale and pick accurately

Own geometry once. Share rectangles, camera, draw order and hit testing between the plug-in and standalone. Separate logical design units, host window units and physical framebuffer pixels. Recompute on resize, display scale change and moving between monitors.

For a letterboxed layout, use `s = min(drawableWidth/designWidth, drawableHeight/designHeight)`. Center the scaled content. Convert each pointer from its source coordinate system to drawable pixels exactly once. Subtract the actual rounded origin, divide by `s`, then hit-test in logical space. Ignore margins. Use the same rounding convention for tracks and hit endpoints. Handle a minimized or zero-size window before dividing.

Allocate render targets for the **current drawable**. Rasterize fonts at the intended scale, rebuild projection and picking buffers, and release replaced resources outside the audio path. Resizing a fixed-resolution bitmap alone produces blur. Test the smallest supported size, an awkward aspect ratio and a high-density display. Drag endpoints, click both key colors, reopen the picker and check the first and last rack parts.

## Make 3D explain the sound

- Derive geometry from model dimensions and material. Attach parts around real pivots. Position the mount, hand or stick and pickup to clear the object throughout the playable range. Keep close microphones aimed consistently when a rack changes size or a bell tilts.
- For a [playable area or moving contact](../docs/modeling.md), show which part responds before the player acts. Keep the next target distinct from the performed gesture. Check that turning the model, switching views or resizing preserves the physical point or path.
- Use the actual performed strike data after variation. Drive the tip to the resolved surface point along the correct angle, then rebound. Separate approach, contact and release. Never delay audio for the animation. If the event arrives at impact, start at contact and show recovery.
- Place the contact circle in the surface plane. For an illustrative wave, expand and fade geometry along the surface with impact energy. Tie vibration and decay to measured mode energy, damp them on choke, and avoid shifting the entire stand. Label exaggerated deformation, resonance coloring and slow motion as visual aids. Slow motion must leave audio time intact.
- Show abbreviated preset names on the numbered slots, scroll overflowing slots with arrows and the wheel, and bring the selected slot into view. Display note names and octaves on white and black keys alongside the computer shortcuts.
- Route click, right-click, drag, zoom, reset, mic manipulation and touch through consistent picking. Distinguish a camera drag from a hit. Respect occlusion. Show the same selected part in the rack, knobs, piano and MIDI feedback.

## Keep it cheap and robust

Use a renderer appropriate to the target. Foundry used bgfx with Vulkan on its accelerated path and a software depth buffer for portable views. Avoid requiring a particular GPU to load a project. Ensure fallback actually works when renderer creation fails. Manage graphics lifetime across multiple editors and repeated open/close cycles. Do not let closing one window invalidate another.

Cache unchanged geometry, bound texture and readback cost, redraw on change, and taper or stop animation when energy falls below a visible threshold. Suspend rendering while hidden. Measure idle, active, disabled and multiple-instance performance separately. Compare the same audio render with each mode and the editor closed.

Provide screenshots from running builds with size, scale, platform and reproducible setup. Verify interaction and actual pixels as well as logical geometry. See [verification](verification.md) and [Foundry's editor](../studies/foundry.md#editor).
