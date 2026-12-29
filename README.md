# Pulso

Pulso is a family of physically modeled percussion instruments. **Start with what the player can change.** Strike the broad face of a cowbell, repeat on the bend, then close your hand to damp the ring. Shake a maraca and let the grains settle. Drag a scraper across a güiro, reverse direction and stop. Each instrument turns those actions into sound in real time.

[How Pulso models a gesture](docs/modeling.md) compares a strike on Foundry, grain impacts in Semilla and the path of the scraper in Surco. Try [Inertia and Surface](docs/modeling.md#shakers-and-scrapers) to hear how braking a shaker or leaning a rake changes a phrase.

[Browse the Pulso website](https://lambdawalker.github.io/physical-modeling.pulso/) · [Build the guides](docs/pages.md)

[Find all 31 roadmap features](docs/roadmap.md) by control, instrument and availability. For individual mic returns, see the [Multi routing table](docs/instruments.md#route-the-microphones).

[Play the instruments](docs/instruments.md) · [Escenario and the modeling lab](docs/escenario.md) · [Sound benchmark](docs/benchmark.md) · [Set up a workspace](docs/workspace.md) · [Pin development commits](docs/dependencies.md#develop-without-tags) · [Agent instructions](AGENTS.md) · [Create a VST](prompts/create-instrument.md) · [Improve a VST](prompts/improve-instrument.md)

## Install Pulso Suite

Choose the offline suite for all seven instruments or download one instrument. These links select the latest complete stable release for each product. Each installer includes the standalone app, stereo VST3 and Multi VST3.

| Download | Windows x64 | macOS universal | Debian / Ubuntu amd64 |
| --- | --- | --- | --- |
| **Pulso Suite** | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Pulso/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Pulso/macos/) | [Installer .pyz](https://lambdawalker.github.io/physical-modeling.pulso/download/Pulso/linux/) |
| Foundry | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Foundry/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Foundry/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Foundry/linux/) |
| Madera | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Madera/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Madera/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Madera/linux/) |
| Cuero | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Cuero/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Cuero/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Cuero/linux/) |
| Dueto | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Dueto/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Dueto/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Dueto/linux/) |
| Chispa | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Chispa/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Chispa/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Chispa/linux/) |
| Semilla | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Semilla/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Semilla/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Semilla/linux/) |
| Surco | [Setup.exe](https://lambdawalker.github.io/physical-modeling.pulso/download/Surco/windows/) | [Disk image](https://lambdawalker.github.io/physical-modeling.pulso/download/Surco/macos/) | [Package .deb](https://lambdawalker.github.io/physical-modeling.pulso/download/Surco/linux/) |

For checksums and previous editions, see [suite releases](https://github.com/lambdawalker/physical-modeling.pulso/releases). See [installation and repair](docs/suite.md) for setup instructions.

**Keep older projects playable.** Versioned VST3 updates keep the previous stereo and Multi plug-ins by default. Rescan in your DAW to choose a version by name. [Check the first supported releases and cleanup options](docs/suite.md#use-two-versions-in-one-project).

## Instruments

Use the on-screen piano if a host captures letter keys. These gestures assume the factory layout and the first part selected. Each name opens that instrument's source and player guide.

| Instrument | Family | First contrast | Listen |
| --- | --- | --- | --- |
| [Foundry](https://github.com/lambdawalker/physical-modeling.pulso.cowbell) | Cowbells | **Q → W** for open mouth and muted body | [Bell ensemble](https://github.com/lambdawalker/physical-modeling.pulso.cowbell/blob/main/Demos/Ensemble.wav) |
| [Madera](https://github.com/lambdawalker/physical-modeling.pulso.clave) | Claves, blocks and slit drums | **Q → E** for center and rim | [Son and rumba](https://github.com/lambdawalker/physical-modeling.pulso.clave/blob/main/Demos/Son-Rumba.wav) |
| [Cuero](https://github.com/lambdawalker/physical-modeling.pulso.congas) | Congas | **Q → R** for open tone and closed slap | [Eight bars](https://github.com/lambdawalker/physical-modeling.pulso.congas/blob/main/Demos/Cuero.wav) |
| [Dueto](https://github.com/lambdawalker/physical-modeling.pulso.bongos) | Bongos and campana | **Q → A** for the high and low drums | [Martillo and bell](https://github.com/lambdawalker/physical-modeling.pulso.bongos/blob/main/Demos/Dueto.wav) |
| [Chispa](https://github.com/lambdawalker/physical-modeling.pulso.timbales) | Timbales | **Q → T** for head and shell | [Cáscara](https://github.com/lambdawalker/physical-modeling.pulso.timbales/blob/main/Demos/Cascara.wav) |
| [Semilla](https://github.com/lambdawalker/physical-modeling.pulso.shakers) | Maracas and shakers | **Q → W** for push and pull, hold **U** to roll | [Seeds](https://github.com/lambdawalker/physical-modeling.pulso.shakers/blob/main/Demos/Seeds.wav) |
| [Surco](https://github.com/lambdawalker/physical-modeling.pulso.scrapers) | Güiros and scrapers | Drag across the ridges, or hold **Z** for salsa | [Gourd](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Demos/Surco.wav) · [12 profiles](https://github.com/lambdawalker/physical-modeling.pulso.scrapers/blob/main/Demos/Profiles.wav) |

See [instrument notes and downloads](docs/instruments.md) for the numeric MIDI maps, choke gestures, build coverage and Multi routing. Installed instruments run without a Pulso checkout or external sample library.

## Where changes belong

| Repository | Responsibility |
| --- | --- |
| [Pulso](AGENTS.md) | Escenario, the modeling lab, suite installers and releases, global documentation, agent workflows, engineering examples, templates and workspace checks |
| [Common](https://github.com/lambdawalker/physical-modeling.pulso.common) | Reusable audio, MIDI and UI code, strike physics, portable tools and the shared build workflow |
| [Art](https://github.com/lambdawalker/physical-modeling.pulso.art) | Procedural 3D geometry, motion, picking regions and model tests |
| The seven instrument repositories | Instrument physics, controls, interaction, compatibility, demos, packages and acceptance tests |

## Set up a development workspace

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git. For a new workspace, run these commands from the directory where the independent repositories should sit. The inner `Pulso/` is this documentation repository. The outer directory can have any name.

```bash
mkdir -p ~/music/Pulso
cd ~/music/Pulso
git clone https://github.com/lambdawalker/physical-modeling.pulso.git Pulso
uv run Pulso/tools/workspace.py clone
uv run Pulso/tools/workspace.py check
```

Already have the repositories? Run `uv run Pulso/tools/workspace.py status` from their parent. You can also clone a [single instrument](docs/workspace.md#work-on-one-instrument). Each tool declares its Python version and dependencies inline. uv selects a compatible interpreter without requiring a manual virtual environment. It leaves existing checkouts in place.

## Release all VSTs

From this repository, run `uv run tools/release_vsts.py` to preview the seven instruments. Run `uv run tools/release_vsts.py --apply` to publish missing versions, verify all seven releases and build [Pulso Suite](docs/suite.md) when its contents change. The command prints the verified suite release link and reuses the current edition on a repeat run. It prompts for a GitHub token or uses `GH_TOKEN` or `GITHUB_TOKEN`. See [token permissions and recovery](docs/dependencies.md#release-all-vsts).

## Work with an agent

Start with [AGENTS.md](AGENTS.md). The [topic guides](AGENTS.md#find-the-right-guide) point to actual implementation files. The [task prompts](docs/assignments.md) define deliverables for design, implementation, audit and repair. Use the [instrument brief](templates/instrument-brief.md) and [verification record](templates/verification-record.md) for decisions and evidence.

The [Foundry surface example](docs/modeling.md#one-cowbell-three-working-areas) covers current XY playing. The [Foundry case study](studies/foundry.md) records a historical build. The [concert triangle study](studies/triangle.md) is a proposed design. The [current product guide](docs/instruments.md) describes the seven existing instruments.

## Desktop and browser formats

Pulso's [format guide](docs/formats.md) covers VST3, versioned CLAP plug-ins,
and browser/WAM instruments, including build and installation limitations.
