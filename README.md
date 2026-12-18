# physical-modeling.vst-design-rules

Reusable prompts for agents building playable, physically modeled instruments. Start with what the player does, build one convincing sound, and prove that the instrument still works in a recorded session, with the editor closed, alongside other plug-ins.

This collection follows the workflow and study structure of [agents.prompts](https://github.com/lambdawalker/agents.prompts). Give an agent one entry point, a target repository, and the musical outcome. These files describe work in **that target**. Reading this library alone requests no changes.

## Choose a workflow

| Entry point | Mode | Deliverable |
| --- | --- | --- |
| [Create an instrument](prompts/create-instrument.md) | DESIGN | Playing brief, architecture, control and MIDI contracts, acceptance plan |
| [Create an instrument](prompts/create-instrument.md) | IMPLEMENT | Playable instrument, repeatable renders, builds and player guide for the requested targets |
| [Improve an existing instrument](prompts/improve-instrument.md) | AUDIT | Reproducible findings with musical impact and suggested fixes, read-only |
| [Improve an existing instrument](prompts/improve-instrument.md) | ALIGN | Baseline, fixes, migration evidence, before/after demos and regression checks |

Both workflows use [shared rules](prompts/shared.md). Read linked modules once, only for the work in scope. A narrow task can start directly from a specialist prompt. Replace bracketed fields in the examples. Use a commit URL in place of `main` when a project needs an immutable reference.

## Copy an assignment

### Design a new VST

```text
Use https://github.com/lambdawalker/physical-modeling.vst-design-rules/blob/main/prompts/create-instrument.md
and its shared rules to DESIGN [INSTRUMENT] in [TARGET_REPOSITORY].
The player should be able to [GESTURE AND MUSICAL RESULT].
Target [DAWS, FORMATS AND PLATFORMS]. Reference material is at [LOCATION].
Show one first-play phrase and how you will verify it. Separate measured
facts from estimates. Deliver a design and acceptance plan only.
```

### Build it

```text
Use https://github.com/lambdawalker/physical-modeling.vst-design-rules/blob/main/prompts/create-instrument.md
to IMPLEMENT [DESIGN_OR_BRIEF] in [TARGET_REPOSITORY] on [BRANCH].
Start with one dry, playable voice. Render it through the actual VST3
and the standalone, then complete the agreed instrument. Keep the audio
independent of graphics. Supply test results, installable builds for
[TARGETS], a short synthetic demo and first-play instructions.
Delivery scope is [LOCAL / BRANCH AND PR / OTHER AUTHORIZED DESTINATION].
```

### Fix a control that feels ineffective

```text
Use https://github.com/lambdawalker/physical-modeling.vst-design-rules/blob/main/prompts/improve-instrument.md
to ALIGN [TARGET_REPOSITORY]. [CONTROL] sounds the same at both ends.
Test its required playing conditions, host automation and saved state.
Fix the signal path, add a failing-then-passing audio regression and
supply an A/B clip. Keep released parameter IDs and MIDI clips working.
```

### Match a set of recordings

```text
Use https://github.com/lambdawalker/physical-modeling.vst-design-rules/blob/main/prompts/reference-fitting.md
to improve [PROFILES] in [TARGET_REPOSITORY] using [LOCAL_REFERENCE_DIRECTORY].
Keep the source media local. Reserve comparison hits before fitting.
Compare the current and revised models with the same performance.
Report per-articulation failures, listening cues and limits of the evidence.
```

For an existing plug-in review, use **AUDIT** in the improvement prompt and name the surfaces being reviewed. For release work, name the exact version, targets and whether publication is authorized.

## Specialist prompts

| When you need to… | Load |
| --- | --- |
| Understand the player, repertoire, real models and dimensions | [Instrument research](prompts/instrument-research.md) |
| Build a lightweight voice, pickup and host adapter | [Audio engine](prompts/audio-engine.md) |
| Derive profiles from demos and test the fit | [Reference fitting](prompts/reference-fitting.md) |
| Define meaningful knobs, variation and backward compatibility | [Parameters and state](prompts/parameters-and-state.md) |
| Play articulations, route CCs, edit patterns and export MIDI | [MIDI and performance](prompts/midi-and-performance.md) |
| Design a resizable editor, optional 3D and low-cost fallback | [Editor](prompts/editor.md) |
| Prove sound, timing, host behavior and resource use | [Verification](prompts/verification.md) |
| Build apps and plug-ins, test installers and publish releases | [Distribution](prompts/distribution.md) |
| Teach the first minute and publish playable evidence | [Player guide](prompts/player-guide.md) |

## Studies and working files

- [Foundry 3.3.0](studies/foundry.md) traces the cowbell project from salsa technique to a 35-profile instrument. Includes pinned implementation links, recordings methodology, listening examples, tradeoffs and mistakes to avoid.
- [A concert triangle](studies/triangle.md) applies the rules to a different instrument. It is a worked design, with suggested tests and no claimed measurements.
- Copy the [instrument brief](templates/instrument-brief.md) and [verification record](templates/verification-record.md) into a target when it lacks equivalent working documents. Keep decisions and evidence with the instrument.

## Maintaining this collection

Put a reusable rule in one prompt. Link to that rule from workflows. Put an implementation choice, numeric result or incident in a study with a source revision and a way to inspect it. Give each new rule a failure it prevents and a check an agent can run. Verify links, example assignments and any modified commands before sharing changes.
