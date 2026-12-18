# Audit or improve an existing instrument

Read [shared rules](shared.md). Use **AUDIT** for investigation and **ALIGN** for authorized repairs. Identify the reported symptom in musical terms. Preserve changes already in the working tree.

For Pulso, locate the [instrument and its default map](../docs/instruments.md). Capture the product commit, dependency pins and the exact bundle loaded by the host. Reproduce with the documented slot, map and controller settings. Where two instruments share code, compare the actual pins before attributing a difference to the library. Use the [shared change procedure](../docs/workspace.md#change-a-shared-library) when the fault spans consumers.

## Freeze a baseline

- Record the exact revision, installed module path, product IDs, host, starting preset and any cached parameters. Distinguish a stale installed bundle from a source regression. Preserve representative old projects, kits, automation and MIDI fixtures in an appropriate test location.
- Render a dry reproducible performance with the released build or a clean baseline. Save the MIDI, sample rate, block sizes, seed, levels and state alongside it. Keep a short real performance as well as isolated notes.
- Trace the path from input to host adapter, control conversion, engine, per-voice state, mixer, output and editor feedback. Test the first point where the expected response disappears.

| Symptom | First experiment | Follow-up |
| --- | --- | --- |
| A knob does nothing | Repeat the same input at low, middle and high values with its dependencies enabled | [Parameters](parameters-and-state.md), [control tests](verification.md) |
| All hits sound alike | Compare open, damped and alternate hits at the same velocity and point | [Model](audio-engine.md), [player behavior](midi-and-performance.md) |
| The pitch matches but the bell feels wrong | Compare onset, body and tail spectra separately at matched levels | [Reference fitting](reference-fitting.md) |
| Controller or groove arrives late | Send a CC one sample before a note and cross a block boundary | [MIDI timing](midi-and-performance.md) |
| Clicks miss after resizing or rendering wastes CPU | Test inverse pointer coordinates and render with graphics disabled | [Editor](editor.md) |
| Old session recalls another sound | Compare raw and normalized parameters, ID tables, defaults and layout versions | [State migration](parameters-and-state.md) |
| A download exists but the DAW finds nothing | Check archive layout, architecture, actual destination, class discovery and a rendered note | [Distribution](distribution.md) |

## Report or repair

In AUDIT mode return a ranked list with affected players, reproduction steps, expected and observed behavior, evidence, likely cause and confidence. Mark gaps untested. Keep the target unchanged.

In ALIGN mode capture a regression that fails on the baseline. Fix the cause in the shared layer that owns it. Keep the scope narrow. Preserve automation slots for retired controls. For intentional sound changes specify the old and new behavior, provide a migration or mix adjustment, and check untouched sounds separately. Avoid applying a resonator redesign to every profile because one recording has a different room.

Repeat the baseline, [verify](verification.md) the shipped path, and provide short A/B audio with exact ordering. Update the [player guide](player-guide.md) and [packaging](distribution.md) where affected. State which issue is fixed, which evidence supports it, what was deliberately preserved and which risks remain.
