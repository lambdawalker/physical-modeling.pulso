# Give an agent a Pulso task

[Agent guide](../AGENTS.md) · [Workspace](workspace.md) · [Instrument map](instruments.md)

Start the agent in the workspace parent or in the target repository. Include the path to the shared guide because the documentation and product checkouts are siblings. Pick only the relevant example. Replace the bracketed fields. The request determines whether the agent should edit files, build, install or publish.

| Intent | Entry point | Expected result |
| --- | --- | --- |
| DESIGN | [Create an instrument](../prompts/create-instrument.md) | First phrase, physical mechanism, map, UI and acceptance plan |
| IMPLEMENT | [Create an instrument](../prompts/create-instrument.md) | Playable implementation, tests, synthetic demo and requested builds |
| AUDIT | [Improve an instrument](../prompts/improve-instrument.md) | Reproduction steps, evidence, impact and suggested changes |
| ALIGN | [Improve an instrument](../prompts/improve-instrument.md) | Fix, compatibility checks, before/after evidence and remaining gaps |

## New product

```text
Read Pulso/AGENTS.md and Pulso/prompts/create-instrument.md.
Design [family] for [style]. The first gesture should [sound] and the
player should be able to change [property] while the body is ringing.
Use [references]. Specify the first phrase, stop gesture, sound model,
CPU budget, MIDI and controls, UI layout and checks for [hosts].
Deliver a design only.
```

To implement it, give the agent the [brief](../templates/instrument-brief.md), destination and build scope.

```text
Implement [brief] in [new product folder or checkout]. Use Cuero as a
reference for wiring, and select the acoustic model by mechanism.
Start with one dry playable voice. Reuse Common and Art. Preserve all
existing plug-in IDs and kits in other instruments. Deliver [targets]
to [authorized destination], a short synthetic demo, a first-play
guide and a verification record.
```

## Investigate a control

```text
Read Pulso/AGENTS.md. In Foundry, audit grip during Hand Bloom on slot 1.
Capture a dry baseline at MIDI 60. Compare an early and a late release
with identical velocities and seed. Test CC1 takeover, CC26 selection
and choke. Separate the attack and tail measurements. Report findings
and reproduction steps without changing files.
```

For a requested repair, specify the permitted changes. A useful follow-up is “Fix the demonstrated failure, keep old mappings and sessions working and add a test that fails on the baseline.” See [parameters](../agents/parameters.md) and [the verification record](../templates/verification-record.md).

## Work across repositories

```text
In Cuero and Dueto, reproduce [shared behavior] at their current pins.
Trace it to the owning repository. If Common owns the fix, test it in
Common and both consumers. Show the baseline and candidate revisions,
audio comparison, controller mapping and bus checks. Keep unrequested
products at their original pins. Delivery scope is [local or named repos].
```

Use the same approach for Art with [visual and interaction checks](../agents/art.md). For a release assignment specify the exact version, platforms, source revision and whether publication is authorized. See [distribution](../agents/release.md).
