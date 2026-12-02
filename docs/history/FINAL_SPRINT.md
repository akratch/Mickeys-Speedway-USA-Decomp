# Final sprint for Mickey’s Speedway USA

> Historical record. The sprint closed in December 2026 before meeting these
> exit criteria. Open work is in the [roadmap](../ROADMAP.md).

The US executable reconstruction has reached 100% under the matching standard.
The final sprint must make the US build and its source understandable,
reproducible and maintainable from a clean checkout. The main work is to
establish overlay storage and reference ownership, then derive the final
layout from those inputs.

This plan treats US as the release target. PAL and JPN need separate matching
campaigns. Native readiness means delivering the contracts needed to start a
port. Implementing the port and finishing the general JFG builder are separate
projects. [Regional status](../REGIONAL_VERSIONS.md) · [Native boundaries](../native-boundaries.md) · [JFG guide](../runlink-handover.md)

## Release baseline

On 26 November 2026, GitHub `master` and the local integration branch were at
`cff461d3809ec0a0d6a178ed8d7d62ef1bd00a2a`. GitHub `campaign/unchain` was
at the earlier `281491f8423a151b3d21d1318b3d94b286a6b62e`. The October
release recorded an exact US ROM rebuild and passed all 151 tooling test files,
clean-room, docs, scoreboard, aliases and graph. Both public checks passed.
The stocktake recomputes tracked inventories. The ROM and full tooling results
come from the published release's recorded checks.
[October handoff](RELEASE_HANDOFF_2026-10-28.md) · [Clean-room CI](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/actions/runs/40770231707) · [Scoreboard CI](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/actions/runs/40770231672)

| Area | At the release baseline | Still open |
| --- | --- | --- |
| Executable bytes | 943,640 of 943,640 resolved. 445,308 resident C, 29,740 verified original assembly and 468,592 overlay C. | Preserve stock compiler output and exact linked identity. Review the 26 unnamed resident functions and document any evidence limits. |
| Overlay text | 104 of 106 nonempty modules have one text C owner. Module 32 is empty. | O001 has 11 text owners and O065 has two. Establish justified boundaries, compatible declarations and retained flags. |
| Initialized overlay storage | 55,084 of 61,312 bytes have canonical C owners (89.84%). Of 87 data-bearing modules, 50 are complete, 19 partial and 18 have no canonical C owner. | 6,228 bytes across 37 modules. The 224 diagnostic bytes contribute no ownership credit. |
| Relocation records | The comparison ledger records zero differences with compatibility inputs. | 4,904 records borrow authority, comprising 4,860 uses of 1,180 placeholder keys and 44 records in retained data. |
| Runtime layout | 32 modules use ordinary section-relative linking. The matching final link consumes 198 generated metadata objects. | 30 BSS header sizes, 20 placements and 22 readonly origins still borrow values. The bootstrap reads retained metadata. |
| Edited build | Registry declares 12 modules and 54 exports. Compatibility supplies 1,950 other export rows. Default selection is O075. | Admit the complete current graph and prove edits without retained layout or identity inputs. |
| Source review | 96 distinct candidates at the release baseline, with one added in the sprint lane. | Reconcile each finding with current source and audit for unlisted forms. |
| Native contracts | 107 verified assembly routines grouped in ten families. Several interface audits exist. | Complete the assembly and already-C boundaries and give each platform dependency a contract and a way to test it. |

The executable totals come from the release scoreboard. Overlay counts come
from the atlas ownership rule, borrowing ledger, edited registry and declared
Make rules. The review count is the union of names in the cleanup queue.
[Scoreboard](../../README.md#progress) · [Atlas](../../config/overlays.us.json) · [Borrowing ledger](../../config/runlink-residuals.us.json) · [Edited registry](../../config/runlink-edited.us.json) · [Cleanup queue](../cleanup-queue.md)

## Work verified in the sprint lane

A second checkout without a baserom exercises the standalone build tools and
source-only checks. After extraction in that checkout, the 3,600-record
checkpoint passed the final link, scoreboard, alias and overlay graph checks.
The packer and kit both reproduced the 693,360-byte retail region. The US ROM
rebuilt with the expected SHA-1. In the sprint lane, `gmake verify` also
rebuilt the 3,558-record checkpoint byte for byte and verified all 370
resident trap identities. Repeat these checks in a clean checkout at the
final candidate and run the edited build proof there.

O009's packet cursor has one C definition. Its camera reads use the existing
table definitions. The two control routines share a compatible state type.
The linked overlay preserves all 6,448 initialized bytes and 16 bytes of BSS.
The scoped packer reproduced all 149 relocation records in order, resolving
16 former placeholders from source. The second checkout rebuilt the US ROM
with 3,542 borrowed records remaining. O009 still borrows its BSS header size
and ten references into retained readonly data.
[O009 source](../../src/overlays/o009/overlay_009.c)

O001 owns the unfinished-racer count and mode selector in its BSS prefix.
Eleven overlays use these definitions through the existing two ORT rows.
The analysis link reproduced the retail region with zero differences and
cleared 70 borrowed records. The ledger now records 3,472. Both runlink
implementations reproduced the 693,360-byte retail region, and the full US
ROM rebuilt byte for byte. The O001 activation and O009 update functions
passed their individual promotion proofs. The rest of O001's BSS and its
initialized gaps still need owners.
[O001 source](../../src/overlays/o001/overlay_001.c)

The O009 smoothing constant now comes from the compiler's literal pool.
It adds four canonical initialized bytes and resolves two more relocation
records. This checkpoint rebuilt the full US ROM byte for byte with 3,470
borrowed records.

O002's collision overlay supplies its whole image from one C translation unit.
The ordinary module link reproduces 9,728 initialized bytes. The generated
module header takes its 128-byte BSS size from the linked section. All 295
ordered relocations agree, clearing 223 borrowed records. O011 binds 119
scalar references to its existing initialized definitions and passes the
full US rebuild in an independent checkout. The combined checkpoint rebuilt
the full US ROM byte for byte. The packer reports zero differences and
3,128 borrowed records across the project. The atlas assigns 55,272 of 61,312
initialized bytes to canonical C owners (90.15%). The 224 diagnostic bytes
are excluded.
[O002 source](../../src/overlays/o002/overlay_002.c) · [O011 source](../../src/overlays/o011/overlay_011.c)

The next checkpoint rebuilt the US ROM in the independent checkout and
reduced borrowing to 2,879 records. O011 resolved 150 references to the handle
arrays, background phases, pad index and resident imports. O046 resolved 64
references to the timer, resources and entry tables. O058 resolved 35 transition
references. The O046 callers and O099 provider now share the entry record and
function declaration. O002 also uses an early return for degenerate lines,
with the same instructions and relocations as before.
[O046 source](../../src/overlays/o046/overlay_046.c) · [O058 source](../../src/overlays/o058/overlay_058.c)

The O008 and O011 follow-up rebuilt the US ROM with 2,861 borrowed records
and zero packer differences. O008 shares one object and state type across
its update functions, and treats the variable-length pointer table as
following its fixed header. The configured compiler reported no warnings
for that translation unit. O011 resolved 18 references using the typed
background triangles, action word and controller-axis reloads.
[O008 source](../../src/overlays/o008/overlay_008.c) · [O011 source](../../src/overlays/o011/overlay_011.c)

O001 now declares the 64-entry value cache, four interpolation pointers,
path cursor and 32-record path pool in C. The compiler emits 7,072 bytes of
the 7,648-byte BSS allocation. The change clears 48 borrowed relocations.
The combined build has 2,813 borrowed records and zero packer differences.
It reproduces the US ROM byte for byte.
[O001 storage](../../src/overlays/o001/overlay_001.c) · [Residual ledger](../../config/runlink-residuals.us.json)

O001 also owns the collision shape pointers, the six-by-six pair table,
and both ends of its allocated path-record array. The same collision shape
and entry declarations serve O001, O002, and O003. The compiler emits 448
additional bytes of O001 storage and clears 38 borrowed relocation records.
The combined build reproduces the US ROM with 2,775 borrowed records.
[Shared collision types](../../include/overlays/collision_shape.h)

The independent path-record build also reproduces the US ROM. It adds the
four path-record pointers and associated counts to the C allocation, and
makes O001 and O086 use the same record and signed selected-index output.
The combined checkpoint rebuilds the US ROM with 2,583 borrowed records.
[Path record and callers](../../include/overlays/overlay_001.h)

The next independent build owns all 7,648 bytes of O001 BSS in C and 108
additional initialized bytes. The initialized input contains the build
failure slot, elapsed-frame value and object-class relation table. It
preserves the US image and resolves 368 records. One alias still lets IDO
emit the four reads of the active-state pointer in the original order.
[O001 initialized data](../../src/overlays/o001/overlay1BuildParameters.c)

The combined build reproduces the US ROM at 2,215 borrowed records. The
independent build also emits O001's four path-mode records from C, with
typed predicates, position writers and heading functions. The combined build
reproduces the US ROM at 2,200 borrowed records. The table clears nine
retained-data records and six placeholder uses.
[Path mode table](../../src/overlays/o001/overlay1PathModes.c)

Four more O001 read-only pools come directly from compiler output. The
build trims only their proved trailing alignment and retains 44 initialized
bytes. The ordered relocation tables match and four previously borrowed
placements now come from the link map.

For O062, the menu translation unit owns the initialized language-buffer
pointer. Seven overlays and two resident consumers use one declaration.
An isolated link puts the four-byte null initializer at its US boundary.
The edited DATA proof resolves all 14 O062 language-buffer relocation sites.
O062 also reads the C-owned resource-cache array at element six and uses the
shared C definitions for its three cursors. The held and newly pressed button
arrays have a C owner. O062 and O063 preserve their text and relocation sites
when reading the newly pressed mask through the shared declaration.
[Language buffer](../asset-loading.md#front-end-language-buffer) · [Array proof](../runlink-toolkit.md#resident-pointer-array-element-reads)

O045 uses the shared font scratch allocation and real font, allocator,
formatter and random-range identities. These replace ten placeholders across
23 records. The compiler emits four bytes for the descriptor-list head
and twelve bytes of alignment in BSS. The scoped retail link matches all 7,328
initialized bytes. The matching recipe checks the head is at the start of
BSS before rebinding. The packer derives all ten list-head `LOCAL` records
in the shipped order. O045 still borrows the BSS header size because its
matching recipe drops a duplicate compiler readonly pool. Its remaining
imports and exports still need proof.
[Residual ledger](../../config/runlink-residuals.us.json) · [Font interfaces](../native-boundaries.md#data-numerical-and-lifetime-assumptions-by-family)

O057 uses its own descriptor arrays, spawned-object list, selection state,
sound handle, position reference, mode object, colour cycle and menu output.
The scoped retail link matches all 28,944 initialized bytes and preserves
symbol positions in 448 bytes of BSS. The packer and kit reproduce all 2,204
ordered relocation records. They derive 76 additional `LOCAL` records from
that allocation, clearing 66 borrowed records. The menu-label input supplies
the runtime RO origin. The paths, animation state, sprite lists and other
initialized inputs supply another 328 relocation records from C definitions,
clearing 256 borrowed records. The grid packets, panel rectangles, mode and
unlock tables, menu labels and response constants supply 44 more records and
clear 42 borrowed records. Five texture slots and their compiler alignment
account for eight bytes now included in the unlock-label object. Four retained
inputs account for 40 initialized bytes, so the BSS header remains borrowed.
The edited layout and complete build proof remain open.
[O057 source](../../src/overlays/o057/overlay_057.c)

O101 now derives all 186 formerly borrowed local BSS records from the existing
order, root and node arrays in the shipped order. Construction and release
share one 20-byte node type. The initialized order counter supplies 44
records from the first pass. Nine typed DATA definitions supply another 168
for presentation state and event dispatch. The clock data and the expanded
order-counter conversion supply 52 more. Presentation builders index the
existing 113-entry pointer array directly, replacing the per-function views
and supplying 106 more records. The dispatcher reads 19 individually named
event streams, and each builder uses its own writable window label. These
two groups supply another 76 local records. The update, input and release
paths use the recorded callees and resident names, resolving all 25 remaining
`SYMBOL` records. The resident configuration cells still come from the
retained resident DATA.

Two references in the variant presentation builder still borrow the
order-counter identity. Using one name throughout that function shortened
the compiler's text by 16 bytes. The regular linker script and nine C
objects produce 76,864 exact initialized bytes and preserve the 4,048-byte
BSS allocation. In the scoped link, the production packer admits all nine
objects through its normal input checks and derives the BSS size using the
recorded linker subalignment. The edited layout remains open.
[O101 source](../../src/overlays/o101/overlay_101.c) · [Residual ledger](../../config/runlink-residuals.us.json)

O092 owns four 84-byte camera records. The resident caller uses the player
index, and O092 copies 84 bytes into the selected record. The scoped link
matches all 2,624 initialized bytes. The packer derives the 336-byte BSS
header size and both camera-record relocations from this allocation. The lane
has 28 borrowed BSS header sizes and 3,558 borrowed relocation records.
[O092 source](../../src/overlays/o092/overlay_092.c) · [Resident caller](../../src/main/charControl.c)

O003, O013, O057, O071, O094 and O101 now supply their runtime RO origins from
ordinary admitted C inputs. The packer and kit use those linker-map
placements, leaving 16 borrowed RO origins.
[Runlink toolkit](../runlink-toolkit.md) · [Residual ledger](../../config/runlink-residuals.us.json)

## What counts as finished

1. A new maintainer can follow the documented US setup using their verified
   input ROM. A second clean checkout reproduces the result using the documented
   versions and prerequisites. List the hosts actually tested.
2. Each overlay has evidenced translation-unit boundaries and compatible
   declarations. Every initialized or zero-initialized allocation has a real
   owner. Derive compiler padding separately. Give original resources explicit
   format and input contracts.
3. Current objects, resources and the ABI registry supply all runtime
   identities and layout. Generate records, headers, the ORT, the main table,
   boundaries and final positions. Require zero borrowed identities or layout
   inputs. Prove a cold build with old metadata and retained overlay images
   absent from its input graph.
4. The retail profile matches exactly. The editable profile supports the
   required section, module and export changes through the same declared inputs
   and rejects invalid changes with specific diagnostics.
5. Each source finding has an exact repair or a narrow retained form supported
   by independent review. Dummy operations, invented bounds, fake identities,
   incompatible declarations and unexplained source shaping block release.
   Preserve authentic target assembly and documented retail behavior.
6. The repo explains build, loader, resource formats, provenance and native
   interfaces. A contributor can reproduce a claim and prepare a small patch
   using the public instructions. An independent reviewer verifies the pinned
   candidate with the complete cold proof and uncached promotion census.

Keep the existing matching standard for already-exact maintenance. Require the
actual compiler output, complete allocation, ordered relocation identities and
linked bytes before changing a status. [Matching standard](../adr/0001-matching-standard.md) · [Instruction editing policy](../adr/0002-no-post-compile-instruction-editing.md) · [Maintenance and source review](../OVERLAY_STRUCTURE_SPRINT.md#structural-exit-criteria)

## Work order

### 1. Reproducible setup and proof inputs

- Exercise standalone toolchain setup without a reference checkout. List the
  pinned parser dependency and publish the exact asm-processor inputs.
  Prove one clean setup route before advertising additional hosts.
  Use the commit pinned in `requirements.txt` for Workbench. The version
  0.8.0 release wheel predates the stock-build declaration used by the
  promotion proof. A clean install of the pinned commit accepted that
  declaration and reproduced the O009 comparison.
- Audit mandatory commands for dependencies on sibling checkouts, ignored
  receipts, cached objects and unavailable history. The old O008 candidate
  adapter has been removed. Its historical authority and the accepted proof
  path are documented in the October handoff.
- Reconcile older mirror workflow guidance with the canonical landing script.
  Give maintainers one release procedure and keep CI claims limited to its
  actual coverage. No-ROM checks should run without private material.
- The Mickey graph check uses compiled function boundaries, dependency edges
  and call sites from a Mickey build. The full comparison still verifies
  the scores and calibration with a built JFG reference. Run both when
  verifying the release report.
  [Graph checker](../../tools/overlay_graph_match.py) · [Reference builds](../references.md)

Exit when a second checkout can follow setup, run the public checks and find
every prerequisite for the private proof. [Setup](../../README.md#setup) · [October handoff](RELEASE_HANDOFF_2026-10-28.md#remaining-evidence-and-source-work) · [Build and proof tools](../tools.md)

### 2. Overlay storage and module ownership

Review related providers together. Close shared owners before revising their
callers. Record the declaration, extent, alignment, relocation identities and
linked ranges for each packet. Reconcile O001 and O065 during this work so
boundaries and flag choices follow ownership evidence. At the current
checkpoint O008 (181), O060 (173), O058 (162), O057 (160) and O046 (122)
account for 798 of the 2,200 borrowed records. Trace the sites to their
providers first so each proved allocation can resolve all of its consumers.
O001 has 106 placeholder uses. Its largest remaining compiled read-only
input includes a jump table whose targets lie inside the dispatch function.
O011 has six borrowed records for the initial axis reads. The unreferenced
initialized ranges need separate evidence.
O057's remaining records cover 154 resident
references, four overlay calls and two references to the retained node-value
table. O101 has four remaining `LOCAL` records. Two refer to the order counter
and two carry the tagged clock-triangle address. Investigate the largest unowned
initialized ranges in parallel.
[Residual ledger](../../config/runlink-residuals.us.json)

Canonical C accounts for 55,488 of 61,312 initialized bytes. The remaining
5,824 bytes span 36 modules.

| Initialized storage still without a canonical C owner | Modules and bytes |
| --- | --- |
| 256 bytes or more | O009 760 · O008 720 · O058 516 · O001 416 · O094 304 · O021 272 · O046 256 |
| 80 to 255 bytes | O051 228 · O012 204 · O070 192 · O096 192 · O099 192 · O067 176 · O086 160 · O041 112 · O043 112 · O060 84 · O007 80 · O020 80 |
| Under 80 bytes | O050 76 · O059 72 · O011 64 · O068 64 · O087 64 · O090 64 · O100 64 · O049 48 · O057 40 · O004 32 · O029 32 · O055 32 · O084 32 · O098 32 · O053 20 · O018 16 · O083 16 |

Investigate the shared initialized prefixes in O008, O009 and O094 together.
The first 720 bytes of O008 and O009 initialized storage match a resident
copy beginning at `D_800794C0`. O094 starts with the same final 304 bytes.
The first 416 bytes contain 13 padded event labels. The final 304 bytes
contain 19 records with two floating-point fields and eight zero bytes each.
The overlay relocation and export census found no references to the overlay
copies and no relocation sites inside them. The linked input objects had no
data-address relocations into the resident copy. Trace the four copies to
identify their field meanings and owner. Classify O018's 16-byte protocol
input before changing its extent. Inventory resource formats and record
which support building, round trips and rejection of malformed inputs.
Use project-owned fixtures for tool tests. Update the atlas and borrowing
ledger after each integration. Exit when every allocation, placement and
origin has an evidenced source or resource owner.
[Storage cases](../OVERLAY_STRUCTURE_SPRINT.md) · [Asset contracts](../asset-loading.md)

### 3. Generate and link from the current graph

Declare ordered producers, flags, resources, imported and exported definitions,
and entry roles. Give module and export IDs a stable ABI where required.
Compute ROM positions from actual output sizes and alignment. Identify every
reference by its real definition, including module and section when several
definitions share a numerical address.

The editable packer can now bind O002's 215 BSS references and four DATA
references to actual static objects. IDO compiles a separate copy of the
preprocessed source with file-scope `sizeof` declarations. The check joins
the resulting sizes to the original compiler anchors and ordinary linked
symbols, and verifies that the probe preserved the initialized bytes and
ordered relocations. The link consumes the original objects. A test grows a
typed static array and checks the new allocation and emitted relocation records.

The edited build now generates all 295 O002 relocations, including four
calls into O001. It links the ordered O001 text inputs, obtains
`overlay1GetEntry` and `overlay1GetEntryIndex` from that link, and checks
their final allocations. O002's old image, header, tables and export rows
were overwritten in the input control. The build still reproduced the US
ROM. With 32 additional TEXT bytes and 48 additional BSS bytes it linked
again and emitted 297 records. A conflicting outside O001 export address
failed before publication. The surrounding modules still use the outside
compatibility image. The complete source selection must cover the whole
provider graph, including O001's outgoing calls.
[Editable build example](../runlink-toolkit.md#cross-overlay-function-imports) · [Static extent proof](../../tools/static_extent_probe.py)

The edited build emits all 375 resident relocation records and 1,956 of
2,004 export rows from current link inputs. A control overwrote the
corresponding retail inputs and the old regions for all 22 registered
overlays. The build regenerated their 1,028 records and reproduced the US
ROM. The outside catalog still supplies 48 export rows and 17,514 overlay
records, plus the unselected images and headers. Replace these inputs
using the same declared ownership and final allocation checks.

O064 proves two function-local static allocations and indexed reads of
resident arrays. A second control moved the O064 export eight bytes and
proved the resident callback still resolves through its original export row.
O092 takes the extent of its four camera records from IDO and reads a signed
resident flag through the C definition shared by the object loader and its
overlay callers. It regenerates all 40 relocation records, including its
imports from O001 and O008.

O042 derives both initialized motion-blur flags from resident C. It
regenerates all 64 relocations and derives the resume entry from the
exported function. The resident draw loop and completion routine use
the flags to coordinate blur submissions.

O010 regenerates all 41 records. The resident font source owns 1,376
bytes containing the mode, resource and glyph pointers, the 32 text
entries, eight windows and four spacing pointers. The compiler emits
array-base and one-past addresses for the counted loops. Effective
declarations, untouched relocation operands and the linked provider
agree on all three allocations.

O027 needs a proved integer representation for graphics command addresses.
O079's initial-scale load compiles exactly against a real scalar at the
start of its constant pool. Its spawn counter is an integer at offset
0x14 of the motion-table range. A five-coefficient candidate preserves
the code and initialized data, and its range still needs a caller proof.
The union candidate preserves the overlapping views and changes two
compiler words in the spawn code. A separate compiler build reproduced
the whole readonly pool when the initializer used its float literal.
The edited trial with O079's actual callback reaches the resident save
state. The EEPROM load and save routines use 24 bytes at that address.
O079 declares a 16-byte prefix, while other consumers use different
views. Recover one shared type and allocation before proving the full
linked layout and ordered records.
[EEPROM load and save](../../src/main/saves.c#L729)
[Resident tables](../runlink-toolkit.md#resident-relocation-and-export-tables)

Feed the ordinary final link with metadata generated from those inputs. Retire
per-object aliases, forced passes, filters, wrappers and borrowed geometry once
their replacements are proved. Audit the complete input closure, including the
bootstrap. [Runlink toolkit](../runlink-toolkit.md) · [Overlay build flow](../CONTRIBUTING.md#overlay-build-flow)

Exercise TEXT, DATA, readonly and BSS growth, moved exports, local and
cross-overlay calls, DATA-site pointers, split-address pairs and resident-table
growth. Prove module and export addition, unreferenced removal under the stated
ID rules, and refusal of removals that leave dependencies. Test wrong owners,
duplicate or missing definitions, stale inputs, broken relocation pairs and
unsupported encodings. Exit with a cold exact retail proof, a successful edited
layout and zero borrowing.

### 4. Source review and native handoff

Reconcile the 97 queue entries against current definitions. Group work by the
actual compiler constraint. Review each change for semantics, integer widths,
type compatibility, pointer lifetime and scope. Use address labels when the
evidence falls short of a semantic name. Give each deliberate retained form an
evidence-backed explanation and check the surrounding functions for similar
issues. [Source review queue](../cleanup-queue.md) · [Retail behavior decision](../adr/0019-preserve-retail-loop-defect.md)

Audit existing C as well as the verified assembly. Cover numerical behavior,
alignment, byte order, serialized pointer rebasing, extents, ownership,
resource lifetimes, overlay unload and calls, interrupts, cache order, PI/DMA
and RSP/RDP. Each contract identifies callers, providers, required behavior and
tests for a future implementation. [Native boundaries](../native-boundaries.md)

Keep README focused on setup, progress and where to start. Organize the
project documentation by purpose, with current build, source map, ABI, resources and
review instructions up front. Keep historical evidence reachable and preserve
links that tools consume. Refresh derived claims and retain donor attribution
and AI-assistance disclosure. Have the final reviewer choose representative
resident and overlay code, trace the evidence and reproduce its checks.

The JFG handover already explains the loader, Splat recovery hints and the
module-79 edit. Revisit it once Mickey's general build is proved and state
which parts transfer. Retain the limits of the JFG evidence and the project's
contribution policy. [JFG guide](../runlink-handover.md)

### 5. Candidate freeze and publication

Use the standard landing procedure on a pinned candidate. Capture the build
inputs and reference prerequisites before the freeze so a second maintainer
can run the same checks. Keep private ROM
inputs and detailed binary receipts out of public history. Publish a short
acceptance record with the source commit, digest, tested host, tool versions,
command results, ownership totals and remaining limitations.
[Landing procedure](../CONTRIBUTING.md#publish-a-verified-release)

| Required proof | Acceptance |
| --- | --- |
| Clean setup and build | An independent checkout follows the published instructions and records US SHA1 `507341c0a40ca3e9a7cee969b396ee53facfb548`. Use a cold checkout without private receipts or warm caches. |
| Repository checks | `cleanroom`, `check-docs`, `check-tooling`, `check-scoreboard`, `check-overlay-syms`, `check-overlay-graph-local`, `check-objdiff-config` and `check-nonmatching-builds` pass. Run `check-overlay-graph` with the JFG reference for the full calibration. Record the prerequisites and explain any skips. |
| Runlink | `check-runlink-tables`, `check-runlink-kit` and `check-editable-layout` pass. The full residual ledger matches the current output and records zero borrowing. Generalized edits and missing-input controls pass. |
| Promotion census | Freeze inputs, then run `check-promotion-proofs` with `PROMOTION_CENSUS_ARGS="--no-build --no-cache --require-coverage"`. Require zero failures and zero uncovered targets. |
| Review and handoff | Review confirms the build, provenance, representative source and native contracts. Verify the remote commit and public checks after landing. |

The earlier `22de4d6c2` release recorded 2,185 uncached proofs with zero failures
and zero uncovered targets. Recompute coverage on the final tree. A failure
reopens the specific packet and its dependent claims.
[Structural checkpoint](../OVERLAY_STRUCTURE_SPRINT.md#current-evidence) · [October release limits](RELEASE_HANDOFF_2026-10-28.md#remaining-evidence-and-source-work)

## Public practice to match

Super Mario 64 gives readers a short setup, exact hashes by version and a
separate status for naming and documentation. Ocarina of Time lists supported
targets and gives contributors clear build options. Paper Mario separates
platform setup from its contribution guide and shows how to check a function's
output. Match that clarity about setup and scope. Mickey's extra standard is to
make its overlay ownership and layout claims reproducible without the original
author's workstation.
[Super Mario 64](https://github.com/n64decomp/sm64#super-mario-64) · [Ocarina of Time](https://github.com/zeldaret/oot#readme) · [Paper Mario setup](https://github.com/pmret/papermario/blob/main/SETUP.md) · [Paper Mario contribution guide](https://github.com/pmret/papermario/blob/main/CONTRIBUTING.md)
