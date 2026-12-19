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

Start with stereo. Where Multi exposes `N` dry stereo pairs plus one wet return, declare `2 * (N + 1)` channels. In [`pm::audio::Outputs<N, RoomPair>`](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/audio/outputs.hpp), `RoomPair` is **zero-based**. Pass the true output span to `Block` and check `clear(frames)` before accessing `voice(slot)` and `wet()`.

| Product | Dry slots | Wet pair in a DAW, counted from 1 | Channels |
| --- | ---: | ---: | ---: |
| Cuero | 7 | 8 | 16 |
| Dueto | 3 | 4 | 8 |
| Foundry and Madera | 13 | 5 | 28 |
| Chispa | 2 | 3 | 6 |
| Semilla | 2 | 3 | 6 |
| Surco | 2 (body and scraper) | 3 | 6 |

Foundry and Madera reserve the fifth pair even when additional slots are active. Keep bus positions fixed when the player changes the count. Check that DPF port names, declared channels and actual writes agree. Excite one slot at a time with the room disabled, then isolate the return. Inactive pairs must stay silent. See [Dueto's bus test](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/Source/tests/buses.cpp).
