# Instruction order and the assembler

This document describes how the final instruction order of an IDO 5.3 function
is decided: the order in which ugen emits code, and the changes that `as1`, the
assembler, makes to it with its list scheduler, delay-slot filler, macro
expansion and peephole passes. It is for residuals where the right instructions
appear in the wrong order or a delay slot holds the wrong instruction.

## Replaying the assembler

`ugen` accepts `-l <file>` and writes its output as text; the driver uses this
for `cc -S`. Re-assembling that listing with `acpp`, `as0` and `as1`, using the
`as1` flags of the C compile path, reproduces the compiler's own object bytes.
Passing the `.s` file through the driver does not, because the driver adds
`-pic0 -noglobal` to `as1` for assembly input; drop those two flags. The replay
makes the last phase directly searchable: edit the listing, re-assemble and
compare, and learn what input `as1` needs before writing C.

Limits of the replay:

- Only the last phase is replayed. A residual decided in uopt or ugen is
  unaffected, and the listing must be regenerated after every source edit.
- A text replay can reproduce every byte while changing symbol types; see
  [symbol metadata](ido-symbol-metadata.md#a-text-assembly-replay-can-preserve-bytes-while-losing-symbol-types).
- Debug context alone changes the schedule. A listing with no `.file`
  schedules differently from the same instructions with one. Every C compile
  emits a `.file`, so this matters only when a hand-written reproduction
  disagrees with the real unit.
- `as1` keeps no state across functions. Deleting any other function from the
  listing leaves a function's scheduling and delay-slot decisions unchanged.

`cc -Wa,-R` prints each block's dependence graph and every scheduling
selection. Read it before reasoning about tie-breaks: the tie-break chain only
decides among instructions that are already ready.

## Emission order from ugen

ugen's order is the scheduler's input, and some of it is fixed before `as1`
runs:

- A pre-loop statement's code is emitted before the loop preheader's hoisted
  invariants, always. Source order, line grouping and spelling cannot reorder
  the two. Moving the statement inside the loop puts it after the invariants,
  but uopt does not hoist a global load out of a loop that contains calls, and
  `const` on the global does not change that.
- Hoisted loop-invariant addresses are materialized in the order their values
  were created. A bound kept in a local created before a count global is issued
  first; the same bound written inline in the loop test is hoisted after the
  count.
- A strength-reduced induction pointer's preheader initialization is appended
  after every user statement in the preheader. A cursor the user declares is
  initialized where the user's assignment sits. Array-index spelling is what
  creates the induction pointer, so an indexed rewrite also changes the
  preheader.
- ugen emits a call's caller-save spill stores in ascending register number.
  Every clean spill group measured across the tree follows this rule. When a
  target's spill order differs and the register assignment already matches,
  ugen's order is not the lever; `as1` reordered the stores, or they are not a
  spill pair.

## The list scheduler

### Source lines decide ties

Among ready instructions with equal scheduling time and latency, `as1` prefers
the lower physical source line stamped on each record, with the last key
resolved last-in first-out. Folding two statements onto one line retires a tie;
swapping them only moves it (L59).

A loop invariant that ugen hoists carries the loop header's line (L80). An
initializer on the line above the loop is therefore scheduled before the
hoisted address even when the target executes it after:

```c
count = 7;          /* own line: scheduled ahead of the hoisted table address */
do { ... } while (--count);

count = 7; do {     /* header line: scheduled behind it */
```

Splitting a loop-header initializer onto the preceding line can conversely move
the initialization ahead of the branch and leave the hoisted address as the
delay-slot fill. `src/main/memory.c` keeps a counter reset on its own line for
this reason.

When the counter is initialized in a `for` header together with a hoisted
pointer, all three instructions carry the loop statement's line, the tie falls
through to list position, and the just-released address add wins. With the
counter on its own statement the instructions carry consecutive lines and the
counter's load-immediate wins. The scheduler does this even though uopt emitted
the induction initialization last.

When several statements share one line, the strict line comparison can keep the
current ready-list winner, which reverses their apparent source order without
changing any uopt decision.

The line rule does not apply to register renames, to delay-slot fills chosen by
latency, or to relocation differences.

### Line barriers

A `.loc` naming a greater line than the current one is a barrier to backward
motion. A repeated `.loc` on the same line, a smaller line, and `.livereg` are
not. Joining statements onto one line removes a barrier; splitting them adds
one. ugen emits at most one `.loc` per statement, and a call's spill stores all
belong to the call's statement, so no source spelling can put a barrier inside
a spill group. Merging lines does not always help either, because ugen still
emits a same-line `.loc` per statement.

Line boundaries matter across larger spans too. Across consecutive clear loops,
an unchanged parse tree emitted a different address schedule when the physical
lines changed; the relevant span began inside one loop, crossed its closing
brace and condition, and ended at another loop's opening brace. A tool that
re-prints source destroys these levers.

### Macros are one line

A macro expansion carries the invocation's line number, so it is exactly one
folded source line. Rearranging statements inside a macro body is inert, and
writing a macro out longhand is worth exactly what splitting those statements
across lines is worth (L132).

- A nested expansion is different. Wrapping a multi-line macro in another,
  `do { INNER(x); next; } while (0)`, resynchronizes the preprocessor's line
  counter, so the trailing statements get their own `.loc`. Writing the same
  statements after the invocation on one physical line behaves like the nested
  form, not like the flat one. Verify a line-grouping result against the object.
- A display-list macro invoked with a post-incremented cursor keeps the command
  pointer, cursor advance and field writes on the invocation's line. Expanding
  them by hand across lines keeps the instruction multiset but not the order.
  Use the SDK macro with its full header context (`_SHIFTL` must be a macro, not
  an undeclared function).
- Reversing C stores to copy the target's final store order can be the wrong
  lever: it changes which temporaries hold the address and the constant.
  Keeping the original expression order with the two stores on one line
  reproduces the schedule.
- A single SDK macro among hand-expanded commands can leave a separate
  command-pointer web. Writing the complete command sequence with the SDK macros
  can restore both allocation and order. Keep custom commands explicit.
- One packet macro per command, taking `(*commands)++`, with the opcode word
  first, is the usual display-list shape in this game.

### Memory disambiguation

`as1` cannot move a store above a load it cannot prove disjoint. This decides
the order of a call's spill stores:

- When an argument load that `as1` cannot prove disjoint from the stack sits
  above a caller-save spill group, both stores depend on the load. Scheduling
  the load releases them in the same step, they enter the ready list in reverse
  emission order, and the later-emitted store is picked first. It goes before
  the call and the earlier store goes into the delay slot.
- With a disambiguation fact for the load, the stores have no predecessor,
  start in the initial ready list in emission order, and keep it.
- Three listing changes restore the order: `.noalias <reg>,$sp` naming the
  argument load's base register, anywhere from the loop preheader to the point
  between the two stores; a `.loc` naming a greater line between the stores;
  and `.set volatile` around the first store. `.noalias` naming another
  register, a fact closed by `.alias` before the second store, `.set volatile`
  around the second store alone, and every form of `.livereg` are inert.
- A fact covers one register value and one region. A register reused for a
  different pointer later carries the later fact only, and a fact after the
  disputed stores cannot let an earlier load cross them. Read every `.noalias`
  and `.alias` in the listing and locate the fact relative to the decision.
- In the measured unit, a symbolic indexed memory operand emitted no explicit
  fact, while a decay-plus-offset address and its indexed equivalent emitted
  identical facts for a later pointer.

A reversed spill pair around a call is a readiness question. Statement
placement, line grouping and liveness annotations do not reach it.

`volatile` does two things: every read loads from the value's home, and the
loads get scheduling edges that pin their order. Taking the address,
`*(s32 *)&param`, does only the first. Without the edges a call-result copy
ties with the reloads and the block falls back to ugen's emission order, which
is what some targets show (L144). A blanket `volatile` on an ordinary data
pointer can likewise keep a scheduling barrier the target lacks.

### Prologue and address placement

- Prologue save order is decided by the order of the value definitions. The
  order of the saves in ugen's output barely reaches the object, so a prologue
  residual is a question about the definitions.
- `as1` moves the high-half load of a hoisted global address into an earlier
  block when a register is free there; uopt does not. Which register the address
  takes decides whether the move happens.

## Delay slots

### Call delay slots

`as1` fills a call's delay slot with a later instruction that does not use the
call's result. It fills a slot only when the block holds a third node, not
merely a dependent successor (L111).

- An independent assignment after a call can fill the call's slot when uopt
  leaves it as its own statement. Where the target's slot holds an argument
  copy, write the assignment in the following loop's `for` initializer ahead of
  the induction, `for (sum = 0, k = 0; ...)`. The reversed order,
  `k = 0, sum = 0`, makes it the last initializer and returns it to the slot.
  Nesting it in a guarding `if`, wrapping the call in a region, and folding it
  into a pointer do not hold it out. If it is already in the slot, the `for`
  spelling changes nothing.
- A local assignment placed immediately after a call can reach the call's slot
  where its before-call spelling precedes the argument setup. The local's
  address must not escape, no argument may read it, and no use may be crossed.
- A discarded comma assignment in the last argument is emitted before the
  register arguments. Making the argument's value depend on it, as in
  `f(a, b, 255 - (index = 0))`, keeps the reset after those definitions and
  leaves it for the slot, though the arithmetic folds away. The effect depends
  on context: it reproduced in a small switch-arm test and not at function
  entry.

### Branch-likely delay slots

`as1` fills an annulled delay slot by duplicating the first instruction of the
branch target block and retargeting the branch past it. The original stays in
place, so whatever the join block begins with is emitted twice. A target that
appears to read a field twice near a branch-likely usually has one load that
begins the join block. Change what the join block starts with, not how the
test is written.

- Work locals that are dead on an early-exit path belong after the exit. Their
  position decides what the join block starts with, and their order within the
  moved group matters. Check that the exit block does not read them.
- A flag set on every path of a branch can be written once after the branch
  instead of in each arm. That changes no instruction but changes which join
  instructions are duplicated.
- A shared `goto` that joins two arms can hide the target's per-arm copies.
  Duplicating the join assignment onto both arms lets each copy land in a delay
  slot and drops a branch.

`as1` declines the duplication in exactly three situations: the target block's
first scheduled instruction is itself a branch; that instruction was moved out
from under its label by an earlier `as1` transformation, leaving the label on
an empty block; or a location-counter directive (`.align`, `.space 0` or
`.text`) stands at the block head. Every other directive, an added label, a
padding instruction and a redundant jump are inert there. Physical line
grouping therefore cannot change a branch-likely fill, and since ugen emits
`.align` and `.text` only at function starts, a target that keeps its own slot
where the candidate duplicates differs somewhere else in the phase input.
Liveness of the duplicated destination on the fall-through path and the
instruction's class do not matter.

## Macro expansion and peephole passes

`$at` in emitted code is a signature. ugen writes `$at` only inside its own
`.set noat` sequences for 64-bit arithmetic; every other use comes from an
`as1` macro expansion. A multiply by a constant is expanded by `as1` with `$at`
as scratch, and two multiplies by negative constants in one block share a
single negation into `$at`. A target that negates into `$at` and shifts out of
it was written as a multiplication; the equivalent shift of a negated operand
makes ugen strength-reduce into a pool register.

The peephole passes delete and contract instructions after allocation:

- A deleted no-op takes its producer's destination; see
  [temporaries](temporaries.md#deleting-a-no-op-moves-its-producer).
- The second peephole pass checks a per-register required-width table as well
  as deadness and the surrounding pattern. The same local input can keep an
  extension in one function and contract it in another. The block's live-out
  mask and the evolving per-instruction mask are different states.
- When a copy is removed by backward producer replacement, the scan checks for
  reads of the copy's destination before recognizing its producer. A read
  inside the producer itself blocks the replacement.
- Moving a signed narrowing ahead of a byte mask kept every temporary claim and
  release, but `as1` then removed the final argument copy before contracting
  the narrowing pair.
- The return type sets the exit live-out metadata passed to `as1`. An integer
  result type retained a post-store copy that the `void` form lost after
  allocation. An ignored integer return is part of the input; see
  [types and calls](types-and-calls.md#return-types).
- Copy retention can depend on which physical register a value lands in,
  because the assembler's exception live-out set is conservative for some
  registers. A change in earlier temporary choices can therefore add or remove
  a later copy.

`-Wab,-r4300_mul` changes the multiply scheduling; see
[flags](flags-and-phases.md#the-r4300-multiply-scheduler).

The working records behind these rules are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
