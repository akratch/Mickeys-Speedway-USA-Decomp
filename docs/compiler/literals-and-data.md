# Literals, addresses and data

This document describes how IDO 5.3 treats constants, floating-point literals,
global addresses and the data sections it emits for this project's code. It is
for residuals in constant materialization, address high/low pairs, literal pool
order, and section or symbol layout. Detailed section-placement cases are in
[initialized storage and compiler pools](ido-data-layout.md),
[symbol metadata](ido-symbol-metadata.md), [buffer contracts](ido-buffer-contracts.md)
and [linker spans](ido-linker-spans.md).

## Constants as webs

uopt treats a repeated constant as a web like any other value. A constant used
twice can be worth a register: its saving exceeds the charge for materializing
it, so it is coloured and every use reads that register.

A literal's type is part of its identity, and it is the literal's type, not the
variable's, that counts (L151):

```c
x &= 0xFF1FFFFF;   /* these two share one constant web ... */
y &= 0xFF1FFFFF;

x &= 0xFF1FFFFF;   /* ... these are two one-use webs */
y &= ~0xE00000;
```

Two one-use webs are not worth colouring, so both uses keep the immediate and
the assembler builds the value once in `$at`. `U` on both sites or on neither
leaves one web. `== 2U` and `== 2` are likewise two webs. Changing the declared
type of a 32-bit variable changes nothing here. Use a type split when uopt
commoned two expressions the target keeps apart, and measure what it costs
elsewhere.

Every loop-hoisted constant web interferes in every block of the loop. One
loop-spanning web more or fewer changes the split decisions of unrelated webs at
every margin at once (see [splitting](register-allocation.md#splitting)), so
treat constant spellings as a whole-function budget.

Floating zero:

- Changing one of two `f32` comparisons from `0.0f` to `0` produced two hoisted
  saved-register zeros and a larger frame; changing both restored one shared
  zero. Test literal types one at a time when constant sharing is in question.
- With a callee declared to take floats, `f(obj, 0, 0, 0)` loads each zero
  separately. `f(obj, 0.0f, 0.0f, 0.0f)` lets uopt share one zero and copy it,
  which is two instructions longer.

The float constant pool is keyed on the constant's spelling, not its value
(L103). A common-subexpression float constant is placed at the head of the first
block that uses it; see [regions](optimizer.md#regions-and-blocks).

## Fake globals that are literals

An extern such as `D_...` or `gScale` whose relocation record is LOCAL against
the module's own `.rodata` is a float literal in the translation unit's pool.
Write the literal at each use; uopt hoists it as a constant web and the
floating colours follow. A named global load and a compiler literal have
different identities and different save totals, so a literal spelled as a
global plus a local carrier adds the carrier's weight.

Authenticate the relocation's section base and addend and read the constant
before substituting. A small stored addend alone is not a data address, and a
plausible value does not show that a mutable global may become a literal.

`const` does not select `.rodata`. Global and static `const f32` definitions are
emitted into `.data`; only literal expressions use the compiler's `.rodata`
pool. See [const qualification](ido-data-layout.md#const-qualification-does-not-select-the-initialized-section).

## Global addresses

Referencing a global twice makes IDO materialize its address once into a
coloured register and load through it. Referencing it once folds the low half
into the load. When a target forms an address and loads from offset zero
through it, especially when it reloads through the same register after a call,
the source named the global at both sites:

```c
use(gValue);
update();
use(gValue);      /* named again: the address stays live, the value is reloaded */
```

Caching the value in a local, `v = gValue;`, keeps the value live across the
call instead, shortens the address's live range and adds a local.

A post-call `g ^= 1; use(g);` on a non-volatile global keeps the address as one
web through both regions and copy-propagates the XOR into the later use.
`volatile` on the global turns the extra mention into a real load. Caching the
XOR result in the same local used before the call moves the address onto a ring
temporary.

A residual where the target recomputes a high/low pair at both accesses and the
candidate materializes the address once is a common-subexpression question.
Qualifiers do not reach it.

### Defined and extern symbols

`as1` shares one high half between two accesses to the same aligned pair only
for a symbol the translation unit defines. Accesses at offsets 8 and 12 of a
TU-defined struct share one high-half load; for an `extern` struct they take
two. A lone access at offset 4 takes its own either way. Read high-half sharing
in a target as evidence that the storage belongs to that translation unit, and
define the object in the TU's `.bss` before matching such code.

Static data reached through a pointer local taken at entry gives direct accesses
that share one high half per aligned pair in every block except the entry. A
pointer local is not enough when the object is extern.

A global loaded through its held address but stored with a fresh high half is a
pointer read, a value copy and a store by name:

```c
p = &gIndex;
v = expr;
n = v;
if (*p < n) gIndex = n;
```

The copy is the necessary part. With only one value local the store goes
through the register.

A multiword counter update can have correct arithmetic and the wrong address
materialization when separate read and write names are collapsed into one
extern. A TU-defined destination with a separate extern read produces a
different load/store sequence, and an extern destination, including a fixed-size
array, adds a second high-half materialization. Where the evidence shows that
the two names are one object, a weak read alias of the TU-defined object keeps
both spellings and binds them to the same storage.

### Names and objects

One extern name can stand for two ROM objects, and one object can carry two
names. The relocation records decide it: `tools/overlay_tables.py --json`
names, per call and data site, which stored addends are one object and which
call words are one callee. Draft C that splits one global across several names
or calls one callee under two names creates webs the target does not have. Use
one symbol for one object everywhere.

Defining the module's `.data` and `.bss` as typed statics in ROM order lets
initializer loops index real arrays, which some functions need before their
loops compile to the target shape.

An address that falls inside a neighbouring symbol's extent is that symbol plus
an offset, for example `&D_800C9460[1]`. Resolve `.bss` addresses through the
linker map, not through the name splat generated.

For linker-boundary arithmetic see [linker spans](ido-linker-spans.md). For a
pointer adjusted between address segments see
[pointer representation](ido-buffer-contracts.md#pointer-representation-can-preserve-a-physical-address-operand-shape).
An address-only carrier emits a zero-addend high/low pair; an encoded address
value must be derived from its real owner and origin
([ADR 0030](../adr/0030-source-backed-encoded-address-values.md)).

## Data sections and symbols

Section placement and declaration order:

- Static const aggregate arrays go to `.rodata` and unqualified arrays to
  `.data`, which can split one table group across sections with independent
  alignment ([details](ido-data-layout.md#static-const-aggregate-arrays-can-split-the-initialized-sections)).
- Real named `const char[]` objects precede the compiler's tables in the same
  `.rodata` input and set their base addends
  ([details](ido-data-layout.md#real-read-only-string-context-can-recover-a-compiler-pool-base)).
- BSS order follows first declaration, including declarations in headers, not
  only the order of definitions at the end of the file
  ([details](ido-data-layout.md#first-declarations-can-change-bss-order-without-changing-its-size)).
  A group of uninitialized definitions placed after the functions that use them
  was emitted in use order; moving the group before its users restored
  definition order
  ([details](ido-buffer-contracts.md#inspect-bss-definition-placement-before-trusting-aggregate-size)).

Section and symbol extents:

- A NOBITS section can exceed its only object's extent. A single `f32`
  definition produces a four-byte object in a sixteen-byte `.bss` section,
  because IDO rounds section size and alignment independently of symbol size.
  NOBITS has no file payload, so reading bytes at its offset cannot prove zero
  padding. `tools/trim_elf_bss.py` trims after the last typed object and
  rejects unexplained extents, unnamed owners and stored relocations.
- A partially specified aggregate initializer can report a smaller `st_size`
  than the object; a text listing's data directives do not account for literals
  that `as1` creates ([symbol metadata](ido-symbol-metadata.md)).
- Ordinary IDO output can keep a file-scoped static object's record and section
  offset in `.mdebug` while omitting its ELF symbol. This differs from an
  eliminated object. A local anchor restored from that record has size zero;
  the debug offset gives neither extent nor declaration.

## Compiler-private data and its relocations

These are object-level facts. Any processing of compiler output follows
[ADR 0002](../adr/0002-no-post-compile-instruction-editing.md) and is audited by
`tools/postprocess_audit.py` ([contribution guide](../CONTRIBUTING.md#auditing-post-compile-steps-toolspostprocess_auditpy)).

- An internal branch can lack the assembler fallback's PC16 relocation because
  IDO resolved its displacement. A same-section symbol at the branch site makes
  the link contribution zero, so the record can be restored as metadata when the
  displacement and destination are independently authenticated.
- A mixed translation unit can emit exact instruction fields and also a
  duplicate compiler-private literal pool. The existing relocations can be
  rebound to the retained overlay-local pool, and the duplicate section
  externalized behind a payload digest. Compiler jump tables use the same form,
  with the duplicate table's relocation section removed. This applies only when
  the compiled words are already exact after ordinary relocation; moving an
  addend into an instruction field after compilation is prohibited.

The configured toolchain can warn on a decimal spelling of the largest finite
single-precision value even when the emitted pool holds exactly that value; see
[the float diagnostic](ido-buffer-contracts.md#a-finite-maximum-float-can-still-produce-a-range-diagnostic).

The working records behind these rules are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
