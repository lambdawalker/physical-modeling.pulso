# Browser audio isolation and HTML/WebGL comparison — 2026-12-19

## User report and cause

Foundry (cowbell) and Cuero (congas) felt laggy and sounded different on Android Chrome after the native UI port. The old native browser entry compiled the SDL standalone, including a main-thread ScriptProcessor audio backend. The plain HTML/WAM entry already used AudioWorklet.

A desktop Chromium diagnostic with 4× CPU throttling and a deliberate 150 ms main-thread stall observed callback gaps up to 271 ms (Foundry) and 214 ms (Cuero), using 256-frame ScriptProcessor buffers at 44.1 kHz. These are reproduction measurements, not measurements from the user's Android device. Rendering/audio contention is established; it does not establish a change in DSP voicing.

## Result

Compile the existing plug-in Editor.cpp against a small browser UI adapter without linking DSP or an audio device. Reuse the original WAM AudioWorklet for all sound. Send parameters, MIDI, gestures and a 10 Hz parameter/meter snapshot across the boundary. Keep native software rendering capped near 30 Hz.

Retain Native UI and add experimental HTML + WebGL in the View menu. DOM knobs, numeric editing, parameter search, touch piano and camera controls surround the existing Art models. WebGL 2 falls back to WebGL 1. It rasterizes the projected mesh directly; it does not texture a native framebuffer. Switching views retains the same audio node and settings. Direct URLs are `play/?view=native` and `play/?view=html`; the earlier `play/wam.html` remains available. Shared JSON preset files work across both views.

The HTML preview uses numeric enum IDs and generic parameter groups. Detailed native profile pickers, pattern/execution-map editing and kit Library stay in Native UI. C++ mesh construction remains on the main thread. GPU loss leaves the DOM piano and controls playable. Native software rendering can still be slow on a phone; actual Android acceptance is outstanding.

## Verification

- Built browser packages for Foundry, Cuero, Dueto, Madera, Chispa, Semilla and Surco with Emscripten 4.0.22 and pinned WAM SDK.
- All seven real Chromium UI tests: native keyboard and surface sound, finite audio, nonempty native pixels, orbit, HTML numeric edits/piano/surface sound, stable audio node and parameter values across view switching, 390px responsive width and simulated GPU-loss fallback. Zero ScriptProcessor nodes; one AudioWorklet node throughout a view comparison.
- Forced WebGL 1 fallback passed on Foundry. Inspected live-rendered Foundry and Semilla screenshots.
- All seven WAM browser and Wasm harness checks passed: audio, independent instances, state recall and sample-timed MIDI.
- Foundry and Cuero produce 76,800 bit-identical samples per rate against the deployed plain HTML/WAM engines at 44.1, 48 and 96 kHz, for the same two-note/velocity sequence. This is a bounded regression comparison, not proof for every preset/gesture.
- Common `make test` passed (five C++ executables and six Python tests).
- Documentation source links and dependency pins checked locally.
- Not tested on physical Android hardware, Safari, Firefox or a physical MIDI device. No claim of measured mobile GPU speed or end-to-end latency.

## Coordinated review

Merge Common before the instrument adoptions. Pages publishes both views when each instrument adoption merges; no tags or binary releases are created by this change.

| Repository | Pull request |
| --- | --- |
| Common | [#16](https://github.com/lambdawalker/physical-modeling.pulso.common/pull/16) |
| Foundry | [#15](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/pull/15) |
| Cuero | [#13](https://github.com/lambdawalker/physical-modeling.pulso.congas/pull/13) |
| Dueto | [#13](https://github.com/lambdawalker/physical-modeling.pulso.bongos/pull/13) |
| Madera | [#12](https://github.com/lambdawalker/physical-modeling.pulso.clave/pull/12) |
| Chispa | [#12](https://github.com/lambdawalker/physical-modeling.pulso.timbales/pull/12) |
| Semilla | [#11](https://github.com/lambdawalker/physical-modeling.pulso.shakers/pull/11) |
| Surco | [#11](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/pull/11) |
