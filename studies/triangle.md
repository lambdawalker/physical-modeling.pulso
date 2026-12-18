# Worked design for a concert triangle

This is an example DESIGN response to [create an instrument](../prompts/create-instrument.md). It is a proposal. No triangle recordings, implemented plug-in, measured dimensions or listening results are claimed.

## Playing goal

A percussionist should be able to make a clean single accent, play a controlled two-sided roll, and close the hand halfway through the ring. Start with one suspended instrument, one stereo VST3 and a standalone for rehearsal. Use the target's agreed desktop platform and host for the first build. Defer rack, room simulation, automatic patterns and 3D until the gestures work.

The first experiment asks whether two contact positions on a shared ringing body are musically distinguishable at matched level. If a blind comparison is inconclusive, investigate the contact geometry and reference material before adding more knobs.

## Provisional performance

| Time | Event on channel 1 | Intended response |
| --- | --- | --- |
| 0 ms | MIDI 60, velocity 104, or Q | Open accent on the lower bar |
| 700 ms | MIDI 61, velocity 104, or W | Alternate contact on the same suspended body |
| 1400–2100 ms | Eight hits 100 ms apart, alternating 60 and 61 at velocity 72 | Continuous roll sharing the prior vibration |
| 2400 ms | CC1 from 0 to 96 over 120 ms | Hand gradually absorbs the ring |
| 2700 ms | MIDI 62 or E | Fast damp of the remaining vibration |
| 3000 ms | CC1 returns to 0 | Silence continues until another strike |

One-shot note-off leaves the ring intact. A zero-velocity note-on adds no energy. The dedicated damp gesture clears pending contacts. Reducing hand pressure cannot recover energy already lost. Offer three clickable pads with labels and an always-visible hand control.

## Sound and state

Use one shared bank of coupled or closely spaced resonances for the first experiment. Each bar has its own signed excitation weights. Shorter, harder contacts should preserve more upper-frequency energy. Let pressure vary modal loss during a tail. Verify whether the player's contact point also alters low partial strength. Choose the mode count after comparing residuals and cost.

| Proposed symbol | Default and domain | Update | Test |
| --- | --- | --- | --- |
| `beater_hardness` | 60%, 0–100% | Next impact | Compare early high-band energy at equal impulse |
| `strike_offset` | 50%, 0–100% of the selected bar's playable span | Next impact | Compare partial ratios across the same bar |
| `hand_pressure` | 0%, 0–100%, CC1 | Live, smoothed | Move it during a long tail and compare decay |
| `output_gain` | −9 dB, −48 to +6 dB | Live, smoothed | Check level and clipping at roll speed |

These defaults are design proposals. Reserve stable symbols and numeric IDs before the first shipped build. For position variation, add one adjacent depth control only after the base mapping works. Seed one gesture per strike. Keep output variation off for calibration.

## Research and acceptance plan

- Capture repeated isolated strikes at both positions, two strengths and two beaters with the same mic and support. Record long tails and a mid-ring hand closure. Reserve separate takes before fitting. Leave public examples synthetic unless source rights permit reuse.
- Render isolated notes and the roll. Listen for a reset, click or level jump on each alternating hit. Compare a live damp with a strike damped from the start. Verify that releasing pressure in silence cannot create a new attack.
- Replay the event table with 64- and 113-sample blocks at 48 kHz. At 44.1 and 96 kHz check peak location and decay in seconds. Require finite samples, no sound before the first event, an audible difference between contact points and lower late energy under grip.
- Compare closed and visible editor renders. For a provisional performance target, use eight active instances on the specified test system at 48 kHz and 128 frames. The whole host has roughly 2.67 ms per block. Agree on the instrument's fraction of that budget before accepting the build.
- Demonstrate a saved and reopened host session, a standalone launch and a clean install. Specify exact host, hardware and package names once the target is selected.

The transferable Foundry choices are shared resonance, independent gesture controls, live damping and reproducible tests. The triangle's contact map, support, note count and lack of a rack follow this brief.
