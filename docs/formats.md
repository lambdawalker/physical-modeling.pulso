# Desktop and browser formats

Pulso keeps one C++ engine per instrument. VST3 and CLAP use the existing
native editor. Browser builds compile the same stereo DPF adapter to
WebAssembly, with a shared WAM 2 wrapper and a lightweight browser editor.

| Format | Delivery | Outputs |
| --- | --- | --- |
| VST3 | Existing native installers | Stereo and Multi |
| CLAP | Native installers and platform CLAP ZIPs | Stereo and Multi |
| Browser / WAM 2 | Product Pages `play/` and Web-WAM ZIP | Stereo |

The first browser edition supports touch/computer keys, hardware MIDI where
available, searchable engine controls, WAM automation and JSON presets. Click
Start instrument to unlock browser audio. Native 3D editing, imported impulse
files, Multi routing and offline/PWA caching are not exposed in this edition.

Each product's Pages workflow builds `play/index.html` and `play/index.js` for
its own checked-out source and pinned Common dependency. The former is a
standalone playground; the latter is the WAM host entry point. URLs become
available only after the updated workflow successfully deploys to Pages.

CLAP filenames and host identifiers include the exact instrument version.
Windows and macOS updates leave older versioned CLAP files available. Debian
package upgrades remove obsolete package-owned files: use the CLAP-only ZIPs
in `~/.clap` when retaining versions on Linux. Existing VST3 IDs are unchanged.

Build commands, platform destinations and limitations are documented in
[Common's CLAP guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/ec27d68c22d656b78c34bd9b44091cb41d8d22b0/docs/CLAP.md)
and [web guide](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/ec27d68c22d656b78c34bd9b44091cb41d8d22b0/docs/Web.md).
No tags or public binary releases are required to review these changes. The
existing tag workflows package the new formats when a release is requested.

See the [verification record](../studies/clap-web-2026-12-19.md) for test evidence and coordinated pull requests.
