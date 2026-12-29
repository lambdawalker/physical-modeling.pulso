# Turn recordings into testable profiles

Use with [shared rules](shared.md). The goal is a playable model that behaves like the reference across gestures. Keep source audio local unless its distribution is explicitly in scope and permitted. The product should run from fitted parameters alone when physical synthesis is requested.

Use the [Pulso measurement examples](../agents/sound.md#fit-evidence-in-stages). A conga fit should track the open tone and muted decay separately. A cowbell fit should compare multiple prominent partials and mouth-to-body balance. Keep the instrument's immutable profile ID when changing fitted values and report any change in saved sound.

## Prepare the comparison

1. Inventory each source with a stable ID, local checksum, model label and confidence, recording context, original sample rate and channel layout. Inspect picture and audio together for implements, mount and contact location. Preserve channel choice and onset alignment. Avoid summing channels with destructive phase cancellation.
2. Identify candidate transients using a short energy rise or spectral flux. Audition and inspect each window. Reject speech, clipped attacks, drum masking, mislabeled bells and overlapping tails when they obscure the target. Keep rejected IDs and reasons. A recording can support an open hit while leaving a tap uncertain.
3. Group by instrument, technique, force, zone and support. Assign fitting and comparison strikes **before** estimating coefficients. Prefer independent sessions when available. Mark hits taken from the same compressed demo as such. A gesture with one example can inform a provisional fit, with no independent score for that gesture.
4. Save the baseline engine revision, model parameters, event list, rate, velocity, mic setup, variation seed and gain. Disable room, bleed, effects and variation when isolating the body. Render matched gestures. Align all windows to the same onset convention and keep the tail until it reaches the noise floor or the next event.

## Inspect the benchmark before fitting

Use the [diagnostic views](../docs/benchmark.md#use-the-next-improvements-panel) to identify the dominant time and frequency region, then inspect individual modes. Check for references sharing a note and profile with very different spectra or tails. Keep the current mapping frozen during the comparison. Record a proposed split separately if the evidence supports it.

Use changes from one-control trials to propose a mechanism. Evaluate the change on nearby articulations and keep a change log for rejected approaches. Never include additional sessions in the fit. Distinguish extra velocities used for model selection from an independent test.

## Fit and listen

- Compare attack, early ring and late ring separately. Track recurring narrow peaks, near pairs, band balance and amplitude envelopes across multiple window lengths. Identify the mode used as tuning reference. The loudest partial can be several times higher.
- Fit modal frequency and sustained loss from repeated observations. For an isolated mode with amplitude-envelope slope `s` dB/s below zero, `T60 ≈ −60/s`. Reject estimates dominated by beating, noise floor, reflections or automatic gain. Estimate early excess loss separately when needed.
- Share the vibrating body across stroke types. Fit separate excitation weights for each contact region, then velocity, hardness and position response. Magnitude spectra alone leave phase and polarity ambiguous. Treat chosen signed weights as model parameters. Use [audio engine](audio-engine.md) for residual transients, support and live damping.
- Check for double application of geometry, material, mount and mic color. Make factory fits, creative overrides and user imports explicit. Restore factory behavior when the import is disabled. Keep a known-good model when an import is malformed.
- Listen at matched loudness to distinguish tone from gain. Also compare the natural level difference between gestures. For a mouth/body pair, match one anchor strike per version and carry its gain over to the other. Independently normalizing every hit would hide the performance balance.
- Test transitions and a phrase in a mix. Match the player's physical behavior before compensating for a particular camera or room. A poor result on one gesture deserves its own explanation even if the global score improves.

## Report a repeatable result

Record exact source IDs, accepted offsets, rejected takes, split, analysis versions, code revision, preprocessing and parameters. Provide the rendering and scoring commands. Include sample count, per-gesture values and outliers alongside any aggregate. Keep the previous named profile and the best match from an older library as **different** baselines.

Use several indicators. Report absolute dominant-peak error in Hz, time-window RMS ratios in dB, onset timing, tail loss and optionally normalized spectral similarity. For cosine similarity state window shape, lengths, frequency limits, binning, smoothing, normalization and how silent windows are excluded. A similarity of 0.86 is a feature comparison. It supplies no percentage of perceived realism.

Publish a small synthetic audition file with an index. Keep any recorded-versus-rendered A/B file in a private, ignored location. Explain what remains estimated and where to listen for differences. See [Foundry's 40-hit comparison](../studies/foundry.md#calibration) and the [verification record](../templates/verification-record.md).
