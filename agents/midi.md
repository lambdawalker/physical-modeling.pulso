# MIDI, computer keys and patterns

[Pulso guide](../AGENTS.md) · [Host integration](host.md) · [Control behavior](parameters.md) · [UI](ui.md)

## Map the gesture first

Keep one mapping for note input, computer keys, the piano, model regions, labels and export. Publish **numeric MIDI notes**, channel rules and selector behavior. Octave labels differ across hosts. For a new percussion family, consider a C such as 36, consecutive strokes per slot, lower notes for phrases and room to grow through note 127. Preserve released layouts.

| Reference | Main strokes | Other behavior to preserve |
| --- | --- | --- |
| [Foundry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/standalone/PLAY.txt) | Default rack starts at 60, five notes per bell through 124 | Phrases 54–59. Q W E R T play mouth, muted body, body, muted mouth and choke. Legacy split modes have their own map. |
| [Madera](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/standalone/PLAY.txt) | Five-note blocks from 60, choke at offset 4 | Phrases 54–59 cover son and rumba clave plus block answers. The Groove page changes the note layout. |
| [Cuero](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/README.md#note-map) | Seven 12-note blocks from 36 | Phrases 30–35. Additional strokes 24–27 use the part's channel. |
| [Dueto](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/README.md#play-and-sequence) | Macho 36–47, hembra 48–59, campana 60–71 | Selection changes typing shortcuts. Optional channel 10 mapping affects some notes. |
| [Chispa](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/README.md#play) | Eight strokes per drum from 36 and 44 | Separate choke for each drum. Q and A start the two rows. |
| [Semilla](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/README.md#play) | Eight gestures per hand from 36 and 44 | Release rolls 42 and 50 on the same MIDI channel. Notes 43 and 51 catch individual hands. |
| [Surco](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/README.md#keyboard-and-midi) | 36–56, hold 30–34 for grooves | CC1 moves the scraper. CC20–23 set pressure, speed, damping and length. Space or 35 clears the room and tool. |

Start computer play on Q and wrap through letter rows. Reserve phrase letters explicitly and avoid collisions with typing, host shortcuts or held keys. Suppress unintended key repeat and clear held state on focus loss. Keep direct choke access through every modifier.

## Resolve controls before excitation

1. Convert user-facing channels 1–16 to zero-based channels once. Distinguish a MIDI channel, controller number and note number. Decide which channels select a part, which accept any channel and which listen for kit-wide controls.
2. Write down precedence between MIDI Learn, factory mappings, automation and direct input. [Cuero](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Controls.hpp) checks learned mappings first. Preserve the ability to unlearn and handle an incoming manual movement during automatic release without a jump.
3. Within a block use [`EventOrder`](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/midi/order.hpp) once per processor. It sorts by frame, puts CC 0–119 first at equal frames and preserves order within each group. Its result aliases input or scratch storage. Consume it before the next call. Above the default 512-event capacity, the original order is preserved. Exercise both 512 and 513 events.
4. Process at the actual frame. Define note-off, zero-velocity note-on, choke, all-sound-off, all-notes-off and retrigger behavior. Test CC and strike at the same frame in both input orders.

Where the technique fits, consider CC1 for pressure, 20–21 for position and angle, 22–25 for release duration, delay, final pressure and curve, and 26 for articulation. Publish exact bands. Cuero uses `floor(value × 15 / 128)`. Foundry uses seven unequal ranges. Check every boundary and both endpoints.

## Separate aim from live control

In [Foundry's XY map](../docs/modeling.md#one-cowbell-three-working-areas), CC102–104 set the next point on the incoming note channel. The note selects the bell. Grip, angle and tangential velocity use the channel matching the bell number. Aiming the next strike cannot move the previous one. CC121 clears aim on that channel. Test a reset before the next note as well as two channels striking different points at the same time.

For a motion model, specify which inputs update during a gesture and what continues after release. Document the time resolution and interpolation of recorded changes. Assign controllers per product. Semilla uses CC20 for travel and CC21 for hardness. In Surco, CC1 moves the scraper, CC20 pressure and CC22 damping can change during a stroke, and CC21 speed and CC23 length shape the next preset stroke.

## Keep playback and export consistent

Base a style-specific phrase on a documented playing technique. Label subdivisions, accents, rests, length, target slots and clave direction. Define replacement, release, tempo fallback, host stop, seek, loop and behavior when a target slot is missing. Test direct strokes during playback.

Drive scheduling and export from the same [pattern data](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Patterns.hpp). [Common's encoder](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/midi/file.hpp) uses a single track at 480 ticks per quarter with velocity zero for release. Use `encode` for notes alone or `encodeTrack` for mixed note and controller events when the pinned revision supports it. The writer preserves order at equal ticks. Place the controllers before their note, as in [Foundry's take recorder](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/Performance.hpp). Set `endTick` to preserve trailing rests. Two bars of 4/4 span 3,840 ticks. Encode, write and drag on a non-audio thread. Reimport the MIDI and compare timing, notes, channels, velocities and duration with the scheduled phrase.
