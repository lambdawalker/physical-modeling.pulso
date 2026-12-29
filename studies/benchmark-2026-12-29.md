# What changed in the seven Pulso instruments on 29 December 2026?

[Benchmark guide](../docs/benchmark.md) · [How to fit a model](../prompts/reference-fitting.md)

The test compares the Linux stereo VST3 for each instrument with its last measured build before this round of tuning. The same recordings, parameters, note assignments, velocity layers and scoring code are used on both sides. **Lower distance means a closer measured match.** Keep the two Madera groups separate because their labels have different evidence.

| Instrument | Source before → after | Reference labels | Strokes | Before | After | Paired intervals below zero |
|---|---|---|---:|---:|---:|---:|
| Chispa | `ad1e4cc7` → `0e6d4e59` | Verified | 6 | 0.219229 | 0.205033 | 5 |
| Cuero | `ffc97ff4` → `4c18cfe6` | Verified | 18 | 0.069699 | 0.068130 | 4 |
| Dueto | `2c2e26a4` → `3e336517` | Verified | 4 | 0.058014 | 0.052421 | 1 |
| Foundry | `12474159` → `afae43ac` | Provisional | 16 | 0.231680 | 0.160208 | 15 |
| Madera | `4d6635d1` → `bac43d05` | Verified | 4 | 0.379749 | 0.275590 | 4 |
| Madera | `4d6635d1` → `bac43d05` | Provisional | 8 | 0.444760 | 0.358527 | 7 |
| Semilla | `bb60b37f` → `9255c897` | Provisional | 18 | 0.253945 | 0.242135 | 13 |
| Surco | `2b745ba3` → `48e08c0b` | Provisional | 6 | 0.327460 | 0.279963 | 5 |

All 80 stroke means fell. For 54 strokes the 95% paired interval for the change was entirely below zero. The other 26 intervals included zero. Each interval comes from 2,000 paired resamples of three takes per velocity, with no correction for selecting settings or comparing multiple strokes. These are estimates of sensitivity to the recorded takes. They cannot establish listener preference or generalization to other performers.

At velocities 43, 85 and 113, 240 of 240 individual distances fell. The smallest reduction was 0.000043. Some changes are far smaller than the spread of the recorded takes. The score combines spectral shape (50%), envelope shape (35%) and level response (15%). The other diagnostics remain separate.

## What to listen for

| Instrument | Change in the model | Where to listen next |
|---|---|---|
| Chispa | Adjusted head tuning, decay, second resonance, air port and stick transfer on the large pair. | Compare the high open tone on the second set with the other high timbales. The recordings differ more than the single setup can explain. |
| Cuero | Adjusted the shape, duration, damping and release of palm contact. A stop now preserves pressure on an already muted head. | Alternate muted and open tumba hits at medium strength. Listen for the hand leaving the head, then check the muted conga in set 3. |
| Dueto | Adjusted the head contact and upper modes, with a small correction to the low drum's level. | Compare the attack on the high bongo of set 1. The envelope matched better, while mean attack error rose slightly. |
| Foundry | Rebalanced mouth and wall modes, early energy loss and velocity response across eight bell profiles. Repaired the default choke. | Try the set 3 mambo bell. The sound is closer, but the exact strike point still needs confirmation. |
| Madera | Rebalanced the second bending plane, air cavity and striking rod in solid, bored, wooden and polymer instruments. | Compare the three block recordings before changing a shared port. The first needs a different sound from the other two. |
| Semilla | Changed how the moving beads settle and compress against the shell during a shake, accent or sweep. | Compare the start and end of a large maraca stroke. The level and timing improved, while the strongest peak frequencies diverged more. |
| Surco | Made scraper speed affect loading, flex and release on six profiles. | Compare the initial scrape with the sound after motion stops. The envelope improved more than the spectrum. Strike-to-strike variation still needs attention. |

The profiles use physical coefficients. The commercial reference audio stays private and is never loaded by an instrument. No MIDI notes, plug-in identities or parameter indices changed.

## Two extra velocities

The same source provided additional takes at 57 and 99 for two instruments. This check uses the upper velocity of that pair as its level anchor. Compare the two columns within the row. The numbers are on a different basis from the three-velocity test above.

| Instrument | Before | After | Stroke means closer | Largest signed change |
|---|---:|---:|---:|---:|
| Cuero | 0.155481 | 0.155000 | 12 of 18 | +0.001986 |
| Dueto | 0.103551 | 0.098268 | 4 of 4 | -0.000158 |

These strokes moved farther away at the extra velocities. The last column gives the 95% paired interval for that change.

| Instrument and set | Stroke | Change | Paired interval |
|---|---|---:|---:|
| Cuero · Set 1 | Tumba mute | +0.000575 | +0.000200 to +0.000730 |
| Cuero · Set 2 | Tumba open | +0.001986 | -0.000710 to +0.002870 |
| Cuero · Set 2 | Quinto mute | +0.000416 | -0.000030 to +0.001020 |
| Cuero · Set 3 | Tumba mute | +0.001609 | -0.001000 to +0.003050 |
| Cuero · Set 3 | Conga mute | +0.000026 | -0.000400 to +0.000200 |
| Cuero · Set 3 | Quinto mute | +0.001292 | +0.000350 to +0.001480 |

The extra checks informed which changes to keep in Cuero. In particular, a stronger contact adjustment that fit the three primary velocities hurt the intervening response. Treat these takes as development checks. An independent recording session is still needed.

## Repeated playing and processor load

The reports contain 912 control comparisons across 59 unique note and parameter combinations. Guidance suggests a first experiment on 60 strokes. The other strokes have no single tested change meeting the selection criteria. The shared-profile check identified 29 pairs of reference sounds to review across Chispa (5), Madera (15) and Semilla (9). A pair indicates conflicting evidence about one setup. Confirm the instrument and gesture before creating new presets.

The 16-step sweeps flagged 10 level drops and 17 large brightness changes. At each flagged transition the test replayed 24 pairs with matching initial states. Of 600 pairs, 0 were quieter at the higher velocity and 0 crossed the brightness threshold. The original three-hit sweeps include performance variation. Check the paired result before smoothing a velocity curve.

CPU figures are percentages of a single core at 48 kHz in blocks of 256 samples. The mean gives equal weight to each tested setup. The last column is the highest 95th percentile across those setups. Each number uses three timing passes on the same Linux workstation. Other work ran concurrently. These observations are useful for finding outliers and exclude graphics, host and audio device overhead.

| Instrument | Setups | Mean during rolls | Highest setup p95 |
|---|---:|---:|---:|
| Chispa | 2 | 5.17% | 7.70% |
| Cuero | 18 | 3.83% | 6.81% |
| Dueto | 4 | 3.16% | 8.00% |
| Foundry | 16 | 7.05% | 12.04% |
| Madera | 4 | 7.09% | 10.53% |
| Semilla | 9 | 3.26% | 6.56% |
| Surco | 6 | 4.51% | 7.12% |

## Reproduce and listen

Follow the [run instructions](../docs/benchmark.md#run-after-a-sound-change). For an exact historical comparison keep both archived binaries, the matching run records and the pinned private WAVs. The report stores the full build digests and source revisions. **Compare with** also offers the original baseline.

Open **Next improvements → Blind test** in an instrument report. The public version compares the two synthesized sounds. The local comparison in `Comparisons/benchmark/index.html` includes the recorded anchor. Pick a stroke, choose **Inspect strokes**, play the three matched takes and vote before revealing the builds. No listener ratings were used for the figures above.
