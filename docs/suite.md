# Install or update Pulso Suite

[Downloads](https://github.com/lambdawalker/physical-modeling.pulso/releases) · [Instrument guide](instruments.md) · [Build workflow](../.github/workflows/release-suite.yml)

Download **one installer for your system**. Every suite release lists the exact instrument versions it carries. You can copy the installer to an offline studio computer. No account, background updater or network access is needed during installation.

1. Save your project and quit the DAW and standalone instruments. Open the new suite installer. On a clean machine every included instrument is selected.
2. Review the installed and available versions. Pick a writable VST3 folder scanned by your DAW for new instruments. Existing installations keep their recorded destinations. Deselect an instrument to skip it on this and future runs. Select it again to resume updates.
3. Install, reopen your DAW and rescan VST3 plug-ins. Search for **Cuero** for stereo or **Cuero Multi** for separate outputs. Play MIDI 36 for an open tone, then 45 to stop it. See the [instrument map](instruments.md) for the other first notes.

Pulso updates only selected instruments. It can repair missing binaries at the same version and skips newer versions even during repair. A later suite can add new instruments by default. Deselecting an installed instrument leaves its files on disk. Personal presets and project files stay outside that installation.

## Use two versions in one project

Starting with **Foundry 4.0.0**, **Cuero 2.0.0**, **Madera 1.4.0** and **Dueto, Chispa, Semilla and Surco 1.3.0**, every instrument release gets its own VST3 class IDs and filenames for stereo and Multi. The suite version is independent. Repackaging the same instrument in a new suite keeps its IDs.

1. Close the DAW and install the update in the same VST3 folder. **Keep the previous plug-ins** (the default). The standalone app updates in place.
2. Rescan the folder in your DAW. An older track can still use **Cuero** while you add **Cuero 2.0.0** or **Cuero Multi 2.0.0** to another track. Save a copy of the project before swapping plug-ins.
3. Open the saved project again to check both tracks. Keep each version the project references. If you remove one, the DAW may report a missing plug-in until you restore the matching build.

The suite and individual installers offer to remove the immediately previous stereo and Multi pair when upgrading to a versioned release. This is optional for each update. Other retained editions stay in place. On Linux, leave **Keep the previous VST3 plug-ins** enabled. On Windows and macOS, leave removal unchecked or answer **No**. A previous unversioned pair can coexist with versioned releases. All builds before those starting versions shared IDs within each variant and still update in place.

## Check which features are installed

Compare the instrument versions in the release notes or `pulso-suite.json` with the [feature guide](roadmap.md). The suite number identifies an installer edition. It does not set the version of every plug-in. If a newer build adds microphone outputs, rescan the Multi bundle in the host. It starts in **One mix**. [Choose a split route](instruments.md#route-the-microphones) before recording stems. [Escenario and the modeling lab](escenario.md) run separately from the installed instruments.

## Windows x64

Run the unsigned `Windows-x64-Setup.exe` from the suite release. It uses Windows .NET Framework 4.8 and runs under your account. The default VST3 destination is `%LOCALAPPDATA%\Programs\Common\VST3`. Start the apps from the Start menu. Remove instruments individually through **Settings → Apps → Installed apps**.

The suite recognizes previous individual installers through their per-user uninstall records. It will stop if a new instrument would overwrite an unregistered bundle. For manually copied VST3 files, first identify their versions and back them up outside the scan path. Avoid duplicate copies in different scan paths.

## macOS 11 or later

Mount the universal disk image and open **Install Pulso**. The app and bundles are ad hoc signed and unnotarized. The default VST3 destination is `~/Library/Audio/Plug-Ins/VST3`. Apps go to `~/Applications`. If you previously chose a custom folder in an individual installer, point Pulso there on the first run. Earlier individual installers did not record the folder. The suite remembers it per instrument.

To remove one release, move only its matching pair, for example `Cuero-2.0.0.vst3` and `CueroMulti-2.0.0.vst3`, to the Trash. The unversioned pair uses `Cuero.vst3` and `CueroMulti.vst3`. Remove `Cuero.app` from your Applications folder separately if you no longer use the standalone app.

## Debian and Ubuntu amd64

Use the terminal installer with system Python 3.10 or later, apt, dpkg and debconf. The target machine needs the usual audio and desktop runtime libraries already installed, including ALSA, X11, XCB, Xext, Xrandr and Cairo. The installer does not fetch system packages. In a folder with a single downloaded suite, preview the changes, then install.

```bash
/usr/bin/python3 -I Pulso-*-Linux-amd64.pyz --dry-run
sudo /usr/bin/python3 -I Pulso-*-Linux-amd64.pyz
```

The packages default to `/usr/lib/vst3` and register standalone apps in the desktop menu. Each package owns its VST3 links. Run `sudo dpkg-reconfigure cuero-congas` to move Cuero's links, or `sudo apt remove cuero-congas` to remove it. The [catalog](../installer/catalog.json) lists all package names.

## Unattended setup and repair

All three installers recognize the following arguments. On macOS, invoke the mounted app's `Contents/MacOS/Setup` executable. On Windows wait for the setup process to exit. On Linux append the options to the Python command above.

| Option | Effect |
| --- | --- |
| `--yes` | Apply defaults and remembered choices without prompting. A nonzero exit status indicates failure. |
| `--vst3-dir "absolute path"` | Choose the VST3 destination for new instruments. |
| `--only Foundry,Cuero` | Select exactly these included instruments and remember exclusions. Names are case sensitive. |
| `--repair` | Reinstall selected matching versions, including damaged files still present. |
| `--remove-previous` | Remove the immediately previous VST3 pair for selected upgrades to versioned releases. Using `--yes` alone keeps it. |

The suite applies individual packages in sequence. If an install fails, resolve the reported conflict or locked file and run it again. Completed instruments are detected on the next run. Use the individual package manager or uninstaller for removal.

## How a suite is released

Run [`uv run tools/release_vsts.py --apply`](dependencies.md#release-all-vsts) to release the seven instruments and wait for the suite in one command. The [Pulso offline suite workflow](https://github.com/lambdawalker/physical-modeling.pulso/actions/workflows/release-suite.yml) also checks the repositories at minutes 08, 23, 38 and 53 of each hour and accepts the optional `pulso-instrument-released` event. To check immediately, choose **Run workflow** on `main` and leave the optional fingerprint empty.

The command and workflow compute the same SHA-256 fingerprint from the Git tree of `installer/` and each instrument's name, version and native package metadata, including its SHA-256 digests. A new month, a documentation change or a reordered checksum file leaves the fingerprint unchanged. The command verifies the requested inputs again on the runner. If an instrument or installer changed while the run was queued, rerun the command to review the new inputs.

- The [workspace map](../tools/workspace.py) supplies source repositories. The [catalog](../installer/catalog.json) supplies Windows registry and Debian package identities. Keep their instrument sets identical.
- The collector picks the highest published stable `vMAJOR.MINOR.PATCH` for each instrument. A product enters the suite at its first stable release. Drafts, previews, untagged branches and development artifacts are excluded. Multiple updates between checks are included together.
- Each run resolves one manifest. Every native builder verifies asset sizes, GitHub SHA-256 digests and the instrument's `SHA256SUMS`. An incomplete release, removed instrument, downgrade or replaced binary blocks the suite.
- The edition is `YYYY.MM.N` in UTC, independent of instrument versions. All runs on `main` share a queue. Each run compares the inputs with the last published suite before building and checks again before publication. An unchanged suite skips native builds and keeps its edition. A Pulso `vX.Y.Z` tag does not trigger an installer build.
- Pull requests build and test without publication. To try a review build, sign in to GitHub, open the successful workflow run and download the artifact for your platform. Extract the ZIP before running setup. On main, only the publication job can write a release. All three native jobs must pass first. The release includes the installers, `pulso-suite.json` and `SHA256SUMS`. A conflicting upload stops publication. Inspect a failed draft before retrying, since rebuilding a disk image can change its bytes. Never replace files in a published tag.

To reproduce a package from a clean checkout, run `uv run tools/suite.py plan` and then `uv run tools/suite.py linux`, `windows` or `macos` on the corresponding platform. Use the native Debian tools, .NET Framework compiler or Xcode command-line tools respectively. The manifest and native inputs are in `build/`, and the final file is in `dist/`. The collector and build steps require internet access.
