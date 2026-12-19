# Foundry 3.3.0 case study

**Historical snapshot.** The [three-area strike model](../docs/modeling.md#one-cowbell-three-working-areas) came later. For the current five-note mapping, gesture selector and shared code see the [Pulso instruments](../docs/instruments.md#foundry), [Common](../agents/common.md) and [Art](../agents/art.md). The older source links below are pinned so that the measured examples remain reproducible.

This study describes [Foundry 3.3.0 at c63c9ad](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/tree/c63c9adbb25f1c42aeeea93fbe77e555f922cba4), a salsa cowbell instrument. It records how choices worked together in one product. Start a different product with the [creation prompt](../prompts/create-instrument.md). Use the [improvement prompt](../prompts/improve-instrument.md) to reproduce a defect.

[Player guide](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/standalone/PLAY.txt) · [20 reference profiles](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Demos/Reference-bells.wav) · [15 original profiles before and after](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Demos/Classic-before-after.wav) · [Alternation at 0% and 100%](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Demos/Alternation-0-100.wav)

## The decision that shaped the product

A salsa player needs to move between a low accent at the opening, a higher answering tap, short hand-muted strokes and a deliberate stop. A single note with velocity-driven brightness could not express all of those actions. The first useful unit was **one physical bell with several ways to excite and damp it**. The next was **a numbered rack position that can hold any bell**. This let the instrument grow from four named roles to a configurable rack without making an instrument name part of a MIDI address.

| Decision | Reason | What to carry forward |
| --- | --- | --- |
| VST3 and a standalone with one C++20 engine | Fast audition without opening a DAW, followed by real host tests | Keep the audio and event code common. Decide AU or CLAP separately against actual host needs |
| DPF wrapper, SDL2 standalone, bgfx accelerated viewport and portable software renderer | A playable instrument on three desktop systems, even when graphics are limited | Keep the model independent of window management and GPU availability |
| Stereo plug-in plus a separate multi-output instrument | Easy default routing and optional detailed mixing | Freeze product identity and output ordering early |
| 16 modeled resonances per factory bell | Control the cost of multiple active voices and plug-in instances | Measure the smallest useful model on target hardware. A different body may need a different topology |
| One rack with 1–13 positions and 35 models | Players can assign two copies of the same profile with different controls | Preserve slot identity and per-part history when sorting or swapping models |

Trace the boundaries through [plug-in identity](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/DistrhoPluginInfo.h), [host adapter](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Foundry.cpp), [engine](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Engine.hpp), [standalone](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/standalone/main.cpp) and [dependency pins](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/.gitmodules).

## Playing map

One hit is a musical action. Its MIDI number, computer key, pad, visual target and phrase step all need to reach the same action. The final default layout makes the first note C, MIDI 60. Six pattern notes below C leave a contiguous expansion region above it. Five actions per part give a last note of `60 + 13 × 5 − 1 = 124`.

| Within a five-note group | Gesture | What changes |
| --- | --- | --- |
| +0 | Open mouth | Low accent with an open tail |
| +1 | Muted body | Bright contact with immediate hand damping |
| +2 | Open body | Higher partials ring freely |
| +3 | Muted mouth | Low accent with hand contact already present |
| +4 | Choke | Damp the ringing voice and cancel pending impact energy without another blow |

The first four letter groups are **Q W E R T**, **Y U I O P**, **A S D F G** and **H J K L Z**. Selection moves the shortcuts through banks of four rack positions. A focused plug-in can only use letters passed by its host. The piano stays playable with the pointer.

| Two-bar phrase | 2–3 son clave | 3–2 son clave |
| --- | --- | --- |
| Campana | X / 54 | C / 55 |
| Mambo bell | V / 56 | B / 57 |
| Both parts | N / 58 | M / 59 |

The pattern starts on one note, continues after note-off and yields to a new phrase. Live hits still work. The campana uses the first bell. Mambo uses the fourth or last available bell. With one bell the combined phrase keeps the campana line. The host supplies tempo when available unless internal timing is selected. CC120 or CC123 stops a phrase and chokes the rack. The step editor offers two bars of eighth notes, velocity and timing offsets, fills, chains and MIDI export. Editor-reported takes have lower timing precision than an audio event log.

**A documentation bug worth testing for.** The table in the pinned [quick-start](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/standalone/PLAY.txt#L46-L74) agrees with the letters above. A later sentence in that file still uses C, M and D as part selectors. The [keyboard implementation](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Panel.hpp#L11-L56) assigns X/C, V/B and N/M. The [panel tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/panel-test.cpp) check pad and note mapping. Also check prose, key legends and actual shortcut events when a layout moves.

### Performance controllers

| Default controller | Target | Check |
| --- | --- | --- |
| CC20 | Strike position, 0–100% | Move along the shell at constant force |
| CC21 | Mallet angle, 0–55° | Compare attack and lateral motion |
| CC1 | Grip, 0–100% | Move during a sustained hit and listen to the remaining tail |

Channels 1–13 address the corresponding active bell for these default CCs. Strike selection follows note numbers. Learned mappings take priority by controller number. The System page offers 16 learned assignments and reserves CC120–127. A useful regression sends learned pan at sample 100 followed by a strike at 101 and checks both channels. Another sends grip at sample 256 after an opening hit. See [controller tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/cc-test.cpp), [note conversion](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Controls.hpp#L178-L198) and [sequencing and export](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Performance.hpp).

## From stick to sound

1. Resolve velocity, fatigue, alternation, momentum, accent and placement for the primary stroke. Keep history with the part. Mallet mass, diameter, material, hardness, wear, flex and angle shape the finite contact pulse. Rebound and intentional double hits have separate timing.
2. Drive signed mouth or body weights on the same ringing modes. Position moves across mode shapes. A small force-dependent nonlinearity changes harder hits. Grip, hand position, support, isolation and wear affect energy loss. A choke applies a short decay, with roughly 18 ms to a 60 dB amplitude drop from the choke coefficient alone.
3. For the fitted banks, add early loss that relaxes on a nominal 24 ms scale. A short, filtered contact component models unresolved treble. Its random state is separate from the player's gesture generator. Quiet modes can go to sleep. Handheld fits already include some damping from the recording, so the extra default mount loss is reduced.
4. Model coupling via the stand separately from sympathetic excitation and pickup bleed. Apply pickup type, distance, off-axis response, polarity, delay, pan and width, then combine with the room. The multi version exposes 28 channels. Pairs 1–4 carry the first four bells, pair 5 is the room and pairs 6–14 carry bells 5–13. That unusual order preserves the earlier room bus.
5. The control surface exposes tuning, decay, hardness, position, angle, grip and output with adjacent variation depths. Amber sets the base, teal sets depth. Position, hardness and angle start at 35% variation. Switching one off remembers its former depth for that editor session. A kit stores active values. Disable all variations for a controlled comparison.

The [engine](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Engine.hpp) and [control registry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Controls.hpp) are the relevant source. The native geometry is a baseline. Thickness is stored as a multiplier, and changing materials adjusts tuning, loss, dispersion, brightness, contact and density. The neutral geometry should not apply a measured pitch shift twice. Measurements and estimates are distinguished in the [dimension notes](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/docs/reference-bells.md#dimensions).

## Calibration

Foundry used three routes to a factory sound and a separate user import.

| Source | Result | Limit |
| --- | --- | --- |
| Original, five LP-inspired designs and eight material interpretations | [14 classic banks](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Classic.hpp) with distinct nearby modes, losses and contact levels | Design estimates informed by other bells |
| Handheld LP ES-15 Salsa Barrio | [Dedicated model](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Barrio.hpp) from eight likely mouth and nine body strikes in a 7.31-second recording | A single player, mounting condition and recording chain |
| Fourteen usable video demos | [20 fitted banks](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/ReferenceBells.hpp), including seven labeled bells in one comparison | A few profiles have sparse examples. LP206AVH body response was inferred from the mouth |
| User hard hit with optional soft hit | [Offline fit importer](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/calibrate.py), eight measured modes | A user fit can override the factory bank. Test the factory reset as well as loading |

The original LP-inspired models were LP206A, LP205, LP229, LP204A and LP228. Glacier and Blue Hour explore glass. Porcelain, Ironwood, Sunset, Silverline, Cobre and North Star explore ceramic, maple, bronze, aluminium, brass and stainless steel. These are creative material interpretations. The later reference set spans LP, Pearl, Stagg, CMS, Herch and La Rosa. An obscured drum-kit take and a comparison without reliable model IDs were excluded. Source recordings stay out of the shipped sound bank.

**Why pitch matching failed.** Open ES-13 Claro strikes emphasized roughly 1,082 and 1,689 Hz. Taps excited modes near 1,825 and 1,904 Hz. The same physical body needed different modal weights. The ES-15 behaved differently again, with a dominant mouth peak near 484 Hz and a strong body component near 2,279 Hz. Changing the pitch of one common waveform would lose that identity.

### A check another engineer can repeat

The [reference script](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tools/reference-check.py) uses the [engine renderer](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tools/reference-render.cpp) at 48 kHz, velocity 110 and variation off. It analyzes 40 additional strikes from the same recordings. Its four Hann windows span 0–20, 18–65, 60–110 and 110–158 ms. Magnitudes below 9 kHz use 10 Hz bins and Gaussian smoothing with 18 Hz standard deviation. The concatenated vectors are normalized before a cosine comparison. Peak error is evaluated separately on the first 5,200 samples.

| Candidate on the same 40 comparison strikes | Mean spectral similarity | Median absolute dominant-peak error |
| --- | ---: | ---: |
| Best match per metric among the original 15 at 3.2.0 | 0.532 | 49.5 Hz |
| Best match per metric among the revised 15 at 3.3.0 | 0.585 | 44.5 Hz |
| Named reference profiles at 3.3.0 | 0.856 | 1 Hz |

The last two rows were reproduced at the pinned revision. The first is the [historical comparison](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/docs/reference-bells.md#comparing-the-sound). The best match can be a different instrument for every strike and metric. This measures library coverage on those clips. It cannot validate the identity of individual classic designs, predict a listener's preference or evaluate the full decay. The 1 Hz search grid alone says little about pitch estimation precision.

For the original bells, level matching the **mouth** exposed how quiet the body taps had been. Their median first-100-ms RMS difference moved from 12.6 dB below the mouth to 4.6 dB below it. Older sequences may need lower tap velocities. In the [one-minute comparison](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Demos/Classic-before-after.wav), listen at 0:12 for Ironwood and 0:36 for Mambo. Each four-second group plays old mouth, old body, revised mouth, revised body.

## Controls that earn their place

An Alternation knob had appeared ineffective at 0% and 100%. A single hit cannot establish alternation. The [player regression](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/player-test.cpp) now compares repeated strokes at fixed velocity, including long gaps. At maximum depth it checks more than 3 dB contrast on the first pair and a strong second pair across all 35 profiles. A rest resets fatigue without erasing stroke order. Chokes and mallet bounces do not advance the alternation.

[Parameter tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/parameters-test.cpp) compare both channels with deterministic fixtures and conditional setup. All 78 comparisons cleared the project's 0.01 relative difference flag on this revision. A changed waveform still needs musical interpretation. The [strike tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/strike-test.cpp) cover repeatability, variation and decay. [Profile tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/reference-test.cpp) protect the earlier mouth pitches, body contrast, sample rates, block independence and user overrides.

## Compatibility

Sorting the picker used a second table of IDs in natural name order. ES-8 precedes ES-10. Next, previous and pointer selection use that order while the engine retains stored IDs. A DAW may still present its numeric ordering. Expanding the original profile range from 15 to 35 is a separate normalized-automation risk. Test both kinds of recall.

The kit loader recognizes versions 220, 222, 223, 300 and 310. Fit files use 221. Compatibility layouts preserve earlier clips with different first notes and trigger positions. Removing a part silences its sound while retaining its settings. A bank of four computer-key groups can address all 13 positions by selection. Inspect [kit handling](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Panel.hpp#L258-L285), [kit playback tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/kit-test.cpp) and [natural sorting](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Controls.hpp).

## Editor

[View the editor](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Screenshots/Viewport.png) · [13-bell rack](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Screenshots/Rack13.png) · [Glass](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Screenshots/Glass.png) · [Handheld profile](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Screenshots/ES15.png)

The 3.3 editor uses a 1120 × 800 logical canvas. The standalone can shrink to 840 × 600. [Shared geometry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/EditorLayout.hpp) translates input and drawing through the same scale and centered bounds. The [accelerated editor](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Editor.cpp) renders at drawable resolution. The [software surface](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/SoftwareCanvas.hpp) uses the shared mesh and its own depth buffer. A single fixed-size image stretched with the window had made resizing look blurry.

- The kit follows rack order. The bells tilt about 45° toward the player from their upper mounts. Microphones follow the mouths. The stick, contact circle, expanding wave and vibration explain where and how the hit happened. The hit label fades above the camera hints.
- Controls on the viewport toggle 3D and vibration independently. Natural, Impact, Resonance and Slow motion use icons and labels. The simplified playing surface replaces the old wireframe idea. Resonance uses grouped energy and illustrative spatial coloring. Slowing an animation leaves the audio untouched.
- The [bgfx path](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/Scene.hpp) requests Vulkan. The portable editor and standalone use software paths. A graphics failure can still leave the piano available. Exercise both paths and several overlapping editor lifetimes. The [renderer stress test](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/render-test.cpp) and [canvas tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/Source/tests/canvas-test.cpp) address different risks.

**Limit to carry forward.** The standalone uses a fixed event queue and UI-side device locking. Meter-driven take capture can merge rapid events. A future sample-accurate recorder needs timestamped events in an independent bounded queue. Copying a UI telemetry path would reproduce its timing limits.

## Delivery

In the source tree, [the Linux build driver](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/scripts/build.sh) builds both DPF VST3 variants and the standalone targets. Zig handles the Windows and Mac standalone cross-builds, and MinGW builds Windows VST3s. The macOS job stages both Intel and Apple silicon code. The [Mac packaging script](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/packaging/macos.sh) handles the plug-in builds and disk image. Check both architectures and verify signatures after the final bundle contents are in place. The app and plug-in paths need separate tests.

The [workflow](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/.github/workflows/release.yml) builds Linux, Windows and macOS products and checks native installation. Windows uses a Setup executable, Linux a Debian package and macOS a disk image with an installer app. Each asks for the VST3 folder, separate from the app. The complete set also contains three portable app archives and a Linux VST3 ZIP. [Installation and support details](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/README.md#install) include signing status and Linux requirements.

The [release script](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/scripts/publish-release.sh) distinguishes a missing release from failed access. Missing files can be added to an existing release after checking the complete inventory. A digest conflict stops publication. [Offline publishing tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/scripts/test-release.sh) cover retries. The [3.3.0 build run](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/actions/runs/50227848654) passed all three platform jobs on main. Publication was skipped. Updating the version and publishing a release are separate operations.

### Reproduce the evidence

Run from a checkout of the pinned Foundry revision. Follow its [build instructions](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/c63c9adbb25f1c42aeeea93fbe77e555f922cba4/README.md#build-from-source) first, including submodules and generated standalone assets. The render-only command needs a C++20 compiler and NumPy. The optional comparison needs the same local audio files, SciPy and PyAV. The output location below is disposable.

```sh
results="$(mktemp -d)"
scripts/test.sh
scripts/test-release.sh
uv run --with numpy Source/tools/reference-check.py --demo "$results/reference.wav"
uv run --with numpy,scipy,av Source/tools/reference-check.py --audio "$REFERENCE_AUDIO_DIR"
```

Set `REFERENCE_AUDIO_DIR` to the local directory of matching tracks before the optional final command. The demo can be generated without source media. The guide, tests and case study should always distinguish observations from inherited assumptions. For a new instrument begin with the [brief](../templates/instrument-brief.md).
