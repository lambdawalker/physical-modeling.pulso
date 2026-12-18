# Create a physically modeled VST instrument

Use this prompt for **DESIGN** or **IMPLEMENT**. Read [shared rules](shared.md) first. Supply the target and instrument, the playing goal, known hosts and platforms, and any reference media. If a product already exists and the assignment concerns its behavior, use [improve an instrument](improve-instrument.md).

For a Pulso product, start with [workspace setup](../docs/workspace.md) and the [project guide](../agents/project.md). Choose an [instrument to study](../docs/instruments.md) by physical mechanism. Use [Common](../agents/common.md) for the shared build and algorithms and [Art](../agents/art.md) for geometry. Put the new product in its own sibling repository. Test a fresh clone before declaring it independent.

## DESIGN

1. Start with [instrument research](instrument-research.md). Describe a real player's hands, tools, mounting, release and musical context. Write one short playable phrase showing why the articulations matter. Include a first-use path for someone with only a mouse and laptop keyboard.
2. Choose an [audio model](audio-engine.md) from the mechanism. Draw the path from gesture to excitation, vibrating body, damping, pickup and outputs. Identify persistent state, voice sharing, cost, failure cases and the simplest experiment that could disprove the choice. For measured profiles, include a [fitting plan](reference-fitting.md).
3. Specify [controls and state](parameters-and-state.md) and [MIDI performance](midi-and-performance.md). Make one table mapping each gesture to the DSP action, UI, note or controller, automation semantics and audible check. Reserve room for expansion without moving the first playable note.
4. Sketch the [editor](editor.md) at minimum and default dimensions. Provide a usable first page and a fallback when rendering is off. List what must animate from a performed event.
5. Choose targets, latency and resource budgets, evidence, [verification](verification.md) and [distribution](distribution.md). Complete the [instrument brief](../templates/instrument-brief.md). In DESIGN mode deliver this specification and the unresolved decisions. Stop before implementation.

## IMPLEMENT

Use the agreed design, or record a short one as you work if the request is to build directly. Keep a playable baseline at each step.

| Stage | Build | Prove before depending on it |
| --- | --- | --- |
| One voice | Offline deterministic render of one dry gesture | Silence before the event, intended onset, plausible tail, repeatable output, safe limits |
| One playable product | Same voice in the real plug-in and requested standalone | Host scan, note at a known sample, live controller during the ring, editor closed, save and reload |
| Expression | Distinct articulations, profiles, player model and variation | Identical inputs reproduce the baseline with variation off. Repeated phrases reveal the intended differences with it on |
| Full instrument | Rack or polyphony, pickup paths, routing and any pattern features in scope | Dense MIDI, transport changes, mute, choke, channel isolation and maximum load |
| Presentation | Resizable editor, keyboard, relevant animation and low-cost mode | Pointer and audio agree at multiple scales. No visual feature is needed for sound |
| Delivery | [Player guide](player-guide.md), synthetic demo, packages and automated checks | Install a clean build, play through the shipped adapter and reproduce the guide |

Test as you build. Use [verification](verification.md) to capture observed results and [distribution](distribution.md) to package approved targets. Add a sequencer, rack or extra format only when it serves the brief.

See the [triangle design](../studies/triangle.md) for a small scope and [Foundry](../studies/foundry.md) for an implemented example.
