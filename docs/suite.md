# Install or update Pulso Suite

[Downloads](https://github.com/lambdawalker/physical-modeling.pulso/releases) · [Instrument guide](instruments.md) · [Build workflow](../.github/workflows/release-suite.yml)

Download **one installer for your system**. Every suite release lists the exact instrument versions it carries. You can copy the installer to an offline studio computer. No account, background updater or network access is needed during installation.

1. Save your project and quit the DAW and standalone instruments. Open the new suite installer. On a clean machine every included instrument is selected.
2. Review the installed and available versions. Pick a writable VST3 folder scanned by your DAW for new instruments. Existing installations keep their recorded destinations. Deselect an instrument to skip it on this and future runs. Select it again to resume updates.
3. Install, reopen your DAW and rescan VST3 plug-ins. Search for **Cuero** for stereo or **Cuero Multi** for separate outputs. Play MIDI 36 for an open tone, then 45 to stop it. See the [instrument map](instruments.md) for the other first notes.

Updates replace only selected, older instruments. The installer can repair missing binaries at the same version. It skips newer versions even during repair. A later suite can add new instruments by default. Deselecting an installed instrument leaves its files on disk. Each instrument includes its standalone app, stereo VST3 and Multi VST3 together. Personal presets and project files stay outside that installation.

## Windows x64

Run the unsigned `Windows-x64-Setup.exe` from the suite release. It uses Windows .NET Framework 4.8 and runs under your account. The default VST3 destination is `%LOCALAPPDATA%\Programs\Common\VST3`. Start the apps from the Start menu. Remove instruments individually through **Settings → Apps → Installed apps**.

The suite recognizes previous individual installers through their per-user uninstall records. It will stop if a new instrument would overwrite an unregistered bundle. For manually copied VST3 files, first identify their versions and back them up outside the scan path. Avoid duplicate copies in different scan paths.

## macOS 11 or later

Mount the universal disk image and open **Install Pulso**. The app and bundles are ad hoc signed and unnotarized. The default VST3 destination is `~/Library/Audio/Plug-Ins/VST3`. Apps go to `~/Applications`. If you previously chose a custom folder in an individual installer, point Pulso there on the first run. Earlier individual installers did not record the folder. The suite remembers it per instrument.

To remove Cuero, for example, move only `Cuero.vst3` and `CueroMulti.vst3` from that folder and `Cuero.app` from your Applications folder to the Trash.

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

The suite applies individual packages in sequence. If an install fails, resolve the reported conflict or locked file and run it again. Completed instruments are detected on the next run. Use the individual package manager or uninstaller for removal.

## How a suite is released

The **Pulso offline suite** workflow in [Actions](https://github.com/lambdawalker/physical-modeling.pulso/actions) checks the seven repositories at minutes 08, 23, 38 and 53 of each hour. It also responds to **Run workflow** and the optional `pulso-instrument-released` repository dispatch event. The scheduled check needs no per-instrument edits or cross-repository write token. GitHub can delay scheduled runs or disable them after 60 days without activity in a public repository. Re-enable the workflow in Actions if necessary.

- The [workspace map](../tools/workspace.py) supplies source repositories. The [catalog](../installer/catalog.json) supplies Windows registry and Debian package identities. Keep their instrument sets identical.
- The collector picks the highest published stable `vMAJOR.MINOR.PATCH` for each instrument. A product enters the suite at its first stable release. Drafts, previews, untagged branches and development artifacts are excluded. Multiple updates between checks are included together.
- Each run resolves one manifest. Every native builder verifies asset sizes, GitHub SHA-256 digests and the instrument's `SHA256SUMS`. An incomplete release, removed instrument, downgrade or replaced binary blocks the suite.
- The edition is `YYYY.MM.N` in UTC, independent of instrument versions. A changed inventory or change to the installer directory produces a new edition. Unchanged scheduled checks stop before native builds.
- Pull requests build and test without publication. To try a review build, sign in to GitHub, open the successful workflow run and download the artifact for your platform. Extract the ZIP before running setup. On main, only the publication job can write a release. All three native jobs must pass first. The release includes the installers, `pulso-dependencies.md`, `pulso-suite.json` and `SHA256SUMS`. A conflicting upload stops publication. Inspect a failed draft before retrying, since rebuilding a disk image can change its bytes. Never replace files in a published tag.

To reproduce a package from a clean checkout, run `python3 tools/suite.py plan` and then `python3 tools/suite.py linux`, `windows` or `macos` on the corresponding platform. Use the native Debian tools, .NET Framework compiler or Xcode command-line tools respectively. The manifest and native inputs are in `build/`, and the final file is in `dist/`. The collector and build steps require internet access.

## Trace a build

Each suite edition includes a [dependency matrix](dependencies.md) with the exact instrument, Common and Art commits. The planner reads the selected instrument tags. An instrument released before dependency manifests were introduced can display an untagged library revision. Its commit link still identifies the precise source. New releases with a manifest must match both library tags.

The JSON inventory stores the same records under the dependencies key. The release notes and the checksummed Markdown file use that frozen inventory. Publishing a library version alone leaves the suite edition unchanged.
