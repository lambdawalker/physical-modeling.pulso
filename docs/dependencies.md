# Versioning Common and Art

[Workspace](workspace.md) · [Release guide](../agents/release.md) · [Live dependency matrix](https://github.com/lambdawalker/physical-modeling.pulso/actions?query=workflow%3A%22Pulso+dependency+matrix%22)

A VST records two Git submodule commits and the full Common commit used to build it. Its generated `dependencies.json` records each exact commit. The optional version is null for a development pin and a numeric version for a stable pin. Each library and instrument has an independent version series. Continue to use the pinned commits when reproducing a build.

## Develop without tags

Use `pin` to work on a development commit. The normal `check` runs offline when both pins are commits. Neither command creates a tag. Run these examples from the workspace parent.

If the submodules are already at the desired revisions, record their staged commits.

```sh
git -C Cuero add Source/vendor/pulso/common Source/vendor/pulso/art
uv run Pulso/tools/dependencies.py pin Cuero
uv run Pulso/tools/dependencies.py check Cuero
git -C Cuero add dependencies.json .github/workflows/release.yml
```

To select exact revisions, first fetch them into their respective submodules. The following example uses the two library checkouts in this workspace. Publish the commits to their source repositories before pushing an instrument PR so CI can fetch them.

```sh
common=$(git -C Common rev-parse HEAD)
art=$(git -C Art rev-parse HEAD)
git -C Cuero/Source/vendor/pulso/common fetch --no-tags "$PWD/Common" "$common"
git -C Cuero/Source/vendor/pulso/art fetch --no-tags "$PWD/Art" "$art"
uv run Pulso/tools/dependencies.py pin Cuero --common "$common" --art "$art"
uv run Pulso/tools/dependencies.py check Cuero --common "$common" --art "$art"
git -C Cuero add dependencies.json .github/workflows/release.yml
git -C Cuero submodule update --init -- Source/vendor/pulso/common Source/vendor/pulso/art
```

The explicit flags take full 40-character commit IDs. When changing only one library, omit the other flag to keep its existing pin. Stable pins are checked against their published tags. A new commit must exist in the matching submodule. The tool verifies both IDs before staging any changes, updates the build workflow to the Common commit and writes the manifest. It leaves the submodule working directories alone. Run the final update command in a clean checkout before building. On `check` the same flags assert expected revisions without modifying files.

## Tag the modeling release

Tag Common and Art first, using the exact commits in this table. Both contain `VERSION` set to 1.2.0. The library workflows accept the matching tag on those revisions. Then tag the Pulso workspace at `v1.0.0` and the instruments at their respective `VERSION` revisions. The Pulso workspace version is independent of the installer.

| Library | Tag | Required revision |
| --- | --- | --- |
| Common | v1.2.0 | 0aca614f80cff1e8d0ef3df60930ab6a4f71e07e |
| Art | v1.2.0 | d7f8c6e11dd16a2756ce965239873ba637baaf6a |

The seven manifests already name those revisions. Until both tags exist, ordinary builds accept the planned pins and release builds are blocked. Once both tags resolve correctly, the same instrument commits pass the release check. No manifest rewrite is needed. Use `pin` for subsequent development by commit.

## Historical tags

These four tag names are reserved for earlier releases. Backfilling them is optional for the modeling release. If backfilling, use the manual tag workflow with the exact historical commit ID.

| Library | Tag | Target commit |
| --- | --- | --- |
| Common | v1.0.0 | a01391b1c4d97d00c44a41f5ddcd12028b552666 |
| Common | v1.1.0 | e5dc8e7bfef94a0f2e9fe311969d0f9283dc164f |
| Art | v1.0.0 | 5c77963632bfb932cb47a46a8427b4f267616af8 |
| Art | v1.1.0 | bf2be3533700ec0c02fe5fc92a7d1429d90b154c |

The earlier pair is used by Semilla 1.1.0. The later pair is used by Foundry 3.5.0, Madera 1.2.0 and the 1.1.0 releases of Cuero, Dueto, Chispa and Surco. These labels remain provisional until tagged. The matrix shows untagged source by commit ID until then.

## Integration order

1. For stable releases, merge the Common and Art tagging workflows. Each tests the requested main-history commit before creating an annotated tag. Use the historical commits above for the four reserved tags. Development builds can use commit pins throughout.
2. Merge the Pulso tooling. Each VST pins a reviewed revision of these tools in its release workflow. Preserve that commit when merging or replace the tooling ref in the consumers with the integrated Pulso commit before deleting the branch.
3. Merge each instrument branch into the current development work. Keep new library pins and run `pin` for development or `sync` to resolve stable versions. The merger should retain both the library validation job and any updated Common workflow SHA.
4. Enable the optional proposal credential after the consumer checks are in place. Inspect the job summary and review each proposed dependency change in the instrument repository.

## Prepare a stable release

Use the sibling layout in the workspace guide. Stage the two submodule revisions first. Run the commands from the parent folder, replacing Cuero with the desired product.

```bash
git -C Cuero add Source/vendor/pulso/common Source/vendor/pulso/art
uv run Pulso/tools/dependencies.py sync Cuero
git -C Cuero add dependencies.json .github/workflows/release.yml
uv run Pulso/tools/dependencies.py check Cuero
uv run Pulso/tools/dependencies.py check Cuero --release
```

Sync reads the staged gitlinks, writes the manifest and aligns the reusable Common workflow. It leaves your working submodule directories alone. An untagged development commit gets a null version unless it is one of the reserved initial revisions. A normal check accepts a null version and warns about a reserved label until it is published. A release check requires both stable tags to resolve to the exact commits. A mismatched manifest, submodule address or workflow pin fails either check. Repeat sync after tagging a development commit.

## Release all VSTs

Run [release_vsts.py](../tools/release_vsts.py) from the Pulso checkout with [uv](https://docs.astral.sh/uv/getting-started/installation/). uv selects Python 3.10 or later for the script. The script reads each instrument's remote `main` and uses its own `VERSION`. For example, a file containing `2.10.3` produces the tag `v2.10.3`. The script leaves Common, Art and Pulso's own `VERSION` tags alone. The [suite workflow](suite.md#how-a-suite-is-released) assigns its own edition. No sibling checkouts or version edits are needed.

Use a GitHub personal access token with **Contents** and **Actions** set to **Read and write** on the seven instrument repositories. Include the Pulso repository in the token's scope. The suite step needs **Contents** read and **Actions** read and write there. The token also needs read access to the public Common and Art tags. Enable Actions in Pulso and the instrument repositories. Use a personal token or GitHub App token that can trigger tag pushes. GitHub's automatic workflow token suppresses those runs.

The terminal prompt hides your input. For automation set `GH_TOKEN` or `GITHUB_TOKEN` in the environment from your secret store. The script prefers `GH_TOKEN`. Keep the token out of command arguments and files.

```bash
# Preview only
uv run tools/release_vsts.py

# Publish missing versions and wait for the verified suite release
uv run tools/release_vsts.py --apply
```

| State for the current version | What happens with `--apply` |
| --- | --- |
| Tag and release exist | Skip. Preserve existing assets, notes, prereleases and drafts. |
| Neither exists | Verify the pinned libraries and build workflow, then create the tag at the inspected main commit. The normal tag workflow publishes the tested packages and checksums. |
| Only the tag exists | Follow the running tag build. If the earlier build failed or is gone, rebuild the same tagged commit and publish the missing release. |
| Release exists without a tag | Report the conflict and leave it untouched. |

Recovery uses the [GitHub CLI](https://cli.github.com/) (`gh` on PATH) to download packages from the successful rebuild and create a release with generated notes, seven packages and `SHA256SUMS`. Install it before running the batch so recovery is available. The script never moves a tag. If main advanced after tagging, the tagged commit must still belong to main's history and carry the same version.

Builds run in parallel. Once they finish, the command verifies that each remote `VERSION` is the latest stable release. It checks all seven package digests per instrument against the published `SHA256SUMS`, including instruments it skipped. An error, draft, prerelease or incomplete package set blocks the suite step.

The script compares the native installers and Pulso's remote `installer/` tree with the last published suite. `SKIP unchanged` links to the existing release. When inputs change, it requests one workflow on `main`, prints the run URL and waits for the result. `READY` links to the release after the command checks the published manifest, three installers and checksums.

The default wait is 90 minutes per instrument and another 90 minutes for the suite. Use `--timeout 120` for a two-hour limit on each. A timeout leaves remote builds running. An error exits the script with a nonzero status once the other instruments finish. Fix the reported problem and run the same command again to resume. If a suite draft already contains some installers, retry the failed publication job with its original artifacts.

## Propose updates

The [scheduled workflow](../.github/workflows/dependencies.yml) scans public main branches hourly and writes a linked compatibility table to its job summary. It also runs on demand. Pull requests and manual previews are read-only. For a local preview run this command from Pulso.

```bash
uv run tools/dependency_updates.py
```

For automatic PRs set the Pulso Actions secret `PULSO_DEPENDENCY_TOKEN` to a fine-grained GitHub token scoped to the seven instrument repositories. It needs read and write access to Contents, Pull requests and Workflows because Common upgrades also edit the workflow pin. The normal repository token has no write access to sibling repositories. With the secret absent the scheduled job still produces the matrix.

The bot compares stable numeric tags, skips products without a manifest and leaves untagged development commits in place. It groups available upgrades for one instrument into one PR and waits for an existing proposal to finish. Repeated runs skip a previously declined target. An interrupted push can resume only if the existing branch has the expected tree. No job merges instrument PRs or changes product versions. Evaluate the normal native builds and listening checks before adopting a revision, especially across major versions.
