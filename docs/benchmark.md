# How close is each Pulso instrument to the recordings?

[Instrument map](instruments.md) · [How to fit a model](../prompts/reference-fitting.md) · [Runner](../tools/benchmark/bench.py) · [Linux host](../tools/benchmark/host.cpp) · [Compare runs](../tools/benchmark/summary.py)

**Lower is closer.** Compare an instrument to its own history. A distance of 0.26 does not mean 74% realism. These are fixed acoustic measurements of specific strokes, with no listener ratings. A different timbre, microphone or execution can all move the score.

## Open the interactive report

Open `benchmark/index.html` at the root of any instrument checkout in a browser. It works over a local file URL with its model preview, measurements and controls embedded. The report shows the latest workspace build. Once a different build has been measured, **Compare with** shows the baseline and any other compatible builds. Click a stroke, then select velocity 43, 85 or 113 to inspect its individual measurements. In Madera, switch between the verified and provisional groups. **Export CSV** includes every case and velocity in the instrument.

A successful run refreshes the HTML. To regenerate the reports from saved numbers, run `python3 Pulso/tools/benchmark/report.py` from the workspace parent. Append a product name to refresh just that report. The generator uses Python 3.11+, the sibling Art gallery PNGs and the stored JSON files. It runs offline without loading audio or plug-ins.

## Listen to a stroke

On GitHub Pages, choose a stroke and velocity in the **Listening edition**. Use **Reference** to hear the recorded hits alone, **VST3** for the measured plug-in and **Compare** for VST3 → recording → VST3 → recording. The hosted reports use a reviewed set of short MP3s bound to each measured binary. The portable public ZIP still contains only synthesized previews.

Open an instrument's `benchmark/index.html` from disk or localhost. With a matching local comparison, the report shows **Private edition** and three buttons above the audio controls. **Reference** plays the recorded takes for the selected stroke and velocity. **VST3** plays the plug-in, and **Compare** alternates the two sources twice. The selection follows the stroke and velocity. The blind test also includes the matching recording.

If the heading says **Public edition**, check the local comparison first. For Chispa, open `Chispa/benchmark/private/comparison/index.html` directly or rebuild it with `Pulso/tools/benchmark/run --listen --compare Chispa` from the workspace parent. The comparison must match the measured plug-in, protocol and validation recordings. Its playback index stays under `benchmark/private/`. Distribute the public ZIP when sharing the reports.

Choose a stroke and velocity in the collection or instrument report. **VST3** plays the three consecutive takes used for that measurement. The play icon on a table row selects and plays that stroke. When the radar shows an average, the player names the individual stroke and velocity you will hear. Choose **Extra velocities** in Cuero and Dueto to hear 57 and 99.

The **public edition** ships synthesized audio only. **Open local MP3** lets you switch between the VST3 and a file on your device. The browser forgets the file when you remove it, change the instrument, stroke, recording set or velocity, or reload the page. Nothing is uploaded. Your file does not change the scores, the blind test or exported data.

The player shortens quiet gaps between takes and preserves levels across velocities. The scores use the full uncompressed renders. **Compare with** changes the chart while the player keeps the current sound.

After measuring a new build, run the following from the workspace parent with its exact Linux VST3 still in place. Omit the product names to render all seven instruments.

```sh
Pulso/tools/benchmark/run --listen Cuero Dueto
uv run Pulso/tools/pages/scores.py
```

The [renderer](../tools/benchmark/listen.py) checks the binary digest, restores the case parameters and renders in benchmark order. It verifies the median level, peak, centroid, onset and tail against the latest report before encoding. Ordinary previews need the measured plug-in. Blind previews also need the archived earlier binary. Keep each instrument's `benchmark/audio/` with `benchmark/index.html` for offline playback. The collection site uses those same files. A new binary without matching clips hides the player until you render again.

### Share the public edition

With all seven public previews available, run this from the Pulso documentation checkout. It builds `_site/benchmark/index.html` and a portable copy in `dist/Pulso-benchmark-public.zip`. Extract the ZIP and open `index.html` to listen offline. The archive includes only the reports, their visual assets and the synthesized MP3s listed in the reviewed public data. The public ZIP and private build options are mutually exclusive.

```sh
uv run tools/pages/build.py Pulso --art ../Art --public-zip
```

### Listen to the VST3 and sample side by side

From the workspace parent, run the following with the pinned private files and the measured plug-ins available.

```sh
Pulso/tools/benchmark/run --listen --compare
(cd Pulso && uv run tools/pages/build.py Pulso --art ../Art --compare)
```

Open `Comparisons/benchmark/index.html`. The **private edition** includes all three sources in the player.

- **VST3** plays the three synthesized hits for the selected stroke and velocity.
- **Reference** plays an MP3 of the three matching recorded takes. The renderer verifies each WAV against its stored digest and checks the measurements before encoding.
- **Compare** plays **VST3 → Sample → VST3 → Sample**. It aligns the attacks of takes 1 and 2 from both sources and preserves the recorded levels. The highlighted label follows playback and seeking.

Changing the stroke or velocity keeps the source selection and stops playback. Press the same source button during playback to stop. Scoring uses all three takes per source. Use **Blind test** for the separate level-matched comparison.

The assembled MP3s live under `Comparisons/benchmark/<instrument>/audio/`. For example, `cuero/audio/reference-01-85-*.mp3` is the first Cuero stroke at velocity 85. The two digits identify the stroke in the original case list, independent of display order. Files starting with `compare-` contain both sources. Blind listening references have `-ref-` in their filenames.

The source reports live in each instrument’s ignored `benchmark/private/comparison/`. Keep the working comparison folder local. Pages uses only the approved [listening archives](../tools/pages/listening/README.md). The standard build and portable ZIP use a separate set of synthesized files.

To reproduce the hosted collection locally, run `uv run tools/pages/build.py Pulso --art ../Art --listening` and `uv run tools/pages/check.py Pulso --listening` in the documentation checkout. Instrument guide workflows use the same option on the pinned builder.

## Use the next improvements panel

Choose a stroke and velocity on the collection page. Compare with **Previous test** or **Original baseline**. **Inspect strokes** carries that comparison into the instrument report. **Blind test** opens the listening comparison at the same stroke and velocity. The **Next improvements** link on each report goes straight to the controls. Change the stroke there to update the radar and player together. **Export data** saves the supplemental JSON, including measurements for all setups. The CSV includes the original per-velocity measurements, the selected comparison distances where available and the change at each main velocity.

### Start with a specific change

1. Open **Guidance**. Read the signed difference in pitch, the time of the attack peak and the time to 90% of energy. Expand **Priorities** to rank the group by distance above the reference's own spectral and envelope spread. Choose a row to inspect the velocity with the largest mismatch.
2. Check for **Review the shared profile**. A single note and identical parameter overrides produce the same synthesized response, even when several source presets have different sounds. The table links to each of those recordings. Compare the peak frequency, sustain and gesture labels. Where the labels are confirmed and the difference repeats, try a separate profile in a future mapping.
3. Inspect **Difference map** and **Resonances** to decide which part of the sound needs work. Click a cell or use the arrow keys. Blue means the synthesized strike lacks energy in that time and frequency region. Orange means excess. An early excess suggests checking the contact. A narrow band late in the sound suggests checking the lifetime of that mode.
4. Open **Sensitivity**. Choose a radar axis or the distance column to rank the experiments. Each row comes from a real VST3 render with one physical parameter changed in host units. Negative changes improve the selected measure. Compare the three velocities, the effect on other strokes and the interval on the distance change. The most promising setting may hurt another gesture.
5. Check **Velocity**, **30 hits** and **Performance & CPU** before keeping an adjustment. Listen in an actual phrase and compare the attacks at matched level. A good isolated hit can still sound mechanical during a roll.
6. Expand the build comparison under **Guidance** to see the mean change and every individual outcome against the prior measured build. Select **Extra velocities** or **Separate session** where available to repeat the comparison on another inventory. Control recommendations use only the main takes. A positive change on a check needs review even if the main distance falls.

### Interpret the evidence

The main distance, radar and stereo readings keep their original definitions. These additional measurements help explain a result.

| Measurement | Method and limits |
|---|---|
| Profile conflict | Compare matching note and parameter setups. Subtract the larger within-recording spread from the median cross-recording gap, using 0.50 spectrum plus 0.35 envelope. Excess above 0.035 at two or more velocities flags a review. Verify the label before splitting anything. |
| Control trials | Change one of five or six relevant controls per product in each legal direction. Test each discrete scraper choice. Replay all nine main hits with a fresh instance per setting. Shared change averages every tested stroke with those overrides and that setting. |
| First experiment | Require a mean reduction greater than 0.00025 and improvements at two or more velocities. Prefer settings without other stroke regressions above 0.005, then those with a paired interval below zero. The ranking does not model interactions between controls. |
| Uncertainty | Resample the three takes independently on each side at each velocity, then recompute all nine pairs, their medians and the dynamics anchor. The 2.5th and 97.5th percentiles of 2,000 deterministic replicates form the interval. Comparisons reuse the same draw indices across builds. Three takes give a coarse estimate. Repeated source files reduce evidence. These intervals are per stroke, with no correction for multiple comparisons or selection. |
| Signed energy map | Compare median normalized stereo power in 41 auditory bands over 31 intervals. Time bins widen from 10 to 100 ms. Hide cells more than 60 dB below the joint maximum on both sides. The color scale saturates at ±30 dB. The initial outline locates the largest squared difference of square-root powers. |
| Resonance tracks | Start with the strongest peaks of the first 80 ms. Follow local maxima in 40 ms windows through 480 ms and require observations in at least two takes. Report relative strength, pitch drift and loss up to the last usable window. A weak or unmatched partial stays unpaired. |
| Expression | Sweep 16 velocities from 1 to 127 with three strikes each. Mark drops above 1 dB or centroid jumps above 0.6 octave. For each flag, repeat 24 pairs from matching initial states at the two velocities. Use the median of within-pair changes to separate a velocity issue from player variation. Separately render 30 strikes at 85 without resetting the player. Compare 10th, 50th and 90th percentiles of level, peak frequency, centroid, attack time and sustain. The main recording set still has only three takes at 85. |
| Interaction | A second hit at 18 ms is compared with the linear sum of two isolated strikes. The stop occurs 12 ms after detected onset. Compare energy 15–200 ms after it against a free strike. Two 16-hit sequences at 64 ms spacing test repeated and alternating strokes. Residual level uses 400–1,000 ms after the last onset. |
| Processor cost | A separate [timing host](../tools/benchmark/performance.cpp) checks a single strike against the scoring host, then measures processor thread CPU time inside each VST3 callback at 48 kHz and 256 frames. The table shows the median of three runs for mean and 95th-percentile load relative to one core. Compare builds on the same machine under similar load. UI, device latency and other DAW work are excluded. |

### Listen blind

Open **Blind test** after measuring and archiving two distinct compatible builds. The public test asks which synthesized take you prefer. The local comparison adds **Reference** and asks which version is closer to it. Use headphones or the same monitors throughout the test.

Play every clip to its end, then choose A, B or no preference. The order of the two builds is randomized for each stroke, velocity and inventory. The report reveals the versions after the vote. **Next stroke** skips completed trials in that group. **Export votes** saves a JSON file with the order, choices, clip names, inventory and exact build identities. A new protocol or recording inventory gets a separate tally. Votes stay in the browser where storage is available. A browser that blocks storage keeps votes only for the page session. These choices never change the numerical score.

The blind player uses the first take, aligned with 40 ms of lead-in and a common 74,000-frame duration. It matches integrated stereo energy, reserves peak headroom and checks the decoded MP3. Encoding stops if the level misses the target by more than 0.05 dB or clips. Equal energy cannot guarantee equal perceived loudness. Use the ordinary player to assess performance dynamics.

## Read the nine-axis radar

The [collection page](https://lambdawalker.github.io/physical-modeling.pulso/benchmark/) lets you select an instrument and velocity. Individual instrument reports also offer a stroke selector and, where available, extra velocities or an independent session. The first view averages the selected reference group. Each axis shows a gap, with an exact match at the center. Select a point or row to read its definition. The largest gap is highlighted initially.

The teal line follows the current VST. The dashed line and hollow circles show the same selection from the baseline or the chosen earlier build. When those measurements are unavailable, the comparison is the full group average across all velocities. The legend identifies the comparison and flags identical profiles. The recordings define the center of the plot.

Point colors use the normalized gap on each axis. Green covers 0–10%, blue covers gaps above 10% and below 20%, amber covers 20–35%, and red covers gaps above 35%. A gap of 0.25 is 25% of that axis’s scale. For example, on resonance loss this means a 15 dB difference. Colors stay fixed when the plot rescales.

Missing peaks leave an open shape. Four linear rings end at the next quarter unit that contains both shapes. Switch on **Fixed scale** for a constant 0–1 range.

The radar keeps all nine measurements separate. The three-part distance and the 0.13 check continue to use the main recordings and their original weights. A large gap on one spoke can still occur on a stroke that meets this check. The numeric table below the chart gives further context in Hz and dB.

The [analysis code](../tools/benchmark/acoustics.py) uses the original onset alignment and stereo channel powers. For each velocity, shape comparisons use the median of nine cross-pairs. The group average gives each stroke and velocity equal weight.

| Reading | How to interpret it |
|---|---|
| Spectrum and envelope | The same two Hellinger distances used in the three-part score. |
| Velocity response | For each softer velocity, measure the absolute level mismatch relative to the loudest strike, divide by 18 dB, cap at one and average. This axis describes the full velocity curve even in single-velocity view. The scalar score also includes the zero-error loudest anchor. |
| Time and frequency | Hellinger distance between energy maps on triangular bands spaced one ERB-rate unit apart, from 45 Hz to 18 kHz. A 2,048-sample Hann window advances every 10 ms. This can detect a partial that rings too early. |
| Attack | A separate map of the first 20 ms uses a 4 ms window and 1 ms hop. Attack peak gives the midpoint of the strongest 1 ms interval. |
| Auditory bands | The same long map with relative power below −60 dB removed and the remainder raised to 0.3 before normalization. This emphasizes quieter details. Treat it as a hearing-inspired proxy. Listening tests are still needed. |
| Peak frequency and loss | Up to three strong peaks at least 40 Hz apart in the first 80 ms, matched in both directions by nearest frequency and weighted by power. Each peak's loss compares 0–40 with 80–120 ms at its own frequency, with a 60 dB floor. The radar uses the absolute frequency difference divided by the higher frequency for each matched pair. The loss mismatch is scaled to 60 dB and capped at one. The strongest peak is listed separately. Noise, very short hits and beating can make the peaks unreliable. |
| Hit variation | Compare the median time-frequency distance between the three takes within each source. A small gap means similar amounts of variation. Repeated sampler layers can lower the reference spread. |
| Stereo | Right versus left power in dB, side energy as a percentage of total mid/side energy and zero-lag channel correlation. A centered mono signal gives 0 dB, 0% side and +1 correlation. Panning alone can add side energy. Original microphone positions are unknown. Never infer distance or angle from these values alone. |

Protocol 3 starts a new series from the current builds. The report and CSV include the nine normalized errors per stroke and velocity. The dataset column identifies main, extra and separate recordings. The analysis fingerprint and validation checksums protect comparisons across runs. When local run files are absent, the saved HTML supplies the latest published measurement.

### Extra velocities and separate sessions

Cuero and Dueto have a second locked inventory in `benchmark/check.json`. It covers the same preset and stroke assignments at velocities 57 and 99 with three takes each. The runner starts a separate processor per case to keep the main sequence identical. Use `--fetch` to restore missing extra WAVs from the same service. These velocities were reserved during this revision. Earlier calibrations used material from the same sampler and may have used the same samples. They test interpolation within the collection.

For independent validation, obtain another recording session with known strokes, velocities and matching instruments. Before fitting, put the full set in `benchmark/private/session/`, using the main inventory filenames, velocities, timing and format. Use separate stereo 48 kHz, 24-bit PCM WAVs of two seconds each with the strike at 100 ms. The next run checks every file, rejects exact reuse across collections, saves `session.json` checksums and exposes **Separate session**. Session recordings are local only. A checksum cannot certify independence, so keep the recording provenance and exclusions with the private audio. Never tune against a reserved session. Comparing builds requires identical validation inventories.

## Fixed protocol 3 baseline

See the [seven-instrument tuning study](../studies/benchmark-2026-12-29.md) for the latest measured changes against the preceding builds. The table below preserves the starting point of the series.

The 80 cases cover 720 isolated stereo recordings. Each case fixes a service preset, source MIDI number, plug-in MIDI number and profile. Nine recordings cover three velocities and three takes per case. The VST3 plays the same velocities three times each. Open the report under each sibling checkout for the individual strokes, including which note and gesture to investigate first.

| Instrument | Cases | Service labels | Distance ↓ | Spectrum ↓ | Envelope ↓ | Dynamics error ↓ | Largest mismatch in this group |
|---|---:|---|---:|---:|---:|---:|---|
| `Chispa/benchmark/README.md` | 6 | Verified | 0.26008 | 0.399 | 0.141 | 1.38 dB | timbales-set-2, Timbale high open |
| `Cuero/benchmark/README.md` | 18 | Verified | 0.07964 | 0.093 | 0.081 | 0.60 dB | conga-set-3, Conga mute |
| `Dueto/benchmark/README.md` | 4 | Verified | 0.07635 | 0.114 | 0.048 | 0.32 dB | bongos-set-1, Bongo high open |
| `Madera/benchmark/README.md` | 4 | Verified | 0.54683 | 0.886 | 0.200 | 4.04 dB | bongos-set-2, Clave |
| `Madera/benchmark/README.md` | 8 | Provisional | 0.55776 | 0.922 | 0.220 | 2.35 dB | hand-percussions-set-2, Clave 2 |
| `Foundry/benchmark/README.md` | 16 | Provisional | 0.25708 | 0.288 | 0.266 | 2.41 dB | timbales-set-3, Mambo bell |
| `Semilla/benchmark/README.md` | 18 | Provisional | 0.30149 | 0.271 | 0.433 | 1.71 dB | hand-percussions-set-2, Maracas 2 |
| `Surco/benchmark/README.md` | 6 | Provisional | 0.39859 | 0.313 | 0.674 | 0.75 dB | hand-percussions-set-3, Guiro 3 |

Verified means the service's verified articulation field identifies the source sound. Even a verified clave recording does not establish the wood species. Provisional means the index identifies the instrument but the stroke or product match is inferred. Compare these groups separately. Across families, a wooden click, a pitched drum and a grain cloud each have a different amount of natural variation.

## Run after a sound change

Use a Linux x86-64 workspace with the documentation checkout named Pulso next to the product folders. Initialize the products’ pinned submodules first. The run command uses uv, Python 3.11 or newer and a C++20 compiler. It resolves the compiler in the local Foundry toolchain when the system lacks one. Set CXX to override it. Alternatively use Python directly with NumPy 2.5.5 installed. Use only trusted plug-ins. Only the named stereo bundles in each product's bin folder are loaded. A full run uses about 469 MiB for private references. Keep these caches on a local filesystem.

Start from the workspace parent. Load your usual Pulso build environment before calling make. The summary only needs Python. The last command identifies individual regressions even if an improvement elsewhere offsets them.

```bash
cd ~/music/Pulso
python3 Pulso/tools/benchmark/summary.py
make -C Cuero/Source -j4 vst3
Pulso/tools/benchmark/run Cuero
python3 Pulso/tools/benchmark/summary.py Cuero --fail-on-regression
```

For the complete benchmark, build each product first. Run the following from the workspace parent. Add one or more instrument names to the first command to refresh a subset. Use the comparison site command after preparing all seven private comparisons.

```bash
Pulso/tools/benchmark/run --full --jobs 3 --compare
uv run Pulso/tools/pages/scores.py
(cd Pulso && uv run tools/pages/build.py Pulso --art ../Art)
(cd Pulso && uv run tools/pages/build.py Pulso --art ../Art --compare)
```

| Command option | Result |
|---|---|
| No option | Measure the main score, acoustic readings, radar and available additional inventories. |
| `--lab` | Also run the [supplemental measurements](../tools/benchmark/lab.py) and archive the VST3 locally. |
| `--lab-only` | Add diagnostics to a matching existing report without redoing the main score. |
| `--full` | Score, run diagnostics and render public synthetic previews. Append `--compare` for private recorded comparisons. |
| `--jobs N` | Run up to N diagnostic setups concurrently. Use one job on a quiet system for repeatable CPU comparisons. |
| `--listen` | Render previews for the current measured binary. Use as the first option and add `--compare` for the private version. |

The [lab](../tools/benchmark/lab.py) groups identical host settings and notes so each physical setup needs one velocity sweep and one set of control renders. It verifies replay against the original measurement, and compares the latest compatible distinct archived binary where available. The report selects this earlier build when it has compatible radar data. You can still choose the fixed baseline or any saved build in **Compare with**. Changes to that selector leave the paired intervals, CPU comparison and blind trial tied to the displayed previous test.

The runner and clip renderer select the stereo bundle matching each instrument’s `VERSION`, for example `Cuero/bin/Cuero-2.0.0.vst3`. An explicit `--bin-dir` also accepts an unversioned historical bundle.

Omit the instrument names to run all seven already-built VST3s. A build must be fresh for the recorded Git revision to describe its sound. Each run records the actual binary SHA-256, revision, time, profile ranges and source edit flag. Rebuild before retesting edits. The default score compares the most recent local checkout run to the first baseline. Inspect individual rows even if the mean improves. These commands also work offline once the references are cached.

```bash
python3 Pulso/tools/benchmark/summary.py --history
python3 Pulso/tools/benchmark/summary.py Cuero --against Cuero/benchmark/baseline.json
uv run Pulso/tools/benchmark/summary.py --per-velocity --tolerance 0.002 --fail-on-regression
```

By default a stroke change greater than 0.005 flags a regression. Negative deltas indicate improvement. Add `--per-velocity` to apply the tolerance to each main velocity as well as the stroke average. This catches an attack that improves on light taps and gets worse on hard hits. The tolerance is a review threshold, with no claim of perceptual significance. Use the tolerance appropriate to your project. A regression returns status 1 with the flag, including provisional cases. Invalid inputs return an error separately. For another build pass one product with `--bin-dir` pointing to the directory containing its bundle and `--revision` naming a local commit. These external reports stay in history without taking over as the current workspace build.

To check an absolute target across the saved HTML reports, run
`uv run Pulso/tools/benchmark/limit.py Cuero Dueto --limit 0.13`
from the workspace parent. The check requires complete velocity coverage
for every verified stroke and fails if any stroke mean or individual
velocity exceeds the limit. It works offline. Run the benchmark first
to test a new binary.

### Recover recordings on a new machine

Set `PULSO_RECORDINGS_URL` using a private environment variable or a hidden prompt on a trusted network. The path includes the service credential. Use a protected connection if going beyond that network. The runner requests indexed WAVs through the MCP read tool. The following uses Bash.

```bash
read -rsp 'Pulso recordings MCP URL ' PULSO_RECORDINGS_URL
export PULSO_RECORDINGS_URL
Pulso/tools/benchmark/run --fetch
unset PULSO_RECORDINGS_URL
```

Each product stores the following under `benchmark/`.

| File | Purpose |
|---|---|
| `cases.json` | Frozen note map, profile automation in plain host units, MIDI schedule and evidence labels |
| `references.json` | SHA-256 of each original WAV. Changed data stops the run. |
| `private/` | Original private 24-bit WAV files. Ignored by Git. |
| `baseline.json`, `README.md` | Fixed first measurements and player-readable comparison |
| `runs/` | Local timestamped JSON and Markdown per build. Ignored by Git. Use a saved JSON for `--against`. |
| `runs/lab/` | Local timestamped diagnostics associated with a protocol, binary and validation inventory. |
| `private/builds/` | Local VST3 processors named by SHA-256. The runner checks the digest before replay. Keep only trusted local builds. |
| `audio/` | Current synthetic previews and blind pairs with a manifest. Keep private comparisons under `private/comparison/`. |
| `previous-*.json` | Selected earlier measurements for a documented change |

Keep the manifests and numerical baselines with the instrument. Share the numerical reports and synthetic previews. Keep WAV inputs, unreviewed comparison clips, service responses and access tokens private. For a deliberately new series, archive the entire previous benchmark directory outside the checkout, provide a reviewed case map in a new folder with the same ignore rules and run `--fetch --initialize`. Initialization only creates missing baselines. The protocol fingerprints the scoring code, native host, case map and reference hashes. Changed protocols or changed profile ranges stop comparison. Pin the old tool revision to reproduce a historical protocol.

## Validate the tools

From the workspace parent, run `uv run --with numpy==2.5.5 python Pulso/tools/benchmark/check.py`. The checks cover gain invariance, onset alignment, channel cancellation, spectral changes, envelope stretch, velocity response, missing energy, drift in a single reference file, incompatible protocols and an individual regression hidden by a matching average. They also exercise signed maps, peak tracking, paired intervals, shared control effects, CPU units, audio matching and isolation of private media. The Pages browser checks exercise the controls, charts, audio and offline voting.

## How to read a result

1. Start a fresh processor for each case, use the factory stereo mix with the indicated profile overrides, then render in order at velocities 43, 85 and 113 with three repetitions each. The host sends MIDI on channel 1 at 100 ms and releases it at 350 ms. It renders at 48 kHz in blocks of up to 256 frames and lets the model settle for a second before each two-second capture. The source is the service's stereo 24-bit WAV. Room coloration, mic position, velocity curves and gesture timing can all influence the comparison.
2. Reject silence, invalid samples, substantial pre-hit energy and late onsets. Align both sides on the first 1 ms window above −30 dB relative to the peak window after MIDI onset. Keep onset offset separately and measure 1.5 s from that point. The JSON preserves peak amplitude, level, onset, spectral centroid and time to 90% of energy. The last measure describes the concentration of energy and is unrelated to an RT60 estimate.
3. Spectrum uses stereo power between 45 Hz and 18 kHz with 2,048-sample Hann windows, 512-sample hops and triangular weighting onto a logarithmic grid. Envelope uses 5 ms stereo energy bins. Each distribution sums to one. Hellinger distance on these distributions goes from zero for identical shapes to one for disjoint energy. The method tolerates gain and stereo phase changes. The spectral grid interpolates FFT bins and cannot resolve individual modes below the FFT’s resolution.
4. Take the median of all nine VST-to-reference pairings for each shape at each velocity. Report the median of the three reference-to-reference distances as a variability guide. A high spread makes small score changes harder to interpret. Repeated sampler takes can share the same underlying audio. A checksum counts distinct files, not independent performances.
5. Compute each velocity's level difference from 113 in dB on each side. Take the absolute discrepancy between the two curves. The distance is **50% spectral shape, 35% envelope shape, 15% dynamics** with the dB term divided by 18 and capped at one. Each velocity and each case count equally within a subset. This weighting is a design choice. Keep the components visible, especially for provisional strokes. Distance is a dimensionless error, not a listening-test percentage.

## Where more recordings would help

The seven initial comparisons all have service material. For a more decisive benchmark, identify or record isolated single strokes with the hand, contact point, velocity and direction marked. Record the same gesture at several strengths and repeat each three times. A clean, dry stereo capture at 48 kHz with 100 ms of lead-in and at least 1.5 seconds of decay will match this protocol.

- **Madera** needs the exact stick or block, strike point and support grip. The spectrum is far from the current default even where the source identifies a clave. Check the body match before changing the engine.
- **Surco** needs direction, path length, speed and scraper type. This has the widest envelope discrepancy.
- **Semilla** needs labelled push, return, accent and sweep examples. Cabasa, caxixi, egg and tube profiles also need isolated clips.
- **Foundry** needs marked mouth, body and muted strikes for each bell, ideally with held and mounted pairs.
- **Chispa and Dueto** need labelled rims, slaps, shell and muted strokes for wider coverage. **Cuero** would benefit from confirmed slap, bass, heel and tip strokes.

The unverified MIDI positions in the folders are hypotheses. Save any confirmed corrections in a new protocol before treating them as evidence of a sound change.
