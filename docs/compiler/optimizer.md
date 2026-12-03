# Optimizer transformations

This document describes the IDO 5.3 optimizer, uopt, as it treats this
project's `-O2` code: forwarding and copy propagation, dead-code removal,
regions and blocks, code motion, loop normalization and unrolling. These passes
decide which values exist by the time registers are allocated, so they explain
many residuals that look like allocation or scheduling problems. Register
colouring itself is in [register allocation](register-allocation.md).

## Forwarding and copy propagation

uopt substitutes values at two boundaries. LOCAL forwarding works inside a
straight-line region as the Ucode is read. GLOBAL substitution works across
blocks after the flow graph is built. A source boundary can stop one and not the
other, and each has its own refusal reasons.

### LOCAL forwarding

- LOCAL decides whether to forward a definition while it reads the variable
  load, before any following conversion. A use-site cast acts after that
  decision and cannot undo it.
- A plain temporary carrier is forwarded into its consumer before a later dead
  overwrite is parsed, so the overwrite finds no carrier dependency to kill.
- An operand kept across an existing source boundary can stay in a result's
  LOCAL tree until a later overwrite marks it killed. A defined overwrite after
  the operand's last real use makes LOCAL refuse substitution, even though the
  overwrite itself is deleted later. GLOBAL may then copy the incoming operand,
  delete the carrier stores, and keep the computed result. An earlier kill can
  instead shorten a range the target needs.
- Redefining an input pointer after deriving another pointer from it makes
  LOCAL refuse to forward the derived pointer, so its store survives and an
  address register appears. A plain self-assignment does not do this.
- LOCAL refuses past an expression-depth limit; a complete address wrapped in
  enough defined identities is retained by LOCAL and the identities are folded
  later by ugen.
- Source statement adjacency does not prove a common LOCAL block. LOCAL also
  cuts a straight-line region at a statement boundary when its count of local
  variable loads reaches a limit; see [block budget](#the-local-block-budget).

### GLOBAL substitution

- GLOBAL can accept a variable right-hand side and then chase that variable's
  reaching definition before reconstructing the copied expression. Its
  complexity check uses the original right-hand side, so an initial
  "copy of a variable" decision does not identify the final copied expression.
- A dead redefinition of an operand makes the copied expression unavailable
  during GLOBAL substitution. The later dead-store pass then deletes the
  redefinition, so the allocation effect survives and no code is emitted. A
  zero identity on the destination alone is copied through and deleted.
- GLOBAL's multiplication substitution tests whether the opposite child is an
  operator before recursing into an operand. A field load satisfies that test
  but can remain as an extra input access. LOCAL does not use this sibling
  context.
- A guarded producer makes its definition unavailable at a later read, which
  retains the value.
- A conditional expression whose result is assigned to a discarded outer
  assignment has its destination preassigned. Both arm stores write that home
  and bypass the result temporary. Each arm store is then unavailable on its
  own at the join, so a later read is not substituted.
- A retained read of the same home in the current generation can preserve a
  snapshot's incoming block-use bit after the old operand has been forwarded.
  Separating those reads with an existing source boundary can let the snapshot
  store be deleted.

### What a single-use local becomes

uopt substitutes a single-assignment local straight back into the expression
that uses it, across block boundaries, through an `if (1) { }` or
`do { } while (0)` region, and out of a condition's comma expression (L102). A
cheap masked value is recomputed at each use rather than kept:

```c
m = x & 0xF;            /* no web: uopt recomputes x & 0xF at each use */
a[m] = 0; b[m] = 1;
```

Naming such a value creates no web and only costs the declaration's frame cell.
To make it a web it must be expensive enough that uopt will not recompute it, or
it must be a surviving evaluation of an existing carrier: `x &= M;` on the
loaded value, then a base-first add of the table pointer, is emitted mask,
table, scale. The carrier must be 32 bits wide or the assignment is a
narrowing chain.

### Dead code timing

The order in which dead code disappears decides whether it affects allocation:

| Spelling | Removed |
|---|---|
| A discarded expression statement, `E;` or `(void)E;` | before GLOBAL; no effect |
| A comma expression's dead first operand | before web numbering; no effect |
| An empty condition, `if (E);` with a tested value | after allocation; its operands count as uses |
| A dead assignment to an existing local | survives GLOBAL, removed by the dead-store pass |
| An empty conditional after the last use, `if (p != q) { }` | after liveness; keeps its operands live to that point |

GLOBAL traverses in reverse, so a dead tail assignment can found the owner of an
expression the real computation already uses without keeping the tail use
during allocation. It does not reorder an already-founded symbol.

A dead store can stop uopt forwarding a conversion as a one-block temporary.
Writing `update = 0.0f;` after `n = (s32)update;` is enough: uopt deletes the
new store as redundant and no longer forwards `(s32)update` into the later
uses. A no-op redefinition such as `index = (s16)index;`, deleted by
the compiler, between two statements stops uopt substituting an earlier
expression into a later call argument.

A late dead branch can keep conversion owners. A transferred guard pattern that
created a shared narrow conversion in an unreachable child block formed one
allocation owner before the known-false branch disappeared. An absent final
instruction does not imply an absent use, definition or control-flow cost
during allocation. A known-false guard between a definition and its first
consumer disappears from the output but leaves its block boundary, which can
keep a store and reload pair.

A dead floating-point result is not automatically inert, because an overflow or
exceptional operand can still matter. A dominating assignment of zero to an
existing integer that guards the expression makes its evaluation unreachable
while keeping its structure through the earlier phases.

### Expression identity

Indirect-load opcode and address expression identity take part in interning.
A qualified early load can leave later ordinary loads of the same field to found
their own expression owners, changing spill order and load order.

Identical final loads can have different identities in uopt. Reading a byte
global through a signed `char` view and converting to the existing unsigned
local kept the entry access distinct from a later direct unsigned access; the
final entry instruction was still an unsigned byte load. Casting only the value
used by the entry test kept the old shared expression.

Expression sharing does not prove shared allocation. Arithmetic common
subexpression elimination can share one operation while adding a short
anonymous owner beside the named destination.

A real self-update can retain arithmetic that an ordinary assignment forwards.
An indirect-load right-hand side resists LOCAL substitution at the old reads;
the self-update then kills that generation and keeps the new arithmetic.

## Regions and blocks

`if (1) { }` and `do { } while (0)` open a uopt region; a bare `{ }` does not
(L97). A region boundary is an allocation lever because it changes block
membership (see [block structure](register-allocation.md#block-structure)). It
also blocks address reassociation through a pointer's own definition, which
costs eight bytes of temporary space, payable by shrinking a local aggregate
(L107).

A common-subexpression float constant is placed at the head of the first block
that uses it. Which block a constant lands in is a region question: an
`if (1) { }` region around three stores, with an import read outside it, puts
the read first. A bare block adds an instruction; `do { } while (0)` ties.

uopt does not merge an address constant across a basic-block boundary, and no
read count produces a stack temporary (L110). An address constant has also been
observed copied across a boundary (L138); preheader hoisting may explain it.
Treat L110 as contested.

### The LOCAL block budget

uopt closes a straight-line block when a counter of local variable loads reaches
20 at a statement boundary (the Ucode stack empty and no call in progress).

- The counter increases on each cfe load of a stack local or parameter that is
  not an equivalenced variable.
- Forwarding an assigned value, indirect loads, constants and stores do not
  increase it. uopt's own common subexpressions do not reduce it; each cfe load
  still counts.
- The statement that reaches 20 stays in the block and the next statement opens
  a new one.

A long field-initialization sequence can split between two stores the target
emits in one block. Count the cfe local loads in the block's Ucode: a store
costing two units that must share the block with a following one-unit store
needs at most 17 units before it. A post-call copy of the pointer into another
local, `p = q;` with no indirect load in the assigned tree, makes later stores
through `p` stop counting their base loads. Chaining `p->f = x = expr` changes
the frame or reloads a truncated field, and combining adjacent zero stores into a
wider store saves a unit but changes the opcode.

## Code placement

- A value consumed by only one deep path is sunk to that path even when the
  source computes it early, keeping its inputs alive in between. Hoisting the
  statement does not stop this, and neither does splitting it across two
  locals. Assigning the result back to the variable that produced it does, and
  so does reading the memory field directly at both the test and the
  computation.
- A converted short value that a separate successor local lets IDO compute late
  is computed before intervening calls when the conversion is assigned back to
  the original short local.
- uopt emits every plain statement before a zero-trip loop guard ahead of every
  hoisted preheader initializer. A carrier initialized before the guard
  dominates the guard's skip edge, so a later re-initialization is redundant
  there and the guard branch is retargeted past it. Moving the initializer
  inside the guard makes the re-initialization live and the branch target
  exact, but the initializer then becomes a preheader statement and is emitted
  after the plain statements. Where the target needs the carrier first, no
  arrangement delivers both; the signature is a one-word branch-target residual
  on a guarded scan.
- Defining a loop count before the surrounding calculations and calls can keep
  a generic loop-entry guard that a later definition lets the optimizer remove.
- Moving a local assignment into an existing nonempty-loop guard can change the
  first-use allocation and remove an extra temporary while keeping the frame.
  The local must be unused on the skipped path.
- A decompiler that hoists an invariant assignment does not prove where the
  source put it. Moving a bound from inside each outer pass to before the loop
  suppressed unrolling the target required.

## Loops

### Exit test normalization

uopt rewrites a basic induction variable's `i < K` exit test into `i != K`,
hoisting `K` into a register. The rewrite runs before copy propagation and needs
a constant initial value at that moment (L90).

- A literal `i = 0` is rewritten for every test spelling and statement order.
- `i = zero;`, where `zero = 0;` was assigned earlier, is not a constant when
  the rewrite runs. The compare against the literal bound survives, and the
  later propagation still emits a register copy for `i`. `src/main/menu_3B1A0.c`
  uses this.
- A register-resident bound, `i < n`, also blocks the rewrite and stays a
  register compare.
- A derived induction variable is not rewritten. A pointer-difference exit test
  keeps the compare against the literal but makes uopt synthesize the derived
  initializer as a self-subtraction, and folding that makes the variable basic
  again. A residual that is exactly that pair cannot be closed by spelling.
- An opaque stride, `index += (index * 0) + 1;` with a literal zero start, keeps
  the signed compare and folds the product in ugen without a spill. Putting a
  different variable in the zero product brings the temporary back.

Object identity does not imply identical allocator weights: two recurrences
that emit identical text can keep different savings for the index, which a
later change in a competing range exposes.

### Induction variables and strength reduction

- A loop whose index dies at strength reduction emits no preheader copy. If the
  target's preheader has none and the candidate's does, give the loop an index
  of its own (L113).
- Pointer arithmetic over a struct whose size is not a power of two
  strength-reduces to a shift-and-add chain. An indexed access to the same
  struct multiplies by a stride that the loop hoists into a register. A
  candidate that computes offsets by explicit byte multiplies gets the register
  form everywhere; declare the element type and let the two spellings
  separate.
- A load's address is lowered later than an ordinary expression, so writing an
  argument as an indexed element instead of reusing an offset variable keeps
  the two from being commoned.
- A real counted loop materializes its initial induction pointer first and
  reads through it. A hand-written chain of reads folds the base into the first
  load and forms the pointer only for the increment. Where the target reads the
  first element through the new pointer, the source was a loop. `volatile` on
  the cursor is a separate requirement that keeps the unrolled loads from
  folding their bases. `for` and bottom-tested `do` are identical here.
- `for (i = 0; i < n; i++, p++) { x = *p; }` is a pointer walk. `p[i]` is
  converted to a byte bound: the count is shifted and the index steps by the
  element size.
- A top-tested loop, `while (n--) { }`, numbers its exit copy below the
  counter; a bottom-tested `do { } while (n--)` does not, so the two hand the
  counter and its dead copy opposite registers. Converting between them changes
  the iteration count unless the initial value is adjusted (L93).
- Typing an interleaved two-word table as an array of structs makes IDO
  strength-reduce the index into advancing entry and byte-offset pointers.
  Keeping a flat word array and spelling its slots as `a[i << 1]` and
  `a[(i << 1) + 1]` keeps the index, emits the per-iteration scale, and reuses
  it.
- Direct integer indexing into a bounded global array kept source-pointer
  hoisting and four-entry unrolling that an advancing destination pointer
  lost. Mixed stores through a less specific cursor duplicated division work.
- cfe's copy propagation of a pointer plus a constant is defeated only by a
  variable array index it cannot fold. Every constant spelling of the address
  leaves the value in a pooled temporary; a variable index moves it into the
  declared local's home, at the cost of the index reload and a multiply.

### Unrolling

The default unroller at `-O2` emits a remainder loop, a four-times body, a
bypass of the leftover test on the no-remainder path, and a strength-reduced
preheader. A ROM loop with that shape is the unroller's output, not source.
Write the loop over the logical element:

```c
for (i = 0; i < n; i++) {
    dst[i] = src[i];
}
```

Writing the remainder and the four-times body in C makes the unroller unroll
the unrolled form and grows the function. `while` and `do` with an explicit
`n > 0` guard are not interchangeable with `for` here.

For a complete fixed-count clear loop the unroller can emit a two-element peel
followed by groups of four stores in second, third, fourth, first order. Recover
the element type and extent before writing the loop; reading the groups as
source records produces a false unroll override.

What decides unrolling:

- A `do { } while (0)` macro as the loop body stops the unroller in a function
  that makes a call after the loop. The same stores as bare statements unroll.
- A `!= 0` countdown unrolls with a negated remainder. `> 0` tests and
  `while (n--)` stay rolled. Whether each branch tests the value before or after
  the decrement, including the zero-count entry guard, decides the tail.
- The `for` loop needs an explicit initializer, and the unroller copies only the
  primary induction variable.
- The loop rotator peels a loop head into the preheader when a separate
  start-value copy keeps the counter live across it, and the unroller then
  emits a wide body plus a runtime remainder. Folding the start value into the
  counter removes the peel.
- A fixed-trip loop over a bounded array, `status |= 1 << i` when entry `i` is
  ready, reproduces unrolled stores to one status byte that four hand-written
  conditional updates do not.
- Typing table returns as direct pointers expanded a multi-exit lookup that the
  same lookup returning each pointer through an unsigned word kept as a loop.

The unroll decision uses a cost estimate taken before dead definitions are
removed:

- Address-tree conversions that never reach the output count toward the
  threshold. Moving an integer offset calculation ahead of the pointer addition
  removed the conversion nodes and restored the earlier unroll factor.
- An address definition and its forwarded use are both counted before the dead
  definition is deleted, so a retained assignment is not free.
- A dead constant assignment after a local's last use blocks GLOBAL
  substitution as a dead XOR-zero update does, but adds fewer operators to the
  estimate.

Inspect the estimator's own totals; the final instruction count cannot stand in
for them.

## Validation

uopt's listing, `cc -Wo,-zdbug:2`, names each pass as it runs (for example
`EQ_INEQ` before `COPY PROPAGATION`) and prints the global-colouring section.
It is ROM-adjacent build output and stays untracked.

The working records behind these rules are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
