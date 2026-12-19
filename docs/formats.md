# Desktop and browser formats

Pulso keeps one C++ engine per instrument. VST3 and CLAP use the existing
native editor. Browser packages include the native portable editor and Art
models compiled to WebAssembly, plus a separate AudioWorklet/WAM 2 entry point.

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

The standalone editor uses SDL browser audio, currently a main-thread
ScriptProcessor backend. The separate `wam.html` page and WAM `index.js` entry
retain AudioWorklet audio, searchable controls, automation and JSON presets;
WAM hosts do not yet embed the native canvas editor. Multi outputs and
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
[Common's CLAP guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/77e05a570cd661219eeeebcb61fe3e08d76bd5da/docs/CLAP.md)
and [web guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/77e05a570cd661219eeeebcb61fe3e08d76bd5da/docs/Web.md).
No tags or public binary releases are required to review these changes. The
existing tag workflows package the new formats when a release is requested.

See the [verification record](../studies/clap-web-2026-12-19.md) for test evidence and coordinated pull requests.

See the [browser editor verification](../studies/browser-editor-2026-12-19.md) for the native UI port.
