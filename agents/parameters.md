# Parameters, profiles and saved state

[Pulso guide](../AGENTS.md) · [Playing controls](midi.md) · [Editor](ui.md) · [Host](host.md)

## Give each control an audible or observable purpose

Define the control once. Follow it from the [specification](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Controls.hpp) through the [host adapter](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Cuero.cpp), [engine](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Engine.hpp), panel, MIDI path, kit and tests. A displayed value can change even when the engine ignores it.

Record its stable index and symbol, owner, unit, range, default, scaling, discrete choices, enabling conditions, automation behavior and recall rules. State when it takes effect. Use a table like this when reviewing controls.

| Control | When to exercise it | What to measure |
| --- | --- | --- |
| Strike position | Next hit, fixed profile and velocity | Relative partial strengths or attack spectrum |
| Grip or pressure | While a dry note rings | Tail slope and continuity during manual takeover |
| Alternation | Several quick identical hits, then a rest | Difference between successive strokes and recovery after the rest |
| Release delay | High initial pressure, lower final pressure | Time at which losses start to decrease |
| Room send | Nonzero return, dry and wet buses isolated | Wet energy, dry isolation and tail length |
| Camera or vibration | While a known phrase plays | Changed pixels and unchanged audio |

## Vary the player coherently

- Put the amount beside its base control, as in [Cuero's layout](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/EditorLayout.hpp). Make zero variation deterministic. Give switchable depths a clear enabled state and preserve the player's setting when bypassed.
- Express depth as 0–100% of the full control span. For a base of 60 on 0–100, 25% allows 35–85. At 95 the interval becomes 70–100. Pass limits in the same units as the base to [varied](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/645c0ef2a759f195963f412503717810b2a7a797/include/pm/dsp/variation.hpp).
- Resolve variation at the meaningful event, usually once per strike. Bound the result in physical units and reuse that realized value for sound and animation. Keep random state per instance. Avoid a redraw changing the next hit.
- Smooth live continuous changes. Latch quantities such as impact position at contact. Define whether replacing a profile lets existing voices ring, damps them or retunes them. Test the choice during playback.

## Preserve existing sessions

- Treat released parameter indices, symbols, enum values, slot strides, stored profile IDs and note assignments as compatibility contracts. In a repeated slot layout, inserting one field can shift every later slot. Append extensions safely or provide explicit migration and fixtures.
- Keep stable profile IDs. Sort a separate list of IDs by the visible name with natural numeric ordering. Verify picker, previous/next, host automation, MIDI and kit reload all select the same profile.
- Specify which data belongs to host state, local kits and transient editor feedback. Keep file access in the editor or an offline worker. See [Cuero session storage](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Session.hpp) and [Foundry kit tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/tests/kit-test.cpp). Validate sizes, versions, ranges and finite values before applying a whole kit.
- Compare extremes and a middle value under enabling conditions, then exercise bypass and recall. Use [parameter tests](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/tests/parameters-test.cpp) as a starting point. Fix an ineffective control or omit it before release. For released controls preserve host compatibility. Reopen an older session after every schema change.
