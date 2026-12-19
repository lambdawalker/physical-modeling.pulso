# Model the player's gesture

[Pulso](../README.md) · [Instrument map](instruments.md) · [Sound design](../agents/sound.md) · [Instrument brief](../templates/instrument-brief.md)

**Give the player control over the action that makes the sound.** On a cowbell, repeat one note at a fixed velocity while moving the stick from the lip toward the crown. The attack changes because the contact changes. Now strike once and tighten the grip. The hand changes the sound already in progress. These two experiments tell us which controls the engine should read at impact and which it should keep following.

For each instrument, ask what a player can change independently, when it matters and what a listener should hear.

## One cowbell, three working areas

A working area is a part of an instrument the player can deliberately reach in the model. It has a physical extent, a coordinate system and a rule for what happens at its boundaries. It can be smaller than the visible object.

[Foundry's playable shell](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/README.md#playing-by-position) shows how three working areas can cover a single curved surface. The broad front, rounded bend and flat left side excite the same 16 ringing modes. Each area gets the full X range, even though the bend is much narrower than the front. Y always runs from the mouth toward the crown.

| Area | CC104 range | Value written to MIDI | Follow the surface with Y fixed |
| --- | --- | --- | --- |
| Front | 0–42 | 0 | Move from X 64 to the left boundary at X 0. |
| Bend | 43–84 | 64 | Start at X 127 on that same boundary. Sweep through the curve to X 0. |
| Side | 85–127 | 127 | Start at X 127 on the second boundary. Move toward X 64. |

In this instrument, CC102 and CC103 set X and Y from 0 to 127. The note selects the bell and stroke. MIDI velocity 1–127 represents strike strength. It is a performance control, with no calibration in newtons. The channel carrying the note remembers the aim. Bell controls such as grip have their own [channel rules](instruments.md#foundry).

The model derives lip contact from the point and the reach of the stick. A hit near the lip can catch it on any of the three areas. As the tip moves across the bend, the force turns with the surface. The additional stiffness at the fold is an estimate. Both descriptions of each shared boundary give the same excitation.

[Listen to nine strikes](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Demos/Surface-XY.wav) or [play the MIDI](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Demos/Surface-XY.mid). After the classic stroke, compare the three near-mouth hits. At four seconds, listen to the path from front to side at a fixed height.

## Choose the controls from the technique

1. **Bound the playing area.** Sketch the useful surface and exclusions. A possible clave model might expose only the cylindrical wall. Test whether position along the rod and angle around it produce useful differences before assigning both controls. Madera's current [playing map](instruments.md#madera) covers the existing center and rim strokes.
2. **Separate the player's decisions.** Location, strength, muting and release can vary independently. Keep named strokes as useful shortcuts. When the contact model already determines an outcome, let the player hear that outcome without asking them to select it again.
3. **Decide what persists.** Capture the point of a strike. Keep earlier vibration alive when adding a new blow. Follow live damping as the hand moves. For a sustained gesture, specify how the motion evolves between events, through reversals and after release.
4. **Make the gesture reproducible.** Translate pointer, keyboard, controller and recorded input into the same physical quantities where they overlap. Display the performed contact or motion separately from the next target. The sound must work with the editor closed.

## Shakers and scrapers

For a shaker or scraper, the path between two positions can matter as much as the endpoints. Try the current gestures first, then change one part of the motion. The experiments below are open questions.

| Instrument | What you can play now | What the engine remembers |
| --- | --- | --- |
| [Semilla](instruments.md#semilla) | Play Q then W for a push and return. Hold U for a roll, release it and listen to the last grains settle. Compare that release with a catch on I. | [The shaker model](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/docs/Model.md) schedules groups of impacts. Motion inside the instrument can continue after the hand stops. |
| [Surco](instruments.md#surco) | Send CC1 to place the scraper silently. Move it across the ridges, reverse, then hold still. Change CC20 pressure during the pass. | [The scraper model](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/docs/Model.md) follows travel, crosses successive ridges and excites the body and rubbing sound. Once the tool stops, the tail can decay. |

**Shaker experiment.** Keep hand travel and overall duration fixed. Compare a gradual stop with abrupt braking. Can a player shape when the grains land and how they settle independently of loudness? Compare the result with Semilla's existing push, return and catch.

**Scraper experiment.** Repeat one pass with the same speed and pressure. Would moving the tool sideways across the width of the ridges, or engaging fewer tines, give useful control over the texture? Compare with Surco's existing angle and pressure controls. Listen to the body and scraper outputs separately before adding another control.

These experiments leave the choice of physical variables, MIDI assignments and engine changes open. An instrument can use one position, a path over time or several coupled motions where the technique warrants it.

## Share code where the behavior matches

[Common](../agents/common.md) provides bounded event transport, MIDI ordering and recording, output routing and DSP building blocks. Its [strike components](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/docs/Engines.md) handle point encoding, contact and force pulses. A motion engine can use the same queue with its own event type and maintain its own simulation state. [Art](../agents/art.md) supplies geometry and motion. Each instrument defines how its geometry, controller map, voice and profiles fit together.

Before adopting a model, test one variable at a time with variation off. Compare adjacent positions, both addresses of every join, a second strike during a tail, release and a recorded replay. For continuous motion, also check stops and reversals across different audio block sizes. Where a model retains random contact noise with variation off, compare timing and texture under matched conditions. State which behaviors were measured, estimated or proposed in the [verification record](../templates/verification-record.md).
