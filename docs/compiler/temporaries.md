# Expression temporaries and evaluation order

This document describes how IDO 5.3's code generator, ugen, assigns registers to
values that uopt did not colour, and how a source expression's shape fixes its
evaluation order, operand order and temporary count. It applies to the
project's `-O2` game code. A register residual that is a uniform rotation, or
that involves `t6` to `t9` or `f4` to `f10`, is usually decided here rather
than in [register allocation](register-allocation.md).

## The integer temporary ring

ugen hands every anonymous expression temporary the head of a first-in,
first-out free list, and returns a register to the tail when its value is
released. The list is seeded `t6 t7 t8 t9 t0 t1 t2 t3 t4 t5`. Registers that
uopt has coloured in the procedure are not on it.

ugen draws a register immediately before it emits the instruction that needs
it. `cc -S` prints ugen's listing before `as1` schedules it, with these
registers already assigned, so the listing order is the draw order and a
candidate's ring position can be read without assembling it (L150).

A residual that is a uniform rotation of the ring from some point onward, with
every opcode, offset and relocation identical and only `t` names shifted by a
constant `k`, means the target created `k` more temporaries before that point.
It is not a colouring question and is invariant under declaration and statement
order. The question is which source expression supplies the missing draws.

### Draws that emit nothing

A draw and the instruction that consumes it are separable. `as1` can fold an
operation into a neighbour or delete it while the draw stays spent, so every
later temporary is one position off and nothing in the emitted code shows why
(L149). Count draws, not registers.

Constructs that spend a draw and, after folding, emit no instruction:

| Construct | Effect on the ring |
|---|---|
| A mask that folds into the field it writes: `x & 0xFF` stored to a `u8` field, `x & 1` to a 1-bit field (L65) | one draw |
| A redundant mask on a narrow value: `(f32)(u32)(x & 0xFF)` where `x` is `u8`, `planes[edge & 0xFFFF]` | one draw |
| A narrowing cast the compiler deletes: `(u8)(x + 1) & 0xF` on a counter | one draw |
| A value stored and read straight back into a temporary: `g = v; h = (u8)g;` | one draw (L129) |
| The same read-back into a coloured symbol | no draw |
| `(a < b) == 0` at a branch | one draw; ugen sets a flag and as1 fuses it into the branch |
| `!(a < b)`, `(a < b) != 0`, `(a < b) != 0U` | no draw |
| `((x << n) & 0x80000000U) == 0` | one draw |
| `!(x & bit)` | no draw; ugen already lowers it to a sign-bit shift and branch |
| `&table[i << 1]` on an `s16` table | one draw; the doubling folds into the one shift |
| `((f32 *)base)[node * 16]` | one draw; ugen shifts and then scales, as1 folds the pair |
| Two constant terms written ungrouped, `a | (3 << 9) | 38` | one more draw than `a | ((3 << 9) | 38)`, where uopt folds the group |
| A no-op such as OR-ing bits a value already has (L127) | one draw |

Constructs that spend a draw and do emit an instruction, so they cost width:
`== 1`, `!= 1` and `^ 1` at a branch; `(y < k) == 0` and similar forms that put
a real comparison into the ring; a field read through a local where a direct
read would do; an index scaled twice where the table could be typed as pairs.
A cast the target lacks costs a draw too. Whether a construct folds depends on
its neighbours: on one function a redundant mask and a truncation at the store
each cost an instruction, so measure the size as well as the draw.

Read-backs are the cheapest zero-width draw. Where both values were stored on
the preceding lines, `s->delta = s->end - s->start;` spends two draws that
`s->delta = end - start;` does not, and emits the same instructions, because
uopt forwards both stores and neither load survives (`src/main/lights.c`). The
same holds for an array chain written back through its elements,
`a[0] = alloc(); a[1] = a[0] + size; end = a[1] + size;`, and for a plain
global, `gWord = value; gByte = (u8)gWord;`. Each needs no call, volatile access
or aliasing write between the store and the read.

A known-zero byte read survives as allocator state after its value folds.
Writing zero to a status byte and then `status | 1` in the next conditional
emits the same constant as a literal `1`, but keeps one ring draw and selects
the unsigned OR-immediate form.

A ring adjustment changes only ugen's ring. It never moves a uopt pool colour,
so it cannot close a residual whose contested register `globalcolor` assigned
(L127). Establish which it is first.

### Deleting a no-op moves its producer

`as1` deletes a no-op by renaming its producer's destination to the no-op's.
A no-op added to buy a draw therefore also moves whatever produced its operand
off the register it held (L150). It works only where that producer's
destination is free to change.

### Ring phase and pool colours together

A pool colour replaces a ring draw. When the target has one more coloured web
and the ring is one slot off, they are one lever seen twice: fix the phase
first, then measure the naming edit. A naming edit measured on a base whose
ring is already behind shifts the whole tail further and reads as a large
regression.

When both objects draw from the ring in the same order and differ only in which
source site draws which ordinal, the residual is not a ring phase. Find the one
site where one side spends a ring temporary and the other a pool colour. Naming
a value adds the colour and inlining it removes it; which is correct is read
from the target (L88).

Which local fills a carrier role can change the class of a construct's effect,
not only its spelling. A table of what a construct is worth at a site must
record which carrier was measured (L44).

### Demand order

A swap of two temporary roles need not be a ring phase error. The final
schedule can hide which expression requested its temporary first. Moving an
unused cursor offset from a call-result initializer into an existing
nonempty-range branch put the bounds demand before the index-scale demand and
closed a register-only residual without changing the ring's state.

A traced draw sequence that is unchanged does not prove unchanged allocation or
schedule. Equal draw counts can come with exchanged operand roles, and source
operator counts, draw counts and instruction counts measure different things.

Other measured effects on demand order:

- Earlier narrow conversions or a table-index expression consume anonymous
  temporaries. Removing them changes later queue choices even when the later
  code is unchanged.
- A named copy is not an anonymous draw. A named result can still need an
  anonymous draw when reference-count or register-class checks override its
  requested destination.
- Reusing a masked index in an existing predicate can make the shared value a
  coloured web across the branch, removing its separate calculation in the body.
  Switching between byte arithmetic and typed indexing separately swaps the
  pointer and scale temporary roles.
- Spelling a test of a masked unsigned bit as a left shift followed by a right
  shift changes ugen's temporary phase even when the final right shift folds
  out of the branch.
- A single-use selector expression written directly in a `switch` removes its
  named carrier.
- Moving an existing once-only load between two independent assignments, with
  no aliasing write, call or volatile access crossed, changes temporary choices
  without changing command order.
- A scoped word local for a clamp value can move stack homes, while placing a
  proved in-range `s16` conversion inside a following negation rotates later
  temporaries. They are separate levers.
- A nested unsigned calculation can spend separate draws even when its value is
  assigned to a local. Naming the masked intermediate before adding the base
  reduced the draws.
- Replacing an assigned scalar snapshot with a direct update and memory retest
  added draws without adding instructions; removing a paired carrier then
  changed which registers belonged to the ring.
- Comparing a countdown's snapshot, scalar truth test and post-decrement guard
  separately: a later countdown guard supplied an extra draw at unchanged
  instruction count.
- Moving an assignment into its consumer, `f(sel = expr)` instead of
  `sel = expr; f(sel);`, keeps the named value and changes the order of
  temporary subtrees.

A floating register can serve either a coloured web or a queue temporary, so
the target's physical register does not identify which lifetime produced it.

### Load reuse

ugen keeps a load common-subexpression table of ten entries. At capacity it
still searches existing entries but cannot admit a new one, so repeated loads
absent from the table stay distinct. A translated label clears the table; after
it the first load enters and the second merges with it. Changing a source block
boundary therefore changes reference counts, evaluation and release order
through this table, separately from any effect the boundary has in uopt. An
emitted label resets the table even where the conditional branch itself emits
nothing.

## Evaluation order and operand order

### Which operand is evaluated first

ugen evaluates the heavier child of a binary operation first and breaks equal
weights toward the structural left child. Releasing the operands is a separate
step: the structural left operand is released before the right, regardless of
evaluation order (L1). The release order is the operand order cfe emitted. It is
invisible in the emitted bytes and shows up only as a later difference in which
temporaries are free.

### Which side an operand lands on

IDO canonicalizes a commutative operation so the heavier operand becomes the
left one, and emits the right operand's load first. `a[k] * x` and `x * a[k]`
compile identically (L92). Weight depends on the reference shape:

- An indexed array reference is heavy. A struct-member reference is not, so
  reaching the same word through a member keeps the written order.
- An explicit same-type cast is a node. `(f32)x * y`, with `x` already `f32`,
  moves `x` to the left. The cast on the right operand, and a unary `+`, are
  inert.
- For an integer add, an unsigned conversion is a node and demotes its operand
  to the right; a same-signedness cast is not a node (L52). Casting an address
  base to `s32` makes ugen sum it base first.
- `(x * 1.0f) * y` on an already-computed `x` changes the emitted operand order
  without adding an instruction.

Other measured operand-order levers:

- For a commutative address calculation where only the base load and the
  scaled-index shift exchange temporaries, spell the sum as integer plus
  pointer or pointer plus integer to match their evaluation order. When IDO
  normalizes both orders the same, cast the base to `u32`, add the byte offset
  and cast back.
- For an add whose other operand is an indirect load off a forwarded value,
  uopt places the indirect load first; against a symbol operand it places the
  symbol first. Source order, reassociation and casts on the load are inert.
  Bind the nested load to an existing local that already has a stack home; a
  fresh local takes a new home and moves every displacement.
- cfe's operand emission order differs between a source variable and a
  non-leaf expression. Naming the two operands separately can set a different
  order before uopt forwards both definitions back into the same tree.
- A comparison prints its copy-propagated variable first, whatever order the C
  wrote: `0 == *s` and `*s == 0` are the same word. Branch operand order is
  evidence about which side arrived through a propagated carrier, not a lever
  (L67).
- Reading a global pointer through a word view, `*(s32 *)&ptr`, changes
  evaluation order in its block compared with the pointer spelling.

### Floating-point expression shape

- In a floating-point sum of products, an equivalent term order changes the
  expression tree and the temporary schedule of later evaluation. Moving an
  independent leading term to the end, or spelling `a*b - c*d` as
  `-(c*d) + (a*b)`, rotates terms without changing the value. `(*p).field` can
  keep an operand-order choice that `p->field` does not.
- A member scale read, `s->scale`, and an indexed read of the same word,
  `table[i]`, have different weights. The indexed form can evaluate a memory
  operand earlier than an inline conversion; a same-type float cast does not
  change that.
- `f32 v[3]` and a struct of three `f32` members at the same offsets compile
  differently. With the struct, uopt forwards an expression over the members,
  so the variable is filled by a copy; with the array, the same expression is
  computed straight into it. For a vector parameter, the array-member and
  named-member types also change the load and product schedule. Use the type
  the callers' storage establishes.
- Retaining an input, an intermediate quotient or a final result of one
  conversion/division/multiplication tree gives a different operation a named
  destination. Moving the final conversion into an integer assignment leaves
  the floating subtree anonymous and creates an integer owner.

## The floating-point temporary queue

In optimized code ugen hands out single-precision temporaries from a FIFO queue:
`f4 f6 f8 f10 f16 f18` in that order, less any register that a coloured web or
an incoming formal holds. A result takes the head before its operands go back;
an operand returns to the tail at its last use; a store is a use. uopt colours
locals into `f0` and `f2` before any queue register is taken.

`tools/fp_queue_model.py` implements this model. `--validate` compiles
generated three-row transform forms under IDO 5.3 and 7.1 at `-O2`, `-O3` and
`-O3 -mips1` and checks that the model reproduces every register field.
`-O1` is outside the model: without uopt, ugen reuses cached memory contents
past a value's last use. When a residual is register numbers only, ask whether
any evaluation order of the target's own values fits the queue before
searching source. If none does from any starting order, the instructions differ
from what was compiled; [verified assembly](../VERIFIED_ASSEMBLY.md) uses this
argument.

A trailing zero-weight term on a memory operand, `+ t * 0.0f`, `+ 0.0f * t` or
`+ (t - t)`, folds away and emits nothing, but changes which of `f12`, `f14`
and `f16` each formal is coloured into and the operand order of the outermost
add, as if the term were present. It acts as an orientation flip. A pure
constant (`+ 0.0f`, `* 1.0f`) or a leading term changes nothing. `t * 0.0f` is
not an identity for an infinite or NaN `t` or for the sign of a zero sum.

IDO 7.1 at `-O3` also runs `ujoin`, `uld`, `usplit` and `umerge`. A recompiled
7.1 that carries only `cc cfe uopt ugen as1` fails at `-O3`; point
`IDO71_DIR` or `fp_queue_model.py --ido71` at a complete set. In the generated
sweep, 7.1 at `-O3` produced objects identical to 5.3 at `-O3`, while at `-O2`
the two differed on most forms.

## Narrowing and masking

- Write load-then-modify as one expression: `v = *p & m;` rather than
  `v = *p; v &= m;`. The AND result becomes the coloured web and the load a
  ring temporary.
- A narrowing assignment into an existing narrow local supplies draws,
  evaluation order and operand order at once. With `delta` already an `s16`,
  `delta = (s32)(amplitude * x); heading + delta` spends the two draws, converts
  before loading `heading`, and reads `heading` first. A mask or `u16` cast on
  the conversion gives the draws but not the order. With a call inside the
  expression, uopt canonicalizes the operands; put the call result in a local
  first.
- Masking in the assignment and masking at the call give the same byte but
  different trees. With `x = v & 0xFF;` read after another stream value, the
  carrier's copy into the argument register was scheduled behind a floating
  divide; with the narrowing left to a `u8` parameter, the copy was folded or
  scheduled early. A shift made in the carrier, `w = (v & 0xFF) << 8;`, is
  emitted at that statement; a shift written at the call is emitted in
  right-to-left argument order.
- During tree translation ugen can replace a suitable memory load under a
  signed narrowing with a load of the requested width and signedness, and then
  emits no conversion temporaries. A register child takes another path, where
  the signed fallback builds a shift pair. For memory loads, a child flag or
  more than one tree reference prevents the replacement. Sharing a narrowed
  halfword between two byte extractions kept the converted owner in uopt but
  produced a signed load in ugen.
- A narrow field load does not establish the width of a local or loop counter.
  Narrowing signed-halfword endpoints and their counter added extension
  instructions even though the values fit.
- Reusing a word-sized parameter for a value narrowed only at its eventual byte
  store keeps the full-width web and a compact frame. A separate byte local can
  truncate at entry and take a byte-sized stack home.

## Validation

Ring and queue levers are measured against ugen's listing (`cc -S`) and the
final object. A draw sequence or a queue replay that fits does not establish
matching output; only stock compiler output with exact bytes and relocations
does.

The working records behind these rules are in
`matching-complete:docs/ido-learnings.md`, `matching-complete:docs/LANE_BRIEF.md`
and `matching-complete:docs/matching-triage-handoffs/`.
