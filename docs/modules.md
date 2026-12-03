# Module map

This document maps what lives where in the *Mickey's Speedway USA* US ROM and
states the evidence behind each name. It defines the naming convention that
`symbol_addrs.us.txt` and the source follow, gives the top-level ROM map, and
covers libultra and the compiler flags. The resident segment and the overlay
system have their own documents, [resident.md](resident.md) and
[overlays.md](overlays.md). It is for contributors adding or changing a name,
a boundary or a flag, and for reviewers checking one.

Two rules govern everything below. Every claim carries its evidence: a range
with no stated method is a defect in this document. Evidence tiers are never
mixed: a byte-identical match and a plausible reading of a disassembly are
labelled separately here and in `symbol_addrs.us.txt`.

All ROM offsets are byte offsets into `baseroms/mickey.us.z64`
(SHA1 `507341c0a40ca3e9a7cee969b396ee53facfb548`). For the resident segment,
`VRAM = ROM + 0x7FFFF400`.

## Naming convention

### Evidence tiers

| Tier | What it is | What may be adopted | Where it is used |
|---|---|---|---|
| **A: byte identity** | The ROM's bytes are identical, under relocation masking, to a named symbol in a permitted decomp's *built* objects | The reference build's name, verbatim | the libultra corridor, DKR game code |
| **B: call graph** | The function's role is pinned by who calls it, with what, and what the caller does with the result | An invented descriptive name, or a public decomp's name where the role matches exactly | `piacs`/`siacs`, the linker cluster |
| **C: string correspondence** | The function builds the address of a distinctive string literal, and a public decomp of the same engine uses that literal in a function whose job matches | That project's name | `diRcp*`, `diCpu*`, `gsSndp*`, `osScGetTaskType` |
| **D: structural inference** | Read off the disassembly and nothing else | An invented descriptive name | `SetLinkSlot`, `ReleaseUnusedLinkSlots` |

Tier A is the only tier that is a measurement. B, C and D are arguments, and an
argument can be wrong. The tiers are kept apart so a reader can tell, at the
point of use, how much a name is worth.

### The tier-A adoption threshold

A byte-identical match is adopted as a name only when all three hold:

- **At least 6 unmasked instruction words** are compared. Masked words are
  those the reference object's own relocation records say the linker patches;
  they prove nothing.
- **The match is unique across the whole 32 MiB image**, not only within the
  scanned window. `occ` in `tools/find_known_objects.py` is window-scoped;
  `--rom-occ` computes the whole-image figure, recorded as `romocc`. Where a
  comparison has no run of two consecutive unmasked words to anchor a search
  on, the tool prints `romocc=?` and the row cannot be adopted on uniqueness
  grounds.
- **There is exactly one candidate name** for those bytes. Different functions
  in one reference build often compile to identical instructions, and then byte
  comparison cannot say which one this is.

Six adopted symbols fall below the 6-word bar. Each is disclosed at its point
of use in `symbol_addrs.us.txt` and rests on one of four arguments that a word
count does not measure:

| Symbol | Words | What carries it instead |
|---|---|---|
| `osScGetCmdQ` | 2 | The pair: two accessors 8 bytes apart, each adding a different constant offset to its argument, in the reference's order, each unique in the ROM |
| `osScGetInterruptQ` | 2 | as above |
| `stack_pointer` | 2 real | The whole body returns the stack pointer, which is unambiguous on its own |
| `__osGetCause` | 2 real of 4 | Same argument as `stack_pointer`: the body reads the Cause register and returns. Those two words occur exactly once in the image, unlike the rejected `leointerrupt`, whose body occurs 39 times, so the padding does none of the work. Three reference builds name those bytes, all identically |
| `__osExceptionPreamble` | 2 unmasked of 4 | Shape: it builds an address in `k0` and jumps to it, and the address is the very next instruction |
| `__osPopThread` | 4 unmasked | Island context: three other matches establish that this is `exceptasm.s` |

`osScGetCmdQ` and `osScGetInterruptQ` share one argument, and `__osGetCause`
reuses `stack_pointer`'s. A new exception that needs a fifth argument should
be treated as suspect; exceptions are meant to stay few enough to list.

Passing the threshold shows the routine is the same routine. The reference
build's name may still describe that project's use of it.
`weather_clip_planes` and `audspat_jingle_off` keep their reference names
because renaming shared code would hide the sharing, and they are flagged where
they appear.

A whole-`.text` match outranks a standalone function match. When both are
available for one address, the whole-object match wins and the standalone one
is recorded as noise; see the `__osPfsGetInitData` and `__osPiGetAccess`
collisions in `symbol_addrs.us.txt`.

### Assembly classified by mechanism

Evidence class 3 of `verified_asm.us.txt` credits a routine as original
hand-written assembly with no byte-identical reference routine behind it, so
no tier-A measurement carries it. Each row below is a tier-D structural
inference from the routine's own bytes (see [odd floating-point
registers](#odd-floating-point-registers) and [the measured
baseline](#the-measured-baseline)), plus tier B where a caller pins the role.
None of these adopts a name: every symbol keeps the name it already had. What
each row adopts is the classification "hand-written, kept as assembly". The
per-routine counts sit beside each boundary in `mickey.us.yaml`. Odd-FP counts
are every odd `$fN` operand outside double-precision instructions.

| Symbol (subsegment) | Tier | What carries it |
|---|---|---|
| `trackMakePolylist` (`main/trackasm`) | D, with B/D boundary | 46 trapping signed add/sub sites; IDO emits only the unsigned forms for C arithmetic |
| `getXZCompareMask` (`main/trackasm`) | D | 9 trapping add/sub sites |
| `getYCompareMask` (`main/trackasm`) | D | 5 trapping add/sub sites |
| `trackLightAsm` (`main/trackasm`) | D | 34 odd-FP operands, 6 trapping add/sub |
| `func_80018544` (`main/shadows_fp_19144`) | D | 33 odd-FP operands; JFG's `shadowYHeight` in a shorter revision, so not class 2 |
| `func_8002AA50` (`main/matrix`) | D | Non-leaf 8-byte frame with no o32 argument area; caller-saved `$f2`-`$f6` (odd `$f3`, `$f5`) live across its `Cosf`/`Sinf` calls; 49 odd-FP operands |
| `func_8002B040` (`main/matrix_2BC40`) | D, by reproduction | Banjo-Kazooie's built ultralib `guMtxXFMF` object minus its six translation-term instructions is this routine word for word (0 of 34 differ); a compiler fed the shorter body reschedules it |
| `snow_update` (`main/weather_snow_asm`) | D | 26 trapping add/sub; a register jump to an arithmetically computed code address inside its own unrolled ladder, no jump table |
| `snow_vertices` (`main/weather_snow_asm`) | D | 44 odd-FP operands, 10 trapping add/sub |
| `func_80058FF0` (`main/conv_mult_matrix`) | D, role B | 37 odd-FP operands (constant loaded into `$f19`), 3 trapping add/sub; JFG's `camTick` calls `conv_mult_matrix` where Mickey calls this |
| `func_800591B0` (`main/gen_anim_data`) | D, role B | 796 odd-FP operands; its six callee-saved FP pairs saved word-wise out of IDO's slot order, each even half below its odd half (a word-wise save alone is no evidence, because `-mips1` IDO saves word-wise too); 113 trapping add/sub, 110 reachable |
| `func_8005A550` (`main/gen_anim_data`) | D | Reads t-registers it never sets (arguments outside o32's `a0`-`a3`); 8 trapping add/sub |
| `func_8005A5C0` (`main/gen_anim_data`) | D | as `func_8005A550` |
| `func_8005A630` (`main/gen_anim_data`) | D | Writes `s0`-`s6` with no save; takes `t1` from its caller; 11 trapping add/sub |
| `func_8005A6F0` (`main/gen_anim_data`) | D, as part of the object | No mechanism of its own: a bare return reached only as `func_8005A630`'s closing jump, so it is that helper's exit |
| `func_800299E8` (`main/math_util`, routine class 3) | D | 1 trapping signed add. JFG's `math_util.s` lacks it, so the subsegment's class-1 identity does not carry it |
| `func_8002A414` (`main/math_util`, routine class 3) | D | 33 odd-FP operands (28 at single width); a non-leaf frame below 0x18. JFG's `math_util.s` lacks it |

`func_8005A6F0` is the one row whose bytes alone prove nothing. It is admitted
only because it has no caller of its own, and the ledger header states that
rule. A future row of that kind needs the same argument.

### Borrowed names and their disclosure

`docs/CLEANROOM.md` permits public retail-derived decompilations (DKR, JFG, PD,
BK, Conker) as sources. This project reads all five, and
[the reference builds](references.md) records each one's repository, pinned
commit, verified baserom checksum, build outcome and yield. They are used as
follows:

- **Diddy Kong Racing**, for tier A, its built objects only: compiled bytes
  plus symbol and relocation tables. That restriction is what makes tier A
  evidence rather than transcription. It is a claim about the method: DKR's
  source is permitted reading under `docs/CLEANROOM.md` and was searched for
  string literals during the tier-C work, which produced no adopted name. Every
  DKR name in the tree came from a built object.
- **Jet Force Gemini**, two separate uses. Its published source was read to
  answer "what did that project call the function that does this", and
  supplies adapted function bodies, disclosed at the point of use. Its built
  objects are the largest source of tier-A names, on the same
  built-objects-only basis as DKR's. [The reference builds](references.md#summary)
  give the per-title counts, which `gmake check-docs` recomputes from
  `symbol_addrs.us.txt`.
- **Perfect Dark, Banjo-Kazooie and Conker**, built objects only for the
  cross-title pass. PD contributed three names (the Transfer Pak driver, which
  no other reference build contains). BK and Conker contributed **none**, and
  that zero is documented in [the reference builds](references.md) alongside
  what they did contribute: independent corroboration of **2** and **8** of the adopted translation units,
  and re-confirmation of **73** and **65** subsegments named from other
  builds. Those are two different measurements and are not summed; see
  [Three different things, counted
  separately](references.md#three-different-things-counted-separately). Only
  the corroboration figures are recomputable from this tree. Separately from
  that pass, PD's and BK's SDK source supplies the C bodies of some libultra
  units (Transfer Pak, EEPROM), each disclosed on its `symbol_addrs.us.txt`
  row.

Nothing in this tree was derived independently from Mickey's bytes and then
found to agree with a reference project. The names are borrowed. The byte
comparison establishes that the routine is the same routine; the name comes
from the other project.

Every borrowed body carries a `PROVENANCE` disclosure at the point of use, and
so does every block of borrowed names. `src/main/runlink.c` opens with one,
because its bodies are adapted from JFG's `runLink.c`. The tier-C block in
`symbol_addrs.us.txt` carries another. Each `src/libultra/*.c` carries a note
that its body is SDK libultra source as published in public decomp trees. The
provenance line goes in before the body, whatever the source.

Where Mickey's ROM and a public decomp disagree, Mickey wins and the divergence
is written down. The recorded divergences are `MipsInstruction`'s field order,
`runlinkCallResumeFunction`'s do/while-15 scan, and `RelocTableEntry`, whose
two words are in the opposite order to JFG's (see [overlays.md](overlays.md)).

### Casing

Follow the surrounding code; do not impose a house style on borrowed names.

| Kind | Style | Examples |
|---|---|---|
| libultra | whatever the SDK calls it | `osRecvMesg`, `__osViSwapContext` |
| Engine code shared with DKR/JFG | that project's spelling, unchanged | `mtxf_transform_point`, `diRcpPrintDL`, `gzip_inflate_codes` |
| The runtime linker | JFG's `PascalCase` / `runlinkCamelCase` mix, unchanged | `ResolveRelocAddress`, `runlinkDownloadCode` |
| Mickey-specific inventions | `PascalCase` for functions, `lowerCamel` for data | `SetLinkSlot`, `overlayCount` |
| Structs and types | `PascalCase` | `OverlayHeader`, `RelocTableEntry` |
| Macros | `SCREAMING_SNAKE` with a family prefix | `RELOC_TYPE_*`, `SC_TASK_*` |

The mix is deliberate. A name spelled exactly as DKR or JFG spells it can be
searched for in that project; a tidied name cannot.

### Names that are not adopted

- No name without a stated tier and stated evidence.
- No name for a function whose C does not match; it would put a second
  evidence tier into the symbol file. Such a name lives in the source file's
  comments only.
- No name inherited from a reference build's address placeholder. Importing one
  would assert an address that does not exist in this game. `func_80070058`
  (DKR's `math_util.s`) matched at ROM `0x2A90C` and is left unnamed, with the
  reason in `symbol_addrs.us.txt`. `func_800676F8` (JFG's `diCpu.c`) is what
  the string evidence for Mickey's `0x80045BBC` pointed at, so that address
  keeps its own `func_` name. 37 further placeholder addresses fall inside the
  translation units the cross-title pass matched, mostly inside JFG's large
  `n_audio` and `gsSnd` objects, and none was imported.

## Top-level ROM map

| Range | Size | What | Evidence |
|---|---|---|---|
| `0x000000`–`0x000040` | 0x40 | header | splat `header` segment |
| `0x000040`–`0x001000` | 0xFC0 | IPL3 boot | standard N64 layout |
| `0x001000`–`0x086640` | 0x85640 | **resident segment** (code, data, rodata) | [resident.md](resident.md) |
| `0x086640`–`0x087000` | 0x9C0 | table of ROM offsets, unidentified | entropy transition; the start of the yaml's `assets` bin |
| `0x087000`–`0x16B0000` | 22.16 MiB | compressed assets | entropy 7.1–8.0 across the band |
| `0x16B0000`–`0x1848B70` | 1.60 MiB | unclassified | Nothing reaches it: the resident segment builds four address literals in `0x1600000`–`0x18FFFFF`, and they are the four block bases below. Entropy 5.5–6.4 with a 0.35 MiB flat run |
| `0x1848B70`–`0x184C3E0` | 0x3870 | the three overlay tables, flat and uncompressed: a count word and `RelocTableEntry[375]`, `RomTableEntry[2004]`, `OverlayHeader[107]` | `gmake overlay-tables`; [overlays.md](overlays.md) |
| `0x184C3E0`–`0x18F1FE0` | 0.65 MiB | 107 overlay module images | [overlays.md](overlays.md) |
| `0x18F1FE0`–`0x2000000` | 7.06 MiB | `0xFF` fill | verified byte by byte |

The resident segment's end is derived: the entrypoint zeroes BSS from VRAM
`0x80085A40`, and `0x80085A40 - 0x80000400 + 0x1000 = 0x86640`, so the ROM
only needs to supply bytes up to there.

`gmake check-docs` checks that each size matches its range and that the rows
sum to the 32 MiB image.

### The build stamp

ROM `0x7AD00` holds three consecutive string pointers, to `"1.1153"`,
`"18/08/00 13:08"` and `"pmountain"` at `0x80081A80`, `0x80081A88` and
`0x80081A98`: a version, a build timestamp and a build host or branch tag.
18 August 2000 is about three months before the game's release, which fits a
release-candidate build. No resident instruction builds the address of this
triple, so whatever prints it is in an overlay.

## The resident segment

The resident segment (`main`, ROM `0x1000`–`0x86640`) is mapped in
[resident.md](resident.md): its translation units, their boundaries and
evidence, and the provenance of adapted bodies. Its tier rules are the ones
in [Naming convention](#naming-convention).

## libultra

### The corridor

ROM `0x6F420`–`0x76D10`, VRAM `0x8006E820`–`0x80076110`, `0x78F0` bytes.
**101 named subsegments, including 100 measured whole-`.text` file boundaries
plus one exact function-tail carve, and 130 named functions**, all tier A. The
yaml carries the boundary argument at both ends, and `symbol_addrs.us.txt`
carries the per-function names. Most names come from DKR's and JFG's built
libultra, which are different builds: code not byte-identical to DKR's matched
JFG's. The EEPROM units are compiled from Banjo-Kazooie's SDK source, with
Mickey's extended EEPROM cases, and keep their `func_` names.

Unnamed code in the corridor is `0x0`, **0.0% of the corridor**. Every
executable byte has an owner.

`__osPiGetAccess` is the same 17 instructions as DKR's, scheduled differently,
and is named from JFG's whole `io/piacs.c` translation unit at `0x80071B80`.
`__osEepStatus` is the one function-tail carve: it is byte-exact to DKR's
`io/conteepwrite.c`, while the preceding functions in that donor unit are not,
so no larger file boundary is claimed.

`gmake check-docs` recomputes the subsegment, function and unnamed-byte figures
above from `mickey.us.yaml` and `symbol_addrs.us.txt`.

### libultra outside the corridor

The corridor is where libultra was first mapped as one block. libultra also
occurs below it:

| ROM | VRAM | What | TUs |
|---|---|---|---|
| `0x4FC30`–`0x506D0` | `0x8004F030` | `os/exceptasm.s`, the exception handler and thread dispatcher, then `createthread` | 2 |
| `0x58810`–`0x5885C` | `0x80057C10` | `osFlashClearStatus` | 1 |
| `0x5E6B0`–`0x6AF90` | `0x8005DAB0` | the `n_audio` synthesis library, with two JFG maths units (`main/math_atan`, `main/math_acosf`) interleaved | 45 |
| `0x6B1A0`–`0x6F3E0` | `0x8006A5A0` | Transfer Pak, Rumble Pak and Controller Pak filesystem, from JFG and PD | 22 |

The scheduler accessors `osScGetCmdQ` and `osScGetInterruptQ` at
`0x30F10`/`0x30F18` (JFG's `sc/sched.c`) are named individually.

The exception handler is stock libultra. The whole `0x9B0` `.text` of JFG's
built `os/exceptasm.s.o` matches ROM `0x4FC30` in one piece, ROM-wide unique,
including `__osException`, `__osEnqueueThread`, `__osDispatchThread` and
`__osEnqueueAndYield`, which match nothing in DKR's build. It stays `asm`: it
is hand-written assembly and is listed in `verified_asm.us.txt`.

The function ending at `0x6F3E0` is `corrupted`, the last routine of
libultra's `io/pfschecker.c`. libultra therefore runs without a break from
`0x6B1A0` to the corridor's end at `0x76D10`, apart from the `0x40`-byte pad at
`0x6F3E0`–`0x6F420`.

### Rejected placements

These candidates are not adopted, and each reason explains a name or a
boundary that is absent from the tree.

- `io/leointerrupt` (`0x4FC20`): whole `.text` matched and ROM-wide unique, but
  the body is a two-instruction return of zero. The uniqueness comes from 8
  bytes of padding: the section occurs once in the image, while the body alone
  occurs 39 times. Banjo-Kazooie also matches here and offers only the
  placeholder `func_8038AAB0`.
- `__osDisableInt`/`__osRestoreInt` (`0x2A25C`/`0x2A288`): `romocc=2`. The
  bytes are the tail of the larger, ROM-wide-unique
  `interrupts_disable`/`interrupts_enable` in DKR's `math_util.s`, which is why
  they matched at an offset of `0xC`.

| ROM | Candidate | Ground |
|---|---|---|
| `0x20008` | Conker `src/init_3920.c.o` | Places only `func_10003920`, a reference-build address placeholder |
| `0x2C8AC` | PD `game/stubs/game_11eff0.o` | `stub0f11eff0`, an 8-byte stub; vacuous on the same ground as `leointerrupt` |
| `0x58E40` | ten objects across four titles | A `0x10` field accessor with ten candidate names and `romocc=?`. Fails the one-candidate rule |
| `0x63B40`, `0x68110`, `0x76C80` | Conker `n_synaddplayer`, PD `n_save`, Conker `ldiv` | Subsumed: each is a fragment of a unit already matched whole at a lower address |
| `0x2A2B0` | BK `src/mgu/mtxxfmf.o` → `guMtxXFMF` | A clean whole-object match (`0xA0`, 0 masked, `romocc=1`) whose boundary is not declared. `0x2A250`–`0x2B650` is JFG's single hand-written `src/hasm/ido/math_util.s` object in JFG's order (four runs, 37 of Mickey's 39 routines; the other two are class 3), and DKR's `math_util.s` matches 15 of the same routines in DKR's order. Mickey has the SDK's `guMtxXFMF` inside a hand-written maths file, as JFG (`mathMtxXFMF`) and DKR do, so a unit boundary here would assert a file that is not there. The identification is recorded in `symbol_addrs.us.txt`; the address keeps `mtxf_transform_point` |

Two one-line accessors are adopted although their own bytes would fail the
uniqueness test: `n_alCSPGetState` (`0x61990`) and `n_alCSeqGetTicks`
(`0x620E0`). Each address falls inside a whole-`.text` match (`n_cseq.c`'s
`0x9D0` unit for the second), so the translation unit places them. The `n_`
prefix identifies them as the n_audio variants.

### n_audio

The 45 `n_audio` units are compiled from JFG's matched naudio tree
(`libultra/src/naudio/` at commit `c75c270`), with `PROVENANCE` notes, using
JFG's headers imported under `include/n_audio/` and `include/n_libaudio.h`.
The base flag group is the Makefile's `LIBULTRA_NAUDIO_BARE_TUS`: bare
`OPT_FLAGS := -g` (no `-O` at all, which is distinct from `-O0`) and
`-mips2 -32`. `cents2ratio` uses the same pair. Units that need more add it per
object:

| Unit | Extra flags | Why |
|---|---|---|
| `n_alcspchan` | `-DRAREDIFFS` | Rare's added MIDI control-change codes |
| `n_csplayer` | `-DRAREDIFFS -Wab,-r4300_mul` | Rare's MIDI controllers and R4300 multiply-hazard scheduling |
| `n_reverb` | `-DN_MICRO -Wab,-r4300_mul` | n_audio microcode command layout; its final multiply |
| `n_drvrNew` | `-DRAREDIFFS -Wab,-r4300_mul` | Rare's per-bus effect arrays |
| `n_synthesizer` | `-DRAREDIFFS -DN_MICRO` | per-bus layout and the n_audio microcode ABI |
| `n_env` | `-DN_MICRO -Wab,-r4300_mul` | microcode commands; the rate helper's multiply spacing |
| `n_resample` | `-DN_MICRO` | the n_audio resampler command encoding |
| `n_load` | `-DN_MICRO` | the n_audio decoder branch |

The units' owned `.data`, `.rodata` and `.bss` sections are declared in
`mickey.us.yaml`. `n_sl`'s `.data` holds the driver singletons `n_alGlobals`
and `n_syn` (`0x80080160`/`0x80080164`), which almost the whole library reads.

## The overlay system

The 107 overlay modules, the tables that describe them, the runtime linker and
the per-module source layout are described in [overlays.md](overlays.md). The
relocation surface that lets overlay C link to the shipped words is specified
in [reloc-surface.md](reloc-surface.md).

## Compiler flags

### Measured flags

The Makefile's per-file flag section and `mk/overlays.mk` are the authority;
the comment beside each group records the function that discriminated it. This
table summarizes the groups.

| Scope | Flags | How established |
|---|---|---|
| Project default | `-O2 -mips1 -32` | splat/IDO preset; not measured |
| `src/main/` game code | `-O2 -mips2 -32` | `ResolveRelocAddress` at `-mips1` gets five load-delay `nop`s the ROM does not have |
| `MAIN_MATH_BARE_TUS` (`math_atan`, `math_acosf`, `math_arc`), `gsSnd` | bare `-g`, `-mips2 -32`; the maths units add `-Wab,-r4300_mul` | byte-identical to JFG's objects; `-O2` changes `atan2f` from `0x1F4` to `0x134` bytes |
| overlay code | `-O2 -mips2 -32`, and `-Wab,-r4300_mul` on most units, set per object in `mk/overlays.mk` | MIPS I inserts load-delay `nop`s; the R4300 hazard schedule changes emitted words where it is set |
| overlay 5's audio-bank patcher | `-O2 -mips2 -32 -Wab,-r4300_mul`, in the module's one unit | DKR builds `bnkf.c` at `-O3`, which inlines the patch calls Mickey keeps; as static functions in one `-O2` unit the six routines compile to the shipped bytes |
| `src/libultra/string.c` | `-O2 -mips2 -32` | branch-likely instructions |
| `LIBULTRA_O1_TUS` and the EEPROM objects | `-O1 -mips2 -32` | at `-O2` IDO folds away a stack frame the ROM has; locals need `register` or `-O1` spills them |
| `LIBULTRA_O2_G3_TUS` | `-O2 -g3 -mips2 -32` | see [the -g3 group](#the--g3-group) |
| `LIBULTRA_UOPT_O1_TUS` (`setglobalintmask`) | `-O1 -mips2 -32`, `uopt` forced on through `tools/ido-phases.py` | the only group the `cc` driver cannot express; see [uopt at -O1](#uopt-at--o1) |
| `ldiv`, `xlitob` | `tools/ido-phases.py` at `-O2 -mips2 -32`, each of `cfe`, `uopt`, `ugen` and `as1` promoted to `-O3` | the driver cannot complete an `-O3` build here (it stops in `uld`); the phase wrapper drives the same four phases |
| `xprintf`, `xldtob` | `-O3 -mips2 -32 -Wab,-r4300_mul` with DKR's libultra `CFLAGS`, direct `cc` | DKR's whole objects; asm-processor has no `-O3` mode |
| `rmonprintf`, `eepstatus` | `-mips2 -32 -Wab,-r4300_mul` with DKR's libultra `CFLAGS`, direct `cc`; `eepstatus` at `-O1` | asm-processor changes IDO's line metadata and the schedule |
| `ll` | `-O1 -mips3 -32`, ELF flags rewritten by `set_elf_flags.py` | MIPS III compiler-runtime helpers, fixed by JFG's `libc/ll.c` object |
| `LIBULTRA_NAUDIO_BARE_TUS`, `cents2ratio` | bare `-g`, `-mips2 -32` | see [n_audio](#n_audio) |
| `sinf` | `-O2 -mips2 -32 -Wab,-r4300_mul` | without the R4300 option the object does not match |

Other libultra units add per-object defines (`-DRAREDIFFS`,
`-DBUILD_VERSION=N`, `-DJFGDIFFS`) or `-Wo,-loopunroll,0`, each beside its
measurement in the Makefile. `-mips2` is set by directory for game code and
per file for libultra, so each claim stays as wide as its evidence.

### The -g3 group

`-g3` is IDO's "optimise, but keep full debug information" level, and it
changes code generation. All twelve combinations of `{-O0,-O1,-O2}` ×
`{with, without -g3}` × `{-mips1,-mips2}` were compiled and compared against
ROM `0x730A0`/`0x730F0`:

| Flags | Function size | Matches the ROM's `0x48` |
|---|---|---|
| `-O0`, any of the four | `0x60` | no |
| `-O1` / `-O2`, `-mips1` or `-mips2`, no `-g3` | `0x44` | no |
| `-O1 -g3 -mips1` | `0x50` | no |
| `-O2 -g3 -mips1` | `0x4C` | no |
| **`-O1 -g3 -mips2`** | `0x48` | **byte-identical** |
| **`-O2 -g3 -mips2`** | `0x48` | **byte-identical** |

`-O1` and `-O2` tie on that function and on `epiread`/`epiwrite`. `pidma`
(ROM `0x6FB90`) breaks the tie: it is 48 instructions at `-O2 -g3 -mips2` and
matches word for word, against 68 at `-O1 -g3 -mips2` and 78 at `-O0`.
Structurally, `-g3` stops IDO hoisting the third argument's spill into the
first call's delay slot and reverses the epilogue's order of the `ra` and `v0`
reloads; the ROM agrees with `-g3` on both.

`-g3` came from a reference build's configuration. Reading a permitted
decompilation's build configuration is the same permission as reading its
source; what makes the flag a fact about Mickey is that it was then measured
against Mickey's bytes.

The same tie applies to the `-O1 -mips2` group: those units match
byte for byte, which establishes the flags that reproduce their bytes. It does
not establish that they were built at `-O1` rather than with some other
combination that produces the same code.

`-g3` makes IDO write a `.u` sidecar into the working directory for every such
compile; `.gitignore` covers it.

### uopt at -O1

`tools/ido/cc` runs `uopt` only at `-O2` and above: `cc -v` lists no `uopt`
stage at `-O1` with any `-g` level. "Optimised by `uopt` at `-O1`" is
therefore unreachable through the driver. `-Wo,-O1` does not reach it either,
because `-W<pass>,-O<n>` is inserted before the driver's own `-O` and the last
`-O` wins.

`tools/ido-phases.py` drives `cfe`, `uopt`, `ugen` and `as1` directly, takes
each phase's command line from `cc -v`, and accepts
`-Xphase,<phase>,<option>` overrides (`-Xphase,uopt,+` forces the stage to
exist). With no override it is byte-identical to `cc`, verified on
`string.c`, `epidma.c`, `si.c`, `pfsreadwritefile.c` and a `GLOBAL_ASM` unit
under asm-processor.

With it, `__osSetGlobalIntMask` (ROM `0x75080`) is byte-identical with `uopt`
at `-O1`: 19 of 19 words, differing only in the six the linker fills in.
Through the driver the same source gives 20 instructions with the first
call's delay slot empty, and no combination of `{-O0,-O1,-O2}`,
`{-g,-g1,-g2,-g3,none}` and `{-mips1,-mips2}` closes it. `-g3` is irrelevant
here, `-mips2` is required, and `-O2` changes the frame size. This is strong
evidence that the vendored IDO is the compiler that built Mickey's libultra:
a whole function, delay slots included, reproduces once the driver stops
hiding a phase. `uopt`'s `-O` is the only per-phase `-O` that changes output:
on `string.c` at `-O2 -mips2`, `-Xphase,uopt,-O1` changes `.text` from `0xA0`
to `0xE0` bytes, while `-Xphase,ugen,-O1/-O3` and `-Xphase,as1,-O1/-O3` leave
it unchanged.

### Odd floating-point registers

Some of Mickey's float routines use odd single-precision FP registers in
ways no SGI IDO build produces. Those routines stay assembly, and
`verified_asm.us.txt` lists them. The reason is a mechanism.

`ugen` implements SGI's `-fp32regs`, which frees the odd single-precision
registers, and the `cc` driver can route it: `-Wc,` reaches the code
generator, while `-Wo,` reaches `uopt`, which prints "unrecognized option" and
drops it. `cc … -mips2 -32 -Wc,-mips3 -Wc,-fp32regs` is byte-identical to
driving the phases by hand, and it does emit odd registers. It still cannot
produce Mickey's:

- **The mechanism.** In the function-matched decompilation of IDO 7.1's `ugen`,
  `-fp32regs` is one unconditional loop that adds all 16 odd registers
  `$f1`…`$f31` to the free list, with no reference to argument, return or
  callee-saved halves. The reservation logic that protects live registers walks
  the register file in even steps only. The two paths are disconnected, so
  `-fp32regs` can never confine itself to caller-saved temporaries and never
  saves what it clobbers. The `-ufsm`/`-ufsa` callee-save tracking is a
  separate feature that the `-fp32regs` path does not consult.
- **Every version agrees.** IDO 4.1, 5.2, 5.3, 6.0, 7.1 and MIPSpro 7.4.4 choose
  the same all-32 register set on the same test function; 5.2, 5.3, 6.0 and
  7.4.4 are byte-identical for it, and 4.1 differs only in schedule length.
- **What the build gets.** With `-Wc,-mips3 -Wc,-fp32regs`,
  `MatrixMultiplyVec4` comes out at the ROM's 53 instructions, with the same
  instruction kinds and odd registers, but allocated across all 32 registers,
  including `$f0`/`$f2` (return), `$f12`/`$f14` (argument) and the odd halves of
  callee-saved `$f20`–`$f30`, in a leaf with no save or restore. The ROM uses
  only `$f4`–`$f11` and `$f16`–`$f18`: the caller-saved even temporaries and
  their odd partners.

Sibling decomps agree. Hand-written float assembly in them (JFG's
`asm/hasm/math_matrix.s`, PD's `src/lib/mtxasm.s`) shows the same odd-register
use and is equally indifferent to the ABI, while IDO-compiled float code in
those trees has no single-precision odd-register arithmetic.

Do not sweep compiler flags or IDO versions for these routines. Two things
would reopen the question: a code generator whose odd-register free list is
gated by the same reservation logic as the even path (no such build is known),
or a matched, non-assembly function in another decomp that uses odd single
registers, with a working build recipe.

No unit is built with `-Wc,-mips3 -Wc,-fp32regs`. If one ever is, it must be a
per-file group and never a default: every already-matching unit tested changes
bytes under it. The damage comes from `-mips3` reaching `ugen`, which
`-fp32regs` requires. On FP-free code `ugen -mips3` with and without
`-fp32regs` are identical, while `ugen -mips3` stops folding small negative
immediates and grows `libultra/string.c`'s `.text` by 30%. `as1` also asserts
on some `-fp32regs` ucode, so any such unit must be built and checked.

`mtxf_transform_point`, `mtxf_mul`, `mtxf_to_mtx`, `vec3s_reflect` and
`mtxf_from_inverse_transform` at ROM `0x2A250` are byte-identical to DKR's
hand-written `.s` sources. The matrix routines that follow are hand-written
too. `main/math_matrix` (`0x2B778`–`0x2BC40`) is JFG's `hasm/math_matrix`
routines two to five in JFG's order: 306 of 306 words agree once the
`R_MIPS_26` fields are masked, and every masked word is a call whose JFG
relocation names `Cosf` or `Sinf`, landing here on `0x8002A8BC` or
`0x8002A8C0`. The four JFG names identify those routines but are not adopted;
adopting them is a rename across their callers.

| ROM | VRAM | JFG name | masked/words | romocc |
|---|---|---|---|---|
| `0x2B778` | `0x8002AB78` | `matrix_RPY_XYZ` | 6/67 | 1 |
| `0x2B884` | `0x8002AC84` | `matrix_XYZ_YPR_SCL` | 6/99 | 1 |
| `0x2BA10` | `0x8002AE10` | `matrix_XYZ_YPR` | 6/87 | 1 |
| `0x2BB6C` | `0x8002AF6C` | `matrixTransposeVectorMultiply` | 0/53 | 1 |

The other two routines of that run are class 3. `0x8002AA50` (`main/matrix`)
is JFG's first routine `matrix_SCL_RPY_XYZ` in a shorter revision, `0x128`
bytes against `0x148`, identical for its first 18 words; its mechanism is its
own (see [the class-3 table](#assembly-classified-by-mechanism)).
`0x8002B040` (`main/matrix_2BC40`) has no JFG counterpart; it is libultra's
`guMtxXFMF` with the translation terms deleted by hand. JFG's object is
followed directly by `memory.c`, exactly as `main/memory` follows it here, so
the whole JFG `hasm/math_matrix` counterpart, `0x2B650`–`0x2BCD0`, is
assembly.

### The measured baseline

Every class-3 mechanism is a claim that IDO emits some shape nowhere.
`tools/hasm_audit.py --baseline` measures it. It runs every mechanism detector
over every C-matched resident function and over every function of every
reference-farm object positively identified as IDO-compiled C: the C file it
was built from is found at the lock's pinned commit and includes no assembly,
no symbol carries asm-processor's `GLOBAL_ASM` mark, and no `.comment` names
GCC. Relocated jumps in an unlinked object are pointed at their relocation
targets. A detector that fires anywhere in this corpus carries no verdict. The
corpus sizes and per-shape hit counts are generated into
[VERIFIED_ASSEMBLY.md](VERIFIED_ASSEMBLY.md) by
`tools/hasm_audit.py --baseline --write-doc docs/VERIFIED_ASSEMBLY.md`. The
run needs a build and the reference farm.

No function of the corpus shows any of these: odd single-precision operands,
odd registers at double width, the trapping signed add/sub forms, a non-leaf
frame below the o32 minimum or with no frame, a non-leaf that never saves
`$ra`, a leaf that saves an otherwise-unwritten `$ra`, a callee-saved register
written with no save, a callee-saved FP pair out of IDO's slot order, a
non-argument register read where no definition reaches, a register jump to a
constant or computed code address, COP0/TLB/cache/system instructions,
`k0`/`k1`/`gp`, `$sp` set other than by a frame adjustment, a plain `j` or a
jump to another routine, a branch out of the routine, falling off its end, a
secondary entry point.

These shapes do occur in compiled C, so they are refused as evidence: the
frame allocation after the first instruction; `$ra` used as a scratch register
and then saved in a leaf; callee-saved FP saved a word at a time, as `-mips1`
does; unreachable code behind a branch-likely delay slot. Odd FP registers
also occur in 32-bit moves, loads and stores as the halves of doubles, which
is why the odd-FP counts exclude those instructions.

### SDK data ownership

ROM `0x76E60`–`0x81590` is `data` in the yaml and `0x81590`–`0x86640` is
`rodata`. A section inside them is assigned to a unit only when a matching
reference object fixes its size and order and Mickey's own relocation reaches
its first symbol. The rest stays anonymous and explicit in `mickey.us.yaml`.

**Naming a fixed BSS address inside an anonymous gap.** Where a BSS range is
an anonymous `bss_gap_*` entry, defining a global in its unit would make the
linker place it by link order, which differs from the ROM's order, and every
fixed BSS symbol after it would move. A name is added without carving the gap:

1. Give the object a plain, untyped `NAME = 0xVRAM;` line in
   `symbol_addrs.us.txt` inside the gap's comment block, with a comment that
   derives the address from a masked `%hi`/`%lo` pair in a boundary-matched
   whole-`.text` function (tier A or B), never from struct layout alone. Splat
   rejects a typed `size:` annotation outside its fixed vocabulary, so use the
   plain form the existing entries use.
2. Declare it `extern` in the shared header (`PRinternal/controller.h` does so
   for every object in its gap) and never define it in a `.c` file. The C body
   reads like the SDK source; the storage-class line carries a `DEVIATION FROM
   THE REFERENCE` comment (see `piacs.c`, `controller.c`). Nothing defines it,
   so its address comes only from the linker-script assignment splat emits from
   `symbol_addrs.us.txt`, and link order is irrelevant.
3. Leave the yaml's gap entry alone. BSS has no ROM bytes, so gap boundaries
   only affect generated assembly labels.
4. Keep function order inside the `.c` file equal to ROM order. Reordering
   functions in a unit moves every relocation into the reordered range, and the
   resulting mismatch looks like a BSS layout fault.

Worked example: `__osContPifRam` (`OSPifRam`, 0x40 bytes) sits at
`0x800D80F0` inside `bss_gap_D800D80F0` (`0x800D80F0`-`0x800D8180`), reached
by `__osContGetInitData`'s and `__osPackRequestData`'s masked `%hi`/`%lo`
pairs (ROM `0x6F8E8`/`0x6F9B8`). `0x800D80F0 + 0x40 == 0x800D8130`, the fixed
address of `__osContLastCmd`, with no slack, which confirms the size from a
second direction. Nothing reaches the rest of the gap by relocation, so
nothing is claimed there.

**`gmake verify` does not check a rodata boundary.** Re-slicing never creates,
drops or reorders a byte, so a wrong boundary rebuilds the ROM
byte-identically. A cut four bytes into `jtbl_80080D2C` builds and passes, and
the part of the table beyond the cut comes out as a fresh `D_80080D30` holding
plain address words where the whole table holds label references: the same
bytes without their typing. Check a boundary by reading the generated `.s` on
both sides of it.

Where the read-only boundary lies:

- **`0x81510` is where read-only content demonstrably starts**, although the
  split is the conservative `0x81590`. A 32-space pad string, a 32-zero pad
  string and `"0123456789ABCDEF"` (libultra `xprintf`'s field-padding tables)
  are followed by the audio subsystem's `printf` format strings, unbroken to
  `0x81920`. The symbol before it ends exactly at `0x81510`.
- **It is an upper bound.** Everything below it in `0x76E60`–`0x81510` is
  undifferentiated, and some of it is certainly rodata too.
- **`0x80080D24` (ROM `0x81924`)** is a weaker bound of a different kind: the
  `FLT_MAX` constant loaded from ROM `0x50B0`, two words below the first jump
  table, and the lowest address any resident instruction reads as read-only
  data. The strings above it are read by nothing resident, like the
  model/sprite strings in [What this map does not
  cover](#what-this-map-does-not-cover), so a reference-derived bound cannot
  see them.
- **Rodata order follows text order.** The jump tables still emitted in
  `asm/` are monotonic in text and rodata order with no inversions, which keeps
  the per-unit carve sound.

Two toolchain facts govern the per-unit split:

- Typing the tail as rodata labels every jump target in the text it lands in.
  Those labels are emitted with `asm_jtbl_label_macro`, and inside a
  `#pragma GLOBAL_ASM` file a `jlabel` line makes asm-processor miscount the
  section. The yaml uses `glabel`, which is the same global label and parses.
- Attaching rodata to a `c` subsegment migrates it into the function's own
  `.s` as `.late_rodata`. The vendored asm-processor recognizes splat's
  zero-size `enddlabel` directive, so symbol-size metadata is preserved. Assign
  a slice only when its object size and ROM references agree.

## What this map does not cover

- **Original source ownership inside overlay modules.** All 107 modules are
  represented and all 106 non-empty text ranges are buildable code segments
  (see [overlays.md](overlays.md)), but the generated assembly does not
  establish original unit boundaries.
- **`0x16B0000`–`0x1848B70`**, the 1.60 MiB `unclassified` segment. It is not
  overlay data and its entropy is not the asset band's. Nothing in the resident
  segment or the overlay tables points into it.
- **The asset region `0x87000`–`0x16B0000`**, one `bin`. Entropy suggests at
  least two classes, a near-random band to about `0xAC0000` and a more
  structured one beyond. `gzip_inflate_*` at `0x4EA60` is the decompressor that
  reads it. The loading path is in [asset-loading.md](asset-loading.md), and
  the open work is in [the roadmap](ROADMAP.md).
- **`0x86640`–`0x87000`**, which looks like a table of ROM offsets.
- **The model/sprite code.** `"CREATE LOD MODEL :: null model pointer!"`
  (`0x80081904`) and `"Cam do 2D sprite called with NULL pointer!"`
  (`0x800819F1`) are in the resident segment's rodata, but no resident
  instruction builds either address: the nearest references are `D_80081898`
  below and `D_80081A1C` above. The asserts that print them are in an overlay,
  and the resident segment holds only their text. `0x1FC9C` is not a
  model/sprite anchor: `func_8001F09C` is a float routine that steps a value at
  `+0x50` toward a bound at `+0x54` and clamps it, with no connection to either
  string.
- **The object system.** The `"null"`, `"setting up"`, `"freeing"`,
  `"processing"` and `"exploding"` phase names occupy five pointers beginning
  at `0x8007A220`. They are followed by a separate five-function patch table at
  `0x8007A234`–`0x8007A244`, including `mmAlloc`, `mmAlloc2`, `mmFree` and
  `mmAllocAtAddr`. `RevealReturnAddresses` consumes the function table to patch
  return-address sentinels, while the crash reporter consumes the phase names.
  Something at `0x8007A214` relates the two, but the evidence does not justify
  a combined struct.

The working records behind this document, including the corridor's mining
history, the per-unit n_audio matching notes and the rejected-candidate
history, are in `matching-complete:docs/modules.md`.
