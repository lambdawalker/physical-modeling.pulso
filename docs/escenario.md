# Escenario and the modeling lab

Escenario is an offline mixer for a Pulso performance. Each instrument starts with a short native render. Replace any part with a recording of your own playing. The page decodes audio locally, renders all active microphones and writes one WAV. It does not run a plug-in host or stream live audio between DAW tracks. Closing the page clears the layout, imports and listening scores.

## Build and listen

Use the [sibling workspace layout](workspace.md) with the seven current instrument checkouts and their pinned submodules initialized. Run `uv run tools/workspace.py check` from Pulso first. The [feature guide](roadmap.md) lists the source versions. Escenario is built separately from the suite installer. The build needs a C++20 compiler and `uv` on Linux. Run from the Pulso checkout.

```sh
uv run tools/escenario/build.py -o Escenario.html
```

Open the generated page in a recent desktop browser. The build compiles the seven engines individually in a temporary directory. Each renders MIDI at 48 kHz with two nearby strikes or strokes and a third after a gap. It checks the default, grouped and individual outputs, then verifies that repeating each take produces identical PCM. No files from your session are embedded.

1. Press **Play mix**. Select a part in the placement menu and try **Solo selection**. Add another instrument or uncheck one in Ensemble.
2. Drag a source or enter its X, Y and height in meters. The close mics move with it. Drag the floor to orbit, scroll to zoom and double-click to reset the camera.
3. Pick a mic and change its position, yaw, pitch, gain or polar pattern. Each part starts with A active and B muted. Select the second pickup and check Active to use it. The optional lobes show the shape of the sensitivity.
4. Use **Load stem** on an instrument to replace the example with a bounce. Prefer a dry mono export. Stereo and multichannel files are averaged to mono. Each file can be up to 20 seconds. The page supports ten parts. Set each start offset in seconds, or use zero for aligned stems.
5. Choose the room size and wall finish. Toggle bleed while listening to a single close mic. Bleed controls off-target instruments on close mics. The shared room and overhead pair always hear the active ensemble when enabled.

Shared stage, free placement, shared mics, bleed and room geometry start on. Ensemble resonance and pickup visualization start off. The mixer uses fractional propagation delays, distance loss, first-order mic directivity and six image sources with material-dependent reflection and high-frequency loss. Ensemble resonance uses a one-way resonator driven by the other parts. Grains and ridges can excite a drum but are never excited as autonomous gestures. These are simplified acoustic models. The room model does not solve diffraction or a diffuse late field.

## Try a two-mic comparison

The page starts with Cuero, Foundry and Semilla. Select Cuero’s A mic and use **Solo selection**. Play with **Bleed** on, then off. Leave all three parts active during the comparison. Select a shared mic instead to hear why turning Bleed off does not isolate the entire room.

Select Cuero’s B mic, turn on **Active** and compare its sound with A. **3D pickup patterns** shows where each microphone is most sensitive. To compare a real take, choose Cuero itself, load a stem and set **Start** to the same offset as your reference. **Restore** brings back the embedded take.

## Export to the DAW

The monitor is always stereo. **Export WAV** defaults to One mix with both room pickups included. Turn on Multichannel to unlock two more routes. By instrument sums A and B into one mono channel per instrument and groups the room and overhead mics into a single Stage channel. By mic preserves each active mono pickup. The channel legend shows the exact interleaved order. WAV export uses 16 bit PCM at 48 kHz with one common safety attenuation across channels. In REAPER import the file and explode the multichannel item to mono items if separate tracks are needed.

The plug-ins themselves use stereo pairs. On a Multi instance choose **Model + I/O → Outputs** and click the current route. Keep One mix to send everything to the first pair. For grouped or separate mic returns, connect the Room pair as well. Inactive buses remain silent. Previous project layouts can be recovered with By instrument. See the [plug-in pair map](instruments.md#route-the-microphones).

## Compare and listen

In Modeling lab, import a reference and choose a native example or import a simulation. A short isolated hit with minimal background noise works best. The spectrograms share a time axis and 0–12 kHz vertical scale. Each is normalized to its own peak to expose low-level tails. The measurement shows up to four separated spectral peaks and a broadband decay estimate. A reverse energy integral after the last large attack estimates the time from −5 to −25 dB and extrapolates to −60 dB. A short or noisy clip can make this unreliable. Shakes and scrapes have a duration governed by motion as well as decay.

**Suggest adjustments** compares dominant frequencies and tail length. Treat any suggested tuning or tension ratio as a starting point. Check that the peaks are the same physical mode before changing a preset. These actions never write into a plug-in. The plug-in's Inspect tab provides the live spectrum and a slow-motion mode illustration.

**Start trial** assigns the reference and simulation to randomized A/B buttons. Listen to both. Vote for a preferred take, repeat, then reveal individual choices and totals. The common target RMS is reduced if needed to preserve peak headroom. Reset or change clips to start over.

## Regression checks

Create a baseline from a known checkout. Rerun the check after an engine or voicing change using the same compiler and platform.

```sh
uv run tools/escenario/build.py --baseline my-baseline.json
uv run tools/escenario/build.py --check my-baseline.json --tolerance 1.0
node tools/escenario/test.js
```

The native render plays MIDI 60 on Foundry and Madera and 36 elsewhere. Attacks at 0, 87.5 and 500 ms use velocities 106, 70 and 106. The split checks enable B and verify energy reaches the added pairs only in By mic. Baselines measure the first stereo pair folded to mono from One mix. They do not compare every stem or the browser room simulation.

The native check compares 50 ms windows of RMS, successive-sample difference energy and peak level. The reporting floor is approximately −70 dBFS. It exits unsuccessfully when a difference exceeds tolerance or the native routes fail. A baseline path is never overwritten. The optional Node test exercises the stage routing and acoustics, a synthetic 440 Hz decay and blind level matching. Keep generated performances and personal baselines outside source control.
