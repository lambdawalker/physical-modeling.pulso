# [Instrument] design brief

Copy this file to the target project. Replace each bracketed item. Delete irrelevant sections with a short reason if the exclusion could surprise a player.

## Pulso project details

| Decision | Record |
| --- | --- |
| Product and repository | [folder, canonical remote, baseline, target branch] |
| Identity | [brand, stereo and Multi IDs, URIs, application ID and kit path] |
| Dependencies | [Common and Art revisions, DPF, product-specific exceptions] |
| Shared work | [who owns each change, affected consumers and adoption order] |
| Delivery | [platforms, host versions, artifacts and scope for publication] |

## Musical promise

- **Player and setting** — [who plays it, genre, ensemble and expected use]
- **First minute** — [starting patch, note or gesture, audible cue, second gesture, release or stop]
- **Hardest passage** — [tempo, voices, expressive input and what must remain clear]
- **Delivery** — [formats, OS and architecture, named hosts, standalone, scope and target revision]
- **Outside this scope** — [features deferred and why]

## Evidence and decisions

| Claim or decision | Status | Source, revision or timestamp | Confidence or alternative | Consequence for design |
| --- | --- | --- | --- | --- |
| [dimension, material or behavior] | [required, observed, specified, estimated, proposed] | [source] | [uncertainty] | [model variable or test] |

## Playing contract

| Gesture | Physical change | Note or continuous input | Keyboard or pointer | Expected sound | Acceptance check |
| --- | --- | --- | --- | --- | --- |
| [first action] | [mechanism] | [channel, number, velocity] | [action] | [cue] | [observable] |

Record held, repeated, simultaneous and cancellation behavior. List any transport, bank, phrase and note-layout rules. Supply a short score with absolute event times or beats and a tempo.

## Physical gesture

Use the [modeling guide](../docs/modeling.md) to describe one representative performance.

| Decision | Record |
| --- | --- |
| Playable extent | [surface, path or motion range, units, reference directions, boundaries and exclusions] |
| Independent inputs | [what the player sets, what the model derives, what the keyboard supplies by default] |
| Timing | [values captured at onset, live controls, motion between events, release and persistent state] |
| Reproduction | [same gesture from the editor and MIDI, recorded data, comparison with variation disabled] |
| Open question | [one change to the physical action, audible prediction and evidence needed] |

## Engine and state

- **Signal path** — [input → gesture → excitation → resonator → support → pickup → mix → buses]
- **Voice policy** — [shared or independent, activation, retrigger, silence, overload, reset]
- **Timing** — [sample rates, block sizes, latency, tail, timestamp authority, smoothing, seed policy]
- **Resource targets** — [named system, instances, active voices, deadline, memory, graphics and fallback]
- **Identity** — [brand, class and parameter IDs, bus order, versioned schema, migration fixtures]

| Symbol and stable ID | Scope | Units, range, default and taper | Update time | Variation | Controller | Active condition | Test |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [symbol] | [voice/global] | [values] | [strike/live/prepared] | [spread or none] | [mapping] | [condition] | [check] |

| Profile ID and name | Physical basis | Native dimensions, support, material | Model and gestures | Fit vs comparison sources | Reset behavior |
| --- | --- | --- | --- | --- | --- |
| [immutable ID] | [recorded or designed] | [units and estimates] | [modes and behavior] | [IDs and offsets] | [overrides] |

## Editor, packaging and proof

- **Surface** — [minimum/default size, primary controls, hit targets, feedback, shortcut focus, reduced motion]
- **Artifacts** — [platform matrix, install path, tests, update/removal, documentation]
- **First experiment** — [hypothesis, smallest implementation, rejection criterion]
- **Acceptance** — [fixtures, thresholds, reference rights, listening checks and open decisions]

Use a [verification record](verification-record.md) to distinguish a planned experiment from its results.
