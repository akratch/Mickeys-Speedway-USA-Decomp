# The overlay system

This document describes how *Mickey's Speedway USA* loads code at run time and
how this repository builds and checks that code. It covers the runtime linker
in `src/main/runlink.c`, the tables it reads, where those tables sit in the
ROM, how resident C names overlay functions, the module manifest, and the
packer that regenerates the tables from compiled objects. It is written for a
contributor who needs to read or change overlay code, or a tool that touches
the runtime tables. Naming rules and evidence tiers are defined in
[the module map](modules.md). The host build is summarised in
[the overlay build flow](CONTRIBUTING.md#overlay-build-flow).

## Terms

| Term | Meaning |
|---|---|
| module, overlay | One of the 107 code images the runtime linker loads on demand. Overlay *n* is ROM header *n* - 1. |
| resident segment | The `main` segment, always loaded. The runtime linker treats it as overlay 0. |
| ORT | `overlayRomTable`, the export table: one row per symbol that a relocation can name. |
| main table | `mainRelocTable`, the relocation records for resident sites that refer to overlays. |
| table 1, table 2 | A module's two relocation tables, sized by `relocTableSize` and `relocTableSize2` in its header. |
| SYMBOL, LOCAL, JUMP, DATA | The four linkage operations of a relocation record (`RELOC_OP_*` in `include/game/runlink.h`). |

## The dangling-jump trap

The resident segment carries a runtime linker from the Rare engine lineage
shared with Diddy Kong Racing and Jet Force Gemini (JFG). Its C is ROM
`0x323E0`–`0x33FA0` (`src/main/runlink.c`). The trap routine
`TrapDanglingJump` follows at `0x33FA0`–`0x34180` (VRAM `0x800333A0`) and is
kept as [verified assembly](VERIFIED_ASSEMBLY.md): its whole text matches the
object built from JFG's hand-written `trapDanglingJump.s`, with relocated
fields masked.

A call from resident code to a function in an overlay that is not loaded works
as follows:

1. The call site is a `jal` to `TrapDanglingJump`. The shipped ROM holds that
   instruction at every such site.
2. `TrapDanglingJump` saves every argument and return register of the
   interrupted call (`a0`–`a3`, `f12`–`f15`, `v0`, `v1`) and computes
   `ra - 8`, the address of the `jal` that reached it.
3. It searches `mainRelocTable` for the entry whose call site is that address.
   The entry gives an index into `overlayRomTable`.
4. That 4-byte ORT row holds a 12-bit overlay number and a 20-bit offset into
   the overlay (`RomTableEntry`).
5. `runlinkDownloadCode` loads and relocates the overlay (see
   [Loading a module](#loading-a-module)).
6. The trap computes `overlayTable[n].vramBase + offset`, restores the
   argument registers and jumps to the real function. The caller sees an
   ordinary call.

`void TrapDanglingJump(void)` in `runlink.c` declares the routine's address.
It is not the signature of the calls it forwards: each forwarded call keeps
the argument registers, stack arguments and return value of the export it
reaches.

References that are not calls use the same routine. When a relocation names
a symbol in an unloaded module, `ResolveRelocAddress` patches an `R_MIPS_26`
or `R_MIPS_32` site with the address of `TrapDanglingJump`, and a `HI16`/`LO16`
pair with the address of the sentinel `D_800D2DC4`. A function pointer stored
in data therefore also holds the trap until its module loads.
`runlinkEnsureJumpIsValid` handles such a pointer: given a slot that holds the
trap address, it finds the relocation record that patches the slot and loads
the target module.

## The runtime linker

`src/main/runlink.c` is one translation unit, compiled at `-O2 -mips2 -32`.
Every function in it is matched C. Names that follow JFG's published decomp
carry `PROVENANCE` notes in the source; the evidence tier of each name is in
`symbol_addrs.us.txt`.

| Function | VRAM | Size | Role |
|---|---|---:|---|
| `GetSymbolName` | `0x800317E0` | `0x10` | Returns the constant string `"unknown"`. The retail build ships the symbol-name lookup as a stub, and the ROM has no symbol-name table. |
| `ResolveRelocAddress` | `0x800317F0` | `0x188` | Turns one relocation record into a target address. |
| `PatchInstruction` | `0x80031978` | `0xB8` | Writes an address into a word, a `j`/`jal` target or an immediate, then invalidates that word in the instruction cache. |
| `ProcessRelocationEntry` | `0x80031A30` | `0x248` | Applies one record. A `HI16` record consumes its `LO16` partner and returns 2. |
| `runlinkDownloadCode` | `0x80031C78` | `0x478` | Loads, relocates and initializes one module. |
| `runlinkEnsureJumpIsValid` | `0x800320F0` | `0x194` | Loads the module behind a stored function pointer that still holds the trap. |
| `runlinkIsModuleLoaded` | `0x80032284` | `0x18` | Returns the module's `vramBase`, zero when not loaded. |
| `runlinkCallResumeFunction` | `0x8003229C` | `0x9C` | Resumes a pending module if needed, then calls its resume entry point. |
| `runlinkFreeCode` | `0x80032338` | `0x2E0` | Cancels a pending load or frees a loaded module, clears its link slot, and unpatches references to it in every other loaded module. |
| `runlinkUnloadOverlay` | `0x80032618` | `0x208` | Frees a module or cancels its pending allocation, and points references to it back at the trap. |
| `runlinkFlushModules` | `0x80032820` | `0xAC` | Unloads every module in descending order, then frees and clears all pending-load slots. |
| `runlinkInit` | `0x800328CC` | `0x248` | Copies the three tables out of ROM at boot. Called once, from `mainInitGame`. |
| `runlinkSuspendCode` | `0x80032B14` | `0xE4` | Records a loaded module's address in a pending-load slot, unloads it, and reserves its address range. |
| `runlinkResumeCode` | `0x80032BF8` | `0x3E8` | Reloads a suspended module at its reserved address and relocates it. |
| `runlinkResumeAll` | `0x80032FE0` | `0x60` | Resumes every pending-load slot not marked `0xFFB`. |
| `SetLinkSlot` | `0x80033040` | `0x50` | Writes both fields of one link slot. |
| `runlinkTick` | `0x80033090` | `0xBC` | Ages the link-slot counters and frees a module when its counter reaches zero. |
| `ReleaseUnusedLinkSlots` | `0x8003314C` | `0x98` | Frees every module whose slot has a tag and a zero use count. |
| `runlinkGetAddressInfo` | `0x800331E4` | `0x1B0` | Maps an address to (module, offset). The debug monitor uses it to print `Module %d at %08x`. |

`runlinkInit` sizes the resident module's synthesized header from four
section anchors. The comment above the `runlinkCodeEnd` definitions in
`runlink.c` explains why the code end and data start, and the data end and
BSS start, are spelled through different symbols at the same address.

### Loading a module

`runlinkDownloadCode` does the following for module *n*:

1. Allocates one block for text, initialized data, BSS and table 1, and
   stores its address in `overlayTable[n].vramBase`.
2. Copies table 2 from ROM into a temporary allocation.
3. Copies text and data from ROM, clears the BSS, and copies table 1 to the
   space after the BSS (`relocBase`). It then invalidates the module's text
   in the instruction cache.
4. Applies table 2, then frees it.
5. Applies table 1. Table 1 stays in memory.
6. Walks the retained table 1 of every other loaded module, and the main
   table, and applies each `SYMBOL` or `DATA` record whose target is module
   *n*. This step points references that held the trap at the new code.
7. Calls the module's init entry point, `vramBase + initFunction`, when
   `initFunction` is not -1.

Table 2 therefore holds fixups needed only once, after placement. Table 1
holds references whose targets can come and go: `runlinkFreeCode` and
`runlinkUnloadOverlay` walk the retained tables again to unpatch them.

Nothing in this path decompresses. Both `runlinkInit` and
`runlinkDownloadCode` copy through `romCopy`, which issues `osPiStartDma` in
`0x400`-byte chunks. Neither reaches the resident gzip decompressor at ROM
`0x4EA60` that the asset loader uses.

### Resolving a record

`ResolveRelocAddress` resolves the four operations as follows:

| Operation | Target address |
|---|---|
| `SYMBOL` | The ORT row's module base plus its offset. Overlay numbers `0xFFD` and `0xFFE` select the resident data section, and `0xFFF` the resident BSS. An unloaded module resolves to the trap or the sentinel, as above. |
| `LOCAL` | The module's own base plus the record's index. For `R_MIPS_32`, the word already at the site is added. |
| `JUMP` | The module's own base plus the target field already in the `j`/`jal`, shifted left two. |
| `DATA` | As `SYMBOL`, with the patch site in the data section. |

The stored image therefore holds the record's stored addend at each
relocation site. It does not hold a final address.
[The relocation surface](reloc-surface.md#the-addend-model) explains how C source
reproduces those stored words.

## The tables

`runlinkInit` writes six BSS variables. Nothing else writes them.

| Symbol | VRAM | Element | Stride | Filled from |
|---|---|---|---|---|
| `overlayTable` | `0x800D2D90` | `OverlayHeader` | `0x20` | ROM `0x184B680`, stored from entry 1 |
| `mainRelocTable` | `0x800D2D94` | `RelocTableEntry` | `0x8` | ROM `0x1848B74` |
| `overlayRomTable` | `0x800D2D98` | `RomTableEntry` | `0x4` | ROM `0x1849730` |
| `overlayCount` | `0x800D2D9C` | count, 108 | | `(0xD60 >> 5) + 1` |
| `mainRelocTableCount` | `0x800D2DA0` | count, 375 | | the word at ROM `0x1848B70` |
| `linkSlotTable` | `0x800D2E48` | `LinkSlot` | `0x2` | allocated and zeroed |

`overlayCount` is 108 and the ROM has 107 headers. `runlinkInit` synthesizes
entry 0 for the resident segment, so overlay *n* is ROM header *n* - 1. It
also adds the module region's base, ROM `0x184C3E0`, to every header's
`romAddress`, and fills the sixteen pending-load slots with `0xFFB`, the
empty marker.

`overlayCount` bounds both the header table and the link-slot table, so there
is one link slot per overlay. The meaning of `LinkSlot`'s two fields, a 10-bit
`tag` and a 6-bit `useCount`, is inferred from that and from
`ReleaseUnusedLinkSlots`.

All structures are defined in `include/game/runlink.h`, whose comments give
the evidence for every field:

- `OverlayHeader`: `vramBase`, `romAddress`, `textSize`, `dataSize` (data and
  read-only data together), `bssSize`, the two relocation table sizes in
  bytes, `initFunction` and `resumeFunction`. JFG calls the field at `0x10`
  `rodataSize`. In Mickey it contributes no ROM bytes and is the BSS size.
- `RomTableEntry`: 12-bit overlay number above a 20-bit offset. Numbers
  `0xFFD`–`0xFFF` are the reserved section selectors.
- `RelocTableEntry`: the ORT index at `+0x00`, then the call site as a 24-bit
  offset from `0x80000450` above an 8-bit flags field at `+0x04`. JFG's header
  declares the two words in the opposite order. Mickey's reader decides the
  order used here.
- `RelocationEntry`: a symbol index, then a 24-bit target offset above a flags
  byte. The high nibble is the ELF relocation type (`R_MIPS_32`, `_26`,
  `_HI16`, `_LO16`: 2, 4, 5, 6) and the low nibble the linkage operation.

## Where the tables are in ROM

The tables and module images are four blocks, stored flat and uncompressed,
back to back. They are `bin` segments in `mickey.us.yaml`.

| ROM | Size | Contents |
|---|---|---|
| `0x1848B70` | `0x4` | `u32 mainRelocTableCount`, 375 |
| `0x1848B74` | `0xBBC` | `RelocTableEntry[375]`, then four bytes of padding |
| `0x1849730` | `0x1F50` | `RomTableEntry[2004]` |
| `0x184B680` | `0xD60` | `OverlayHeader[107]` |
| `0x184C3E0` | `0xA5C00` | the 107 module images, each `[text][data][table 1][table 2]` |

`runlinkInit` computes each block's size from the linker symbols of these
segments, allocates it and copies it. It sets `mainRelocTable` to the copy
plus 4, past the count word. Decoding 8-byte entries from `0x1848B70` instead
reads every entry one word out of phase.

`gmake overlay-tables` (`tools/overlay_tables.py`) decodes all four blocks
from the baserom and checks the layout on every run:

- For all 107 modules, `next.romAddress - this.romAddress` equals
  `textSize + dataSize + relocTableSize + relocTableSize2`. The last module
  ends at `0x18F1FE0`, the start of `rom_fill`. No read-only-data term fits
  this sum, which is why the header field at `0x10` is the BSS size.
- 370 of the 375 main-table entries name a call site whose ROM word is
  `jal TrapDanglingJump`. The other five are two `HI16`/`LO16` `SYMBOL` pairs
  that load the address of `D_800D2DC4` and one `R_MIPS_32` `DATA` record
  that patches a data word, which is what their flags bytes say.
- `clone/clone.c`'s two `__FILE__` strings, located independently in the
  ROM, fall in overlay 43's initialized data at module offsets `0x1500` and
  `0x1510`.
- Every header has `vramBase == 0` and a strictly increasing `romAddress`.
  Modules ship unrelocated and are placed at load time.

The census of all module records, from `config/overlays.us.json`:

| Measure | Count |
|---|---:|
| module relocation records | 18,542 |
| in table 1 / table 2 | 6,943 / 11,599 |
| `SYMBOL` / `LOCAL` / `JUMP` | 7,346 / 10,578 / 618 |
| `R_MIPS_26` / `HI16` / `LO16` / `R_MIPS_32` | 4,834 / 6,480 / 6,526 / 702 |
| references to selector `0xFFF` / `0xFFD` | 1,824 / 1,146 |
| cross-overlay records / directed module edges | 608 / 97 |

## Resident calls into overlays

The `jal` at a trap site encodes only `TrapDanglingJump`. Which overlay
function the site calls is data, in the main table. The C states it anyway,
as JFG's decomp does with its `tools/patch_symbols.py` and
`overlay_funcs_to_trap.txt`:

- Resident C calls each overlay export by the export's own name. Each export
  is declared in `include/game/overlay_exports.h`.
- After a resident object compiles and its own `POSTPROCESS` runs,
  `tools/trap_names.py rename` renames every undefined reference to a name
  in `config/overlay_funcs_to_trap.us.txt` to `TrapDanglingJump`. Only symbol
  names change. The instruction words, relocation offsets and types, and the
  linked ROM are what a literal `TrapDanglingJump(...)` call produces.
- The rename refuses a listed name that the object defines, a listed name
  referenced by anything other than a `.text` `R_MIPS_26` call or a
  zero-addend `.data` `R_MIPS_32` callback, and an undefined name spelled like
  an overlay export (`func_overlay_NNN_...`, `overlayN...`) that the list
  lacks. It writes a `.trapsites` sidecar beside the object that records the
  C-level name at every renamed site.

The list is generated. `gmake trap-names` follows every main-table record
whose call-site word is the trap `jal`, through its ORT row to (overlay,
offset), to the function the linked ELF defines there. It takes that
function's semantic name when it has exactly one, and its generated
`func_overlay_NNN_...` name otherwise. The list holds 314 names: the exports
the 370 trap calls reach, and one that a resident data callback names. That
callback is the first slot of the four-entry texture callback array in
`src/main/fxTextureCallbacks.c`, which names overlay 64's procedural texture
export. Ordinary linking fills the slot with the trap address.

After the ROM hash matches, `gmake verify` runs `tools/trap_names.py check`
(also available alone as `gmake check-trap-names`). It requires that:

- the name the C used at each site, read from the sidecar, is a function that
  site's ORT row targets;
- no resident C calls `TrapDanglingJump` literally;
- the list equals what the tables generate;
- the site's ORT target agrees with the atlas's `resident_inbound` row.

A swapped callee leaves the ROM hash unchanged, so this check is the gate
that catches it.

A declaration in `overlay_exports.h` is the overlay definition's own
prototype, with overlay-private or untyped pointer types spelled `void *`.
One declaration is old-style, `T name();`, tagged `[arity]`:
`func_overlay_029_F00010C4_187E374` reads two arguments, but its resident
caller `func_80056274` passes a third, which uopt keeps live across a `sqrtf`
call. Removing that argument changes the caller's code, so the original
call had three arguments. The header's comment defines the tags.

Typed weak aliases cannot replace this arrangement under IDO. IDO turns
`#pragma weak name = extern_symbol` into a weak undefined symbol named
`name`, so every alias would still need a rename before the link.

To rename an overlay export that resident code calls, run `gmake trap-names`,
then update the resident call and its declaration. The rename step reports
any stale spelling it finds.

## The module manifest

`config/overlays.us.json`, generated by `tools/overlay_atlas.py`, is the
canonical projection of the shipped tables. For every module it records the
ROM and section ranges, BSS size, entry points, exports with their ORT rows,
resident callers, imports, relocation census and text and data ownership. Its
`dependency_graph` lists every directed cross-overlay edge with its record
count. The same tool writes the generated overlay block in `mickey.us.yaml`.

```sh
gmake overlay-atlas          # regenerate both in memory; fail on drift
gmake overlay-atlas-write    # update the tracked JSON and yaml block
python3 tools/overlay_atlas.py --overlay 61   # one module in detail
```

| Surface | Total |
|---|---:|
| headers / non-empty modules | 107 / 106 |
| text | 469,264 bytes |
| initialized data and read-only data | 61,312 bytes |
| BSS | 77,680 bytes |
| ORT rows | 2,004 |

Overlay 32 is a real header with zero length. It appears in the manifest and
has no ROM segment. Seven modules declare header entry points: overlays 3 and
6 have an init entry, and overlays 1, 13, 16, 33 and 42 a resume entry.

The header gives one size for initialized data and read-only data together.
The manifest therefore calls that range `data_rodata` and does not invent a
split.

### Addresses and identity

Every shipped `vramBase` is zero, so the build links every module at the
synthetic address `0xF0000000`. That value is a link address only, and never a
claim about where a module runs. Its low 28 bits are zero, so an intra-module
`jal` linked there carries the same target field as the shipped `JUMP` site.

Because all modules share that address, an overlay symbol is identified by
`(overlay, section, byte offset)`, and a bare synthetic address is not unique.
A generated name such as `func_overlay_001_F0002B4C_184EF2C` encodes the
overlay, the synthetic address and the ROM address.

Every module segment shares one splat `exclusive_ram_id`, which splat uses to
keep symbols from mutually exclusive segments apart. Distinct IDs would leak
one module's local labels into another.

The relocation-table segments use `subalign: 0x1`. The tables are only 8-byte
aligned, and the linker's default input alignment would insert bytes the ROM
does not have.

### Module identities

Each module's role is described at the top of its source file. These modules
have an identity tied to evidence outside Mickey:

| Overlay | Identity | Evidence |
|---:|---|---|
| 5 | Audio start-up. Its static libaudio bank patcher (`alSeqFileNew` to `_bnkfPatchWaveTable`) is adapted from DKR. | DKR `bnkf.c`; `PROVENANCE` in `src/overlays/o005/overlay_005.c` |
| 43 | Clone submission. | `clone/clone.c`'s `__FILE__` strings in its initialized data |
| 45 | The shared resource-descriptor API: `overlay45CreateDescriptor` (`+0x00C`), `overlay45ReleaseDescriptor` (`+0x270`), `overlay45SetMode` (`+0x1BE0`). | Target of 298 cross-overlay records from 11 modules, the most of any module |
| 49 | `refractOutput` | JFG overlay 2 body and name |
| 61 | The Controller Pak menu. | File-extension selection shares semantics with DKR `save_data.c`; no DKR name is adopted |
| 106 | `osRamTest3_6105` | Whole text matches JFG overlay 144 |
| 107 | `osRamTest4_6105` | Whole text matches JFG overlay 156 |

`config/overlay-donors.us.json` records, per module, the result of scanning
pinned DKR and JFG builds for exact donors (`gmake overlay-donors`).
[The overlay graph comparison](overlay-graph.md) proposes structural
correspondences with JFG's modules.

## Module source and build

Each module's source lives in `src/overlays/oNNN/`. The layout follows
[ADR 0006](adr/0006-overlay-source-layout.md): one translation unit per module,
`overlay_NNN.c`, with functions in ROM order, over shared headers in
`include/overlays/`. Additional files in a module directory own initialized
data that the module's text does not define. Overlay 1 and overlay 65 have
more than one text translation unit; merging them is open work (see
[the roadmap](ROADMAP.md#3-source-quality-and-names)).

Source rules that follow from the runtime format:

- A function without an ORT row is `static`, and calls to it are `JUMP`
  records, as in the ROM. A function that nothing in its translation unit
  names, such as one reached only through a stored pointer, stays extern,
  because IDO deletes an unreferenced static function.
- Overlay objects compile at `-O2 -mips2 -32`. Per-object additions,
  `-Wab,-r4300_mul` and `-Wo,-loopunroll,0`, are listed in `mk/overlays.mk`
  and the `mk/overlay_NNN.mk` files beside the evidence for each.
- `tools/static_symbols.py` adds a sized local function symbol for each
  static function from the object's `.mdebug`, because IDO writes no ELF
  symbol for a static function.
- A compiler-private literal pool or jump table that duplicates bytes the
  module's retained data already owns is dropped after its digest is
  checked, and its relocations are rebound to the retained copy. The rules
  are in `mk/`, and [ADR 0002](adr/0002-no-post-compile-instruction-editing.md)
  defines which object edits are allowed.
- References to other modules and to resident symbols are written against
  placeholder names whose linked values reproduce the stored addends.
  `gmake overlay-syms` generates those values (`overlay_undefined_syms.us.txt`)
  and the resident-call renames (`mk/overlay_resident_rebinds.generated.mk`).
  See [the relocation surface](reloc-surface.md).
- A complete single-TU module listed in `MODULE_LINKED_OVERLAYS` links its
  sections at independent zero bases through `tools/link_overlay_module.py`
  ([ADR 0021](adr/0021-source-module-linking.md)).

The object recipe runs, in order: the compile, the static-symbol step, the
module link where selected, `POSTPROCESS`, the surface rebinds and, for
resident objects only, the trap rename. Promoting an overlay function follows
[the documented sequence](CONTRIBUTING.md#promoting-an-overlay-function).

## The runlink packer

`tools/runlink_pack.py` rebuilds all four ROM blocks from compiled objects:
every module's header, table 1 and table 2, the ORT and the main table. It
compares the result with the shipped blocks and classifies every difference.

The build uses its output. The ordinary splat script first links
`build/runlink/bootstrap.elf` with the extracted tables. The packer reads that
link and emits the metadata bins, and the final link replaces the extracted
tables with them. [The runlink kit](runlink-toolkit.md#fixed-layout-final-consumers)
documents that step.

```sh
gmake runlink-raw            # raw overlay objects -> build/runlink_raw/
gmake runlink-ort            # regenerate config/runlink-ort.us.txt
gmake check-runlink-tables   # the gate (also in tools/gates.sh --promotion)
gmake runlink-residuals      # rewrite config/runlink-residuals.us.json
tools/runlink_pack.py compare -v   # every residual, expected and got, by name
tools/runlink_pack.py pack         # write the tables under build/runlink/
tools/runlink_pack.py region       # byte-compare the whole overlay region
```

The table comparisons need the baserom and a linked build, so they do not run
in CI. `gmake runlink-ort` reads only the export registry.

### Inputs

- **Raw overlay objects.** `gmake runlink-raw` reruns make with
  `RUNLINK_RAW=1`, which compiles every overlay source into
  `build/runlink_raw/` with its configured rule and flags. The module link,
  `POSTPROCESS`, the surface rebinds and the trap rename are off, so the
  packer reads what the compiler emitted. The ordinary build's objects are
  not touched.
- **The manifest.** `config/overlays.us.json` gives object order and text
  placement.
- **The ordinary build.** The linked ELF supplies resident and overlay
  symbols. The map supplies resident link order and each module's text and
  data image. The resident objects and their `.trapsites` sidecars supply the
  main table.
- **The ORT name list.** `config/runlink-ort.us.txt` holds one `<row> <name>`
  line per ORT row and an `entry <overlay> init|resume <name>` line per module
  entry point. `gmake runlink-ort` derives it from
  `config/runlink-edited.us.json`, the authored export registry. Rows that no
  symbol names carry the canonical generated name. A further row for an
  address that already has one takes an `_ort<row>` suffix. The packer
  resolves every name to an address from the build, so the ORT words are
  build output.

### Rules

The packer reproduces these rules, which hold for every shipped record:

- **Emission order.** Records come in each object's `.rel.text` order, with
  objects in manifest order. The data-site records follow: the `.rodata` ones
  ascending, then the `.data` ones ascending.
- **Table split.** Table 1 holds records whose target lies outside the module.
  Table 2 holds the rest.
- **Operation.** An in-module target is `SYMBOL` when it has an ORT row.
  Otherwise it is `JUMP` for a call and `LOCAL` for an address. A
  section-relative (static) reference is never `SYMBOL`.
- **LOCAL bases.** The index is 0 for text, the text size for `.data`, text
  plus data for `.bss`, and the module's read-only-data base for `.rodata`.
- **JUMP index.** A `JUMP` record's index is the most recent `SYMBOL` index in
  table 1 then table 2 order, or 0 before the first. The runtime ignores it.
- **Main table.** In link order: every resident `R_MIPS_26` to
  `TrapDanglingJump`, named by its sidecar; every resident `HI16`/`LO16` to the
  sentinel `D_800D2DC4` outside `runlink.c`; then each `R_MIPS_32` to
  `TrapDanglingJump` in resident data, as a `DATA` record relative to the data
  base. Address-of references to `TrapDanglingJump` inside the runtime are
  excluded. The sentinel pairs therefore fall between the trap calls in
  address order.

### Identity

Each relocation's symbol resolves to an address without reading the shipped
tables. The routes, in order:

1. a definition in a raw overlay object, placed by the manifest;
2. a resident address label (`func_8...`, `D_8...`) that a resident source
   function defines;
3. a generated name, which encodes its own (overlay, offset);
4. a call proxy for a generated function, `<generated name>Reloc`;
5. a per-module alias, `<name>_oNNNReloc`, resolved through the name it wraps;
6. a resident symbol or absolute resident address;
7. a linked overlay symbol.

A name that reaches none of these is a **placeholder**.

### Borrowing and the gate

What the source does not express is taken from the shipped tables and
recorded per entry in `config/runlink-residuals.us.json`. The categories:

| Category | What is borrowed |
|---|---|
| `placeholder` | the identity of a symbol the source names only by placeholder |
| `hybrid-data` | a data-site record in data that a binary blob still owns |
| `placement` | an object's data section placed from the shipped references |
| `rodata-base` | a module's read-only-data base that the objects do not determine |
| `bss-size` | a header BSS size with no complete source allocation |

The residual manifest's `totals` give the current counts. The same file
lists differences, records where the packer's output disagrees with the
shipped table. The goal for both lists is empty;
[the roadmap](ROADMAP.md#1-overlay-storage-and-reference-ownership) tracks it.

`gmake check-runlink-tables` first checks that the ORT name list is current,
then runs `python3 tools/runlink check-build`. That command compares the
packer with the shipped tables, fails on any difference or borrowing the
residual manifest does not list and on any listed entry that does not
occur, and proves the region: with exactly the listed residuals replaced by
their shipped values, the packed region `0x1848B70`–`0x18F1FE0` equals the
ROM, record order included. The gate keys entries by category, module and
site, so a fix fails the gate until `gmake runlink-residuals` regenerates the
residual manifest, which can therefore only shrink. Regenerate it after a
merge rather than resolving it by hand.

`tools/runlink_pack.py` exits 0 on success, 1 on a gate failure (a new or gone
residual, a stale name list, a region mismatch) and 2 when inputs are missing
or unusable.

### The kit

`tools/runlink/` reimplements the codec, rules and comparison without
MSU-specific code, for Mickey and JFG alike. `gmake check-runlink-kit`
requires it to reproduce this packer exactly: the same residuals, the same
generated region bytes and the same region proof.
[The runlink kit](runlink-toolkit.md) documents it, and
[its JFG measurements](runlink-jfg.md) record what it finds on JFG.

## Source-selected edited build

`gmake edited-runlink` builds a ROM in which selected modules come from their
current source instead of from the retail image. It is a separate,
nonmatching build. The retail build and its zero-difference checks are
unchanged.

```sh
gmake edited-runlink                     # the registry's default selection
gmake edited-runlink EDITED_MODULES=34,75
```

| Variable | Default | Meaning |
|---|---|---|
| `EDITED_MODULES` | `default_selected` in the registry | comma-separated module numbers |
| `EDITED_DECLARATIONS` | `config/runlink-edited.us.json` | the registry to use |
| `EDITED_VARIANT` | `control` | `peer` and `unreferenced` select build diagnostics for module 75 |
| `EDITED_OUT` | `build/edited-runlink` | output directory |
| `EDITED_OUTSIDE_ROM` | `baseroms/mickey.us.z64` | the image that supplies unselected modules |

`config/runlink-edited.us.json` (schema `mickey-source-module-abi-v1`) is the
authored ABI registry. Each registered module declares its source file, a
build profile, its exports as `{row, name, kind}`, and its init and resume
names or null. The `registered` profile uses the module's existing recipe.
The `complete-overlay` profile uses one fixed complete-module recipe: the
overlay flags plus `-Wab,-r4300_mul`, the static-symbol step and the module
linker. The `compatibility` block holds every other ORT export and entry
name. The registry carries no addresses, offsets, section sizes or BSS
capacities: those come from the compiled sections and raw references.

Each selected source is compiled fresh with its own flags, linked at
independent zero section bases, and given runtime records derived from its
relocations. Unselected modules with their headers, records and ORT rows,
resident storage and extracted assets remain compatibility inputs from the
outside image and the existing extraction. The build
therefore proves that the selected modules build from source. It does not
prove that the whole image does, or that a changed image behaves correctly.

New export rows must form a contiguous suffix of the registry, and new module
numbers a dense tail after the existing ones. A reference to an undeclared
target refuses before linking and names the caller. Removing a module from
the middle and renumbering compatibility exports are unsupported.

[The runlink kit](runlink-toolkit.md#ordered-c-inputs-in-the-msu-edited-builder)
documents the supported input forms and their limits, and
[the roadmap](ROADMAP.md#2-a-build-that-survives-edits) records what is
still needed for a build that survives arbitrary edits.

## Checks

| Command | What it proves |
|---|---|
| `gmake overlay-tables` | The ROM blocks decode and the layout checks above hold. |
| `gmake overlay-atlas` | The manifest and the yaml block match the ROM and the source. |
| `gmake verify` | The ROM is byte-identical, and every trap site names its real callee. |
| `gmake check-overlay-syms` | The generated relocation surface is current. |
| `gmake check-runlink-tables` | The packer reproduces the shipped tables up to the listed residuals. |
| `gmake check-runlink-kit` | The kit reproduces the packer. |

The working records behind this document, including the per-epoch matching
ledgers, overlay ownership checkpoints and per-function closure notes, are in
`matching-complete:docs/overlays.md`.
