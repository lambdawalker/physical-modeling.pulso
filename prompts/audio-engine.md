# Build a lightweight physical model

Read [shared rules](shared.md). Deliver a headless, deterministic sound path plus thin adapters. Begin with the physical cause of the sound and a cost limit. Each audible component should have an independent way to audition or measure its contribution.

Trace the [Pulso host adapter and outputs](../agents/host.md) and [sound model](../agents/sound.md) for the target. First inspect its pinned [Common](../agents/common.md) resonators, MIDI ordering and routing. For a rack, test slots on both sides of the wet return. For a coupled pair, separate energy transfer through the bodies from wet bleed.

## Choose the mechanism

- For a struck rigid object, a small modal bank with a finite contact pulse is a useful first experiment. Increase the mode count only when residual peaks or listening justify the cost. A broad shell, a bar and a stretched membrane need different frequency relationships.
- For a propagating string or air column, consider a delay line or waveguide with explicit boundary conditions, losses and excitation. Verify tuning across rates and fractional delays. For driven models, test sustained energy, feedback limits and release as carefully as the onset.
- Separate gesture, force, vibrating system, pickup and space. Make a dry reference render. Keep instrument coupling, microphone bleed and room return distinct so a change to one can be diagnosed.

## Decide when the player can intervene

Use [the working area and motion examples](../docs/modeling.md) to choose an experiment.

- **Discrete impact.** Define playable areas, coordinate directions, excluded surfaces and how adjacent areas meet. Show how a given point and force change the sound. Compare two positions at equal strength and two strengths at one position. If two areas touch, test both descriptions of the same point.
- **Motion with delayed impacts.** Track which bodies are still moving when the hand changes direction. Test a held gesture, a reversal and a catch. Keep the sequence reproducible across audio block boundaries.
- **Sustained contact.** Use [Surco](../docs/instruments.md#surco) as a reference. Try a slow pass, a fast pass over the same distance and a lift halfway through. Specify whether the player supplies a path or a speed, how contact is maintained and what happens at zero motion. Treat these as design questions until a playable comparison supports a choice.

Choose the family-specific code after identifying the state the model needs. Check [Common's engine components](../agents/common.md#choose-what-to-share) before adding a new abstraction.

## A struck-body implementation path

1. **Excitation.** Resolve velocity, effective mass, stick hardness, contact diameter, wear, flex, angle and position into impulse, duration and direction. Normalize a discretized pulse to the intended impulse, including short and fractional lengths. A soft, broad contact suppresses high modes. Resist adding an unrelated gain boost to simulate hardness.
2. **Resonance.** For a mode at `f` Hz with amplitude decay time `T60` seconds and sample rate `Fs`, a damped rotation has angle `2πf/Fs` and radius `exp(−ln(1000)/(Fs·T60))` per sample. A useful check is a free mode reaching 0.001 amplitude after its T60. Keep positive lifetimes and stable radii. Taper modes approaching Nyquist, disable out-of-band modes and clear residual state. Test rate changes during a tail.
3. **Coupling.** Give each mode a signed excitation weight for each strike zone. Move through nodes with position and vary normal versus tangential force with angle. Drive the same ringing body on repeated contacts where physically appropriate. A new hit must not discard the previous tail or move an already queued pulse to a new location.
4. **Loss.** Separate steady decay from a quick initial drop. An optional envelope is `exp(−λt − E(1 − exp(−t/τ)))`, with positive sustained loss `λ`, nonnegative integrated early loss `E` and positive relaxation time `τ`. Its extra damping rate is `(E/τ) exp(−t/τ)`. If updating coefficients in chunks, integrate over elapsed samples independently of host blocks. Fit early loss only when repeatable. Close modes can beat and resemble changing damping.
5. **Contact detail.** If the residual contains a repeatable broadband attack, try a brief, shaped, seeded resonant noise band. Vary it with hardness and position. Listen to it alone. It should disappear with the contact, respond to a choke and avoid a constant hiss or identical loud click.
6. **Body and support.** Make dimensions, stock thickness, mass, stiffness and material affect appropriate ratios, losses and contact response. Use relative changes around measured defaults so the neutral setting reproduces the fit. Account for native mounting loss once. Bound energy transfer between coupled bodies. Excessive coupling must never sustain an unstable loop.
7. **Pickup.** Decide how distance, off-axis angle, polar response, filtering, proximity, phase inversion, delays, pan and stereo width are approximated. Label compressed distance or other artistic scaling. Check mono sum, polarity, mic bleed, return levels and headroom with all voices playing.

## Keep the hot path small

- Preallocate voices, contact storage, delay lines, event queues and scratch buffers. Declare capacities, worst-case delay at maximum supported sample rate, overflow behavior and voice stealing. Handle note releases and panic even during overload.
- Keep file access, logging, allocation, UI operations, model fitting, blocking locks and graphics synchronization outside the audio callback. Publish prepared state through a bounded handoff with safe object lifetimes. Send meters and visual hits through a separate bounded path. Allow stale frames to drop.
- Recompute coefficients when inputs change. Smooth gain, pan and other discontinuous changes where appropriate. Preserve exact event offsets. Apply live damping to active modes. Retire inaudible tails and suppress denormals. Bound nonlinear energy and check aliasing on hard or repeated hits.
- Keep all mutable audio and player state instance-local. Define prepare, reset, suspend, resume, rate change and offline behavior. Clear every output presented by the host, including inactive buses. Test silence after deactivation, the first hit after a restart and a second instance at another rate.
- For multi-output builds document every pair, dry versus wet paths and host routing. Preserve released bus indices when adding voices. Explain any differences from the stereo mix due to summation, saturation or room routing.

Return a signal diagram, voice-state and cost inventory, dry renders and [verification results](verification.md). Use [reference fitting](reference-fitting.md) before adding profile-specific constants.
