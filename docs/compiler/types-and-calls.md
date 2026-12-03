# Types, prototypes and calls

This document describes how declared types, prototypes and the o32 calling
convention change IDO 5.3's output in this project. Types and prototypes are
compiler input like statements are: a wrong return type, an extra argument or a
wrong signedness can leave a register or conversion residual that no spelling of
the body reaches. Recover the real ABI before tuning code.

## Prototypes and translation units

A merged translation unit, or a placeholder prototype shared by several
callers, can change a caller's code while the callee looks exact on its own.
Symbol binding, visible prototypes and translation-unit ownership are part of
the compiler input. Review the declarations of a translation unit as well as
its function bodies when moving a result from a scratch build into the tree.

A draft's extra argument is often a leftover intermediate that the target
happens to leave in an argument register. Read the callee's real arity from the
callee and from every call site.

How resident code names overlay functions, and why a disagreement between a
prototype and a call site is usually one side's reconstruction, is in
[the overlay format](../overlays.md).

## Return types

- An ignored integer return is part of the allocation input. A caller declared
  against a `void` callee that really returns an integer can keep a small
  register mismatch; restoring the real return type closes it without using the
  result. This is an ABI correction: prove the callee's return behaviour and
  check every caller.
- The return type also sets the exit live-out information passed to `as1`. An
  integer result type kept a post-store copy that the `void` form lost after
  allocation. A discarded call result does not by itself establish a `void`
  signature.
- `s32` is `long` in this project, and an `||` expression has type `int`.
  Returning `a || b || c` from an `s32` function adds an `int`-to-`long`
  conversion that changes the generated sequence; declaring the function `int`
  removes it. When a form seems closed, check which typedefs the translation
  unit's includes actually supply.
- Storage width does not establish return width. A function returning an
  unsigned byte field compiled identically with byte and signed-word return
  types, because the loaded byte is already zero-extended. Choose the provider
  signature from its consumers, including function-pointer uses.
- Returning table pointers directly or through an unsigned word can change
  whether a lookup loop is unrolled; see
  [pointer return spellings](ido-buffer-contracts.md#pointer-return-spellings-can-change-loop-unrolling).

## Arguments

### Float formals in integer registers

Under o32 a `float` parameter that follows an integer or pointer parameter
arrives in `a1`, `a2` or `a3` as raw bits and must be moved to a floating
register. At `-O2` IDO moves at most two such formals directly; the third is
stored to its argument home and reloaded, which costs one word. No source form
changes this: indexing style, a typed pointer parameter, the `register` class,
copying the parameters into locals and simplifying the body all give the same
split, at `-mips1` and `-mips2`. `-O3` moves all three.

A target whose prologue moves three integer-register float formals directly is
therefore an `-O3` object or not compiled C, which is decidable before any
source work. In the allocator records the third formal's web has `totalsave` 3
against a best callee-saved cost of 4, and the caller-saved `f16` is priced
infinite for every incoming-scalar web, so the web is not coloured (L139). Extra copies,
address forms and region splits only rotate which formal goes through memory.
`func_8002B040` shows this signature; it is
[verified assembly](../VERIFIED_ASSEMBLY.md), not compiled C.

This concerns formals that arrive in integer registers, not `f12`/`f14`
arguments.

### Other argument rules

- A single 64-bit integer argument occupies an aligned `a0`/`a1` pair, and IDO
  materializes the two halves of a constant zero separately. Two adjacent
  argument-register zero loads can therefore be one `u64` or `OSTime` argument
  rather than two scalars. Prove it from relocation or callee evidence.
- Arguments five through eight occupy stack words. Correcting their prototype
  from full words to the unsigned bytes the provider actually loads left the
  caller's stores unchanged in the observed big-endian o32 family. This says
  nothing about register arguments or variadic calls.
- A stack-passed fifth argument that the target re-reads from its incoming home
  at every use shows register pressure. Adding declarations to such a function
  can move the argument into a callee-saved register and displace a value the
  target keeps there. Keep the declaration count at the level that leaves the
  argument in memory; qualifiers are not a substitute.
- An unused trailing `...` changes the provider's prologue and frame even when
  the body never reads it
  ([details](ido-buffer-contracts.md#an-unused-variadic-tail-can-change-the-provider-prologue)).
- Converting a pointer argument to an integer, or the reverse, can add an
  argument copy although both are one word
  ([details](ido-buffer-contracts.md#pointer-valued-buffer-contracts-preserve-argument-affinity)).

## Widths, signedness and conversions

Expression association, signedness and width change uopt's internal values even
where C semantics look equivalent. Use a typed rewrite only when the data model
supports it.

- A byte used both as a table index and as a stored selector gets an extra
  zero-extension if some reads are signed and others unsigned. Declare the field
  unsigned when the target loads it that way, or convert consistently at every
  use. A conversion only at the lookup leaves a shared signed load and a mask.
- A byte copied onto a signed field is a signed load. Where an otherwise exact
  copy loop differs only in load signedness, declare the source `s8`. A cast at
  the store is not a substitute.
- A narrow field load does not establish the width of a local or counter; see
  [narrowing](temporaries.md#narrowing-and-masking).
- A decompiler-style unsigned-to-float conversion, written as a signed
  conversion plus a test for negative and an added correction, keeps both the
  compiler's own correction and the explicit one. A logical right shift by one
  proves a 32-bit value is in the signed-positive range; in that domain the
  explicit correction can go, though the alternatives keep different frames and
  schedules.
- A signed byte distance divided by eight adds the negative-dividend correction
  that a scaled pointer difference does not
  ([details](ido-buffer-contracts.md#complete-word-counts-from-a-bounded-byte-span)).

## Bitfields

A flag word tested by a shift into the sign bit and set by a byte OR is a
bitfield struct. Declaring the bitfield spends the ring draw the extract needs
and produces the shipped byte update.

IDO can read a bitfield through a wider container than it writes. A 4-bit field
declared in a `u16` bitfield group was read with a word load and written back
with a halfword store:

```c
struct { u16 pad : 5; u16 field : 4; u16 rest : 7; } flags;
flags.field |= bit;
```

The hand-expanded shift-and-mask form reproduced every word except the operand
order of the final OR, which `flags.field |= bit` gets right because cfe orders
it. `u32` and `s32` containers kept the halfword store but changed other code;
`u8` changed the container. When mask and shift arithmetic match and one
commutative operand order does not, declare the bitfield.

## Unions and pointer views

- An integer/pointer union written through one member and read through the
  other keeps one typed constant web for a sentinel stored to raw words; see
  [index and pointer representation](register-allocation.md#index-and-pointer-representation).
- A pointer/signed-word union can preserve an address operand shape that plain
  unsigned arithmetic loses
  ([details](ido-buffer-contracts.md#pointer-representation-can-preserve-a-physical-address-operand-shape)).
- Converting an already captured cursor back to the real pointee type keeps the
  original flow; re-reading the containing pointer field adds a copy
  ([details](ido-buffer-contracts.md#preserve-the-captured-pointer-when-recovering-its-real-pointee-type)).

These rely on the N64's 32-bit pointers and two's-complement integers. They are
not portable C idioms.

The working records behind these rules are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
