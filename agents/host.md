# DPF, real-time audio and routing

[Pulso guide](../AGENTS.md) · [Shared code](common.md) · [MIDI](midi.md) · [Verification](verification.md)

## Keep the plug-in adapter thin

The standard stack uses C++20, GNU Make, DPF for VST3 and SDL2 for the standalone. Use [Cuero.cpp](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Cuero.cpp) and [DistrhoPluginInfo.h](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/DistrhoPluginInfo.h) as a pair. Keep a single engine and parameter specification for plug-in, standalone, test and offline builds.

- Set a distinct product name, namespace, brand ID, four-character plug-in ID and URI. Give stereo and Multi separate IDs, URIs, names, build directories and bundles. Preserve released identities. Match the application ID, preset folder, installer upgrade ID and package name to the product.
- The [include generator](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/tools/generate_includes.py) expects a brand usable as a C++ identifier by default. The shared workflow checks `Source/<Product>.cpp`. Align the version in `VERSION`, `getVersion()` and the standalone guide.
- Declare instrument category, inputs, output count, MIDI, transport and editor capabilities accurately. Map units, ranges, defaults and enumerations to the same definitions as the engine. Keep transient meters and performed-hit feedback out of user automation.
- In the [editor adapter](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Editor.cpp), bracket a drag with `editParameter(index, true)` and `editParameter(index, false)`. Send the changed value during the gesture. Reflect host callbacks without echoing the write. Handle host rejection of a requested change and keep the engine usable when no editor exists.

## Process a block safely

1. Prepare bounded voices, event buffers, delay lines and sample-rate dependent coefficients before rendering. Give every instance its own mutable synthesis state. Handle activation, reset, rate changes and editor reopen separately.
2. Read valid transport once per block. Check beat metadata and ticks per beat before division. Use the documented fallback clock when unavailable. [Order MIDI](midi.md) and render up to each event's frame before applying it.
3. Clear outputs once. Handle zero frames, inactive slots, denormals, invalid values, queue overflow, voice stealing and panic. Verify finite output during dense rolls and parameter changes.
4. Keep allocations, waits, mutexes, logging, filesystem operations, MIDI export, drawing and device discovery outside the callback. Pass a bounded snapshot of performed values to the UI. Animation must never drive synthesis time.

## Give every output a stable destination

Stereo declares two channels. Each current Multi build reserves A and B for each of `N` parts plus one fixed Room pair, so the host sees `2 × (2N + 1)` channels in every mode. The [output helper](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/audio/outputs.hpp) with `N` voices only accounts for the original grouped span. Include the appended pairs when declaring ports and clearing the complete buffer.

| Product | Parts | Room pair (one-based) | B pairs | Host channels |
| --- | ---: | ---: | --- | ---: |
| Cuero | 7 | 8 | 9–15 | 30 |
| Dueto | 3 | 4 | 5–7 | 14 |
| Foundry and Madera | 13 | 5 | 15–27 | 54 |
| Chispa, Semilla and Surco | 2 | 3 | 4–5 | 10 |

Keep the original indices fixed, including the gap for Room after the fourth rack slot. For zero-based part `i` and zero-based Room index `r`, the primary pair is `i + (i >= r)` and B is `N + 1 + i`. Validate the [player map](../docs/instruments.md#route-the-microphones) against each product's `DistrhoPluginInfo.h`, port groups and actual writes.

1. Exercise **One mix** and disabled **Independent outs**. Check the entire mix on the first pair and silence elsewhere.
2. Select **By instrument** with room and bleed off. Excite each part, then enable the wet return and check Room in isolation.
3. Select **By mic**, switch B on and check both pickups. Mute one, verify its return and repeat after switching back to One mix. Check inactive parts for stale output.
4. Run the [native route checks](../docs/escenario.md#regression-checks) and a host test such as [Chispa's bus test](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/tests/buses.cpp). The engine render alone cannot verify host enumeration or bus names.
