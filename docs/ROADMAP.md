# Roadmap

The matching decompilation of the US release is complete. This page records
what that covers and what is still open. Nothing below is being worked on at
the moment; each item stands alone, so a contributor can pick one up.

Counts here were taken in December 2026. Recompute them before quoting.

## Complete

| Area | State | Check it |
| --- | --- | --- |
| US executable | All 943,640 bytes resolved: resident C, overlay C and 107 routines kept as verified assembly | `gmake verify`, `gmake check-scoreboard` |
| Promoted functions | Each has a proof of bytes and relocation identity | `gmake check-promotion-proofs` |
| Verified assembly | Every routine has a re-derivable reason to stay assembly | [Evidence](VERIFIED_ASSEMBLY.md) |
| Runtime tables | The build generates overlay metadata that matches the retail region | `gmake check-runlink-tables`, `gmake check-runlink-kit` |

"Matched" is defined in [ADR 0001](adr/0001-matching-standard.md). Matching
does not mean that every byte of overlay storage or every reference has a
real C owner. That is the first open item.

## Open

### 1. Overlay storage and reference ownership

The matching build still takes some identities and layout from the retail ROM.

| Measure | Now |
| --- | --- |
| Initialized overlay bytes with a C owner | 55,600 of 61,312 (90.7%) |
| Data-bearing modules: complete, partial, none | 52, 19, 16 |
| Relocation records that borrow retail authority | 2,088 |
| Modules whose BSS size is borrowed | 27 |

The [borrowing ledger](../config/runlink-residuals.us.json) names every
remaining case. `gmake check-runlink-tables` fails if the build and the ledger
disagree. The goal is an empty ledger.

### 2. A build that survives edits

`gmake edited-runlink` rebuilds the modules registered in
[`config/runlink-edited.us.json`](../config/runlink-edited.us.json) from their
own sources. 22 of the 106 nonempty overlays are registered. The rest still
come from a compatibility image, so adding, removing or growing an arbitrary
module is not supported yet. See the
[runlink toolkit](runlink-toolkit.md#resident-relocation-and-export-tables).
A cold build with the old metadata removed from its inputs is the acceptance
test, and it depends on item 1.

A related dependency: O079's edited trial reaches the 24-byte EEPROM settings
record at `D_800D3128`. Its consumers declare different views of it. They need
one shared type before the record can have a C owner.

### 3. Source quality and names

- 71 entries in the [source review queue](cleanup-queue.md) are exact matches
  written in a form a reviewer would question.
- 15 resident functions keep address labels. All are verified assembly: 11
  have no reference identity, one matches a JFG routine that JFG also leaves
  on an address label, and 3 match JFG routines too short to pass the
  [tier-A threshold](modules.md#the-tier-a-adoption-threshold). An address
  label is correct until there is evidence for a better one.
- Overlay 1 has 11 text translation units and overlay 65 has two. Their
  boundaries and flags still need ownership evidence.

### 4. Work outside the US matching scope

- **PAL and JPN.** Neither builds. [Measured status](REGIONAL_VERSIONS.md).
- **Assets.** Resource formats are partly documented and there is no repacking
  round trip. [Asset loading](asset-loading.md).
- **Native port.** Not part of this project. The platform contracts a port
  would need are incomplete. [Native boundaries](contracts/native-boundaries.md).
- **Jet Force Gemini builder.** The [handover](runlink-handover.md) covers one
  bounded example. A general builder is not done.

## Background

The records of the matching effort are in the
[`matching-complete` tag](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/tree/matching-complete/docs). The [November 2026 sprint plan](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/history/FINAL_SPRINT.md) set exit criteria for
items 1 to 3 and recorded the evidence gathered toward them. The sprint closed
before meeting those criteria.
