# Native browser editor verification — 2026-12-19

Common `77e05a570cd661219eeeebcb61fe3e08d76bd5da` builds the existing portable
editors and procedural Art geometry for all seven products. Product sources
and native plug-in identities remain unchanged. Each product pins that Common
commit in its manifest, gitlink and reusable packaging workflow.

The browser `index.html` is the native canvas editor. `wam.html` and `index.js`
retain the previous AudioWorklet/WAM path. The native canvas uses SDL browser
audio (ScriptProcessor), so heavy rendering may affect audio on slower devices.
WAM hosts still use the parameter editor. No binary release or tag is needed.

## Checks run locally

- Built all seven native editors with Emscripten 4.0.22 and pinned Art models.
- Chromium checks for all seven: populated canvas, finite keyboard-triggered
  audio, model surface clicks producing audio, camera changes, Escape keeping
  the editor alive, and no uncaught page errors through the storage checkpoint.
- 390-pixel viewport checks: the full canvas scrolls within its viewport;
  the document itself does not overflow horizontally.
- Common's five C++ test programs and six Python tests passed.

All seven final package builds also passed the existing WAM tests for
independent instances, preset recall and real AudioWorklet audio, plus the
compiled-engine harness and sample-timed MIDI checks. Device MIDI, real phones, Firefox, Safari and long-session audio
performance have not been tested. Automated surface/audio checks do not prove
every secondary panel or every possible instrument profile is correct.

## Delivery

The seven Pages workflows initialize the pinned font rasterizer and build the
same package as the release workflow. The reusable release workflow runs the
native-editor Chromium test alongside the WAM test. Public pages change only
once the product branches are merged and their Pages deployments succeed.

## Coordinated review

Merge [Common #15](https://github.com/lambdawalker/physical-modeling.pulso.common/pull/15)
first, then the product adoption PRs:

- [Foundry #14](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/pull/14)
- [Cuero #12](https://github.com/lambdawalker/physical-modeling.pulso.congas/pull/12)
- [Dueto #12](https://github.com/lambdawalker/physical-modeling.pulso.bongos/pull/12)
- [Madera #11](https://github.com/lambdawalker/physical-modeling.pulso.clave/pull/11)
- [Chispa #11](https://github.com/lambdawalker/physical-modeling.pulso.timbales/pull/11)
- [Semilla #10](https://github.com/lambdawalker/physical-modeling.pulso.shakers/pull/10)
- [Surco #10](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/pull/10)
