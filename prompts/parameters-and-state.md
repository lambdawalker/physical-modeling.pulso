# Define useful parameters and preserve sessions

Read [shared rules](shared.md). Deliver a parameter inventory, an audible demonstration for every sound control and a migration check. Work from the parameter all the way to rendered audio, including any host conversion or controller override.

See [Pulso control ownership](../agents/parameters.md). A repeated slot stride affects every later slot. Verify a saved kit with a nondefault value on the last part before and after editing the control table. Sort labels for display without rewriting persisted profile IDs.

## One contract per control

Use one registry for DSP, UI, automation, MIDI, text formatting, defaults and tests. For each entry record stable ID and symbol, display name, units, scope, legal range, default, taper, step or enumeration, physical meaning, update time, smoothing, dependencies, persistence and test. Keep output meters, commands, editor preferences and expression inputs distinct from automatable sound parameters.

- Use Hz, seconds, milliseconds, millimeters, degrees or dB when meaningful. Choose a perceptually workable taper and supply forward and inverse conversions. Round-trip minimum, midpoint, maximum, an off-grid point and displayed text. Validate finite values before clamping. Test both knob endpoints after resize.
- Distinguish stored relative values from the selected profile's physical values. For example, store a multiplier of 1 as the neutral thickness and display the resulting millimeters. Decide which settings follow a profile change and which persist as player offsets. A reset command should say exactly what it clears.
- Separate **on strike** settings from **live** damping, mix or pitch controls and **prepared** changes such as a new model. Exercise automation during a tail. Bracket host edits as gestures, update the host after controller changes when supported and prevent feedback loops. Verify behavior with no editor.
- Prefer a musician's action over a duplicate macro. If hardness already changes the spectrum, adding Brightness requires a distinct purpose, such as independent pickup EQ. Retire a redundant control from the surface after checking saved automation. Keep its released ID reserved.

## Variation and playing history

Place an individual variation depth beside the base control it changes. State its spread, unit and distribution. Use 0–100% to set the maximum change in either direction as a proportion of the full control range. A base of 60 on 0–100 at 25% can vary from 35 to 85. Preserve intended bounds without piling most draws onto endpoints. Keep variation out of model selection, routing, load/save and other discrete commands.

Sample the gesture once per primary hit and share the resolved position, angle, force and grip with the renderer. Keep random streams and stroke history reproducible per instance and voice. Separate parameter draws from contact noise, sequence timing and graphics. Turning one variation down should not reshuffle all others. Distinguish a temporary mute of a variation from resetting its amount. Define what is saved.

Assign each performance control a distinct timescale and consequence. Alternation changes successive primary strokes. Drift moves the aim gradually. Muscle memory correlates repeated placements. Momentum depends on recent intervals. Fatigue accumulates over a run and recovers after a rest. A rebound or choke must follow the declared stroke-count policy. Do not silently defeat a control because another defaults to zero. Explain or disable such dependencies.

## Protect identity

1. Inventory released product IDs, parameter slots, enum encodings, note layouts, output order, state versions, sample kits and default assignments. Never reuse an old slot for a different function.
2. Store immutable internal IDs. Use a presentation index for natural name order, search, menu checks and next/previous buttons. Verify both directions and wraparound. Keep a numbered rack position separate from its model, so changing a profile preserves the player's map.
3. Test stored integer IDs **and** normalized automation. Expanding a 0–14 parameter to 0–34 can map a stored 0.5 from 7 to 17 even when every old ID is intact. For new designs choose a stable encoding with expansion space. For shipped encodings preserve the original range or provide a compatible new parameter and explicit migration. Test with real old host sessions.
4. Version the state schema separately from the application version. Include per-voice values, global controls, mappings, layout, calibration and sequence data as appropriate. Provide defaults for absent fields. Validate counts, enum bounds, nonfinite values and lengths in a temporary state before applying. Reject unsupported or corrupt files without destroying the active performance.
5. Test host save/reload and standalone kit round trips independently. Remove a rack slot while ringing, silence it and clear delayed output, then restore the slot and verify the intended settings. Decide whether old sounds need a legacy mode or a documented audible change.

Use [verification](verification.md) to prove the inventory. See [Foundry's compatibility lessons](../studies/foundry.md#compatibility).
