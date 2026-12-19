# Shared rules for instrument work

Apply this file once per task. Follow the user's scope and the target's applicable guidance. A Foundry example supplies a starting point. Product decisions belong to the target instrument.

Start with the [Pulso task index](../AGENTS.md) and [workspace map](../docs/workspace.md). Keep the player-facing contract with the product. Shared algorithms belong to Common, procedural geometry to Art and collection-wide instructions here. Each instrument can adopt a new library revision independently.

## Establish scope

1. Identify the instrument, player, desired gesture, target repo and revision, formats, operating systems, DAWs, hardware constraints and delivery scope. Read its README, build entry points, relevant code, issue, tests and any existing design. Inspect the working tree and preserve unrelated changes.
2. Use **DESIGN** for a proposal, **IMPLEMENT** for a build, **AUDIT** for findings only and **ALIGN** for an existing product that needs fixes. Infer the mode from the request when clear. A request for installation help, a recording comparison or a UI fix can stay focused.
3. Keep a short decision record. Distinguish user requirements, measured observations, published specifications, estimates and proposed defaults. Record conflicts and identify which alternatives you chose. Resolve routine choices from the target. Ask only when the answer materially changes the deliverable and cannot be inferred.
4. Treat local recordings, session files and credentials as private inputs. Use only assets suitable for the intended use. Keep source clips, unlicensed screenshots and private paths out of commits, CI logs and public demos. For published evidence prefer rendered audio, original MIDI and shareable measurements. Track asset origin and permission separately.

## Design priorities

- **First sound.** Name the first note, articulation, listening cue and stop gesture. The initial patch must be useful without external sample packs, a network connection or a visible editor unless the brief explicitly requires a dependency.
- **Playable gesture.** Follow [the modeling guide](../docs/modeling.md). Describe what the player controls at contact, what can change while playing and what continues after release. Test whether varying one physical action at a time gives the player an audible and repeatable choice.
- **One instrument.** One model and parameter definition serve plug-in, standalone, renderer and tests. Adapt clock, MIDI, audio, UI and file access at the edges. A host opening the editor or changing frame rate must leave the audio performance intact.
- **Physical meaning.** Tie every exposed sound parameter to a mechanism, range, enabling conditions and expected result. Keep levels, tone, timing and visual feedback distinguishable. Represent uncertainty honestly, especially for material, thickness and dimensions inferred from a video.
- **Coexistence.** Budget CPU, memory, idle work, maximum voices and rendering cost on named hardware with other instances active. Provide an inexpensive playing surface even if graphics initialization fails.
- **Session integrity.** Preserve identity, automation, MIDI, bus order and saved sounds across changes. Offer explicit migration or versioned behavior where a change would recall a different performance.
- **Evidence.** Prove the smallest relevant behavior in the model, in the actual plug-in and in the installed product where applicable. Distinguish a compile, a factory scan, a rendered note, a host session and a listener evaluation.

## Select the implementation

The current shared stack uses a C++20 engine, DPF for VST3, SDL2 for standalone playback and separate stereo and Multi plug-in identities. The resizable editor has a playable 2D path and optional model rendering. See [the host guide](../agents/host.md) for stable bus and parameter contracts. Choose new formats or adapters according to the requested hosts, footprint, licensing and verification needs.

Select formats against named hosts. VST3 was the first deliverable in [Foundry](../studies/foundry.md). Add AU, CLAP or another adapter when requested or justified by a host requirement. Verify each format's SDK, distribution terms, host discovery, event semantics and validation procedure for the actual version. A macOS VST3 and standalone alone establish no AU support.

### Decide what to ship first

| Candidate | Choose it when | Evidence before claiming support |
| --- | --- | --- |
| VST3 | Target DAWs and desktop systems support the instrument and its bus needs | Host scan, instrument classification, event input, bus layout, state and offline bounce |
| AU | The requested Apple host needs an Audio Unit | Correct component type, platform validation, discovery and playback in the named host |
| CLAP | A named host or an expression feature justifies this adapter | Discovery, negotiated features, event mapping and session recall in that host |
| Standalone | The player needs immediate audition, rehearsal or a diagnostic path | Actual application launch, device handling, first note, settings and clean shutdown |

Keep a small capability table against the requested host versions. If a host cannot deliver an event, document any fallback such as CC, automation or on-screen control. Avoid claiming feature parity merely because the engine is shared.

## Complete the assignment

Use the [brief](../templates/instrument-brief.md) and [verification record](../templates/verification-record.md) as compact checklists. Keep them proportional to scope. Deliver code and evidence to the requested destination. Respect the target's branch and review workflow. Separate preparation, merge, tag, publication and deployment. A version bump by itself does not request a public release.

Report what changed, how to hear it, how to reproduce the checks, what may affect older sessions, what remains unverified, and where the actual artifacts are. Do not claim a subjective improvement solely from a score.
