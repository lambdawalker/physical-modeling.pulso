# GitHub Actions, installers and player guides

[Pulso guide](../AGENTS.md) · [Common](common.md) · [Verification](verification.md)

## Release the collection

[Pulso Suite](../docs/suite.md#how-a-suite-is-released) collects independently versioned release assets. Its [workflow](../.github/workflows/release-suite.yml) tests native installers on all three systems. Keep individual product builds and releases in their own repositories.

## Reuse the shared build

Start with [Cuero's caller](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/.github/workflows/release.yml) and [Common's reusable workflow](https://github.com/lambdawalker/physical-modeling.pulso.common/blob/main/.github/workflows/build-vst.yml). The product supplies its trigger, product name, slug, Debian package name, optional listening guide and release job. Put cross-platform build changes in Common and keep product-specific metadata, assets and tests in the instrument.

The shared job expects the product's `Source/`, `packaging/`, `scripts/`, `VERSION` and `LICENSE`. Check executable bits on shell entry points. Match `VERSION` to `d_version` in the product source and the version line in `Source/standalone/PLAY.txt`. A version tag must match `v` followed by that version.

Use the **same full Common commit** in the submodule and the reusable workflow's `uses` line. After staging both changes, verify the staged revisions from the [workspace parent](../docs/workspace.md). Set `product` to the intended folder.

```bash
(
  set -eu
  pin=$(git -C "${product:?Set product}" rev-parse :Source/vendor/pulso/common)
  git -C "$product" show :.github/workflows/release.yml |
    grep -F "lambdawalker/physical-modeling.pulso.common/.github/workflows/build-vst.yml@$pin"
  git -C "$product" diff --cached --check
)
```

Keep build permissions read-only. Give write access only to the gated publication job. Test the publication logic offline with the product's [release test](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/scripts/test-release.sh). Keep credentials, local SDKs, private references and captured third-party audio out of the source archive.

## Check the actual artifacts

| Job | Expected result |
| --- | --- |
| Linux | Recursively fetch pinned dependencies, test both libraries, build stereo and Multi, run the product tests, package Linux and Windows builds and the portable macOS app, then test Linux installation. |
| Windows | Install into a custom VST3 path, load both variants, run the standalone smoke test and uninstall while preserving an unrelated file. |
| macOS | Build native Intel and Apple silicon VST3 components, combine universal binaries, package the disk image, mount it, run the installer and test the installed bundles and app. |

Linux stages the required sources, dependencies, generated font and checker in `native-inputs` for the other runners. If a new header is missing on macOS, inspect that archive and the staging step. For a failed run, inspect the first failed step, distinguish network failures from source failures, fix the owning repository and verify the run for the intended commit.

- **Workflow artifacts** are available from the successful run. Direct testers to `<slug>-packages` and `<slug>-macos-installer`. Keep `native-inputs` for the build jobs.
- **GitHub Releases** use the product's version-tag job. Check asset names and checksums. Preserve existing assets with different digests. Follow the user's requested scope for pushes, tags, installs and publication.
- **GitHub Pages** uses a [shared guide builder](../docs/pages.md) and an independent workflow in each repository. A guide that compiles example audio needs its pinned DSP dependencies, as in [Madera](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/.github/workflows/pages.yml). Verify deployment separately from guide generation.

## Deliver to a player

Offer a selectable VST3 destination. Test a path containing spaces, an upgrade, DAW rescan and removal with unrelated plug-ins and user kits still present. Check the packages from a clean machine or runner.

Give the player a first-minute exercise, a way to stop, a note and controller chart, output routing, kit locations and a short synthesized demo. Link the precise artifact paths or run, list the platforms actually tested and identify remaining limitations.
