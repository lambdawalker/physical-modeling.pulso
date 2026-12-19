# [Instrument and version] verification record

## Reproduce

| Field | Value |
| --- | --- |
| Source and baseline | [repo, revisions, dependency lock, build flags] |
| Shared dependencies | [Common commit, Art commit, reusable workflow reference or product-specific build] |
| Playback fixture | [profile ID, slot, note layout, trigger and choke notes, CC values, seed, dry and wet pairs] |
| Tested binary | [path, product ID, format, version, architecture, digest] |
| Environment | [hardware, OS, host, device or dummy driver, scaling] |
| Performance | [fixture path, sample rate, blocks, tempo and note or CC timeline] |
| Starting state | [preset, model bank, mount, seed, variations, mic, room, gain] |
| Commands | [clean checkout, build, test, render, compare and install] |
| Evidence | [log, audio, MIDI, screenshot or workflow URL and precise reproduction steps] |

## Results

Use **pass**, **fail**, **untested** or **out of scope**. Include a reason for skipped work. Add one line per important combination or link a generated matrix.

| Area | Stimulus and context | Expected result or bound | Observed result and evidence | Status |
| --- | --- | --- | --- | --- |
| Model and articulation | | | | |
| Gesture boundaries, continued motion and replay | | | | |
| Controller, automation and variation | | | | |
| Transport, performance and note release | | | | |
| State and old sessions | | | | |
| Audio rate, block layout and output buses | | | | |
| Plug-in discovery and real host render | | | | |
| Standalone launch and input | | | | |
| Editor, DPI, picking and fallback | | | | |
| Callback, memory, idle, graphics and multiple instances | | | | |
| Installer, custom location, upgrade and removal | | | | |
| Guide, links and playable examples | | | | |

## Listening and calibration

- **A/B recipe** — [order, time offsets, signal used for matching, gain per version, unmodified level differences]
- **Reference inventory** — [shareable IDs, accepted groups, exclusions and reasons, calibration and comparison split]
- **Analysis** — [onset, windows, units, normalization, silence policy, method, dataset size, worst cases]
- **Listening observations** — [who listened, playback environment, concrete cues, unresolved differences or no listening test]

| Gesture | Baseline | Candidate | Reference | Uncertainty and remaining issue |
| --- | --- | --- | --- | --- |
| [gesture] | [value and unit] | [value and unit] | [value and unit] | [observation] |

## Handoff

State user-visible changes, known regression risks, migration steps, unresolved failures and where to download artifacts. Separate verified local builds, native CI results, uploaded artifacts and confirmed public releases.
