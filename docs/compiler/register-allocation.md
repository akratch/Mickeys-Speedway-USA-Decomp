# Register allocation

This document describes how IDO 5.3's optimizer, uopt, assigns registers to
values in this project's game code (`-O2 -mips2 -32`), and which source shapes
change those assignments. It is written for someone who has a function with the
right instructions and the wrong register names. Expression temporaries that
uopt does not colour are handed out by ugen and are covered in
[expression temporaries](temporaries.md). Stack homes are in
[stack frames](stack-frames.md).

## Webs and their identity

uopt's global allocator, `globalcolor`, colours live ranges called webs. A web
is the union of every use/definition chain of one IR name, and two webs
interfere when the sets of basic blocks they occupy intersect (L115). The
interference test is block-coarse: two webs that are live at different
instructions of the same block still interfere.

The IR name decides what a web is:

- A declared local or parameter is a symbol. A symbol is either coloured from
  the procedure's colour table or given a stack home. It is never handed a ugen
  temporary register, so a register outside the colour table is unreachable by
  any declaration, carrier, qualifier or spelling (L130).
- A repeated expression is one IR name. The same address expression written at
  three sites is one range whose hull spans everything between them. Deleting
  the local that holds it does not split the range, and neither does giving each
  site its own local. To split the range the spellings must differ (L131).
- A literal's type is part of its identity. The same value spelled signed and
  unsigned is two webs (L151); see [constants](literals-and-data.md#constants-as-webs).
- Reusing an existing local for a new value joins the new value to that
  symbol's other live ranges. The joined web imports every interference of the
  other region, at no instruction cost. A fresh local has no second range and
  imports nothing (L115).

A parameter is precoloured only on its entry chain. Later chains of the same
parameter are ordinary parts of its web.

### Web numbering

Web numbers break colouring ties, so the order in which uopt numbers webs is
often what a register residual depends on.

- A web's number follows its type first and its first use second. Address
  constants are numbered above every symbol web, and within one type webs are
  numbered by first occurrence in the instruction stream (L154). A value the
  source declares and a value the compiler creates (a common subexpression, an
  induction temporary, a bound produced by linear-function test replacement)
  are numbered from different tables.
- Pool webs are numbered in the order of each web's first surviving definition,
  in source statement order, and ugen emits them in the same order. Reordering
  statements to fix a colour therefore always moves the schedule too (L87).
- A value spelled as a field or global access instead of a named local becomes
  a common-subexpression temporary, numbered after every named local (L87).
- Expressions receive their value numbers in four passes: while reading the
  source, then for loop-unroll copies, then for expressions rewritten by copy
  propagation, then for anything still unnumbered when live ranges are built.
  An expression that exists only after copy propagation, such as `i << 1` where
  `i = width` was assigned in an earlier block, is numbered after every unroll
  copy. The same expression written directly is numbered while reading. A copy
  in the same block is propagated while reading and does not move the number
  (L177).
- A `for` loop's increment is numbered where it is emitted, after the body.

A first mention changes numbering only if it survives to web formation:

- A dead store to a local that is defined for real later does survive.
  `doubled = 0.0f;` placed before an unrelated statement makes `doubled` an
  earlier web than `normalX` in `doubled = -(v * (normalX = n->x))`, which
  swaps their colours and emits nothing (`src/main/anim.c`).
- A comma expression, a bare discarded expression, and a zero initializer of
  an otherwise unused local are deleted before numbering and move nothing.
- An expression table tie goes to the entry made first. A dead read assigned
  into an existing local (`lowerWord = table[i].w0;`) enters the load's address
  into the table first and reorders two tied webs. The same expression as a
  bare statement is dropped before numbering. An assigned value with a
  different address expression does not move the tie.
- Assigning loop-invariant subexpressions such as `width - 1` to locals before
  a loop numbers them ahead of a later table base.

Two webs defined inside one statement have their relative order fixed by
evaluation order, so no statement or declaration permutation separates them.
A residual that stays flat under every permutation is the signature of that
case; a dead store ahead of the statement is the lever.

## Colour tables

Integer colours, as decoded from the decision records:

| Colour | Register |
|---|---|
| c1, c2 | `v0`, `v1` |
| c3 to c6 | `a0` to `a3` |
| c7 to c12 | `t0` to `t5` |
| c14 to c22 | `s0` to `s8` |

The set offered to a given web is per procedure. Decode it from that
procedure's own `p1cost` and `p1color` records before deciding that a
`t`-register row is out of reach (L114). `t6` to `t9` are never colours; they
belong to ugen's temporary ring.

Floating-point colours (class 2):

| Colour | Register |
|---|---|
| c24, c25 | `f0`, `f2` |
| c26, c27 | `f12`, `f14` |
| c28, c29 | `f16`, `f18` |
| c30 and above | callee-saved; each adds prologue and epilogue words |

`f4`, `f6`, `f8` and `f10` are never colours. A floating register difference
among the six pool registers is an allocator decision. A difference outside
them is a ugen queue question, although one pool colour more or fewer
upstream rotates the whole queue downstream.

## The colouring decision

### Save and its divisor

A web's priority is `save = totalsave / nocs` (L100).

- `totalsave` is the web's weighted reference count. References inside a loop
  are weighted by ten per loop level. The count is taken after copy
  propagation.
- `nocs` counts basic blocks, not references (L147). With `B` the number of
  occurrence and auxiliary blocks the web spans, `nocs = 1 + floor((B + 2) / 4)`:
  2 for 3 to 5 blocks, 3 for 6 to 9, 4 for 10 to 13. Merging two references
  into one block can raise a save at zero width; removing one block need not
  cross a divisor boundary.
- Where a web's references already sit in one block, `nocs` is at its floor
  and a block edit can only lower the save.

### Costs

- A caller-saved colour costs 0 for a web that crosses no call.
- A web that crosses calls pays `2 x` the number of crossings, weighted by
  block weight, for a caller-saved colour. In practice its available set holds
  only callee-saved colours, and a force onto an argument register is ignored.
- The first callee-saved register a procedure opens costs
  `clamp(nBB / 4, 4, 60)`, where `nBB` is uopt's basic-block count: one block
  per call, two per `if`, plus one. It is a size term, saturating at 60 in large
  procedures. A callee-saved register already in the save mask costs 0 to a web
  that does not interfere with it, so one web opens the bank and cheaper webs
  follow it at no cost (L56).

### Colour, split, or no colour

`globalcolor` colours a web only when its `totalsave` is strictly greater than
the best available colour's cost. Equality takes the split path (L139). Two
consequences:

- Normalized `save` orders the processing. Total net saving decides colour
  against split. Lowering a web's priority changes its turn but does not make
  it split, and a function-wide toll change affects unrelated webs whose
  saving equals the new cost.
- A split web has no colour, so no force sweep over other webs can reach it.
  Read the contested web's own record before sweeping. A floating `0.0f`
  constant web with `totalsave 1.0` against `cost 3.0` is split; reaching a
  register needs both a cheaper cost (more references, or a live range that
  crosses no call) and the colour freed by an interferer.

A split piece of a symbol lives in its stack home. A split constant or
expression is rematerialized at its uses.

### Visiting order and colour choice

There are two sweeps.

- Phase one visits webs by descending `save`, breaking ties by ascending web
  number, and gives each the lowest-numbered colour of minimum cost. Among
  caller-saved colours that all cost 0, the lowest number always wins.
- Phase two visits webs in ascending web number and gives each the lowest
  colour that no already-coloured interferer holds. `save` is not a priority
  there; it only gates colour against no colour.

In a census of three translation units, every procedure containing a call
emitted only phase-one records and every leaf only phase-two records. A
call-free procedure has also been traced running both phases, so read the
procedure's records before applying a phase-specific rule.

Webs with fewer interferences than the number of available colours can always
be coloured, and are coloured after the constrained webs, in web order. In one
measured procedure the threshold was 22 interferences: nine hoisted constants
with 21 each fell behind the variables until one more web live across the loop
made them constrained.

### Forbidden colours

`forbidden0` is a mask with bit `31 - colour` set for each colour the web may
not take. It holds the colours of interfering coloured webs plus registers
pinned by calls or parameters the web is live across.

- A caller-saved colour is forbidden only by a pool web of that colour or by a
  physical register web the web overlaps.
- A call later in a block forbids only its argument registers to the webs of
  that block. `v0` enters a block's mask only from an integer-returning call
  that delivers into the block. A float result or float argument never writes
  the integer mask, and parameter reads leave it empty. When the target keeps a
  value off `v0`, look for an earlier call in the target's block.
- A web whose span reaches a call result is not offered `v0` at all. It is
  absent from the web's cost list, so a force onto c1 is declined silently
  (L101).
- A web whose definition lands in the entry block is treated as live from
  function entry, so it interferes with the incoming parameter registers.
  Collapsing `x = 0; if (c) { x = 1; }` into `x = c;` removes two blocks, can
  move later definitions into block 0, and hands them that interference. A
  definition after a call can never be in block 0, and floating parameters in
  `f12`/`f14` supply no integer interference.

The `available` mask in a record is written after the decision and reflects
the colours consistent with it. The colours it clears were mostly outbid, not
forbidden; the cost list for the same web is the authority on what was
offered.

### Splitting

A piece grows across neighbouring blocks only while its count of neighbours not
yet sent to memory stays within twice the colours left. One extra web that is
live across a loop moves that count in every loop block at once, so a single
added or removed loop-spanning web can flip several unrelated split decisions.

In the observed split mode, admission compares new shared interference against
the old available-register count and the combined interference against twice
the new count. Rejecting one block restores its tentative forbidden colours,
which can make a later block admissible and strand a use in an unprofitable
fragment. Later ranges join the candidate set only after their parents split,
so a change in initial priorities can change creation order and a later tie.

## Source levers

Each lever below changes compiler input without changing behaviour. Which one
applies is decided by reading the decision records, not by sweeping spellings.
The [matching workflow](matching-workflow.md#classifying-a-register-residual)
lists the readings.

### Making a lower colour unavailable

When a residual web is one caller-saved colour too low, priority changes cannot
move it: being decided earlier only makes the lower colour more free. The only
fix is one more web that interferes with it, is decided before it, crosses no
call, and already has the colours below the wanted one forbidden. Such a web
need not emit anything.

A discarded expression used in a condition supplies one (L37, L109):

```c
if (start << 2);        /* gives uopt a web live from here ... */
use(start);
if (start << 2);        /* ... to the target web's last use */
```

- It needs two references. A single mention is folded before web numbering.
- The value must be tested. `if (E);` and `if (!(E));` work. A bare `E;`,
  `(void)(E);` and `while (0) { E; }` are discarded first. Repeating the
  expression inside one statement is commoned back to one reference.
- It must out-rank the web being moved. Put the second reference on the target
  web's own last use; a reservation a few statements too far away loses a
  divisor step and is coloured behind its target.
- Value-guarded spellings such as `if (v != 0.0f);` are preferable to a bare
  `if (v);`, which can merge with a neighbouring empty guard and cost a real
  branch.
- The temporary takes a spill-temporary slot, which can change the frame (see
  [stack frames](stack-frames.md#the-spill-temporary-pool)).

Only OR with zero, AND with minus one and XOR with zero reliably count as
references. `x + 0` and `x - 0` are folded before counting. A probe reading a
global that is already read is commoned away. A probe's weight is its loop
depth, so `x |= 0` inside a loop raises the save of `x` by ten per level.
Confirm in the records that `totalsave` moved before building on a probe.

Check for a register-pressure cliff first. Add one throwaway web and compare the
size. If the procedure's marginal web already holds the last callee-saved
colour, any extra web flips it from colour to split and the reloads cost a
fixed number of words wherever the web is placed. Then the reservation family
is closed for that procedure and the route is to remove a web instead.

A copy back into an existing carrier also makes an invisible coloured web.
`temp += offset; ptr = (u8 *)temp;` in place of `ptr = (u8 *)temp + offset;`
keeps `temp` live as its own web. A copy into a fresh carrier coalesces to
nothing and reserves no colour.

### Moving a symbol boundary

Declaration scope changes both terms of `save` at zero width (L100):

- Merging raises save. A variable declared once per block in two arms of a
  dispatch is two webs. Declared once at function scope it is one web with
  double the references.
- Naming splits, and splitting lowers save. One front-end temporary serves the
  same construct in every arm, so it is often the longest web in the region.
  Giving it an explicit per-arm name halves it.

Read the saves from the records and solve for the order needed. The edits
compose: two edits that each regress alone can be exact together, so a search
that accepts only single improving edits rejects both halves (L88).

### Deleting a carrier

A declared carrier can hide a web the target has (L160). When a web took the
lowest free colour and the target's value has a different one, look for a
cursor or intermediate the source declares and the original did not:

- Write an access as an indexed subscript instead of a walking pointer. Strength
  reduction then creates the cursor, the array-base web survives, and it takes
  the colour the target shows. Keep the array base distinct from a loaded data
  pointer, and express a bounded coordinate recurrence as base plus index times
  stride.
- Remove a named intermediate that wins a tie. A declared scale with
  `totalsave` 11 beat an incoming angle at 10; without the declaration the
  angle came first and both took their colours.
- To put a value in a ring temporary, delete its local. With no pointer or
  index local at all, the expression on both sides of a call is one IR name
  and one range, both occurrences take one caller-saved register, and the
  pre-call read lands in a ring temporary (L145). A force toward the same
  result on the split shape is declined with a forbidden mask, because the two
  address webs interfere.
- A pair of webs whose colours are swapped around a copy, where the target
  loads a global into one register and copies it to another, is a numbering
  problem. Two named locals take colours in definition order and can only swap.
  Deleting the second local and spelling its use as the global read again makes
  the loaded value a common subexpression, numbered after every named local.
  Keeping the local declared but assigned from the global adds a second address
  materialization.

The general question for any web-order residual: does the target's source
declare these values at all? A value the compiler creates and a value the
source declares are numbered from different tables (L154).

### Ending or shortening a range

- When a pool colour is wrong, move the other web. A one-colour residual is a
  two-body problem between the carrier and whichever web holds the wanted
  colour. Ending the other web's range before the carrier's definition closes
  it. The cheapest way to end a local's range early is to read the field back
  where the local was about to be used again, since uopt forwards the store on
  the line above to that load at no cost. Check the overlap in a `cc -S`
  listing: interference is against ugen's schedule, not source order.
- A web that reaches a call result can regain `v0` only by no longer spanning
  the call. Two dereference sites in different switch arms that share one
  front-end temporary form one web spanning both; carrying one site in an
  existing local splits it.
- A neighbouring web that dies too early can leave a common subexpression one
  or more colours too low. Moving the next block's setup statements onto the
  previous block's statement line keeps the earlier web live across them, which
  removes its colour from the subexpression's choices. Position within the line
  matters.
- A call result kept live to the exit holds `v0` through the body. A trailing
  empty conditional such as `if (walked != base) { }` keeps it live through
  allocation and is deleted afterwards. `return base;` creates a copy web
  coloured last and does not do this, and neither does a non-void return type
  with no return statement. The extra reference can also decide a save tie
  between neighbours (`src/main/menu_3B1A0.c`).

### Live-range splits that look like swaps

A value the target computes straight into a callee-saved register, where the
candidate computes it into a temporary and copies it, is a live-range split.
The extra carrier renumbers the saved webs, so two unrelated variables appear
swapped. Read the first instruction that writes the value.

A decompiler's copy variable is often that split. Where `b = a` and the two
names are equal on every later path, `b` is the allocator's own copy and
declaring it makes the compiler add a second carrier. Folding the names lets
the compiler place its copy. Expect the freed callee-saved register to change
loop-invariant hoisting.

Repeating a memory read that a named local already holds is how a target
keeps the loaded value in a caller-saved carrier while the named local takes
the callee-saved one:

```c
count = obj->count;
f(count);
g(obj->count);    /* commoned with the first load, but a second carrier */
```

The second reference is commoned, so no load is added, but the two references
keep two live carriers and produce the copy. This requires that no store to
the field intervenes. It is the inverse of the null-test rule below.

A pointer tested for null through a cached local gives the load a copy;
testing the field directly does not. `if (p->next == NULL)` keeps the load in
the first argument register and gives the copy to the second; caching the
field first exchanges the two across every later use.

### Reusing and sharing locals

- One variable for several loops can free a register. Three loops sharing one
  counter keep it in one saved register, which frees another for a value that
  otherwise spills.
- A local used for one value in two regions is one web with the merged
  priority. Where the target reads a raw load in the second region, give that
  region its own read.
- A local shared between a clear loop and a copy loop joins both lifetimes. In
  a clear-then-copy routine, using the copy source as the clearing cursor
  promoted it to the higher-priority pointer web; reusing the destination for
  both phases left the source local to the copy.
- Reusing an expired loop counter for a later selector changes the selector's
  web even when the frame is unchanged. Reuse only a counter that is dead on
  every path, and keep a value that is read from an object field separate.
- Reusing an existing integer local for successive width and height masks, with
  disjoint lifetimes, removed a register residual that inline masks caused.
- A known-false copy into a live local keeps use and definition cost without an
  emitted copy. Assigning a formal parameter instead can keep an exit
  writeback.

### Block structure

Basic-block count decides saved-register ties through `nocs`. Source supplies
blocks at zero instruction cost with:

- a one-line `do { ... } while (0)` around a statement group (GBI macros are
  this form),
- `if (1) { }`, which opens a uopt region (L97),
- an `if`/`else` that a candidate folded into a conditional expression,
- an `&&` chain.

A bare `{ }` does not open a region, and an ordinary nested `if` was inert in
the measured case. Read the tied pair's `nocs` in the records before choosing
which statement to wrap. A region can also raise the first callee-saved toll
past a caller-saved cost without changing the call set, letting the desired
caller-saved bank win; it cannot raise a toll already at 60.

An empty branch emits nothing but its blocks still count. Record occurrence
blocks and auxiliary blocks before predicting a change; an equivalent
conditional that removes incidences may still leave the divisor unchanged.

Statement shape changes block membership too:

- Early returns kept at the end of a function instead of an `else if` chain
  can keep uopt from hoisting a constant and a table base into saved
  registers, because the extra blocks move the callee-saved toll.
- A default-then-override assignment where the target branches over an empty
  arm is `if (c) x = f; else x = K;`, not `x = K; if (c) x = f;`. It changes
  the saved-register order and several colours at once.
- A changed loop form can change the blocks a competing web spans while
  keeping the same bounds; with tied ratios, web order then picks the winner.
- A guard before upcoming loads can create PRE owners and home traffic even
  when the guard is known false. Moving it after those definitions avoids the
  interference.

### Call arguments and results

- uopt forwards a call's return register into every use in the block that
  contains the call. A statement in the call's block reads the raw result; the
  same statement in a later block reads the callee-saved copy. Moving one
  assignment from before an `if` to after the `if`/`else` join changes which
  it reads (L105).
- uopt copy-propagates a bare variable into a call argument but not into an
  operand of an operator. Writing `f(x | 0)` keeps `x` as the argument where
  `f(x)` would pass the common-subexpression temporary `x` was copied from.
  `x & -1` and `x & 0xFFFFFFFF` behave the same. `x + 0`, `x - 0` and a
  `(s32)(u32)` round trip fold too early; `* 1`, `/ 1`, `^ 0`, shifts by zero
  and double negation emit code.
- A cast round trip gives a value its own IR name.
  `f((void *)(s32)obj->handle)` splits the tested load from the argument copy.
- When a table index local adds an unwanted coloured value before a call,
  assign the looked-up result to a local before argument setup and pass that.
  Nesting the lookup in the call or overwriting the incoming parameter instead
  adds a spill or a store.
- A leftover value that arrives as a parameter should stay the parameter. A
  named copy is a different web and can lose the argument register to a value
  of slightly higher save, pushing the copy into a saved register.
- A call argument computed from a value just stored to a global costs a copy
  when it is computed from the global and none when it is computed from the
  parameter that was stored. Computing from the parameter lets the result go
  straight into the argument register; computing from the global keeps the
  stored value's carrier live across the computation. The target shows which:
  a direct write to the argument register, or a temporary plus a copy.
- A conditional result used in a call argument can share a 32-bit front-end
  temporary home with unrelated post-decrement results elsewhere in the
  function, adding argument-register exclusions and call cost to that shared
  range. Assigning the conditional to a named local does not reproduce this.

### Identity operations

These are measured, behaviour-preserving spellings that change allocation
inputs and emit nothing. They are not natural source; a function that keeps one
discloses it at the point of use and lists it in the
[source review queue](../cleanup-queue.md).

- `value * 0` on a path that already returns zero keeps `value`'s web live
  through allocation and still folds to a zero return.
- An initialized integer assigned through `| 0` or `^ 0` keeps extra weighted
  references and changes the allocator's divisor before the operation is
  removed. Addition of zero does not behave the same.
- A canceling pointer increment and decrement between two groups of stores is
  removed as arithmetic but keeps enough of the pointer's lifetime split to
  change a two-web colouring. The intermediate pointer must stay inside the
  array.
- An integer self-copy through a float/word union kept a float in its stack
  home and changed downstream temporary allocation without changing the frame.
- An empty condition containing floating-point comparisons keeps its operand
  uses through allocation accounting although no comparison survives.
  Establish finite values and exception behaviour for every extra evaluation.
- Two equal-weight floating webs can take load order and colour order apart
  through a copy: load the first value into the local that needs the first
  colour, copy it to its lasting local, then overwrite the first local with the
  second value. IDO coalesces the copy.
- Two independent initializations that need reversed caller-saved colours, but
  whose separate statements let the scheduler split a relocated address pair,
  can be kept in one comma expression: `(a = x, b = y);` keeps the web
  formation order and schedules the address pair together.

### Constants and loop invariants

- A constant the target restores at many exits, where a candidate materializes
  it a few times, is a coupled split decision. Forcing the constant's colour
  can make a shared address stay allocated, removing its materializations and
  shortening the function even though the constant's own count grows. Count
  both inventories before pricing.
- The lexical start of a conditional block can be an allocation boundary for a
  loop invariant. If IDO hoists an invariant into a saved register, initialize
  the existing local at the start of the only branch that consumes it; IDO can
  then keep a per-iteration temporary and a smaller frame.
- A signed conversion that loses a tie to unrelated calculations although it is
  loop-invariant can win when its unsigned source value is established before
  the competing calculations and the signed conversion is repeated at the
  guarded use. Moving a definition alone can also hoist dependent arithmetic.
- A cached floating-point scale that is really a compiler literal, spelled as a
  global plus a local carrier, adds the carrier's definition weight and can
  lose a tie to an incoming parameter. Writing the literal at its use removes
  that weight; see [fake globals](literals-and-data.md#fake-globals-that-are-literals).

### Index and pointer representation

- An index type can partition a shared strength-reduced range. Making the
  subscript unsigned in one of two regions that share an array cursor separates
  their ranges and lowers each range's save; the same unsigned spelling in both
  rejoins them. The conversion is valid only for a proved index domain.
- A local that carries a byte offset instead of an element index removes the
  scaled-index common-subexpression web. With an element index, a shared `<< 2`
  at two reads is a web `globalcolor` colours; carrying the index pre-scaled
  and reading through `(u8 *)` bases makes the pre-scaled sum the coloured web.
- A mixed integer/pointer sentinel can cost a second constant carrier even when
  the bits are identical. Writing both sentinel words through the same member of
  an integer/pointer union keeps one constant web.
- In a leaf, a GBI macro's cursor local emits nothing but is still numbered and
  coloured. Taking the display-list copy before the first packet numbers the
  parameter's web ahead of the macro's cursor web; taking it after lets the
  cursor take the lower argument register first.
- Sequential component post-increments (`*p++ = x; *p++ = y;`) can change a
  cursor's allocation compared with fixed subscripts and one aggregate
  increment, with identical pointer effects.
- `command = (*cursor)++` creates an additional interfering web compared with a
  load followed by a separate cursor update.

### Floating-point values

- `volatile` on a local forces each reload to be named in source, and a named
  local takes a pool colour that also carries later arithmetic. Dropping
  `volatile` lets `x + x` load once and hand the sum to queue temporaries; when
  the pool is already full, the extra symbol is not coloured (`no-color` with a
  nonzero `bestcost`) and the memory round trip stays. The named form costs
  pooled cells, so solve frame and registers together.
- Volatility does not reach an address-materialization residual. A repeated
  high/low address pair is a common-subexpression question.
- When a magnitude is tested and then inverted, assign it through the eventual
  scale local before the test. Testing one local and assigning the reciprocal to
  another splits the carrier web and recolours everything downstream.
- A uopt region boundary moves the split between pool colours and queue
  registers. `do { } while (0)` opened at a square-root statement freed `f16`
  from the pool and widened the queue at no cost; placements across one block
  produced three different splits.
- A named readonly coefficient read twice keeps its address and reloads after
  a call. One `f32` local assigned after the preceding call and used by both
  later calls keeps the value in a saved register and keeps the original
  readonly cells in place. Literal substitution instead changes pool order.
- A float value the target saves once across calls is a local assigned once
  before the first call. A value the target spills has few references; its
  source re-reads the field.

## Validation

A forced colour or a diagnostic retention control is causal evidence only. A
force is accepted only if the force's own `p1color` record shows it; a record
showing `forced=-2` never applied, and an unchanged object from it proves
nothing. Only stock compiler output with exact bytes and relocations is
evidence of a match.

The working records behind these rules, including the per-function
measurements and decision-record traces, are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
