# Physical modeling and reference fitting

[Pulso guide](../AGENTS.md) · [Parameters](parameters.md) · [Audio thread](host.md) · [Verification](verification.md)

## Start with a gesture

Use the [gesture model](../docs/modeling.md) to distinguish a point captured at impact from a movement tracked over time. Describe the working area or path, the source of force, the vibrating body, support, damping, pickup and room. Identify what can still change during contact and what remains in motion after release. Use the lightest model that reproduces the important differences in the chosen playing style.

| Body | First contrast to model | Local example |
| --- | --- | --- |
| Stretched skin | Open edge versus center, finger pressure, pitch fall, shell and air | [Cuero membrane](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Membrane.hpp) |
| Metal shell | Mouth versus body, lip contact, stick rebound and changing hand losses | [Foundry engine](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/Engine.hpp) |
| Coupled pair | Isolated strike versus transfer through the shared support | [Dueto model notes](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/docs/Model.md) |
| Wood or cavity | Striker noise versus body modes, support and cavity response | [Madera bodies](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/Bodies.hpp) and [timbre](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/Timbre.hpp) |
| Hoop and shell | Head-only stroke versus simultaneous rimshot or shell pattern | [Chispa drum](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Drum.hpp) |
| Loose grains and bead nets | Compare the two stroke directions and the settling time after a roll | [Semilla contact model](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Rattle.hpp) |
| Scraping ridges | Reverse direction halfway, stop moving, then check that contact stays silent. Compare the spacing and contrast of impacts between surfaces. | [Surco scraper](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Scrape.hpp) and [spectral fitting](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/tools/measure.py) |

## Check how the gesture evolves

- For a struck surface, map local coordinates to a physical point and direction. Resolve edge contact from geometry when possible. Let adjacent areas excite the same modes when they belong to one vibrating body. At shared joins compare the same physical hit from both directions with variation off.
- For motion, identify what continues between events. Semilla schedules collisions after the hand stroke. Test a reversal during settling and compare a held roll with a catch. In Surco, reverse a slow scrape across a block boundary and check that the tool reaches the same ridges as it does within a block.
- Keep the performed event separate from the next aim. An earlier impulse keeps its location. Live grip can still change the decay. Show the same distinction in [the renderer](art.md).

## Fit evidence in stages

1. Collect representative strokes, several velocities and repeated hits. Record the source, instrument, technique, dimensions, tuning, mic and processing when known. Separate manufacturer specifications, measurements, listening observations and estimates. Label uncertain strokes in ensemble recordings. Keep private recordings, credentials and access URLs outside Git.
2. Set aside independent hits for evaluation. Align onsets and compare level-matched, dry audio. Preserve original levels separately for dynamics. A room echo or another drum can resemble a second strike.
3. Start with an isolated, fixed-seed render. Fit modal frequencies and decay first. Then match attack duration, high-frequency noise, velocity response, position and mute behavior. Finally adjust coupling, pickup, room and variation. Compare the same phrase after each change.
4. Record the comparison windows, sample rate and units. Use [Cuero's measurement tool](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/tools/measure.py) and [model notes](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/docs/Model.md) as examples. Estimate decay only over a usable range above the noise floor. Treat extrapolated decay as an estimate. For inharmonic bodies, track individual partials as well as the strongest peak.
5. Validate against the reserved examples. Document mismatches and limitations per profile, as in [Foundry's reference notes](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/docs/reference-bells.md). Use synthesized examples for distribution.

## Use the shared performance tests

From the workspace parent, run `Pulso/tools/benchmark/run --full --compare "$product"` on the unmodified VST3 and again after a fresh build. Open `benchmark/private/comparison/index.html` inside the product. Follow the [next improvements guide](../docs/benchmark.md#use-the-next-improvements-panel). The previous build, reference inventory and diagnostic method must match the intended comparison.

Start with the largest repeated discrepancy above the reference spread. Test a suggested physical change on every stroke sharing that patch. Check the other velocities, the 30-strike distribution, choking and CPU load. Repeat a suspicious velocity transition with identical player states before changing the response curve. Record the number of uncertain and provisional matches. A bootstrap interval from three takes does not capture different musicians or rooms.

## Preserve physical behavior

- Derive modal excitation from contact position, area, force and the motion of each mode. Reuse [Common's resonators](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/resonators.hpp). For circular membranes, the [mode table](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/radial_modes.hpp) and [generator](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/tools/membrane.py) belong together.
- Sum repeated excitations into ringing state where physically appropriate. Update loss smoothly on grip or choke. For an amplitude decay rate `gamma` per second, the sample multiplier is `exp(-gamma / sampleRate)`. Match the resonator's convention before using it. Releasing the hand can preserve remaining energy. It cannot revive a silent body.
- Band-limit high modes and contact noise at every supported rate. Bound velocity, stiffness, feedback and simultaneous voices. Check extreme settings, dense rolls, long silence, sample-rate changes and the cost of several instances.
- Keep intensity differences between strokes. Test every claimed technique against its closest neighbor. A single master-gain change cannot explain a different attack or decay.
