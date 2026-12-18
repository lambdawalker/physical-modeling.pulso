# Verify the instrument a player receives

Read [shared rules](shared.md). Use the [verification record](../templates/verification-record.md) or the target's test report. Define the expected observation before changing the sound. Label proposed checks, executed checks, failures and untested work separately. Preserve enough input data to reproduce each result.

Use [Pulso's build commands](../agents/verification.md) for the intended product. Record the stereo or Multi identity, host-visible version, exact dependency revisions, test seed and signal path. Select one [short phrase](../docs/instruments.md) as a repeatable check. Distinguish an isolated build from a build that can see sibling library edits.

## Render from a controlled starting point

Use the same DSP and event parser as the product. Define a fixture with revision, patch, sample rate, block layout, complete event list with absolute sample times, random seed, room, gain and render length. Keep the original and new files. Use a fresh instance or a verified reset for each repeat. Give comparisons sufficient time for the attack and tail. Record first, last and silent windows.

| Test | Suggested fixture | Assertion |
| --- | --- | --- |
| Basic voice | Silence, soft, medium, hard, fast retrigger and overlapping notes | Correct onset, finite samples, usable dynamic range, expected tail and headroom |
| Time independence | Same performance at 44.1, 48 and 96 kHz where supported, with 1, 64, 113, 256, 1024 and irregular blocks | Within a rate compare samples with a justified tolerance. Across rates compare frequency, timing and envelopes in seconds |
| Articulation | Fixed velocity and aim, change gesture only | Measurable spectral, damping or timing difference in the intended direction |
| Live expression | Grip or pressure after impact, CC before note, same-sample changes | Ring changes immediately according to event order. No crosstalk to another part |
| Performance | Singles, rests, repeated pairs, rolls, rebound, choke and panic | Stroke history follows the contract. No stuck voice, delayed ghost hit or skipped release |
| Transport | Internal and host modes, seek, loop, stop, optional phrase replacement | No duplicate first beat, drift, leftover events or altered live timing |
| Compatibility | Old and current state, automated enum positions, reordered library, bad import | Same identity and routing. Rejection leaves the previous good state usable |
| Mixing | Solo paths, mute, hard pan, mono collapse, room-only, bleed, maximum rack | Expected silent channels, no unexpected doubling or overload, stable output layout |

For stochastic effects, run a deterministic baseline, repeat with the same seed, then compare the distribution over multiple hits or seeds. Test zero depth and enabled depth separately. Disable unrelated randomness. Include a known unchanged voice as a control.

## Audit every exposed parameter

Generate the list from the shipped parameter definitions. Mark scope, intended outcome, active context and test type. Exclude telemetry and editor commands from audio-difference tests, then verify them via their own behavior. Cover other parts through routing tests when equivalent controls share the same implementation.

For two equal-length stereo renders A and B, concatenate corresponding channels and compute

```text
power = sum(A² + B²)
difference = sqrt(2 × sum((A − B)²) / power)
```

Reject nonfinite samples and unexpected double silence before division. Foundry used 0.01 as a flag for a weak or inactive control. This ratio detects a change, including a simple phase or gain shift. It cannot establish usefulness. Follow it with a directional assertion and a listening cue.

| Control | Easy false negative | Stronger check |
| --- | --- | --- |
| Alternation | One isolated hit | Four equal strikes with variation off, two intervals including a long rest, compare odd and even early RMS |
| Hand position | Open hand | Apply grip, move the contact, inspect partial decay |
| Mount isolation | Suspended part | Clamp it, enable transfer, measure the neighboring voice |
| Room return | Dry environment | Enable a room, inspect the late stereo tail |
| Pan or polarity | One channel or RMS alone | Inspect both channels and signed samples, then compare summed output |
| Variation | One draw | Compare repeatability at zero, spread at depth and independence of other controls |
| Automation | UI slider only | Write host values, render with the editor closed, reopen and verify feedback |

Exercise endpoint, midpoint and in-flight changes. A failed check should lead to a test correction if the fixture is wrong, a signal-path fix if the knob is ineffective, or a documented retirement plan if it lacks a useful role. Preserve identity when retiring controls.

## Test the actual adapters and their cost

1. Run build checks and the format validator where available. Load the installed bundle by an explicit path. Check manufacturer, version, class IDs, buses, parameters and editor creation. Render real MIDI through the host. Refresh parameter handles when a host replaces the processor during reset.
2. Compare standalone, plug-in and offline output under equivalent settings. Verify bypass, transport, automation recording, save/load, offline bounce, repeated editor open/close, graphics failure and two instances. Record the host and version actually used. A factory scan proves discovery only.
3. Check the [editor](editor.md) at default, minimum and high-DPI sizes. Compare real screenshots, hit targets, profile ordering and resize behavior. Confirm no audio change with rendering off. Use native input and device tests where available. Label tests using a dummy audio or display driver.
4. Measure on named hardware with a release build. A block's deadline in seconds is frames divided by sample rate. Report elapsed callback time relative to that deadline, upper percentiles, worst block, missed deadlines, audio dropouts, memory, CPU and GPU use. Measure idle, dense, maximum polyphony, shared session, editor closed, 2D and animated 3D. Record warm-up and run length. An offline render speed is useful separately from callback deadlines.
5. Verify [installation and removal](distribution.md) in an isolated environment. Replay the documented first minute on the installed product. Include a short listening comparison and known limitations in the report.
