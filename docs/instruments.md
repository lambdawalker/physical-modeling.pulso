# Playing and testing the seven instruments

[Pulso](../README.md) · [Workspace setup](workspace.md) · [MIDI guide](../agents/midi.md) · [Output routing](../agents/host.md)

Use the factory patch, first part selected and default note layout for these checks. MIDI numbers are independent of a DAW's octave naming. Try the direct strokes before starting a phrase. If a DAW intercepts typing, send the same notes from its piano roll.

| Instrument | First note | Choke first part | Pattern triggers | Part pairs or A | Room |
| --- | --- | --- | --- | --- | --- |
| Foundry | Q · 60 | T · 64 | 54–59 | 1–4 and 6–14 | 5 |
| Madera | Q · 60 | T · 64 | 54–59 | 1–4 and 6–14 | 5 |
| Cuero | Q · 36 | P · 45 | 30–35 | 1–7 | 8 |
| Dueto | Q · 36 | P · 45 | 30–34 | 1–2 | 3 |
| Chispa | Q · 36 | I · 43 | Play the supplied MIDI file | 1–2 | 3 |
| Semilla | Q · 36 | I · 43 | Hold U · 42 or J · 50 for rolls | 1–2 | 3 |
| Surco | Q · 36 | Space · 35 clears all sound | Hold 30–34 for grooves or K · 51 for a roll | 1–2 | 3 |

Pair numbers above start at 1 as shown to a player. The [Common output helper](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/audio/outputs.hpp) takes zero-based indices. A choke targets a sounding body. Stopping a running pattern or clearing an entire room return is a separate operation.

## Route the microphones

A fresh Multi instance sends **One mix** to stereo pair 1. To split it, open **Model + I/O → Outputs**, leave **Independent outs** enabled and click the route name. The standard VST3 and standalone stay stereo.

- **By instrument** combines A and B on the part pairs above. Connect Room separately. Use this mode to recover the older split layout.
- **By mic** keeps A on those same pairs and adds B in part order. Choose **Live stage** on the current strip or set a B pattern in **Mic + FX → Mics**. An off or muted B produces silence.
- If the host still shows the old count, rescan Multi and enable the extra returns. Pair 1 means channels 1 and 2. Pair 5 means channels 9 and 10.

| Multi build | Part order | B pairs in By mic | Total pairs |
| --- | --- | --- | ---: |
| Foundry, Madera | Slots 1–13, with Room between primary slots 4 and 5 | 15–27 | 27 |
| Cuero | Drums 1–7 | 9–15 | 15 |
| Dueto | Hembra, macho | 4–5 | 5 |
| Chispa | Hembra, macho | 4–5 | 5 |
| Semilla | Left, right | 4–5 | 5 |
| Surco | Body, scraper | 4–5 | 5 |

**Example.** In Cuero Multi, connect pairs 1, 8 and 9. Play MIDI 36 with By mic and Live stage on drum 1. Solo 1 for A and 9 for B. Pair 8 carries the room when a wet return is present. [Escenario exports](escenario.md#export-to-the-daw) use a different channel order.

## Foundry

[Play and control guide](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/standalone/PLAY.txt) · [Measured bell profiles](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/docs/reference-bells.md) · [Gesture tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/tests/gesture-test.cpp)

Play **Q W E R T** for open mouth, muted body, open body, muted mouth and choke. Thirteen five-note slots extend to MIDI 124. Each slot keeps its address when a profile changes. **X** triggers the 2–3 campana phrase. CC123 cancels a phrase.

**Place the stick.** In a build with the [three working areas](modeling.md#one-cowbell-three-working-areas), set velocity to 105 and turn off variation. Choose Front, Bend or Side, then compare X 64 at Y 8 and Y 95. The point and the reach of the stick determine whether it catches the lip. The [3D view](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Screenshots/ES15.png) highlights the area under the pointer.

**Try it from MIDI.** On channel 10 send CC104 = 64, CC102 = 64 and CC103 = 8 before note 60. This hits Bell 1 on the bend near the mouth. Raise CC103 to 95 and repeat. Use CC1 on channel 1 to damp Bell 1. Send CC121 on channel 10 before the next note to clear its XY aim. [Position guide](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/README.md#playing-by-position) · [Recorded MIDI](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Demos/Surface-XY.mid)

**Compare classic gestures.** With gesture controllers enabled and no learned override, compare note 60 with CC26 at 0 and 30 for original and direct edge. Send CC26 at 85 with a high starting grip and a low final grip to hear Hand Bloom. Check that release preserves the remaining vibration and choke still works. Restore CC26 to 0. The [historical study](../studies/foundry.md) predates the current gesture and shared-library code.

## Madera

[Player guide](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/standalone/PLAY.txt) · [Body models](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/Bodies.hpp) · [Host comparison](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/tools/verify-vst3.py)

Use **Q E R Q T** to compare center, rim, damped center, open center and choke. On a solid rod, the rim stroke moves toward the end. Try the same notes on a hollow block. **X** and **C** play the two orientations of son clave. **V** and **B** play rumba clave. The two answer patterns use a second slot when available.

For a material change, compare matched strikes through the body model and the hosted VST3. Keep the fifth Multi pair reserved for the room even with fewer than five active voices.

## Cuero

[Note map](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/README.md#note-map) · [Model and measurements](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/docs/Model.md) · [Host test](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/tests/host.py)

Play **W E R E W E Q Q** evenly, then **A** for the low answer. **X** plays marcha. The first three drums start at 36, 48 and 60. Up to seven 12-note blocks fit above the phrases. Notes 24–27 use the part channel for extra techniques.

Compare pressure changes during an open note with pressure set before the strike. Check CC26 using Cuero's 15 selector positions. A test that assumes Foundry's selector bands will exercise the wrong stroke. Measure the open tone with variation off before fitting a new profile.

## Dueto

[Parts and controllers](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/README.md#play-and-sequence) · [Coupling and tuning](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/docs/Model.md) · [Bus tests](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/Source/tests/buses.cpp)

Play **F D A S F D Q S**. Press **X** for the two-bar martillo. The left hembra starts at **Q** (MIDI 36–47, controllers on channel 1). The right macho starts at **A** (48–59, channel 2). In General MIDI mode, channel 10 notes 60 and 61 play the high and low drums respectively.

For a coupling change, isolate one struck drum, compare both dry returns with the room off. Check linked and independent profile selection and both handedness settings.

## Chispa

[Player guide](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/README.md) · [Cáscara MIDI](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Demos/Cascara.mid) · [Model](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/docs/Model.md) · [Verification](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/docs/Verification.md)

Play **T T Q T / U T A F** for the contrast between shell, open head, muted stroke and rimshot. MIDI 36–43 control hembra and 44–51 control macho. **I** and **K** choke them individually. CC120 or CC123 clears both and the room. CC1 and the Pressure knob combine by taking the higher value.

[Art’s timbales model](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/timbales.hpp) supplies the pair and the playable regions. [Chispa’s renderer](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Scene.hpp) uses a CPU depth buffer for 3D. Build both VST3 variants and the portable standalone before running [the engine, bus and editor checks](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/scripts/test.sh).

## Semilla

[Player guide](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/README.md) · [Four-bar MIDI](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Demos/Seeds.mid) · [Model](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/docs/Model.md) · [Reference measurements](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/docs/Measurements.md) · [Verification](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/docs/Verification.md)

Play **Q A W S** with the Rawhide pair to hear the forward and return strokes of two sizes. Hold **U** for the left roll and add a right accent with **D**. Note-off ends a held roll. The last grains settle. **I** and **K** catch the hands individually. **Space**, note 35, CC120 or CC123 clears both hands and the room. CC1 applies grip, CC20 travel and CC21 hardness.

Use [the profile picker](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Screenshots/Profiles.png) to assign any two of the 16 profiles. Compare a long cabasa sweep with a short egg shake. [Art](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/shakers.hpp) supplies the shaking body, moving beadwork and pickable regions. Test block boundaries, tempo changes, roll release, focus loss and independent dry buses with [the product suite](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/scripts/test.sh).

## Surco

[Player guide](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/README.md) · [Four-bar MIDI](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Demos/Surco.mid) · [Contact model](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/docs/Model.md) · [Reference measurements](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/docs/Measurements.md) · [Tests](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/scripts/test.sh)

Play **Q R E** on the Cuban gourd, then hold **V** on Merengue. Use K for alternating strokes. The 21 gestures occupy 36–56. Z through B play five one-bar grooves on 30–34. A release stops new loop events and lets the current stroke finish. Space, 35, CC120 and CC123 clear everything. The dry pairs carry body resonance and scraper friction separately.

Drag along the ridges, send CC1 or hold 60 and automate Scrape position. The first CC1 places the tool. Subsequent movement excites ridges in either direction. Verify that parking the tool allows the sound to die away. Check the [flat strip](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Screenshots/Strip.png) with 3D off. Compare the two Multi surfaces and both spring counts with the [profile comparison](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Demos/Profiles.wav).
[Compare Semilla and Surco](modeling.md#shakers-and-scrapers) to see which motion inputs each engine already follows and what to try next.

## Builds and downloads

For a single offline installer with all published instruments, see [Pulso Suite](suite.md). For an individual versioned build, start with the product's Releases page. For a development build, open a successful Actions run for the desired revision. Under Artifacts, select the product packages and, for macOS, the separate installer. `native-inputs` is an intermediate archive. A published version and a successful development build can differ.

| Product | Build and test | Versioned packages |
| --- | --- | --- |
| Foundry | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/releases) |
| Madera | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.clave/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.clave/releases) |
| Cuero | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.congas/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.congas/releases) |
| Dueto | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.bongos/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.bongos/releases) |
| Chispa | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.timbales/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.timbales/releases) |
| Semilla | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.shakers/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.shakers/releases) |
| Surco | [Workflow](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/actions/workflows/release.yml) | [Releases](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/releases) |

All seven instruments use [the shared Linux, Windows and macOS workflow](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/.github/workflows/build-vst.yml). Each product pins the workflow to its own Common revision. A version tag triggers publication.
