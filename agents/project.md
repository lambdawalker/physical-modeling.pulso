# Start an instrument

[Pulso guide](../AGENTS.md) · [Shared code](common.md) · [Sound design](sound.md)

## Write down what the player should hear

For a design request, give the user a playing map, model, editor sketch and acceptance plan. For an implementation, keep a short brief with the product's docs. Record the family, style, physical dimensions, references, first gesture, contrasting gesture, way to stop, target hosts, formats and requested delivery. Mark estimates and assumptions. Start with one dry playable voice and one audible contrast.

Use this prompt to start a new assignment. Fill in the details the player supplied.

> Build [instrument] in [folder] for [style]. The player should be able to [gesture] and hear [result]. A contrasting stroke should [difference]. Use [references]. Deliver [formats and platforms] to [local folder or approved repository]. Verify [short phrase and expected behavior].

For example, use this exercise to design a variable hand damper. Substitute the instrument's own technique and mappings.

| Action | Input | Audible check |
| --- | --- | --- |
| Play freely | Q, MIDI 36 or click the head | Clear attack followed by a free decay |
| Dampen during the tail | Raise CC1 or the pressure knob | Tail shortens without a second attack |
| Lift the hand | Lower CC1 | Remaining energy rings longer. A silent body stays silent. |

Repeat the first two strokes softly and loudly. Capture the phrase as the first regression test and a player-guide example. Make the default patch work offline without an external controller.

## Choose a reference by mechanism

| Instrument | Best starting points |
| --- | --- |
| [Cuero](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/README.md) | [Membranes](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Membrane.hpp), [measurement notes](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/docs/Model.md), [variable ensembles](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Source/Panel.hpp) and the standard build layout |
| [Dueto](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/README.md) | [Coupled drums and a bell](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/Source/Models.hpp), [handedness and selection](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/Source/Panel.hpp) |
| [Foundry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/README.md) | [Metal shells and racks](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Source/Engine.hpp), [hand release and edge contact](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/include/pm/dsp/rack_gestures.inc) |
| [Madera](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/README.md) | [Solid and hollow bodies](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/Bodies.hpp), [material response](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/Timbre.hpp) and [host comparisons](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Source/tools/verify-vst3.py) |
| [Chispa](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/README.md) | [Timbale head, shell and hoop](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Drum.hpp). The [timbales adapter](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Art.hpp) and [CPU renderer](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Scene.hpp) share geometry across editors. |
| [Semilla](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/README.md) | [Particle impacts and sliding contacts](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Rattle.hpp), [profile fitting](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/tools/measure.py) and [tempo-following rolls](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Source/Engine.hpp). |
| [Surco](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/README.md) | [Ridge crossings and friction](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Scrape.hpp), [held grooves and manual position](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Source/Engine.hpp) and [12 fitted profiles](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/docs/Measurements.md). |

## Create the project

1. Use the requested repository or create a new sibling of the documentation checkout for the product. Check the directory and remote first. Keep the product's history, build output, preset directory and documentation separate.
2. Adapt [Cuero's ignore rules](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/.gitignore) and retain relevant licenses. Start with clean sources. Leave other instruments' Git metadata, generated includes, binaries, recordings, demo files, user kits and credentials behind.
3. Run product setup from the [workspace parent](../docs/workspace.md). Follow [Common's setup](common.md) for dependencies and build rules. Follow [host integration](host.md) for names, plug-in IDs, ports and the thin DPF adapter. Search for inherited product names, URIs and paths before shipping.
4. Connect the same engine and control definitions to a test, the VST3 and the standalone. Add the [playing map](midi.md), [editor](ui.md) and [model](art.md) around that sound. Verify the first phrase before expanding the catalog.

For a longer assignment use the [creation prompt](../prompts/create-instrument.md) or [improvement prompt](../prompts/improve-instrument.md). Record choices in the [brief](../templates/instrument-brief.md) and results in the [verification record](../templates/verification-record.md). Put the completed records with the product. The [triangle study](../studies/triangle.md) shows how to design an instrument without assuming a rack, drumhead or salsa pattern library.
