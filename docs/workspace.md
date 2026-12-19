# Workspace setup and maintenance

[Pulso](../README.md) · [Agent guide](../AGENTS.md) · [Common](../agents/common.md) · [Build and verification](../agents/verification.md)

## Know which Pulso directory you are in

The outer directory groups independent Git repositories. The inner `Pulso/` carries the global guides, scripts and their Git history. You can choose any parent. The example below matches the original development layout.

```text
~/music/Pulso/
  Pulso/     README.md, AGENTS.md, agents/, prompts/, templates/, studies/, docs/, tools/
  Common/    shared code and reusable workflow
  Art/       reusable 3D models
  Foundry/   physical-modeling.pulso.cowbell
  Madera/    physical-modeling.pulso.clave
  Cuero/     physical-modeling.pulso.congas
  Dueto/     physical-modeling.pulso.bongos
  Chispa/    physical-modeling.pulso.timbales
  Semilla/   physical-modeling.pulso.shakers
  Surco/     physical-modeling.pulso.scrapers
```

If starting an agent inside a sibling instrument, point it at `../Pulso/AGENTS.md` and the task. A tool that only searches ancestor directories may miss a sibling. Do not copy the guides into each product. [Assignments](assignments.md) includes example tasks.

## Work on one instrument

Install Git and [uv](https://docs.astral.sh/uv/getting-started/installation/). Run from the parent in the diagram. When only the conga product and this repository are wanted, clone the guides once, then ask the [workspace script](../tools/workspace.py) for Cuero.

```bash
git clone --recurse-submodules https://github.com/lambdawalker/physical-modeling.pulso.git Pulso
uv run Pulso/tools/workspace.py clone Cuero
uv run Pulso/tools/workspace.py check Cuero
```

For SSH use `git clone git@github.com:lambdawalker/physical-modeling.pulso.git Pulso` and `uv run Pulso/tools/workspace.py clone --ssh`. With no product names, the script considers all eight sibling repositories. Use `clone Common Art` to add just the shared development checkouts. The tool keeps each product's history and uses shallow submodules to limit repeated SDK downloads. Only clone sources you trust.

| Command from the documentation checkout | Behavior |
| --- | --- |
| `uv run tools/workspace.py status` | Read-only local inventory. Reports revisions, versions where present, missing checkouts, remotes, modified trees and submodule issues. |
| `uv run tools/workspace.py check Foundry Cuero` | Inspect selected checkouts. Return a failing status for missing projects, unexpected origins, uninitialized or mismatched submodules and a Common workflow mismatch. Local changes are reported separately. |
| `uv run tools/workspace.py clone Dueto` | Clone only missing projects beside this checkout. Leave existing paths untouched. No pulls, branch changes, installs, builds or pushes. |
| `uv run tools/check_docs.py --sources` | Verify documentation links, including referenced Git objects in all sibling histories. Use full product histories for pinned studies. |

For an existing product, review `git status` and `git submodule status --recursive` from that product before updating dependencies. Use `git submodule update --init --recursive` to restore the revisions recorded in the product after a pull. A missing directory marked with a minus needs initialization. A plus indicates a different checked-out revision. Inspect local work before changing it.

## Repository addresses

Each repository belongs to [lambdawalker](https://github.com/lambdawalker). The [workspace script](../tools/workspace.py) contains the canonical folder-to-repository mapping. Verify both fetch and push URLs with `git remote -v`. For an existing Cuero checkout, the SSH example from the workspace parent is

```bash
git -C Cuero remote set-url origin git@github.com:lambdawalker/physical-modeling.pulso.congas.git
git -C Cuero remote -v
git -C Cuero ls-remote origin refs/heads/main
```

Keep personal fork origins when working in a fork. The canonical-origin check describes the upstream layout. Repository renames leave product names, plug-in IDs, paths in saved sessions and the local folder names intact.

## Change a shared library

See [library version tags and update PRs](dependencies.md) for release pins, manifest generation and the live dependency matrix.

1. Reproduce in a consumer at its existing revision. Decide whether the behavior is shared. Keep single-instrument tuning, UI decisions and tests with the product.
2. Work in the sibling [Common](../agents/common.md) or [Art](../agents/art.md) checkout. Run the relevant library tests. In a disposable product checkout try the candidate commit in the corresponding submodule and verify the actual consumer.
3. Before publishing a consumer, ensure the library revision is available from its configured source. Stage the updated Git link in each intended product. For a development revision run [the commit pin command](dependencies.md#develop-without-tags) and stage the updated manifest and workflow. The reusable workflow always points to the Common gitlink.
4. Check the staged change with the [workflow comparison](../agents/release.md) and inspect `git diff --cached --submodule=log` in the product. Validate from a clean recursive checkout. Check the results of each targeted platform.

For example, run `uv run tools/workspace.py check Chispa` to check the timbales pins. Its [Makefile](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Makefile) uses Common’s build rules and its [adapter](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Source/Art.hpp) includes [the model in Art](https://github.com/lambdawalker/physical-modeling.pulso.art/blob/main/include/pulso/art/timbales.hpp). Verify the result with [Chispa’s build instructions](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/README.md#build-from-source).
