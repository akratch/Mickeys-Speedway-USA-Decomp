# Stack frames

This document describes how IDO 5.3 lays out a function's stack frame in this
project's `-O2` code and how source declarations decide the frame size and each
value's stack home. It is for residuals where every instruction agrees except
stack displacements, or where the frame size is wrong.

## Layout

From the top of the frame down:

| Region | Owner | Contents |
|---|---|---|
| Declared locals | cfe | One home per declared local, in declaration order, first-declared highest, each aligned to its type |
| Front-end temporaries | cfe | Temporaries cfe creates itself, such as the result of a nested call used as an argument |
| Spill-temporary pool | uopt | One slot per register temporary that needs one |
| Saved registers | ugen | Return address and callee-saved registers |
| Outgoing arguments | ugen | The widest call's argument area, from `sp` |

The frame size is the sum rounded up to eight bytes. The saved-register and
argument areas are the fixed part: dropping a five-argument call to four moves
the saved registers and everything above them down eight bytes.

## Declared locals

cfe owns the declared-local block. Its rules (L99, L121):

- Homes descend from the top of the block in declaration order. With the block
  top at `T`, the `k`-th declared scalar (counting from one) is at `T - 4k`.
- A declared local reserves its home whether or not it ever reaches memory,
  including a local that uopt keeps in a register for the whole function.
- A value written as an expression instead of a named local is homed, if it
  needs a home, in the temporary regions below the block. Rewriting an
  intermediate as an expression therefore moves it into the region where the
  target usually keeps compiler values.
- An unused declared local takes a cell only when the function already keeps
  some other value in its own frame across a call, either a declared local or
  a compiler temporary. Leaves, frames holding only arrays or volatiles, and
  functions whose live values all sit in callee-saved registers pay nothing.
  Because the frame rounds to eight bytes, a one-cell change can be invisible
  in the frame size.
- The gap between two homed objects, divided by four, is the number of
  register-class scalars declared between them. A frame of the right size can
  still have every homed object displaced by locals declared in the wrong
  place.

The two independent properties of the declaration list are its length and its
order. The length sizes the block in eight-byte steps: a frame `N` bytes too
large is about `N / 4` declarations too many. The order then fixes where each
spilled local lives. Census the target's stack displacements, decide which
source variable each holds, and order the declarations so those variables land
on the measured offsets. Positions the target never spills are free, so many
orders satisfy the census and natural names fit.

A residual where the frame, opcodes, registers and relocations already agree
and every differing word is a stack displacement is a declaration question.
Reading the wanted home as `T - 4k` gives the position directly.

Declaration order sets homes and statement order sets colours (L87). Do not
permute declarations to chase a register. Declaration order can still change
register assignment in some units without moving the frame; a family of
permutations that all compile to one object means the excess frame is not in
the declared block. The `register` storage class has been inert in every
measured placement.

A frame of the right size can also be the wrong frame. A callee that reads and
writes a full vector, or consumes a transform with a later field, exposes
undersized arrays and disconnected scalars in a draft. Reconstruct the
aggregate from the callee's accesses before tuning homes; for a descriptor
passed by address, declare the complete descriptor type rather than separate
scalars (`src/main/textures_354C8.c`). Only the fields the callee reads need
initializing.

### Measured cases

- Removing a named local and letting a call-crossing common subexpression stay
  a compiler temporary moves it one word lower. Reusing an existing local as
  the carrier lowers the declared count by one and a later spill by one slot.
  Declaring a pair after the local whose slots it must follow lands both on the
  target's homes.
- A never-read scalar whose initializer is optimized away still displaces
  compiler-created homes. Removing it moves the call-crossing homes below it by
  one word, provided the initializer has no side effects.
- One redundant input alias removed alone can disturb exact homes while removing
  two together restores both the frame and the remaining homes. Removing aliases
  in pairs changes the frame by a whole eight-byte step.
- Used scalar copies recover a declared region that a draft omitted without the
  memory traffic an equivalent three-element array adds.
- Moving a spilled return pointer earlier in the declaration list shrank the
  frame without removing any declaration. The front end's reserved offsets are
  not the final frame, and declaration count is not a lower bound on frame size.
- Coloured locals declared before the deepest spilled local can enlarge the
  frame, so the total local count alone does not predict the frame.
- Address-taken arrays and structs keep their declaration-relative placement
  even when the scalars and cursors declared before them are coloured, so
  moving an aggregate past those declarations changes only its offset.
- Lexical pointer aliases receive homes even when they are coloured later.
  Removing aliases that only name direct array accesses can shrink the frame
  and move a surviving address-taken scalar to its target home.
- An existing unused pointer already in the frame can carry a display-list
  packet copy at no cost; a new block-scoped cursor takes its own home.
- Reusing a consumed input parameter for a later result can remove a surplus
  home when the target stores that result in the parameter's caller home.
- Frame held by unused integer declarations can often be replaced by real
  values that the function consumes, such as colour and index stores or saved
  comparison results, keeping the value, width and store order.

Ordinary lexical scopes do not overlay scalar homes. Compound scopes share the
enclosing function's automatic-storage counter, and uopt identifies a variable
location by offset, memory type and block number. Braces and distinct names do
not give an early address-taken owner and a later register owner one home.

An unobservable array length is a free parameter of the frame. With
`frame = round8(fixed + block + temps)` and `block = base + element_size x count`,
put the target's frame in and read the count out (L112).

## The spill-temporary pool

After `globalcolor`, uopt's `spilltemps` step walks the register temporaries
(induction pointers, common-subexpression values and call-crossing copies,
never declared locals) in web-index order. Each takes the lowest existing slot
of its size that no interfering, earlier temporary holds, or else a new slot
below the front-end region.

- Every such temporary takes a slot whether or not it ever touches memory, so a
  coloured induction pointer still blocks the slot of a spilled one in the same
  loop. A function can reserve a dozen slots and write one.
- Web index is creation order: the first textual encounter of the expression in
  the function. The loop-exit test belongs to the last-created induction
  pointer, so reference order alone cannot move a slot and the exit variable
  independently.
- Cell `k` of the local area, counting from zero, is at `T - 4(k + 1)`. With `N`
  cells the area is `round8(4N)` and the last cell's home is at
  `round8(4N) - 4N`, so a target home at `4(sp)` requires `N` odd.
- The strength-reduced induction pointer took the second pool cell, not the
  first, in every census of the measured function.
- A pooled temporary never takes a declared local's home. A live home inside
  the declared block belongs to a declared local, and the question is why the
  front end propagated it away.
- A reservation web from a discarded-expression probe takes a slot too, so the
  frame is `round8(4 x declared locals + 4 x temporaries)` plus the fixed part.
  Carrying one value in an existing local instead of a new one buys a step
  back.

To read the census, calibrate with two builds. Add one unused declared local:
if every home moves down one slot and the frame grows, each declaration costs
one cell. The target's home then names the cell index it needs, and the census
is edited to hit it.

`cc -Wo,-zdbug:2` writes a uopt listing whose global-colouring section prints
one `isvar M` row per declared local and one `isvar P` row per parameter, with
class and offset. A `-K` Ucode dump's `Uvreg` records name cfe's own
temporaries and their sizes.

Dropping a declaration and dropping a cell are different moves. Removing a
local and re-reading its field can keep the cell count, because the re-read's
own web takes the freed slot. Trading a declaration for a temporary the
compiler creates anyway, for example spelling a doubling as `-x * 2.0f` so uopt
emits the sum it was already emitting, removes a cell.

### Frame equations

The frame has two unknowns besides the fixed part: the declared block `L` and
the reserved temporary area `S`, with `frame = fixed + S + L`. The declared
block's bottom is at `frame - L`, where the last declared local sits. Solve `L`
from that local's offset and `S` from the frame. A frame wrong by a constant can
need fewer reserved temporaries rather than more declarations.

With aggregates declared after the scalars, one measured function satisfied:

```text
frame          = round8(fixed + 4 x scalars + aggregate)
aggregate_base = frame - 4 x scalars - aggregate
```

Every declared scalar reserves four bytes above the aggregates, used or not.
Because of the rounding, adding a scalar can move an aggregate up. To move an
aggregate down at a fixed frame, a declared local must also displace a compiler
temporary, by naming a value the compiler would otherwise create.

Loop-invariant common subexpressions in a loop's controlling condition are such
temporaries:

```c
while (a->c >= f(a)) { a->c -= f(a); }               /* two compiler temporaries */
while (a->c >= (period = f(a))) { a->c -= period; }  /* one declared local, same code */
```

Keeping the field read in the condition and using the name only in the body
leaves the instructions identical and changes only the frame's split. Removing
the loop outright is a quick detector: if an aggregate's home drops by eight,
the condition owned two temporaries.

### Spill order and allocator reserve

- A spill home's position follows the order in which expressions are
  discovered and their spills requested, not declaration order. An early
  conversion helps only if its definition survives to the relevant block cut.
- A conflict graph proves a minimum slot count for that graph, not the emitted
  frame. Distinguish reserved variable storage, spill-slot allocation, later
  temporary requests and the highest home actually emitted.
- Graph spill slots can all be allocated before emission. Anonymous expression
  caches then reuse them by block reservation, size and free flags; a
  graph-backed reservation can stay busy for a whole block after its last
  emitted use.
- An oversized frame with no extra stack traffic need not hold an extra spill.
  A retained register-home annotation can raise its own high-water mark
  separately from the allocated spill reserve.
- Generating an induction pointer instead of declaring one can add a temporary
  home; removing a cached value can recover it.
- Naming an intermediate changes register use and adds a declared home. Confirm
  the allocation change first, then place the home with the census.

## Debug mode

`-g3` changes executable output in this toolchain, so a debug build is not an
annotation of the stock object. The [optimized-debug control](stack-source-provenance.md)
shows this on a small input. The ECOFF local table from `cc -g3` can still help
tell declared locals from compiler temporaries, as secondary evidence; homes it
does not attribute to a declared local are uopt pool cells.

The working records behind these rules are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
