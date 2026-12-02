# Documentation

The supported build target is the US release. Start with the setup and ROM
verification commands in the project README. The regional status page records
what is known about PAL and JPN.
[Setup](../README.md#setup) · [Regional status](REGIONAL_VERSIONS.md)

| To do this | Start here |
| --- | --- |
| Prepare and verify a contribution | [Contributing](CONTRIBUTING.md) and [clean-room policy](CLEANROOM.md) |
| Find a subsystem, function boundary or name source | [Module map and evidence tiers](modules.md) and [reference builds](references.md) |
| Follow a module from source to the runtime loader | [Overlay format](overlays.md), [host build flow](CONTRIBUTING.md#overlay-build-flow) and [runlink tools](runlink-toolkit.md) |
| Understand the executable scoreboard | [Executable accounting](executable-accounting.md) and [verified assembly](VERIFIED_ASSEMBLY.md) |
| Review resource ownership or platform assumptions | [Asset loading](asset-loading.md) and [native boundaries](native-boundaries.md) |
| See what is finished and what is open | [Roadmap](ROADMAP.md) and [source review queue](cleanup-queue.md) |
| Apply the overlay findings to Jet Force Gemini | [JFG handover](runlink-handover.md) and [measurements](runlink-jfg.md) |

The [decision records](adr/README.md) define matching, provenance, allowed
object processing and source maintenance. [Tooling](tools.md) documents the
available commands and the evidence each check provides.

The [campaign record](campaigns.md), [experiment ledger](experiment-ledger.md),
[per-function handoffs](matching-triage-handoffs/) and
[project history](history/README.md) preserve past work and failed approaches.
Their measurements describe their stated checkout or date. The
[roadmap](ROADMAP.md) and the generated scoreboard describe the current state.
