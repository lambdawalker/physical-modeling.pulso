# Design playable MIDI, controls and patterns

Read [shared rules](shared.md). Produce a musician-facing map and tests of the actual event path. Specify musical actions first, then encode them as notes, shortcuts, controllers and automation.

Read the [Pulso MIDI guide](../agents/midi.md) and [current product maps](../docs/instruments.md). Check CC26 against the actual product. For example, value 85 selects Hand Bloom in Foundry and selector index 9 in Cuero. Test a modifier and note at the same sample in both input orders, then repeat across a block boundary.

## Layout

- Define the articulation order, pitch range, reserved triggers, per-part stride, channel policy and note-off behavior. Use numeric MIDI notes as the portable reference. Octave labels may vary by host. Protect the usual playable range of pitched instruments.
- For an unpitched rack, consider beginning the first group on C and keeping all of one part's gestures together. Put optional phrase triggers below that range. Check `last = first + stride × parts − 1` against 127 and test all collisions. Verify forward and inverse mappings, including inactive parts, earlier layouts and note 0.
- Keep the keyboard geometry, black-key hit priority, pads, animated lights, click targets and export bound to logical actions. Let the visible keyboard fit the rack. Clearly distinguish keys that add a part from keys that play one.
- Offer letters starting at Q, continuing across rows, when a computer keyboard is useful. Suppress key repeat, handle focus loss, avoid capturing typing and host shortcuts, and provide on-screen and MIDI alternatives. On bank changes, release held notes using the mapping active at key-down.

## Expressive control

Map the few most useful live gestures first. State the channel for each part, units, curve and whether a controller affects the ringing voice or the next hit. Distinguish a CC number from a MIDI channel. Treat user-facing channels as 1–16 and check any zero-based implementation boundary.

Foundry uses CC20 for classic position, CC21 for mallet angle and CC1 for grip. Its [XY controls](../agents/midi.md#separate-aim-from-live-control) can arrive on a note channel above the active bell count. Test the receiving channel and the addressed bell separately. Check values 0, 64 and 127, every area boundary, two independent positions, reset and replay. For a sustained gesture, test a change between note-on and release.

Test each mapping with the editor closed. MIDI learn needs visible assignment, overwrite, conflict precedence, clear and recall behavior. Protect channel-mode messages. Test pressure, sustain, release, all-notes-off and all-sound-off according to the instrument contract.

## Timing and performance

1. Merge input with sequenced events on an audio-sample timeline. Document ordering for coincident events. Apply CC at its offset before a subsequent note in the same block. Test offset zero, last sample and adjacent blocks. Account for note-on with zero velocity, malformed events and retriggers.
2. Define what starts, stops, replaces or layers a phrase. State length, pickup, rests, dynamics, note-off policy, live-over-pattern behavior, and fallback if a required rack part is missing. Keep phrase triggers separate from traditional pitched notes. Label idiomatic patterns and alternate orientations accurately.
3. Specify internal, stopped and host-clock behavior. Handle invalid tempo, absent beat position, start in the middle, loop, seek, tempo change and stop. Recompute position from the host where available and use a fractional accumulator between updates. Bound negative offsets at transport start. Keep random microtiming out of live input unless deliberately requested.
4. If there is a step editor, distinguish preset, copied grid, chain and fill. Persist articulation, velocity, timing and source selection. Identify destructive replacements. Export from the same score and mapping used by playback. State tempo, tick resolution, pickup and randomness policy. Parse the exported file back and compare events by absolute time. Provide file import when drag and drop is unavailable.
5. For recorded takes, use the event timeline when precision matters. A UI meter can coalesce adjacent hits. Label editor-based capture as approximate and test dense rolls.

Validate the first-use phrase by mouse, available keyboard shortcuts, MIDI and the actual host. Compare the displayed map and [player guide](player-guide.md) to the executable mapping. See the [Foundry layout](../studies/foundry.md#playing-map).
