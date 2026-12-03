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
| Resolve a relocation identity | [Relocation surface](reloc-surface.md), [witness diagnostics](relocation-diagnostics.md) and [storage-use evidence](storage-views.md) |
| Learn how IDO 5.3 behaves | [The compiler notes](compiler/README.md), starting with [the matching workflow](compiler/matching-workflow.md) |
| Understand the executable scoreboard | [Executable accounting](executable-accounting.md) and [verified assembly](VERIFIED_ASSEMBLY.md) |
| Review resource ownership or platform assumptions | [Asset loading](asset-loading.md) and [native boundaries](contracts/native-boundaries.md) |
| See what is finished and what is open | [Roadmap](ROADMAP.md) and [source review queue](cleanup-queue.md) |
| Apply the overlay findings to Jet Force Gemini | [JFG handover](runlink-handover.md) and [measurements](runlink-jfg.md) |

The [decision records](adr/README.md) define matching, provenance, allowed
object processing and source maintenance. [Tooling](tools.md) documents the
available commands and the evidence each check provides.

The records of the matching effort (per-function handoffs, experiment ledgers and
campaign tools) are not part of the current tree. They are preserved in the
[`matching-complete` tag](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/tree/matching-complete/docs).
A reference written as `matching-complete:path` points there.
