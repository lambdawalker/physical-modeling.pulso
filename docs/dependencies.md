# Versioning Common and Art

[Workspace](workspace.md) · [Release guide](../agents/release.md) · [Live dependency matrix](https://github.com/lambdawalker/physical-modeling.pulso/actions?query=workflow%3A%22Pulso+dependency+matrix%22)

A VST records two Git submodule commits and the full Common commit used to build it. Its generated `dependencies.json` associates each commit with a stable version from the corresponding library. Each library and instrument has an independent version series. Continue to use the pinned commits when reproducing a build.

## Start from existing releases

The initial tags name four existing revisions. They require no changes to previously released binaries. In each library run the manual tag workflow on main once per row, with the tag and full commit ID. Start with v1.0.0.

| Library | Tag | Target commit |
| --- | --- | --- |
| Common | v1.0.0 | a01391b1c4d97d00c44a41f5ddcd12028b552666 |
| Common | v1.1.0 | e5dc8e7bfef94a0f2e9fe311969d0f9283dc164f |
| Art | v1.0.0 | 5c77963632bfb932cb47a46a8427b4f267616af8 |
| Art | v1.1.0 | bf2be3533700ec0c02fe5fc92a7d1429d90b154c |

The earlier pair is used by Semilla 1.1.0. The later pair is used by Foundry 3.5.0, Madera 1.2.0 and the 1.1.0 releases of Cuero, Dueto, Chispa and Surco. These labels remain provisional until tagged. The matrix shows untagged source by commit ID until then.

## Integration order

1. Merge the Common and Art tagging workflows. Each tests the requested main-history commit before creating an annotated tag. Create the four initial tags on the historical commits above. Never move a tag to the merge commit.
2. Merge the Pulso tooling. Each VST pins a reviewed revision of these tools in its release workflow. Preserve that commit when merging or replace the tooling ref in the consumers with the integrated Pulso commit before deleting the branch.
3. Merge each instrument branch into the current development work. If that work has new library pins, keep them and run the sync command below. The merger should retain both the library validation job and any updated Common workflow SHA.
4. Enable the optional proposal credential after the consumer checks are in place. Inspect the job summary and review each proposed dependency change in the instrument repository.

## Work on a VST

Use the sibling layout in the workspace guide. Stage the two submodule revisions first. Run the commands from the parent folder, replacing Cuero with the desired product.

```bash
git -C Cuero add Source/vendor/pulso/common Source/vendor/pulso/art
python3 Pulso/tools/dependencies.py sync Cuero
git -C Cuero add dependencies.json .github/workflows/release.yml
python3 Pulso/tools/dependencies.py check Cuero
python3 Pulso/tools/dependencies.py check Cuero --release
```

Sync reads the staged gitlinks, writes the manifest and aligns the reusable Common workflow. It leaves your working submodule directories alone. An untagged development commit gets a null version unless it is one of the reserved initial revisions. A normal check warns about these pending tags. A release check requires both stable tags to resolve to the exact commits. A mismatched manifest, submodule address or workflow pin fails either check. Repeat sync after tagging a development commit.

## Propose updates

The [scheduled workflow](../.github/workflows/dependencies.yml) scans public main branches hourly and writes a linked compatibility table to its job summary. It also runs on demand. Pull requests and manual previews are read-only. For a local preview run this command from Pulso.

```bash
python3 tools/dependency_updates.py
```

For automatic PRs set the Pulso Actions secret `PULSO_DEPENDENCY_TOKEN` to a fine-grained GitHub token scoped to the seven instrument repositories. It needs read and write access to Contents, Pull requests and Workflows because Common upgrades also edit the workflow pin. The normal repository token has no write access to sibling repositories. With the secret absent the scheduled job still produces the matrix.

The bot compares stable numeric tags, skips products without a manifest and leaves untagged development commits in place. It groups available upgrades for one instrument into one PR and waits for an existing proposal to finish. Repeated runs skip a previously declined target. An interrupted push can resume only if the existing branch has the expected tree. No job merges instrument PRs or changes product versions. Evaluate the normal native builds and listening checks before adopting a revision, especially across major versions.
