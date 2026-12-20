# Desktop and browser formats

Pulso keeps one C++ engine per instrument. VST3 and CLAP use the existing
native editor. Browser packages include the native portable editor and Art
models compiled to WebAssembly, an experimental HTML/WebGL view, and shared AudioWorklet/WAM 2 audio.

| Format | Delivery | Outputs |
| --- | --- | --- |
| VST3 | Existing native installers | Stereo and Multi |
| CLAP | Native installers and platform CLAP ZIPs | Stereo and Multi |
| Browser / WAM 2 | Product Pages `play/` and Web-WAM ZIP | Stereo |

The browser page opens the full native editor: procedural 3D models, surface
picking, camera navigation, piano, knobs, profiles and secondary panels. Click
Start instrument to unlock audio. Hardware MIDI requires browser support; WAV
impulse import and browser-local saved kits are available. MIDI exports download
as files. On narrow screens the editor scrolls horizontally.

Use **View → HTML + WebGL (preview)** to compare the responsive HTML controls
and GPU rendering with **Native UI**. Both views retain the same AudioWorklet
and sound parameters when switching. Direct links accept `?view=native` and
`?view=html`. The earlier plain HTML editor remains at `wam.html`. The repaired
native UI no longer uses SDL/ScriptProcessor audio on the rendering thread.

The HTML preview exposes searchable sound parameters and a piano; native profile
pickers, pattern editing and the kit Library remain in Native UI. WebGL 2 falls
back to WebGL 1; loss of graphics leaves the HTML piano playable. WAM hosts
continue to load `index.js` and its plain HTML `createGui()`. Multi outputs and
offline/PWA installation remain outside the browser edition.

Each product's Pages workflow builds `play/index.html` and `play/index.js` for
its own checked-out source and pinned Common dependency. The former is a
standalone playground; the latter is the WAM host entry point. URLs become
available only after the updated workflow successfully deploys to Pages.

CLAP filenames and host identifiers include the exact instrument version.
Windows and macOS updates leave older versioned CLAP files available. Debian
package upgrades remove obsolete package-owned files: use the CLAP-only ZIPs
in `~/.clap` when retaining versions on Linux. Existing VST3 IDs are unchanged.

Build commands, platform destinations and limitations are documented in
[Common's CLAP guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/2246061788aaeb04bc63e036a5150e2f8b352e85/docs/CLAP.md)
and [web guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/2246061788aaeb04bc63e036a5150e2f8b352e85/docs/Web.md).
No tags or public binary releases are required to review these changes. The
existing tag workflows package the new formats when a release is requested.

See the [verification record](../studies/clap-web-2026-12-19.md) for test evidence and coordinated pull requests.

See the [browser editor verification](../studies/browser-editor-2026-12-19.md) for the native UI port.

See the [audio fix and HTML/WebGL comparison](../studies/browser-audio-html-webgl-2026-12-19.md) for the follow-up and review links.
