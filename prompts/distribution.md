# Build, install and release the requested formats

Read [shared rules](shared.md). Establish the requested scope before changing any publication workflow. Deliver reproducible artifacts for named targets and an accurate path from download to the first note.

Check [Pulso's release workflow](../agents/release.md) and [current product coverage](../docs/instruments.md#builds-and-downloads). Keep the Common submodule and workflow SHA together for every instrument. Test the staged native archive when adding new inputs. Include the generated fonts for the portable editors in Chispa, Semilla and Surco.

## Source and build

- Inventory each application and plug-in variant, product identity, format, OS, architecture, minimum requirements, build toolchain and bundle name. Preserve released IDs. Give a separate multi-output product its own identity where appropriate. A standalone binary is a different deliverable from a VST3 bundle.
- Separate source, tests, build scripts, packaging, guide, original demos, approved screenshots and CI. Ignore intermediate objects, local SDKs, generated outputs, private recordings, user kits and credentials. Pin toolchains and dependency revisions, document recursive submodule setup, verify downloaded inputs and retain licenses.
- Supply a clean-checkout build and test command. Generate font atlases, shaders, meshes and other required includes from pinned inputs before compiling consumers. Test from an empty cache. Make local launchers locate their actual bundle and adjacent runtime files. Keep desktop shortcuts usable after moving or extracting a package.
- Run platform builds with the appropriate toolchain. Cross-compilation gives a binary to test. Use native runners or machines for load, signing, installation, launch and removal. State exactly what was exercised.

## Make the standalone useful

Give the app the same patch, control semantics, voice allocator and output protection as the plug-in. Own device discovery, MIDI ports, clock and recovery in the app adapter. Respect the actual device rate and buffer size. Show the current devices and an actionable message if one fails. Keep the mouse and computer keyboard available when a hardware MIDI port is absent. If connections are only detected at launch, tell the player when to reconnect and restart.

Test starting without MIDI, losing an audio device, switching rates, quitting with notes held, running from another working directory and relaunching with a saved kit. Separate per-user settings from read-only installation assets. Supply a bounded smoke mode that plays a known phrase, measures actual output, exits with a useful status and can run under dummy drivers. Test physical I/O separately before claiming it works.

## Installer contract

Ask where the DAW scans for plug-ins when the platform and format permit a choice. Show a sensible default and an explicit, writable custom location. Keep the app destination separate. Explain any fixed system-managed format paths. Provide equivalent unattended options and document what happens without a prompt.

| Example target | Interaction and checks |
| --- | --- |
| Windows | Browse page, per-user or system scope, quoted silent path with spaces, runtime libraries, uninstall entry, clean upgrade, signature status |
| Debian or Ubuntu | Interactive configuration, noninteractive default, change destination after installation, ownership of package files versus managed links, portable user-level alternative |
| macOS | Application and plug-in destinations, bundle structure, deployment target, native architecture slices, nested frameworks, signatures after final staging, notarization status and removal |

Install the complete format bundle with resources. Validate invalid, read-only and already occupied paths. Avoid silently overwriting other products. Record exactly what the installer owns. Test paths with spaces and non-ASCII characters. Change the destination, rescan, and verify old entries are handled. Uninstall with a sentinel unrelated plug-in and user preset in place. Both must survive. Test file deletion and ownership behavior only in a disposable environment.

Ship concise instructions for installation, standalone launch, host rescan, finding the instrument by name and removal. State unsigned, ad hoc signed, notarized or other actual status precisely. Do not weaken a machine's protections to obtain a passing result.

## CI and release behavior

1. Keep one canonical version and derive or verify the plug-in, standalone, package metadata, filenames and guide against it. Preserve historical comparison labels. Treat state schema and product ID as separate contracts.
2. Build and test review branches and main. Save unambiguous artifacts with platform, architecture, format and version. Distinguish intermediate build assets from end-user downloads. Publish the documentation independently with links to the correct distribution channel.
3. For a requested version bump, update sources, run checks, merge or push as authorized and report the resulting commit. For a requested public release, verify the versioned tag or the target's equivalent trigger and exact source revision. Keep credentials and publication permissions in the authorized job only.
4. Gate publication on all required platform jobs. Validate a complete, nonempty artifact inventory. Produce SHA-256 checksums over the final bytes and verify downloads. Include separate names for an installer, a portable app and a plug-in archive. State which formats each actually contains.
5. Make retries safe. Distinguish an absent release from an authentication or network error. If the release exists, preserve its notes, compare every asset name and digest first, skip identical files and add missing assets only. Stop on uncertain or conflicting digests. Test missing, partial, identical and conflicting cases without publishing.
6. Verify the public release page and download links if publication occurred. If only CI ran, link the successful run, mention any sign-in requirement and artifact expiry, and avoid advertising an untagged build as a public release.

See [Foundry's packaging decisions](../studies/foundry.md#delivery). Include [verification evidence](verification.md) and a [player guide](player-guide.md).
