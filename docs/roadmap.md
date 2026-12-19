# Pulso feature guide

[Play the seven instruments](instruments.md) · [Controls and routing](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/docs/Modeling.md) · [Build Escenario](escenario.md) · [Install the suite](suite.md)

The [roadmap planner](https://pulso-roadmap-planner.lemony-amber-5141.chatgpt.site) groups 31 ideas by what you want to hear. This guide maps them to the current source. It covers Foundry 3.6.0, Madera 1.3.0 and Cuero, Dueto, Chispa, Semilla and Surco 1.2.0, using Common and Art 1.2.0. Check the versions in your suite's `pulso-suite.json`. Each instrument ships on its own schedule.

**Try this first.** Open Cuero on its factory layout and play MIDI 36 twice. Open **Model + I/O → Bodies**, select **Part 1** and drag **Pressure** up while the second note rings. Move the damper and repeat. Return Pressure to zero. In **Outputs**, try **Close** and **Overhead** on the same note. The first experiment changes the drum's vibration. The second changes what the microphone hears.

## Physical modeling

| Planner feature | Where to try it | What changes |
| --- | --- | --- |
| Independent radiation sources | Bodies → Radiation | Move a mic while repeating a hit. Contact, body, shell and opening contributions can take different paths to each capsule. Their balance depends on the instrument. |
| Sympathetic resonance | Bodies → Sympathetic | On a struck instrument, play one part and listen to a neighbor. Coupling and mount settings matter. Dueto links its two heads. |
| Contact physics | Contact | Change Mass, Elasticity, Diameter, Angle, Touch time or Rebound. On Semilla these describe the grain impacts and on Surco the tool. |
| Material simulation | Bodies → Material | Try Grain on wood, Wall on metal or Tension on a drum. Play again after each change. These controls adjust the native voice relative to its profile. |
| Persistent vibration | Bodies → Persistence | Repeat a strike before the first tail dies away. Switch it off to restart the struck resonators. Shakers and scrapers keep their own motion history. |
| Physical muting | Bodies → Damper | Choose a part, place the resting contact on the pad and raise Pressure. The next hit point stays independent. Semilla and Surco use their own grip or damping controls. |

## Virtual percussionist

The **Player** tab affects the performance of a gesture. A key's execution profile still chooses its gesture and starting point. To hear one layer at a time, use a fixed velocity, zero the variation rings and keep the kit unchanged.

| Planner feature | Current behavior |
| --- | --- |
| Independent hands | **Two hands** gives each hand its own strength, scatter and touch. Semilla keeps its assigned hands. Surco uses one tool. |
| Hand alternation | **Alternate** on the five struck instruments favors opposite hands for gaps under 340 ms. A new phrase starts right after a gap over 650 ms. |
| Movement constraints | **Not implemented as a reach model.** Alternation uses timing and part order. A jump across the rack does not enforce travel time or reject a note. |
| Correlated humanization | **Humanize** links small changes in force, aim, angle and timing. The engine adapts them to each gesture. Added delay is bounded at 7 ms. |
| Musician profiles | Enable **Profiles** and click the style name. Compare Precise, Relaxed, Aggressive, Experienced and Beginner on a repeated phrase. Experienced is the default. |
| Fatigue and recovery | **Instrument-specific.** Foundry, Madera, Cuero and Dueto have a Fatigue control that reduces repeated strokes and resets after a gap. The shared player has no whole-body stamina model. |

## Recording studio

| Planner feature | Where to try it |
| --- | --- |
| Independent mic outputs | In **Multi → Model + I/O → Outputs**, leave Independent outs on, choose **By mic** and activate B. Use the [pair map](instruments.md#route-the-microphones). |
| 3D pickup patterns | Switch on **Pickup 3D** in Outputs. Change the pattern and aim in **Mic + FX → Mics**. Lavender indicates reversed polarity. |
| Acoustic occlusion | **No obstacle simulation.** Distance, source direction, microphone pattern and air loss color the signal. Placing another object in the line of sight does not block it. |
| Custom impulse responses | Use **Import WAV** in the plug-in or drop a WAV on the standalone window. Enable **Custom IR**, then raise **IR level**. |
| Real-time spectrum analyzer | **Inspect → Spectrum** highlights peaks and reports the strongest frequency of the mix. Solo a sound before using it to judge tuning. |
| Recording presets | **Outputs → Close, Overhead, Live stage** writes mic settings for the current strip. Live stage also enables B. It does not open the separate stage mixer. |

## Pulso Escenario

[Build the offline page](escenario.md#build-and-listen) from all seven repositories. Start with the embedded examples or load synchronized dry stems. The page mixes audio files locally. It cannot exchange live audio between VST instances.

| Planner feature | Experiment |
| --- | --- |
| Shared 3D stage | Enable **Shared stage**, choose two parts in Ensemble and change their separation. |
| Free mic placement | With **Free placement** enabled, move a pickup and edit its height, yaw and pitch. |
| Shared room and overhead mics | Switch **Room + overhead** on and solo a shared mic to hear the active ensemble. |
| Acoustic bleed | Solo a close mic and toggle **Bleed**. This affects other parts reaching that mic. The shared mics still hear the ensemble. |
| Ensemble resonance | Enable **Ensemble resonance** to let nearby sources excite a simplified resonator on a struck instrument. A shaker can drive a drum. A drum cannot start a shake. |
| Room geometry and materials | Enable **Room geometry**, resize the room and compare Curtains, Timber, Brick and Concrete. Six first reflections approximate the boundaries. |
| Multichannel recording | Enable **Multichannel**, choose **By instrument** or **By mic** and export WAV. Check the channel legend. These are interleaved mono stems, unlike the plug-in's stereo pairs. |

## Physical modeling lab

| Planner feature | Where it runs and what to look for |
| --- | --- |
| Reference recording analysis | In Escenario's Modeling lab, load an isolated hit. Check up to four frequency peaks and the estimated decay. A sustained roll is a poor decay reference. |
| Spectrogram comparison | Compare a reference and simulation at the same time scale. Each plot normalizes independently, so color does not compare absolute loudness. |
| Parameter suggestions | **Suggest adjustments** compares peaks and tails. Check that the peaks represent the same mode before adjusting a plug-in manually. |
| Vibration modes in 3D | In the instrument's **Inspect** tab, use **Modes 3D** and **Next**. This is a slow-motion illustration. It does not measure the live mesh. |
| Acoustic regression tests | Run the [baseline and comparison commands](escenario.md#regression-checks) on one machine. Review peak, RMS and difference-energy changes in 50 ms windows. |
| Blind listening tests | Use **Start trial** in Escenario. Listen to both level-matched clips, vote, repeat and reveal the assignments. Save your observations before closing the page. |

## Follow the implementation

- [Player and material rules](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/modelling.hpp), [source paths](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/field.hpp) and [control visibility](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/ui/model_panel.inc) live in Common.
- [Art](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/README.md#microphone-directivity) draws the pickup lobes. Each [instrument](instruments.md) defines its own playing surfaces, voices and outputs.
- Pulso owns [stage acoustics](../tools/escenario/sound.js), [listening and export](../tools/escenario/app.js) and [native regression renders](../tools/escenario/performance.cpp).
