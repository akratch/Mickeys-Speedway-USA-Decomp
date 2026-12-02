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
| See what remains for release | [Final sprint](FINAL_SPRINT.md), [source review queue](cleanup-queue.md) and [October release results](RELEASE_HANDOFF_2026-10-28.md) |
| Apply the overlay findings to Jet Force Gemini | [JFG handover](runlink-handover.md) and [measurements](runlink-jfg.md) |

The [decision records](adr/README.md) define matching, provenance, allowed
object processing and source maintenance. [Tooling](tools.md) documents the
available commands and the evidence each check provides.

The [campaign record](campaigns.md), [experiment ledger](experiment-ledger.md)
and [per-function handoffs](matching-triage-handoffs/) preserve past work and
failed approaches. Their measurements describe their stated checkout or date.
The final sprint and the generated scoreboard carry the current starting
point for review.
