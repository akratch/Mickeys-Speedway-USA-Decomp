# Standing lane brief

Read this once at the start of a lane. Your dispatch message carries only your
targets, their measured numbers, and whatever is specific to them; everything
that is true for every lane lives here so it is written once and stays correct.

This file is the authority. If a dispatch message contradicts it, the dispatch
message is stale — say so in your report.

## What you are doing

Mickey's Speedway USA, a byte-identical matching decompilation for the N64. The
ROM must rebuild to SHA1 `507341c0a40ca3e9a7cee969b396ee53facfb548`. Read
`CLAUDE.md` in your worktree before anything else; it carries the build rules,
the clean-room policy, and the overlay promotion sequence.

Work only in your own lane worktree. Never touch the integration worktree or
another lane. Do not merge, rebase, or push — the coordinator integrates.

## Measure the cause before choosing a lever

`tools/align_symbol.py <symbol>` aligns your candidate against the target on a
register-erased shape and splits the residual four ways. Run it first, and
again after every adoption:

| bucket | what it means | where the lever is |
|---|---|---|
| byte-exact | agreed | — |
| register naming | same instruction, different register | allocation |
| immediate only | same instruction and registers, different displacement or constant | the frame, or a wrong literal |
| really different | different instruction, or present on one side only | structure |

It also prints a **displacement tax** — how much of the positional count is
pure shift — and the offsets where instructions are surplus or missing. On a
size mismatch that last pair is the whole question.

`tools/register_census.py <symbol>` says *which* registers the two sides disagree on and whether they form a cycle. A closed cycle over the temp ring is one ring-phase fact with a single cause (L127, fixable from source at zero byte cost); scattered substitutions are per-web colour questions. Reading a cycle as N colour problems is how a lane spends a day on the wrong axis -- on one function 195 of 279 words were a single four-cycle.

  **Read it in address order.** The tool reports how much of the residual one global mapping explains and how many windows are needed. One window function-wide is a single ring-phase fact; a mapping that changes every few sites is per-iteration consumption and each window is its own question. Measured: a function whose dominant mapping printed a clean four-cycle needed **six windows at 60%**, while a sibling two functions away was **one clean shift at 83%**.

  **Read the coherence line, not just the cycle.** A cycle in an incoherent mapping is not a ring phase: a transfer was applied on cycle presence alone and refused. The lead that transferred reads 88% of substitutions following their source's dominant target; the sibling that refused reads 51%, with one source register splitting three ways. Check the size delta too -- the lead was +4 with identical frames, the sibling -76 with frames 0x10 apart.

`tools/residual_map.py <symbol>` splits the same residual by **address**: differing rows per window, naming/immediate/structural, the candidate-only and target-only offsets that bracket every +1 run, and a register substitution census **per window** with its cycles. Use it whenever a whole-function census reads as incoherent, because a rotated tail and an un-rotated head average each other away: on the overlay 58 whale the function-wide reading was "flat per-web colour, twenty-odd windows", and split at the single candidate-only word it was 150 of 212 slots in one closed nine-cycle after that word and no cycle at all before it. One extra instruction had rotated the free list for 1,196 bytes. `--lo`/`--hi` restrict every section, which is how you price a region.

`tools/residual_map.py` also takes `--object <path>` to map a *retained* object
instead of recompiling the tree, and `--against <path>` to print the **aligned**
per-window delta between two objects. That delta is the reading to trust when
comparing two candidates: `force_lattice`'s blast radius is positional, which
is right for locating a force (both objects face the same target, so an
insertion's shadow cancels) and wrong for ranking a window (L155).

`tools/web_footprint.py <symbol> --trace <base allocator.log> --out DIR` probes
**every** coloured web of a procedure once -- forcing it to the cheapest legal
colour of its own kind -- and inverts the result into a `window -> webs`
nomination table. That table is what turns "this window has eleven naming rows"
into a list of forces to try. Read L157 before choosing a probe colour by hand
and L158 before believing any lattice's floor. One compile per web; the overlay
58 procedure colours 139 of its 431 decisions, so a full map is 139 compiles
and is a lane's job, not a sweep you run inside another sweep.

`tools/draw_census.py <symbol>` wraps the freelist trace below into a per-SOURCE-LINE
census: draws, frees and emissions for every line of the function, plus the draw
order as a sequence. `--save a.json`, change one thing, `--save b.json`,
`--compare a.json b.json` names the lines whose draw or emission count moved.
`--source FILE` censuses a candidate C file in place of the tracked TU (relative to your cwd), so no lane swaps anim.c in the tree.
**A line whose draws did not move was not moved by your edit**, however much the
score moved -- and a score moves for causes the edit did not create. This is the
instrument for the blockers the colour axis leaves behind: "pre-colour web
creation order", "the emission-order blocker", "ring release order". It reads
what OUR source makes the compiler do; the target side still comes from
`residual_map.py`.

`docs/history/WHALE.md` is the standing plan for `func_overlay_058_F000138C_18B0574`,
the tree's largest unmatched function. Read it before any pass on that symbol:
it carries what the 187 residual is made of, which axes are closed with
evidence, and the one that is not. **The allocator makes 395 recorded decisions
on it and 254 of them are `decision=split`, which no `CDX_FORCE` addresses** --
every landscape ever run on this function measured only the 141 colour
decisions.

`tools/frame_census.py <symbol>` censuses both sides' stack slots and diffs
them: each side's ladder from the frame top down, the slots only one side uses,
and shared slots with different traffic. Run it on any residual with a frame or
displacement component -- three of six closures re-tested on 2026-09-11 were
home-set problems nobody had measured. It reads the objects, so it is symmetric;
`cc -g3` names which of *your* slots are declared locals rather than compiler
temps, which is the other half of L118.

`tools/fast_score.py <symbol> <candidate.c> [--diff]` compiles a whole
candidate TU directly with the tree's own configured command (per-file flags
included, read from the recipe, never typed) and scores it in about a second.
`tools/shape_product.py <symbol> <candidate.c>` measures a whole PRODUCT of
shapes from one candidate: mark each alternative with a preprocessor axis
(`#if SHAPE_loop == 0 ... #elif SHAPE_loop == 1 ... #endif`), and it compiles
every cell of the Cartesian product in parallel and ranks them by masked words
and size delta. Six cells a second; a 500-cell product is under two minutes.
Its exit status is 0 only when an exact delta-0 cell exists.
`tools/donor_match.py <symbol>` ranks Jet Force Gemini / Diddy Kong Racing /
Perfect Dark / Banjo / Conker functions as counterparts of a target by the
named callees they share (verbatim libultra names, adopted names, and the
donor names `symbol_addrs.us.txt` comments record for `func_` symbols). On
a target at 80%+ residual, port the counterpart's natural shape before the
checklist; the tool also lists the unnamed callees whose naming would
sharpen the match. A hit is a lead, read both bodies, and record
`PROVENANCE` at the point of use.
`tools/sibling_scan.py [--symbol NAME] [--min 0.45]` ranks MATCHED functions
as sibling shapes for every unmatched target, by opcode-sequence similarity of
the target listing to what our C compiled to (two seconds for the queue).
Run it before writing a first draft: on 2026-10-02 the sibling-copy lever
closed o051 F00000D0 (1,928 B of pure GLOBAL_ASM), o073 F0000D70, o002
F0001364 and func_8000F198, each from a lead of 0.48-0.78. A lead is not
proof; o051's scan named o055 and the relocation records named the real
sibling, o050 F0000334 (the only other module calling the same o059 functions).
`tools/shape_lint.py <symbol>` lists the candidate's inherited artefacts
against the checklist below, each with the axis name to give it in a product
candidate; run it before writing the first cell. `tools/score_symbol.py
<symbol>` scores the tracked tree the same way. **Work the masked number**, never the raw
one: the difference is relocation artefacts, already partitioned and stored.

**Concurrency.** `score_symbol.py`, `align_symbol.py` and `frame_census.py`
each swap `nm_ranking`'s work directory for private scratch, so any number of
them can run at once in one worktree — measured: three in parallel return the
same numbers as a serial run. **`nm_ranking.py` run directly does not**, because
a whole-queue pass is meant to own the tree. So do not start a `--refresh-stale`
or `--out` pass while a harness is measuring in the same worktree; that is the
one combination that collides.

  **The isolation is the work directory, not the source file.** A *sweep* --
  `blockclimb.py`, or any candidate harness -- writes the TU's own `.c` in the
  tree between compiles, so anything else that measures that TU while it runs
  reads whichever variant happened to be on disk. This is not the scratch
  collision the memory note records; the work directories are private and the
  numbers still come back, plausibly, and wrong. It cost this lane an identity
  gate that read FAIL with 4 words differing and then PASS byte-identical on the
  same source once the sweep had finished. **One sweep per TU at a time, and no
  measurement of that TU beside it.** Different TUs in parallel are fine, and a
  sweep on one TU beside a measurement of another is fine.

## Go to the records early, not after the lattice fails

**This is the biggest measured difference in how lanes spend their time.** The
instrumented-`uopt` loop — dump the decision records, force the decision you
think is wrong, score the *forced object directly* — has been **decisive in
about twenty minutes per function**, twice in one lane, and the harness runs
roughly 1.5 candidates/sec against the full configured TU. Over the same period
spelling lattices have overwhelmingly come back flat: a 64-cell
commutativity lattice, a 128-point region sweep, a 162-placement sweep, and one
closure recording 4,190 flat forms whose function then moved on a single
hoisted definition.

So on a naming residual, **the order is records first, lattice second**:

1. Confirm the instrumented toolchain's `.text` is byte-identical to the tree's
   object. That is the identity gate; an ungated instrument attributes
   decisions to the wrong pass, which is worse than having no instrument.
2. Dump the records and read the ladder — each web's `save`, `nocs` and
   `totalsave`, in the order they are offered a colour.
3. Force the decision you believe is wrong and **score the forced object
   against its target directly**. `score_symbol.py`, `align_symbol.py`,
   `frame_census.py` and `register_census.py` all recompile the TU with the
   configured command first, so they report the *unforced* build — one lane
   read the same score for twelve consecutive forces before noticing.
4. **Set `CDX_PROC` alongside `CDX_FORCE`.** Without it the force is *silently
   ignored*: the record reads `forced=-2` and the object comes back
   byte-identical — which is indistinguishable from L101's already-forbidden
   decline, so a dropped experiment reads as a real negative. Verify acceptance
   by reading the `forced` value (`-1` accepted, `-2` never applied), never by
   whether the object changed. A sweep inherited from a handoff is only evidence
   if it recorded acceptance.

What this buys is a *number*: "this one decision is worth N words". Two
functions were priced at 48 → 9 and 26 → 11 this way, both at size delta 0.
That converts an open-ended search into arithmetic — you then know what the
source form has to achieve, and often that the requirement is unreachable,
which is equally valuable and far cheaper than discovering it by sweeping.

A worked example of the second outcome: on one function the force proved 15 of
26 words were a single ranking, and the ladder then showed the wanted web
carries one occurrence more than its rival at the same net. Since `nocs` is
non-decreasing, no added basic block can reverse the ranking — a closure with a
named decision variable and an argument, reached in one sitting, where a
spelling lattice would have returned "flat" with nothing learned.

## The call test — ask this before any allocator work

Every procedure that issues a call emits **p1 allocator records only**; most
leaves emit **p2 only**. 59 procedures classified with zero counterexamples
until 2026-09-23, when `func_80049B14`, a leaf, emitted 14 p1 decisions and
changed regime (14 coloured webs to 4) when its size gap closed. So for a leaf,
read the record kinds once before trusting the p2 rule; a leaf whose webs are
global candidates is on the p1 axis.

- **Your function contains a call** ⇒ p1 only ⇒ the axis is the `save` ratio
  (L100) **only for colours the web is actually offered**. What this retires is
  **L106 specifically** — ugen's p2 web-number ordering — and nothing else.
  A closure that swept L106's axis on a p1-only function measured something the
  function does not have.
  **It does NOT retire statement order.** This brief previously said
  "definition position, declaration order and statement order decide nothing",
  and that is false as written: statement order reaches **as1's scheduling** and
  **ugen's emission order**, neither of which the call test touches. On one lane
  statement order was decisive on **all seven** functions it closed, and a shard
  carrying the old phrasing had told the next lane not to look. Read the
  retirement narrowly.
  **Check the offer list before the ratio (L142).** A web live across a call is
  denied `v0`/`v1` *and exactly those argument registers the spanned calls
  load*. The denial is recorded in the web's **`forbidden` mask**; it also shows
  as absence from the `p1cost` list, because that list omits every forbidden
  colour. Calls loading `a0`/`a1` give a list starting at c5; calls loading
  `a0`–`a3` give c7.
  **Two limits, both measured:** the denial is **per call, not per call-set** —
  one spanned call can carry it while another does not, and one argument on one
  call is worth exactly one colour. And it reaches **only the caller-saved head
  of the colour table**, so where the contested colours are `s`-registers the
  arity lever is entirely inert (1, 3 and 4 arguments left every web's `save`,
  `nocs`, `totalsave`, mask and colour bit-for-bit identical). **Establish which
  bank the contest is in before spending a pass on arity.** If the register you want is not in the list,
  no ratio, carrier or spelling reaches it and raising `totalsave` will move the
  number without ever producing the colour — two closures were written demanding
  exactly that. The lever that does exist is **the arity of the calls inside the
  web's range**: dropping one argument moved a mask from `0x7803e000` to
  `0x7003e000` and globalcolor then chose the wanted register at an unchanged
  save. The float bank behaves identically — `f12`/`f14` are argument registers,
  so a call taking two floats masks them both.
- **Your function is a leaf** ⇒ p2 only ⇒ the axis is ascending web number, and
  moving a defining statement is a lever (L106).

This costs one look at the body and it retires or opens a whole family of
levers. Two lanes were sent after L106 on p1-only functions before this was
known; both spent a sweep finding out.

## Treat a closure as a claim, not a fact

A plateau handoff saying "N forms measured, all flat" is evidence about the
axis its author varied. The measured base rate here is poor: of sixteen
closures re-tested, **ten fell**. One recorded 4,190 flat forms — an exhaustive
4,096-cell lattice plus 82 declaration-order forms — and the function then
matched on a single hoisted definition. Another was recorded as a 562-word
structural residual and matched on a compiler flag.

So read each closure adversarially and ask:

1. **Does it name a decision variable?** If it says "no source form reaches it"
   without naming one, it is not a closure. The closures that survive re-testing
   name one; the ones that fall do not.
2. **What did it vary, and therefore hold fixed?** Declaration order and
   definition position are different axes. A spelling lattice holds block
   membership constant by construction. A force sweep says nothing about
   statement placement.
3. **Was it written before the law that reaches it?** `tools/reopen_candidates.py`
   lists closures that predate a law touching their territory.

Read the in-source `/* PLATEAU-HANDOFF:<symbol>:start … */` block and
`docs/matching-triage-handoffs/<symbol>.md` for every target before touching it.
Re-running a lattice another lane already exhausted is this project's single
largest measured waste.

**A closure is a statement about a shape, and the shape is usually inherited.**
`overlay20RemoveEntry` sat at 2 of 53 masked words through eight lanes and more
than a thousand measured spellings, behind a closure that named a real
allocator contradiction. It matched on 2026-10-01 in the first 42-cell product
that discarded the m2c-derived shape: the count is read from its global at
every use and decremented in place, with no parameter reuse and no bound
carrier, and both loops index one array symbol instead of two alias extern
names. Every earlier lane had varied spellings *inside* that shape and held
its prologue fixed, so the contradiction was true of the shape and false of
the function. Cells that are bad alone are exact together: the in-place
decrement was recorded as 52 words and four bytes long on the old search shape
and is 0 on the new one.

So before allocator work on a plateau, read the target listing and write the
function from it as its author plausibly did, list the candidate's inherited
artefacts -- alias extern names for one object, parameter reuse, carrier
locals, copies of globals, `volatile`, or-with-zero, dead stores, `if (1)`,
`goto` loops, `#line` -- and measure a full product of the natural
alternatives for each region. It is a measurement, not a rule: the same
product on `overlay14CreateValue`, 490 cells, bottomed at 71 words against an
inherited 2, so there the contortions are load-bearing.

### The shape checklist (measured on 60 matches, 2026-10-01)

Sixty queued functions matched in one day, every one by rewriting an
inherited shape and not one by forcing a colour. Before any allocator work,
read the target listing, write the function as its author plausibly did, and
measure a **product** of natural alternatives per region with
`tools/fast_score.py` -- cells that regress alone were exact together on
nearly every one of those sixty. The artefacts that were load-bearing, in
order of how often they decided a match:

1. **Carrier locals** holding a field, global or call result that the target
   re-reads: read the field at each use (`g -= n; if (g <= 0)`, not
   `v = (g -= n)`). The reload is then the same expression web, and a
   store-then-reload spends the ring draw as1 folds away (L149).
2. **Fake globals that are literals.** Any `D_`/`gScale`-style extern whose
   relocation record is LOCAL against the module's own rodata is a float
   literal in the TU's pool. Write the literal at each use; uopt hoists it as
   a constant web and the float colours land.
3. **Alias extern names for one object** (two names for one array, one timer
   reached through seven aliases): one symbol everywhere.
4. **Flag words tested by shift-and-sign and set by byte OR**: a bitfield
   struct. The extract spends one more draw and the set is the shipped byte
   update.
5. **Loops**: `while (n--)`, `for (i = 0; i < count; i++)` reading the global
   count, plain `while (*p)` string compares with no byte carriers, indexed
   subscripts instead of walking pointers (uopt then creates the pointers and
   the noalias facts). `goto` loops, hand-unrolled blocks and `volatile`
   cursors are nearly always inherited.
6. **Display-list code**: one packet macro per command, taking
   `(*commands)++`, opcode word first (JFG `f3ddkr.h` operand order).
7. **Frame homes**: plain locals in frame order, plus unused `s32` pads
   counted with `tools/frame_census.py`; never a padded struct or a union
   standing in for locals. Displaced homes that `-g3` does not attribute to
   a declared local are uopt spill cells, moved by indexing loops.
8. **Default-then-override** (`x = K; if (c) x = f;`) where the target shows a
   branch over an empty arm is `if (c) x = f; else x = K;`; it moves saved
   register order and several colours at once.
9. **Call arity**: a candidate's "second argument" is often a leftover
   intermediate the target leaves in a1; read the callee's real arity.
10. **Static data reached through a pointer local taken at entry** gives
    direct accesses that share one high half per aligned pair in every block
    but the entry's (two o015 matches).
11. **Per-file flag overrides inherited from a plateau** (`-Olimit`, unroll
    caps) hide the regime. `-Wo,-loopunroll,0` alone hid four matches
    (o010, o050, o047 F0000000, o008 F0000058: the target's "hand-unrolled"
    copies were IDO's default unroller). Before anything else, remove every
    inherited override on the TU, re-score every function in it, and keep
    the override only if some function regresses; `check_isa_overrides.py`
    rules on what remains. Do this before the first source cycle, not
    after the plateau: o020 F000038C's inherited `-O2 -g3` hid 24 words
    (68 -> 44 when dropped), none of which a source edit could reach.
    A `-g3` alone also counts as an override.
12. **The rotated, branch-likely float easing loop is `-Wab,-r4300_mul`.**
    With that per-file flag IDO emits the shape from a plain `for` loop; no
    source spelling reproduces it without the flag, and with it the
    hand-unrolled copies earlier lanes wrote are wrong. It closed the two
    6 KB initialisers (o054 from 851 words, o050 from 1,115) on 2026-10-02
    and the same loop appears in overlays 47, 51, 52, 53, 55 and 84. Try the
    flag first on any target whose listing has `bc1tl`/`bnezl` tails after
    float compares; `tools/check_isa_overrides.py` must accept the override.
13. **Write load-then-modify as one expression** (`v = load & m;`, not
    `v = load; v &= m;`): the AND result becomes the register web and the
    load a ring temporary (track, 148 -> 91).
14. **One local reused across two regions is one allocator web** with the
    merged priority class; where the target reads the raw load in the second
    region, give it its own read (func_80020B10, the whole residual).
15. **Early returns kept at the end instead of an else-if chain** can stop
    uopt hoisting a constant and a table base into saved registers (the
    allocator's cost of an extra saved register crossed 18.0:
    overlay57UpdateSelection).
16. **A narrowing cast or a masked store that the compiler deletes still
    spends a ring draw**: `(u8)(x + 1) & 0xF` on a counter was worth 149
    words on R8; `field = value & 0xFF` closed 109 -> 83 on o017 and
    213 -> 190 on o068. The inverse also holds: a cast the target lacks
    costs a draw.
17. **Static data defined in the TU** (the overlay 54/50/52 move: `.data`
    and `.bss` as typed statics in ROM order, a rebind spec binding the
    section-relative records, sections dropped by POSTPROCESS) is what lets
    an initialiser's loops index real arrays; three initialisers matched
    only after it.
18. **Basic-block count decides saved-register ties.** A web's save divisor
    is `1 + floor((blocks + 2) / 4)` over the blocks its range spans, so two
    webs tied on `totalsave` are ordered by how many blocks each spans. The
    source supplies blocks at zero instruction cost with a one-line
    `do { ... } while (0)` macro around a statement group (the GBI macros
    are exactly this), an `if`/`else` the candidate folded into a
    conditional expression, or a `&&` chain. o035 (77 -> 0) and o063
    (104 -> 0) both closed on it; read the decision records' `nocs` for the
    tied pair before choosing which statement to wrap.
19. **A float value the target saves once across calls is a local assigned
    once** before the first call and never re-read from its field (o087's
    missing four words); a value the target SPILLS has few references, so
    the target's source re-reads the field rather than holding it (o053).
20. **Decode the overlay's relocation table before rewriting an m2c
    candidate.** `tools/overlay_tables.py --json` names, per call site and
    data site, which stored addends are one object and which call words
    are one callee. Inherited candidates split one global across several
    extern names, cross two tables, and call one callee under two names;
    each of those is a web the target does not have. Two overlay 57
    functions (585 and 356 words) matched in one pass once the table had
    been read and the body rewritten in the matched sibling's shape.
21. **A tie in uopt's expression table goes to the entry made first.** Two
    pointer webs tied on save (600/2 against 900/3) took the wrong
    registers until a dead read of the second element, placed before the
    compare, entered it into the table first; the compiler deletes the
    read and keeps the order (track.c func_8001398C, 45 -> 11).
22. **An independent assignment after a call can fill that call's jal
    delay slot.** uopt leaves the assignment as its own statement, and
    as1 schedules it into the delay slot when it does not use the call's
    result. Write it in the following loop's for-init, ahead of the
    induction (`for (sum = 0, k = 0; ...)`), so it stays with the
    induction and the delay slot keeps the argument copy. The reversed
    comma makes the assignment the last init expression and it returns
    to the delay slot. Nesting it in the guarding if, wrapping the call
    or the assignment in a region, and folding it into the pointer do
    not hold it there. If that assignment is already the instruction in
    the delay slot, moving it into the for-init leaves the object
    unchanged. This is statement placement. Checklist item 11, the
    inherited unroll cap, is a separate measurement and is not this
    lever.

23. **A literal's type is part of its IR identity.** `== 2U` and `== 2`
    are different constant webs, so typing one use's literal gives that use
    a web of its own and moves which saved register each takes. One product
    over `int` against `unsigned` literals at the kind tests and axis bounds
    took func_80053868 from 522 to 438 (x-anim, 2026-10-02).
24. **A cast round-trip gives a value its own IR name.**
    `(void *)(s32)object->soundHandle` as a call argument splits the tested
    load from the argument copy, so the load is offered v0 and the copy
    fills the branch delay slot as shipped (func_80051364, 12 -> 9).
25. **One extern name can stand for two ROM objects, and one object can
    carry two names.** The relocation records decide it (item 20). Both
    open residuals on o058 F00005FC were a case-3 table and a camera mode
    word sharing a name with a different object (109 -> 89); o101 C6E8's
    selector and queue were one symbol (106 -> 0); o051's sibling was
    found from the records (only o050 and o051 call the same o059
    functions), not from the opcode scan.
26. **Sibling copy before reconstruction.** Run `tools/sibling_scan.py`
    first. In wave X, leads of 0.48-0.78 against a matched function closed
    o051 F00000D0, o002 F0001364, o011 F00022E8, o073 F0000D70,
    func_8000F198, func_8000BB84 and fxScreenEffect, most in under ten
    cycles. A donor in another decomp also counts: func_800180B4 is DKR's
    `func_8002DE30` (DKR `src/tracks.c`), and `donor_match.py` missed it
    because the counterpart calls only unnamed helpers.

27. **A dead store can stop uopt forwarding a conversion as a one-block
    temporary.** R8's last three words (the count's first read in v0 where
    the target has v1) closed by making the count the symbol web that owns
    v1 and writing `update = 0.0f` after the conversion; uopt deletes the
    store as redundant and no longer forwards `(s32) update`. Twenty-five
    result-side kills, cast round-trips and literal types were inert there.
28. **uopt numbers expressions at first occurrence, and a loop preheader
    emits in that order.** Assigning `(width - 1)` and `(height - 1)` to
    locals before the loop numbered them ahead of a table base and fixed
    every register in fxMakeConeTextureCoords (33 -> 13); the same idea is item 21's
    dead read.
29. **What makes IDO unroll.** A `do { } while (0)` macro as the loop body
    stops the unroller in a function that makes a call after the loop; the
    same stores as bare statements unroll (o011 F0000150, 534 -> 0). A
    `!= 0` countdown unrolls with the shipped negated remainder, while
    `> 0` tests and `while (n--)` stay rolled (func_8000A39C). An explicit
    init in the `for` is needed, and the unroller copies only the primary
    induction variable (o015).
30. **as1 shares one high half per access only for symbols the TU
    defines.** A pointer local taken at entry (item 10) is not enough when
    the object is extern; carve it into the TU's `.bss` first
    (`D_800CB2C0` into charControl.c).

31. **A global loaded through its held address but stored with a fresh
    high half is a pointer read, a value copy, and a store by name.**
    `p = &g; v = expr; n = v; if (*p < n) g = n;` is the statement group of
    the matched `overlay1AssignRecordIndex`, and it closed
    `overlay1LoadBuildRecords` from 6 words. The copy is the part that
    matters: the pointer with one value local leaves the store going
    through the register. The copy may reuse an existing integer local at
    no cost; the first value local may not. Each new local is a frame
    cell, so look for byte-neutral merges elsewhere (a dead float or
    pointer local reused for a later role) before giving up on the frame.

32. **A narrowing assignment into an existing narrow local supplies
    scratch draws, evaluation order and operand order at once.** In the
    overlay 26 update, `delta = (s32)(amplitude * x);` (delta is an `s16`
    already declared for another role) followed by `heading + delta` was
    the only exact form of twelve: the narrowing spends the two draws the
    ring needed, the conversion is evaluated before the heading load, and
    the add reads heading first. A mask or a `u16` cast on the conversion
    gives the draws but not the operand order. Spelt inline with a call
    in the expression, uopt canonicalises the operands and source order
    does nothing; put the call result in a local first.
33. **A float parameter passed plain `0` is its own immediate load.** With
    the callee declared to take floats, `f(object, 0, 0, 0)` loads each
    zero separately, as shipped; `0.0f` three times makes uopt share one
    float zero and copy it (two instructions longer).

34. **A three-float local declared as a struct forwards its expression as
    a value; declared `f32 x[3]` it is computed in place.** With the
    struct, uopt forwards an expression over the members, so the symbol
    is filled by a copy (ugen emits the `mov`; `cc -S` shows it) and later
    uses read the temporary. As an array the same expression is computed
    straight into the symbol, as shipped. Eleven dot and abs spellings on
    the struct shape were flat. charControl func_8001E5C4: 54 -> 43
    aligned from the array alone (157 -> 8 over the lane), and the same
    edit in func_8001DD70 (lane a-char). Give the position offset the
    same declaration for its load order (43 -> 8).
35. **In a leaf function a GBI macro's cursor local emits nothing but is
    still numbered and coloured.** Taking the display-list copy before the
    first packet numbers the parameter's web (19) ahead of the packet's
    `_g` web (22), so the parameter takes a2. Taking it after the first
    packet lets `_g` take a2 first and the parameter lands in a3. A
    placement grid found 0 for every placement after the first packet
    (overlay83DrawStrip, 58 -> 0, lane a-ovl1).
36. **Priority colouring considers only webs with at least 22
    interferences; the rest are coloured afterwards in web order.** In
    func_80049B14 the nine hoisted constants had 21 each and fell behind
    the variables. One more web live across the record loop, a state
    local (`mode = record->state;`, `s32`; `u8` adds an `andi` per use,
    `s16` falls back to 178-185), made every constant constrained, and
    181 at 0 became 105 at +4. The finish used the same count in the
    other direction: a limit local for case 2 returned the constants to
    22 and carry to 21 (28 -> 0). Read the interference counts in the
    records before choosing which web to add or remove (lanes a-front,
    c-fx).
37. **Two constant terms grouped in parentheses draw one register;
    ungrouped they draw two and fold afterwards (L149).** A
    `FE_VERTEX`-style macro whose word 0 ORs `(3 << 9)` and `38` spent
    eight draws against the first line's seven, so every later temporary
    sat one register ahead. Writing the two terms as one parenthesised
    group folds them in uopt: func_80037C74, 191 -> 19 -> 0
    (`tools/draw_census.py --proc 10` found the line; lane a-front).
38. **A call later in a block forbids only its argument registers for the
    webs of that block; a call earlier in the block forbids v0.** The
    instrumented allocator on o008 F00034A0 recorded `forbidden0
    0x1c000000` (a0-a2) with the pair web still on v0 when the call
    followed it, and `0x40000000` (v0 only) when a spare call preceded
    it. v0 enters a block's mask only from an int-returning call
    delivering into that block; a float result or float argument never
    writes the integer mask, and parameter reads leave it empty (lanes
    a-o008b, f-o008). Look for the earlier call in the target's block,
    not a later one.
39. **One variable for several loops frees a register for another
    value.** shadowGenerate's model-part loop, sort passes and final call
    loop use one `k` (the target keeps all three in s2), and that frees
    fp for `type`, whose `s16` home at +0xAA had been the spill and reload
    pairs: 419 at +24 -> 318 at -8 -> 0 (lane a-shad).
40. **A declared, unused local can be load-bearing for the frame.**
    Deleting `distance` in func_80016890 moved cells (165 masked), and
    deleting the unused `i` in shadowGenerate moved the frame (29). Every
    declared local takes a home in declaration order, so remove one only
    by measuring the frame (lane a-shad).
41. **`for (i = 0; i < n; i++, p++) { x = *p; }` is the pointer-walk
    loop; `p[i]` is converted to a byte bound.** The indexed form shifts
    the count by two and steps the index by four. The index-plus-cursor
    form with both increments at the tail and `continue` on the skip
    test reproduced func_8001B798's loop exactly, count reloaded from
    its home each iteration (lane a-res1).
42. **The return type can decide an `||` chain.** `s32` is `long` here;
    an `||` expression has type `int`, so returning it from an `s32`
    function carries an int-to-long conversion. With `int` the bare
    chain gives the target's 27 instructions (ring temps copied to v0 in
    the delay slots); with `long` the 25-instruction a0 form that every
    earlier spelling collapsed to. func_80028FCC, 10 -> 0 by declaring
    it `int` (lane d-near). Bisect the TU's includes before calling a
    form closed.
43. **A redundant mask or cast the compiler deletes can still spend the
    scratch draw the target spends.** `planes[edge & 0xFFFF]` in
    func_80010654 put the edge-loop index temps on t6/t7 as shipped,
    7 -> 0; `(u16)`, `(s32)`, `(u32)`, `^ 0`, a mask on the load and
    eight more spellings stayed at 7, and `& 0x7FFF` or `(s16)` gave 125
    (lane d-near). The same draw is spent by `((f32 *) base)[node * 16]`:
    ugen shifts the node by 4 and scales the subscript by 4 into a second
    register, and as1 folds them into one shift but the draw stays.
    func_8005AF14, 32 -> 0, which let the loop-0 node mask and the loop
    1/2 vertex masks that had stood in for it go (lane h-4, e-res2).
44. **An assigned dead read into an existing local breaks a save tie; a
    bare dead read is inert.** `lowerWord = settings->lower[tableFlags]
    .words.w0;` took texDPTextureX from 5 to 0 at all five positions
    tried, while the bare expression statement was dropped before uopt
    numbered anything, and `lowerWord = tableFlags << 3` stayed 5: the
    load's address expression entering the table first is what reorders
    webs 226 and 233 (lane e-res1, item 21).
45. **Reading a global pointer as a word changes evaluation order in the
    block.** In the o001 switched block, `*(s32 *)&D_1DA0` as the
    selector made ugen evaluate the base load first with the pointer
    reading, and as1 then lifted it across a test; the pointer spelling
    everywhere (`STATE`, the word spelling deleted) took
    func_overlay_001_F0001D78_184E158 from 62 to 0, where the word
    spelling in the switched block floored at 77 (lane e-ovl2).
46. **as1 moves the `lui` of a hoisted global address into an earlier
    block when a register is free; uopt does not.** In texDPTextureX the
    high half lands at +0x60 as shipped when the table's register is free
    through the frame block, and one block later when it took a register
    the frame block uses (lane e-res1). Look at which register the
    address takes before placing the assignment.
47. **A web splits only when totalsave <= bestcost, whatever wraps the
    block count.** For overlay17CreateChain the size web (web 12) has
    totalsave 4 against bestcost 3, so it does not split; block-count
    wrappers left the rule alone (lane f-o069, shard). Compute both
    numbers from the records before building a wrapper to force a split.
48. **A no-op redefinition of a local kills uopt's forward substitution
    into a later use.** `index = (s16)index;` (deleted by the compiler)
    between the `atStart` statement and the call stopped uopt substituting
    `index < 1` into the argument, so the symbol's call-block piece kept
    a reference, was coloured v0 and saved with the call's spill group.
    overlay68UpdateAnimation, 2 -> 0 masked (56-cell product, 16 exact
    cells; lane g-near). Items 21 and 27 are the same family.

### Promotion traps (each cost a lane a cycle on 2026-10-01)

1. A promoted overlay object that calls resident functions by their resident
   names needs a `<n>=<n>_oNNNReloc` rename per callee. `gmake overlay-syms`
   declares it in `mk/overlay_resident_rebinds.generated.mk` (unless the
   object's POSTPROCESS rule already spells it), and the compile recipe
   applies it, so rebuilds keep it; commit that file with the promotion.
   (Until 2026-10-21 the renames were written into objects in place, and
   `gmake verify`'s candidate guard discarded them.)
2. Cross-overlay callees are `*Reloc` placeholder declarations in the C
   (`overlay-syms` says so). Same-module calls can be direct or placeholder
   per call site; read the target's call word.
3. Compiler-emitted `.rodata` (float literals, jump tables) that already lives
   in the retained overlay data: externalize by sha256 digest; for a jump
   table use the overlay 14/46 form (add-symbol, rebind spec, drop
   `.rel.rodata`, `True` on the atlas ownership row).
4. A single-function overlay object usually needs
   `trim_elf_section.py $@ .text <size>`.
5. A header edit rebuilds the tree; the declared renames survive it. Run
   `gmake overlay-syms` only when an overlay object's sites or resident calls
   changed (`check-overlay-syms` tells you).
6. Some TUs are hash-pinned by tests (`tools/test_resident_storage_view.py`,
   `config/overlay_storage_bindings.us.json`): repin in the same commit, never
   skip the test.
7. `config/postprocess-audit.us.json` goes stale on any POSTPROCESS edit and
   only `tools/postprocess_audit.py --write` fixes it.
8. Resident C calls an overlay function by its real name: never write
   `TrapDanglingJump(...)` and never add a typed weak alias. Declare the callee
   in `include/game/overlay_exports.h`, using the definition's prototype with
   overlay-private pointers as `void *`, or an old-style `T name();` tagged
   `[arity]`, `[types]` or `[codegen]` when that prototype changes the shipped
   call. A disagreement is usually one side's reconstruction: an argument
   register the site never loads, an unused argument IDO homes whatever its
   type, a cast that only matched the other side. Fix that side and keep the
   tag only with evidence that the original call differed (116 of 117 were
   reconciled on 2026-10-22). After the object compiles, `tools/trap_names.py` renames the listed
   names (`config/overlay_funcs_to_trap.us.txt`) to `TrapDanglingJump`, and
   `gmake verify` fails unless every site's name is the export its main-table
   ORT row targets. The ROM hash cannot see a swapped callee. If you rename an
   overlay export that resident code calls, run `gmake trap-names` and then
   update the resident call and its declaration (docs/overlays.md §5.1).

## The laws

Full statements and receipts are in `docs/compiler-laws/ido-5.3.md` in the
workbench at `~/Desktop/dev/n64-decomp-workbench`. Skim the index; do not read
it end to end. The ones that carry most of the weight:

- **L100** — a web's save is `totalsave/nocs`, and a symbol boundary moves both
  terms at zero width. Merging a per-arm declaration to function scope raises a
  save; naming what was one shared cfe temp splits it; a reference inside a
  loop weighs ×10. Ties keep the incumbent, scanning in ascending web number.
  One function went 21 → 5 on this where **each edit alone was a 31-word
  regression** — do not discard a direction because one half regresses.
- **L101** — a web whose span reaches a call result is not *offered* v0; it is
  absent from the `p1cost` list rather than forbidden in it. A declined force
  has three kinds: nothing in the record ⇒ split the web; a `forbidden` mask ⇒
  genuine interference no ratio or spelling reaches; already forbidden at
  decision time ⇒ the force never applied and **the object returns
  byte-identical, so the experiment proved nothing**. Check a force was
  *accepted* before reading an unchanged object.
- **L114, corrected 2026-09-11** — globalcolor's colour table reaches further
  down the caller-saved registers than this brief used to say, and **the
  boundary is per procedure**. One procedure decodes as c1 `v0` … c9 `t2`, c10
  `t3`, c11 `t4`, c12 `t5`, c13 unnamed, c14 `s0`, c15 `s1`, with two webs
  carrying `color=10 reg=t3` outright — so `t3`–`t6` are priced candidates a
  force can reach there, and only `t7`–`t9` and the float ring sit outside.
  **Decode the table from the `p1color`/`p1cost` records on your own procedure**
  rather than assuming a boundary. Splitting a naming residual by register bank
  is still the right first move; just do not treat a `t`-register row as
  unreachable until the records say so. Roughly a sixth of a naming residual is
  colour, and that figure is a **floor** — a force sweep never offers a colour
  another web has forbidden, so free the interferer before concluding a lever is
  out of reach.
- **L115 + L131** — a live range is formed per *IR name*, and interference is a
  block-set intersection. Reusing a local that is already live elsewhere imports
  its interference at zero width and no instruction; adding a fresh one does
  not. Which existing local you pick is the whole decision.
  **A repeated expression is one name** (L131, 2026-09-11): the same address
  expression written at three sites is *one* range whose hull spans everything
  between them, and whose uses are every site's uses, not the ones beside any
  single occurrence. So deleting the local that holds it does not split it, and
  neither does giving each site its own local — to split the range the
  *spellings* must differ. Measured on the o101 quadruplet: removing the pointer
  local moved nothing; changing the spelling at the store sites moved 8 words.
- **L112** — an unobservable array length is a free parameter the frame identity
  solves for: `frame = round8(fixed + block + temps)`, `block = base +
  element_size × count`. Put the target's frame in, read the count out. Check
  every dimension the ROM cannot see before concluding the frame has no cell to
  give.
- **L99** — stack homes descend from the frame top in declaration order, and
  only a memory-class local gets one. The offset is a linear readout, so sweep
  and solve rather than guess. Frame *size* is a count, not an order.
  **Corrected 2026-09-23:** an unused `s32` is *not* reliably eliminated
  before the frame is sized. Five Track B matches (`func_8000DB34`,
  `func_800133FC`, `wakeDraw`, `fxMakeConeLength`, the overlay 20 match) depend
  on unreferenced `s32` pads to land the target's homes; removing three from
  `wakeDraw` moved its frame from 0x88 to 0x78. Treat unreferenced locals as
  a frame lever, sweep their count and position with `frame_census.py`, and
  do not assume the compiler drops them. The condition, measured on mini TUs
  with the tree's IDO (workbench law page, 2026-09-23): an unused local takes
  a 4-byte cell only when the function already keeps some other value in its
  own frame across a call (a declared local or a compiler temporary). Leaves,
  frames holding only arrays or volatiles, and functions whose live values
  all sit in callee-saved registers pay nothing. `align8(4N)` hides a
  one-slot change.
- **L150** — **a deleted no-op is not side-effect free.** as1 removes it *by
  renaming its producer's destination*, so a no-op placed to buy a ring draw
  also moves whatever produced its operand off the colour it held. That is why
  this family keeps failing where it looks like it should work: the edit buys
  the draw and breaks an agreeing register at once. Precondition: the operand's
  producer must be a value whose destination you are willing to lose. Two facts
  come with it — **ugen draws a ring register immediately before each
  instruction it emits, so `cc -S`'s listing order IS the draw order** (read it
  off the listing, do not infer phase from a census); and **L147 only opens a
  function whose references are split across blocks** — where they already sit
  in one block `nocs` is at its floor of 1 and a block reading can only divide
  the save further.
- **L149** — **count draws, not registers.** A ugen draw and the instruction
  consuming it are separable: as1 can fold the operation into a neighbour and
  delete it while the draw stays spent, so every later row is one position off
  and nothing in the emitted code shows why. No register census or spelling
  lattice can see it. Use `DKWB_UGEN_SCHED=1`'s `DKWB-FREELIST …
  ALLOC_GP_RESULT` records, stamped per source line, and count draws per
  iteration **before** classifying a per-row phase. The generator to recognise
  on sight is a redundant mask on a narrow type: reading a `u8` local already
  emits the `and`, so `(f32)(u32)(x & 0xFF)` masks twice and as1 folds the pair
  into one `andi`. Removing the second mask emptied a naming bucket 87 → 0 and
  closed three 1,520-byte siblings.
- **L145** — **to put a value in a ring temp, delete the carrier.** A declared
  local is a symbol and a symbol is *never* handed a ring temp (L130), so no
  probe, no-op or qualifier placed through a local supplies a ring draw. Writing
  the uses as the expression itself — the global's own subscript, with no
  pointer or index local at all — makes the expression on both sides of a call
  **one IR name** (L131), so it is one range and both occurrences take the one
  caller-saved register, while the pre-call read lands in a ring temporary.
  Split and merge are **not symmetric**: a spelling lattice explores only the
  split side, and on the split shape a force onto the wanted colour is *declined
  with a forbidden mask* because the two address webs genuinely interfere. Five
  functions were promoted on this, priced at delta 0: index locals everywhere
  179, mixed 165, **no locals at all 98**.
- **L155 (2026-09-12)** — **a positional score counts the shadow of an
  insertion, and no colour can move it.** One extra or missing word makes every
  following word mismatch *by position* while aligning perfectly, so a
  positional count charges the whole span to whatever window it falls in. On
  the overlay 58 function 81 of 227 positional words sat in two windows
  bracketed by one-word insertions; their aligned residual is 22 rows. A force
  lattice that reads its floor off the positional score therefore reports a
  floor that is partly unreachable *by any colour at all*: 185 there, of which
  81 was insertion shadow that five forces could not and did not touch. **Rank
  a window by `tools/residual_map.py`'s aligned rows, never by the positional
  count**, and read the candidate-only/target-only offsets it lists first --
  they are the source-shape questions, and they are usually a different lane's
  work from the colour questions.
- **L156 (2026-09-12)** — **disjoint blast radii predict additivity, so n
  measurements replace 2ⁿ.** A force's blast radius is the signed per-window
  change in residual between its object and the unforced one
  (`tools/force_lattice.py`). Where two forces' radii share no window, their
  pair is additive. Measured on all ten pairs of the overlay 58 lattice: at a
  window of `0x80` every pair reads disjoint and every pair measured an
  interaction of exactly zero, and at word granularity no two of the five
  forces move the same word. **The width is the whole reading**: at `0x200`
  the two forces nearest the entry shared a window and read as contending
  though their scores did not, so a collision at a coarse width is a question
  for a narrower one, not a verdict. Use this to stop paying for the
  higher-order cells, and to predict a pair before compiling it.
  **Confirmed in both directions on a second lattice (2026-09-12).** Seven
  forces on the same function, 21 pairs, 11 of them measured: nine read
  disjoint and measured an interaction of exactly zero, and the two that read
  as contending were the only two antagonistic pairs -- `w75+w950` collided in
  three windows and measured `+43`, `w379+w963` collided in four and measured
  `+10`. 11 of 11 predicted from 7 single measurements. The original five were
  all additive, so "disjoint implies additive" had never been tested against a
  positive case; it now is. The antagonistic pairs also read as near-duplicate
  radii -- `w963` moves `0x1700-8 0x1780-2 0x1900-1`, exactly `w379`'s window
  set -- which is the signature of two webs competing for one slot, so **a
  radius that is a subset of another force's is a rival, not an addition.**
- **L157 (2026-09-12)** — **the colours a web can be forced to are its own
  `p1cost` table, not its `available0/1` mask.** The mask is the state at the
  moment that web was decided and a force overrides the decision, so it
  under-reports: on overlay 58 it called three of the five colours a lane
  *successfully forced* illegal, while all 139 coloured webs list their own
  final colour in their cost table. The `kind=` field on the same rows
  separates caller-save from callee-save; probing a web across that boundary
  rewrites the prologue, moves the function's size and shifts the insertion
  shadow, which throws the cell away. **Screen a nominated force against the
  web's cost table, and prefer its own kind.**
- **L158 (2026-09-12)** — **nominating five webs out of 139 is not a floor, it
  is a sample.** The overlay 58 procedure takes 431 p1 decisions and records
  139 `p1color` rows; a lane hand-picked five from the cost table, swept all 31
  subsets and reported "diagnostic floor 185". The five moved 10 of 22 windows
  and left the two largest naming blocks (+0x800 with 11 aligned naming rows,
  +0x1200 with 12) untouched, and one of them — the count/stride force — *added*
  three naming rows at +0x1200 while saving ten overall, which score-level
  additivity hides completely. `tools/web_footprint.py` probes every coloured
  web once and inverts the result into a window→webs nomination table, which is
  the step that was missing. **Before believing a lattice's floor, ask what
  fraction of the coloured webs it sampled and which windows it never moved.**
- **L159 (2026-09-12)** — **the best set of forces is a PACKING over blast
  radii, not the top of the winners list, and a better single force can be a
  worse member of a set.** Measured on the complete 1,875-probe landscape of
  the overlay 58 procedure: `w225=c20` scores 217 alone and `w225=c14` scores
  220, yet the five-force set holding c14 measures **185** and the one holding
  c20 measures **192**. `w225=c20` shares its radius *byte for byte* with
  `w379=c20`, so taking it duplicates a slot already covered and abandons the
  separate region at `+0x780` that only c14 reaches. Greedy by single score
  gets this wrong every time. Two constraints make the packing correct: radii
  must not overlap, and **at most one colour per web** -- without the second
  the packing cheerfully proposes `w225=c14` and `w225=c20` together and
  predicts a score no compile can produce. `tools/web_footprint.py --report`
  computes it; on this function it returns exactly the five forces a lane found
  by hand, and the 185 it predicts is the measured value. **A set of forces
  whose radii are identical is one question with several handles** -- three
  webs share the `+0x1700` radius here -- so nominating two of them pays for
  both and gets neither.
- **L160 (2026-09-12)** — **a declared carrier can HIDE the web the target
  needs; delete the declaration and let IDO generate the value.** When the
  decision records say a web took the lowest free colour and the ROM took a
  different one, the usual cause is that our source DECLARES a cursor or an
  intermediate that the target's source does not. Writing the access as an
  indexed subscript instead of a walking pointer makes strength reduction
  create the cursor, and the array-base web then survives to take the colour
  the target wants. A named intermediate also changes which of two tied webs
  comes first in the priority order, which is what decides the tie: on one
  function the old declared scale had total save 11 and beat the input angle's
  10, and removing it left the angle first among the tied FP webs so both took
  their wanted colours with no force at all. This is L145 generalised off ring
  temps -- **try it first on any "this web took the lowest free colour"
  residual.** It matched `overlay1FindType47ByAngle` and
  `overlay89InitializeEffect` in one edit each, both of which had first been
  reduced to a proved zero-scoring force by the exhaustive landscape. The route
  is: exhaust the colour axis, get a force that scores 0 at delta 0, then ask
  which declaration is standing in the way of the compiler choosing it alone.
- **L154 (2026-09-12)** — **a web's number follows its TYPE first and its first
  USE second, and the source decides which type a value gets.** Measured on one
  leaf with the decision records: its address constants are type-1 webs numbered
  above every type-3 symbol web, and within type 1 they are numbered in order of
  first occurrence in the INSTRUCTION STREAM, not by constant-table slot. A loop
  bound written as a local initialised from an address constant is therefore
  propagated away, re-created at its use in the loop tail, numbered last,
  coloured last and hoisted last — three symptoms, one cause, and no
  declaration, statement or grouping order touches any of them. The same bound
  produced by linear-function-test replacement, from a source that declares only
  an INDEX and lets uopt strength-reduce the subscript, is numbered with the
  induction temporaries and takes the target's colour. 288 order and grouping
  cells floored at 9 on the pointer-pair shape; the index shape was 0 first try
  at delta 0. **Before sweeping any spelling axis on a walking pointer and its
  bound, ask which of the two the source declares.** The general form: where a
  residual is the colour ORDER of two values, check whether the target's source
  declares them at all, because a value the compiler creates and a value the
  source declares are numbered from different tables.
- **L151 confirmed on two more functions (2026-09-12)** — a literal's type is
  part of its IR identity, and it is the *literal's* type, not the variable's.
  Giving two otherwise identical `- 1`s different types splits a common
  subexpression that no carrier, order, scope or region edit splits; 96 cells
  over signed/unsigned/16-bit declared types of the same variables were
  byte-identical, so the declared type of a 32-bit local reaches nothing. Use it
  when the residual is "uopt commoned two expressions the target keeps apart",
  and price what the split costs before adopting: on both witnesses it bought
  the target's shape and lost one instruction elsewhere.
- **L146** — **a statement-order optimum belongs to the shape, not the
  function.** After any edit that changes the carrier shape, every recorded
  order sweep on that function is void and must be re-climbed. A 630-order
  exhaustion naming a unique optimum was overturned the day the shape changed,
  worth 98 → 26, and a second group then went 26 → 0. Conversely a plateau
  sitting behind an exhausted order sweep is a strong reopen candidate the
  moment a shape-changing edit lands.
- **L144** — `volatile` does *two* things: it makes every read a load from the
  value's home, and it emits scheduling edges pinning those loads in order.
  **Taking the value's address (`*(s32 *)&param`) does only the first.** With no
  edges a call-result copy ties with the reloads at `aftercycles` 0 and the
  block collapses to **ugen's emission order** — so where the target's order is
  ugen's, `volatile` overshoots and the address form lands exactly. A swept and
  failed `volatile` axis therefore does **not** retire the reload: one function
  had eight `volatile` forms measured flat and then **matched** on the address
  form. Ask which of the two effects the target's shape needs; on three siblings
  the address form failed for three different measured reasons.
- **L110** — uopt never merges an address constant across a basic-block
  boundary, and no read count produces a stack temporary. **Contested** — see
  L138; an address constant has been observed copied across a boundary, and
  preheader hoisting may explain it.
- **L105** — uopt forwards a call's return register into every use in the call's
  own block; move the assignment to a later block and it reaches the
  callee-saved copy instead.
- **L113** — a loop whose index dies at strength reduction emits no preheader
  `move`. If the target's preheader has none and yours does, give the loop an
  index of its own.
- **L109** — a discarded-expression probe's weight is its loop depth, so a save
  ratio is settable from source at zero instruction cost. Narrow: uopt counts
  after copy propagation, a probe reading an already-read global is CSE'd away,
  and only OR-with-zero, AND-with-minus-one and XOR-with-zero reliably count.
  Verify a probe moves `totalsave` in the records before building on it.
- **L107** — a uopt region boundary blocks address reassociation through a
  pointer's own definition, costing 8 bytes of temp, payable by shrinking a
  local aggregate. **L97** — `if (1) { }` or `do { } while (0)` opens a region;
  a bare `{ }` does not. **L111** — as1 fills a delay slot when the block holds
  a third node. **L59** — as1's tie-break reads physical source line numbers,
  last key LIFO; folding two statements onto one line retires a tie while
  swapping them only moves it. **L103** — the float constant pool is keyed on
  the constant's *spelling*, not its value. **L44** — carrier identity is the
  lever, not its presence. **L132** — a macro expansion carries the
  invocation's line number, so it is exactly one folded source line:
  rearranging statements *inside* a macro body is byte-inert, and "write it out
  longhand" is only ever worth what splitting those statements across lines is
  worth.

## Instruments

- `cc -S` — ugen's allocation before as1 schedules. Scratch cwd; `-o` is
  ignored and it writes `<base>.s` beside the input.
- `cc -Wa,-R` — as1's scheduler trace, byte-inert.
- `cc -g3` plus the `.mdebug` reader — exact frame home census.
**Scoring a forced object.** `score_symbol.py`, `align_symbol.py`, `frame_census.py` and `register_census.py` all recompile the TU with the *configured* command before measuring, which overwrites whatever object a `CDX_FORCE`d or instrumented run produced — so they report the **unforced** build. A lane read the same score for twelve different forces before noticing. They now warn when force or instrumented-compiler environment is set; score a forced object against its target directly instead.

- `uopt -Wo,-zdbug:2` — writes `./uoptlist` with the colouring decision records.
  **Never commit it.**
- **`DKWB_UGEN_SCHED=1 DKWB_UGEN_TRACE=1` — the freelist trace, and the most
  productive instrument of the campaign.** Each `ALLOC_GP_RESULT` /
  `ALLOC_FP_RESULT` row is stamped with its source line, so the draw index at
  any statement is a **direct readout**: "the target spends one more draw here"
  becomes arithmetic rather than inference. It was decisive on three of five
  targets in one lane and it is the only way to see an L149 folded draw. It also
  gives the free list itself — one integer list read `t6 t7 t8 t9 t1 t2 t3 t4
  t5` FIFO after `t0` was removed, and the **fp scratch ring is five registers,
  `f4 f6 f8 f10 f18`**, the complementary `f0 f2 f12 f14 f16` being globalcolor's
  colours 24–28. A "cycle" a census reports is not necessarily the free list's
  order; the trace settles it.
- The instrumented toolchain at `~/Desktop/dev/ido-instrumented` (`CDX_LOG`,
  `CDX_PROC`, `CDX_DETAIL_WEB`, `CDX_FORCE`). **Two usage facts that cost a lane
  time each:** `CDX_LOG=1` alone does nothing — the log path is **`CDX_OUT`**;
  and **`CDX_PROC` must be an ordinal**, which you get by first running with a
  non-numeric value to print the `procindex` table. **Confirm its `.text` is
  byte-identical to the tree's object before trusting any reading** — and
  **derive the compile command from the build rather than retyping it**. Take
  `nm_ranking.configured_compile_commands` and replace only the compiler binary.
  A hand-written line that drops a per-file flag makes *both* sides of the
  identity gate wrong in the same way, so they agree with each other and
  disagree with the tree: one TU's per-file `-Wab,-r4300_mul` produced 33
  against the configured 31, a gap small enough to read as noise. Then `cmp` the
  objects rather than trusting the gate's verdict alone.
- **`tools/web_report.py <symbol> [--proc N] [--web W] [--block B]`** -- per web: its expression over the function's own locals (`(col & 7)`), symbol or temporary, save/nocs/totalsave, order, colour and `forced`;
  per occurrence the block, uses, defs, loop weight and term with the block's source lines (summing to totalsave); every split piece's growth tests checked against L161 with the first refused block;
  and the forbidden seed with the pinned value behind each bit. One instrumented compile, identity-gated against stock, procedure found by itself. `--source FILE` reports a candidate C file in place of the tracked TU; `DKWB_CUT_*` reach the instrumented compile (the gate then compares against an instrumented compile with the same cuts and no logging).
  `CDX_FORCE`, `CDX_BIAS` and `DKWB_SUBST_KEEP` in the environment now reach the instrumented compile (with a numeric `--proc`; a force with no ordinal is refused), and the gate then compares against an instrumented compile with the same settings, saying so in the header; variable names still resolve. `--neighbours WEB` prints that web's interferers per block with their assigned colours (it wraps the `CDX_DETAIL_WEB=<web>` capture and `trace growth --neighbours`; `--block B` keeps one block).
  A relative `--source` path is the caller's cwd's (`fast_score.py`'s candidate likewise).
  It needs `CDX_WEBREPORT=1` records, added to the shared instrumented uopt on 2026-10-07 (`uopt-cdx-webreport.patch` beside its `uopt.c`;
  unset, object, stderr and every other record are byte-identical). Its references are per block, not per expression node: the lines are the block's.
- **`CDX_BIAS="web=delta,..."`** (with `CDX_PROC`) adds `delta` to a p1 web's save in globalcolor's candidate *selection* only, so a whole decision ORDER can be priced where `CDX_FORCE` prices colours; records still print the true save.
  Added 2026-10-08 (`uopt-cdx-bias.patch` beside `uopt.c`, previous source and binary kept as `*.pre-cdxbias`); unset, `.text`, data and relocations are identical to stock (o045, o064).
  To impose an order, give each named web key minus its save (keys descending). On o045 F0001158 the target's full order took naming 50 to 1, which made it the oracle for a source search.
- Direct `cc` equals the asm-processor build for a candidate with no
  `GLOBAL_ASM` pragma, at roughly 130 candidates/sec, which makes a small
  lattice exhaustive rather than sampled.
- **`tools/shape_product.py --rank aligned`** (the default whenever any cell is off
  size) ranks a product by `align_symbol.py`'s residual -- naming + immediate +
  really-different, one-sided words included -- then size delta. Positional
  masked misranks any cell an instruction long or short; do not write a private
  scratch runner for it. On `func_80056DD8` it prefers a +4 cell (residual 136)
  over the delta-0 cell positional picks (165 masked, residual 154).
- `--json` carries every cell's masked, delta, residual and four buckets. The target
  is read once per run; `--jobs` runs cells in parallel (16 cells in ~1.0 s).
  `tools/fast_score.py --aligned` prints the same buckets and one-sided spans for one
  candidate. `fast_score.py` and `shape_product.py` also accept an already-matched symbol: the target is its built object (`build/<source>.o`, proven equal to the ROM by `verify`), so post-match cleanup is measured as `masked 0 delta +0`. `--diff` reads only the function's own text, so a `.late_rodata` pool before it no longer shifts every row. A `#define SHAPE_x N` in the candidate fixes that axis (`--all-axes` enumerates it).

- **`tools/lever_sweep.py <symbol> --proc N --oracle 'p1:wN=s,...' [--candidate F] [--web W] [--block B]`** turns a priced force into a source search: every catalogue lever (assigned/masked dead read, `|= 0` keep-alive, `x = (T) x`, narrower type, subscript mask/scale, `do {} while (0)` and empty `if (v) {}`, global re-read, `k = 0` between loops, split/merge locals, reorder, loop move, constant IV init) at every statement position on the lines of the named webs/blocks, inserted on the same physical line.
  Each cell compiles stock and instrumented with the build's own recipe; size moves over `--max-size-delta` are dropped before scoring, inert cells cost one compile. It ranks by aligned residual with an `oracle` column: whether the UNFORCED records now show the forced state, matching webs by expression and line overlap because numbers move (`=F`: bytes equal the forced object).
  First run matched func_80009414 (368 cells, 22 s): `if (vector) {}` after `count = 0;` reproduced `p1:w387=s` byte for byte. `sem check` marks a lever that can change behaviour; read it before adopting. With no `--oracle`/`--bias` it ranks cells by masked words, aligned residual and size delta (`dbase` column) with the oracle column `-`. Exit is 1 when no cell is exact (scripts rely on it); `--no-fail` makes a completed sweep with no exact cell exit 0, and either way a `no exact cell` line says the sweep finished.
  With the v3 farm (uopt-v3/ugen-v3/as1-v3 in `~/Desktop/dev/ido-instrumented`, 2026-10-21) `--oracle` also takes the verdict forces `p1:wN=y|y<save>|n` and the `.K` pricing qualifier on any force (`p1:w851.2=y`: the piece split() left under web 851, read as its K-th decision row), and `--weight 'p1:wN[.K]:bbB=+k'` / `--grow 'p1:wN=seed|-bbA-bbB'` set `CDX_WEIGHT` / `CDX_GROW` on the forced base. Acceptance reads the always-printed `force_verdict` / `force_weight` / `force_grow` records (a `declined=no-regs` verdict refuses); the state to reproduce is the colour the forced base then took (`=y` -> that `cK`, `=n` -> memory, a weight or grow force -> whatever web N decided), matched in each cell by expression and line overlap as before.
- **`tools/lever_sweep.py <symbol> --source-levers [--case 0x22 ...] [--diag 'decl:NAME=TYPE'|@FILE] [--pairs N] [--greedy --rounds N] [--emit OUT.c] [--json P]`** is the catalogue's source-lever mode (no `--proc`, stock compiles only, 2026-10-21): the five levers that moved func_800517E0 that day -- `literal_type` (N/NU, `M`/`~M`/`-N` bit-identical spellings, only at `==`/`!=`/`&`/`|`/`^`/`&=`/`|=`/`^=`, case labels and shift counts, never against a float operand), `carrier_rename` (a case-scoped rename to another declared local, accepted only when def-before-use holds on the renamed program: the carrier is written before read in the region and neither name is read unwritten on any exit, the loop back edge and nested switches included), the dependence-checked `reorder`, `mask_shift` (`x = (E) & M; f(x)` <-> `x = E; f(x & M)`, likewise `<< k`, plus a byte/halfword mask introduced or dropped when the callee's prototype narrows to it) and `read_order` (permutations of a run of adjacent stream reads). Every cell carries `sem` = `safe`, `check:<reason>` or `diag`; `--pairs` adds same-handler combinations. `--diag` pins a NON-adoptable base (the s8 `signedValue` that puts 0x60 at size 0) and measures every cell on both; the table prints both columns and ranks on the diag one whenever the adoptable base is off size. `--greedy` adopts the best *safe* improving cell, re-enumerates and repeats; `--emit` writes the frozen adoptable TU and a function-local `.diff`. 230 cells with both bases take about a minute at `--jobs 3`.
- **`tools/shape_freeze.py <cand.c> [--cell 'a=1,b=0'] -o out.c`** resolves `SHAPE_` axes (pinned by `#define SHAPE_x N` or `--cell`) into plain C with its own evaluator, passes `#ifdef NON_MATCHING` through, and expands single-identifier carrier macros (`#define T45 timer`; `#define X X` guards and `--keep-macro` names stay). `shape_product.py --emit-best OUT.c` writes its best cell through it. Freeze a lane's candidate before a def-before-use check or a diff: the axes hide the real locals.

- **`tools/stream_surgery.py <symbol> --edit DIFF|--script PY [--enumerate A-B,C-D]`** edits the function's `cc -S` listing, reassembles it with the C compile's own `as0`/`as1` flags (never the driver's `.s` path, whose `-noglobal` renames registers) and prints masked and aligned buckets (with any `CDX_*`/`DKWB_CUT_*` set, or `--instrumented`, the listing and the control object come from the instrumented compiler, so a biased or cut-forced listing round-trips); a CONTROL line proves the untouched round trip equals the configured object. `--dump` numbers the lines; `--enumerate` scores every ordering of the named line ranges.
  It answers "if ugen had emitted this stream, would as1 give the target?" with a known destination. Validated on o020 F000038C: a copy-back `move` after the size copy takes 10 to 4, naming 0.
- **Instrumented scoring of `DKWB_SUBST_*`/`DKWB_CUT_*`/`CDX_*`:** `fast_score.py` and `shape_product.py` (and `stream_surgery.py`) compile with `~/Desktop/dev/ido-instrumented/cc` whenever any such variable is set or `--instrumented` is given, so `DKWB_SUBST_KEEP=<lines> tools/fast_score.py <sym> <cand.c>` prices a kept substitution directly (func_80054B3C: 344 unforced, 349 with `DKWB_SUBST_KEEP=2658`).
- **`tools/cut_log.py <log> [--source F] [--proc NAME] [--range LO-HI --lines A,B]`** folds a `DKWB_CUT_OUT` log (tens of thousands of records per TU, appended by every compile: `rm` it first) into one row per source line: procedure, line, statement counter and the counter the cut test saw (`pre`, natural cut is `pre >= lim`), whether a block was closed there and by which `AG` site, and whether `DKWB_CUT_RANGE/LINES` forced it. The override itself is not logged, so `forced` is computed from the range you give (or the environment).
- **`tools/subst_report.py <symbol> [--source F] [--keep LINES]`** runs the `DKWB_SUBST_TRACE` instrumented compile (uopt's forward substitution and copy propagation) and prints LOCAL/GLOBAL/STORE decisions grouped by variable with use/def source lines, the reason and every reaching definition's verdict; a local keeps its stack home only if its STORE is kept. `--keep` sets `DKWB_SUBST_KEEP` (changes code; price it with `fast_score.py`). On func_80054B3C `twoZ1` (M-76) is substituted at L2665/L2671 and its store deleted; on o020 F000038C `size` is `kept treekilled` at L170/L172.
- **`tools/keep_search.py <symbol> --candidate F --def LINE[,LINE] [--want kept] [--also-oracle 'p1:wN=s,...' --proc N] [--known EXPR] [--classes a,b] [--jobs 3] [--json P]`** turns a `DKWB_SUBST_KEEP` counterfactual into a source search. For each chosen definition it prints the trace's whole picture (variable id, RHS operands/ILOD/operator, every read it reaches with the LOCAL or GLOBAL verdict, this definition's candidate entry, intervening calls and the operator the read feeds, and the STORE row that says KEPT or forwarded), then generates one same-line variant per KEEP-predicate class (`addr_taken` diag, `operand_redef`/`operand_cast`, `dead_carrier` in both the local and the shard's early-snapshot form, `zero_after`, `rhs_ilod`, `cast_def`, `hoist`/`sink`, `known_region`/`multi_def` on `--known` or auto-detected `v == LIT` facts, `dup_in_arms`), measures each with the stock compiler (masked, aligned buckets, size) and the subst trace (is the definition KEPT now?), optionally checks a `CDX_FORCE` oracle through `lever_sweep`'s reader (the forced base carries `DKWB_SUBST_KEEP` of the chosen lines so the webs exist), ranks goal state first and bytes second, and composes pairs (and the all-definition product) of single-definition winners. On func_80054B3C's R4 cell (z1/z2/x1/twoZ1 reused for 4A/B^2/2A/-B) z1 and twoZ1 are kept natively; z2 and x1 reach KEPT only through `addr_taken` (diag), `known_region` (a real branch) and `zero_after` (safe, but 366 words at -12 when paired), which is the measured shape of the D1 wall.
- **`tools/block_probe.py <symbol> --candidate F --proc N --owner NAME[,NAME] [--blocks 0,4,8,...] [--maker if0|dowhile|while0] [--from LINE] [--json P]`** measures the callee-saved threshold (N/4, L171) directly: it appends empty blocks (`if (0) { }` by default; an unused label adds none) to the first k statement lines, compiles each cell stock and with `CDX_WEBREPORT`, and prints N, N/4, bytes and every phase-1 row of the named owners found by expression (web numbers renumber). The empty blocks are not inert in the allocation, so the bytes are a reading aid. On func_80054B3C's safe R4 cell: x1 (totalsave 9) splits at N=36 and z2 (13) at N=53, exactly N/4; the split remainder of z2 is then coloured c27 (its caller-saved option costs 2) while x1's pieces all reach memory at N=53, and the bytes move away from the target (326/-4 at +4 blocks, 375/+32 at +24).
- **`tools/slot_trace.py <symbol> [--proc N] [--source F] [--candidates] [--raw]`** compiles with `~/Desktop/dev/ido-slottrace/cc` and `DKWB_UOPT_SLOT_TRACE` (stderr only, no file path), resolves the procedure from the object, and prints each stack-slot request in uopt's order with its path, owner, size, index and reserve, the slot chosen (new or reuse, offset, frame before and after) and the candidate count; `--candidates` adds the rejected ones. `--instrumented` (implied by any `CDX_*`/`DKWB_*` variable) compiles with the shared instrumented toolchain instead, whose uopt carries the same `DKWB-SLOT` rows, and passes the forces through, so a forced state's slot requests can be read (the slot-trace toolchain ignores forces silently).
- **`tools/merge_locals.py <symbol> [--source F] [--target-frame N]`** merges every same-typed local pair (rename, drop the declarator), classes each cell inert / frame-only (identical outside `N($sp)` and the frame) / code-changing, applies the frame-only ones greedily and reports the frame delta; code-changing cells rank by aligned residual. `lever_sweep.py --levers merge_pairs` uses the same renaming. On func_8001291C's 293 body it reaches the target frame 0x288 with eight neutral merges.

- **`tools/behaviour_check.py CAND.c --driver D.c --reference SRC.c`** is the semantic gate: exit 0 same behaviour, 1 different (a candidate that crashes or hangs where the reference runs counts as different), 2 a build failure or a failing reference. It compiles both sides for the host through LLVM IR with the o32 type widths (`tools/behaviour_drivers/host/PR/ultratypes.h`), `-fwrapv -ffp-contract=off`, `#pragma weak` aliases dropped and K&R narrow parameters made explicit, and on a difference re-runs the first differing scenario verbosely and prints the lines that differ. A driver that does `#include BEHAVIOUR_TU` sees the TU's own types; `#define BEHAVIOUR_AUTO_STUBS` (or `--auto-stubs`) generates every external nothing defines -- each callee a stand-in recording its arguments after the prototype's conversions and returning a deterministic value, each call through an unprototyped declaration (TrapDanglingJump) recorded with its own argument count, each global a definition seeded from its name with pointers NULL; `#define BEHAVIOUR_BIG_ENDIAN` byte-swaps every wide load, store and initializer in the IR so `*((u8 *) p + 5)` reads what the N64 reads (on a little-endian host it and `*(u16 *) (p + 4) & 0xFF` disagree, and a sweep trading one for the other would be misjudged). The runtime (`behaviour_rt.[ch]`) gives drivers a fixed-address arena, `bh_reset()`, a CPU-time watchdog for code that may spin, and digests that print pointers as region+offset. `--coverage SYMBOL` lists the lines and branch outcomes a driver never reaches. Drivers: `anim_interpreter.c` (func_800517E0: every opcode at 64 edge variants -- each field meets 0x00/0x7F/0x80/0xFF with every path state -- plus dense small-value, default-entry, gate, rewind and chain scenarios; every branch outcome taken; func_8005AD64's clamps modelled, so the `s8 signedValue` carrier is rejected) and `anim_collision.c` (func_80054B3C: flags, touch, tangent and root boundaries one ulp either side, integer sweeps, random, near-equal steps and specials, exact bits; every branch outcome but one that monotonic rounding makes unreachable). Outputs are cached under `build/behaviour-cache/` (`--no-cache`). It is a filter on the driver's inputs, not a proof.

### The insertion-pair reader, for any function whose size is off

`tools/insertion_pairs.py <symbol>` is the instrument for a size-mismatch
function, and the one to run **before** any colour or draw work on it. Every
other instrument here works at size delta 0; they move a register, never an
instruction. This one answers the question a nonzero delta actually asks:
which word is extra or missing, and which construct of our source emitted it.
`--object` of a scratch candidate needs `--source <its C file>`: the traced compile then runs on the candidate, so the identity gate compares like with like (without it the gate fails and the trace is discarded; the message says so).

What it measures, all from one alignment (the same edit script
`residual_map.py` reads, so its offsets agree with that tool's by construction):

- **Pairs.** A pair opens at the first one-sided word and closes where the two
  streams are index-aligned again; one that never closes runs to the end. Two
  shifts that touch are two pairs.
- **Shadow**, per pair: positional masked words inside it less the aligned
  disagreement inside it. `aligned residual after shadow` is the positional
  count less every pair's shadow, which is exactly align_symbol's aligned
  disagreement. **That is the number to rank a size-mismatch function by**, not
  the masked count (L155). It also prints how much of that residual is
  register naming *inside* a pair -- the rows a free list rotated by the
  one-sided word would produce. Read that as an upper bound on what fixing the
  word could take with it, not as a measurement of it.
- **Class** of each one-sided word from its encoding (move, stack-load,
  stack-store, load, store, alu, const, branch, call, frame, delay-nop, nop).
- **Owner**: the source line from the candidate object's own `.mdebug` line
  table, and the ugen handler that emitted a word of that family on that line
  (`iloadistore` = ILOD/ISTR, `loadstore` = LOD/STR, `move_to_dest` = a copy,
  `jump` = FJP/TJP, `gen_reg_save_restore` = a callee save), read from the
  `DKWB_UGEN_TRACE` call stack. It compiles the trace itself and identity-gates
  it per function. Every owner states its **basis**: `line`, `prologue`,
  `nearest` (within three lines, because as1 schedules across statements),
  `as1` for a nop, or `neighbour` for a target-only word placed only by the
  line beside it -- the weakest. A word nothing owns says `unowned`.
- A **label** per pair from a fixed rule (`pair_label` states it): hoist,
  unrolled-loop, extra-ILOD, extra-ISTR, missing-CSE, split-not-copy,
  spill/reload, callee-save, control-flow, delay-slot, other, unowned.

What it cannot do. It reads **our** compile only: the target has no trace and
no line table, so a target-only word is owned by what our code does beside it.
The label names the one-sided word's class and owner, **not the edit that
removes it**. Measured: `func_800084C4` reads one extra ALU word on a line that
spells one subexpression twice, labelled missing-CSE; binding that
subexpression to a temporary left the object byte-identical, because uopt had
already shared it. The label tells you which word and which line; finding the
spelling is still a source edit judged by `draw_census.py --compare` and the
reader run again. It does not see uopt's decisions (a CSE, a hoist, an unroll)
except through the word they leave behind. `-g3` is not used for lines: it
changes the size of 30 of the 65 `objects.c` functions.

When to run it: first, on any function with `size_delta != 0`, and again after
every edit that moves a one-sided word. It refuses delta 0 (use
`residual_map.py`) and refuses a force or trace environment without
`--object`; score a forced object with `--object` and its own log with
`--trace`. `gmake small-delta-census` runs it over every |delta| <= 12 row
and writes `docs/small-delta-census.md`, sorted by aligned residual after
shadow -- the dispatch order for Track B.

### Workflow instruments (2026-10-21)

- **Permuter scratch fidelity.** `tools/permute.sh <fn>` now compiles the
  imported scratch once and compares the function's `.text` words and
  relocation records with the same function compiled from the tree's own
  configured recipe (`tools/scratch_fidelity.py check`), printing
  `SCRATCH FIDELITY: identical` or `N words off at +0x..`, and refuses to
  search an unfaithful scratch unless given `--allow-unfaithful`
  (`--fidelity-only` imports and gates without searching). The import runs
  through `scratch_fidelity.py import`, which restores what the importer
  drops: a block-scope prototype inside a stripped function stays in force
  for the rest of an IDO TU, so it is re-applied at file scope, and a K&R
  identifier list on a stripped declaration is dropped (cfe Warning 731).
  `permute_batch.py`'s grouped importer applies the same restoration. This
  was the func_800517E0 false ceiling: anim.c declares
  `void func_8005055C(u8 pathIndex);` inside func_800511C4, the importer lost
  it, and the scratch was one instruction short; it is now identical.
- **`tools/permute_transplant.py <sym> <output-dir|source.c> <tu.c> -o out.c`**
  splices a permuter winner's function into a copy of the TU (the definition
  inside `#ifdef NON_MATCHING` when there are two) and prints
  `fast_score.py --aligned` beside the permuter's `score.txt`. Lines the
  permuter changed outside the function are listed, because they are not
  carried over and the tree score is measured without them.
- **`tools/lane_combine.py <base.c> --lane NAME=cand.c ... -o product.c`**
  turns each lane's hunks against the shared base into a `SHAPE_<NAME>` axis
  (`--per-hunk`: `SHAPE_<NAME>_<k>`), ready for `shape_product.py`. A hunk is
  widened until it holds whole `#if ... #endif` chains on both sides, so a lane
  that froze an axis does not break the product's nesting. Overlapping lanes
  are reported with their base line ranges and joined into one
  `#if/#elif/#else` chain (the earlier `--lane` wins where both are on;
  `--strict` refuses). `--rebase newbase.c` carries every hunk onto a newer
  base where the lines it touched are unchanged, and names the ones the new
  base changed or already contains. `--function SYM` keeps that function's
  hunks only. Checked on two of the 2026-10-21 func_800517E0 lanes (copyfold,
  diagE over naming best4): the four cells reproduce each lane's own residual
  (102, 118) and the base's (122).
- **`tools/microlab.py --template T.c --vars spec.json --flags-from <tracked TU>`**
  writes one probe TU per variant (`{{NAME}}` placeholders; the spec is
  `{"vars": {NAME: [values]}}` for a product or `{"variants": [...]}`) under
  `build/microlab/`, compiles each with that TU's configured recipe (never a
  typed cc line; `--instrumented` or any `CDX_*`/`DKWB_*` variable switches
  driver as fast_score does), and prints per function the instruction count,
  registers named and opcode counts, and which counts moved against variant 0.
  `--listing` adds the probe's disassembly, `--function` narrows it.
- **`finalize_plateau.py --record-only --allow-dirty PATH...`** refreshes the
  shard header and the source marker without committing while the named dirt
  (exact paths, `dir/` prefixes or globs: the owner's `docs/history/NEXT_CAMPAIGN.md`,
  untracked `slotprobe3.*`) sits in the tree. Dirt nobody named still refuses
  before anything is written, and the plain refusal now says which flags to use.
- **`tools/gates.sh`** retries `check-promotion-proofs` once when it stops on
  "proof inputs changed during census" and says why: a source changed
  mid-census, so stop the lanes compiling in this tree and rerun. When
  `check-objdiff-config` fails it names every split file the linker script
  never places (`tools/objdiff_config.py --orphans`; `--check` names them too)
  with the fix: delete the leftover extract, never regenerate `objdiff.json`
  around it. The 2026-10-21 case was a stale
  `assets/overlays/o064/overlay_064_data_rodata.bin`.
- **`tools/hasm_audit.py [--json] [--check [--strict]]`** re-derives the proof
  behind every routine `verified_asm.us.txt` credits, reading neither the yaml
  notes nor `symbol_addrs` comments. Coverage: the routines are enumerated with
  `progress.py`'s own functions (107 asserted), each must link from a `.s.o`,
  and nothing under `src/` may define it or name it in a GLOBAL_ASM pragma.
  Identity: each subsegment's run, then each routine, is searched in every
  object of the farm `tools/reference-builds.lock` pins (each title's digest
  is checked), with only the reference's own relocated fields masked, and the
  matching object is classed hand-written source / the reference's `hasm` /
  GLOBAL_ASM (asm-processor's `.NON_MATCHING` twin, or the pinned C source) /
  extracted / compiled C, which refutes. Mechanisms: per-routine detectors
  (odd single FP, trapping add/sub, non-argument registers read on entry,
  callee-saved writes with no save, computed jumps into own code, frame
  shapes, COP0/system, reserved registers, foreign control transfers,
  secondary entries) that also run over every C-matched resident function as
  a negative control; a label that fires there carries no verdict. IDO does,
  measurably, schedule a load before the frame, use `ra` as scratch and then
  save it in a leaf, save callee FP by word at -mips1, and leave dead code
  behind a branch-likely. A routine with neither is accepted only as an
  instruction-deleted copy of a reference routine or as a private helper all
  of whose references (resident code and data, the overlay export table, raw
  overlay constants) lie in one parent. A ledger comment `# routine class N:
  <subsegment> <routine>... -- why` files routines apart from their
  subsegment (main/math_util's two non-JFG routines), and a class-1 run may
  be several runs of one object in its order around those and zero padding.
  `--baseline` also scans every farm function identified as IDO-compiled C
  (corpus sizes in `docs/VERIFIED_ASSEMBLY.md` §8, regenerated by
  `--write-doc`) and refuses any label that fires there; it
  caught two detector bugs on its first run, so run it after touching a
  detector. Offsets and labels only; ~3 s (~7 s with `--baseline`) with a
  build and the farm. `--check` fails on an unsupported or refuted routine
  or a coverage failure; `--strict` also on a ledger-class mismatch.
- **`gmake check-runlink-tables`** (`tools/runlink_pack.py`, docs/overlays.md
  §5.3.1) rebuilds every overlay module's relocation tables, the ORT and the
  main table from the objects, compiled raw into `build/runlink_raw/` by their
  exact recipes. It then fails on any difference from the shipped tables that
  `config/runlink-residuals.us.json` does not list. This is the only check that
  sees a **wrong target behind matching bytes**: a `SYMBOL` call stores 0
  whatever it names, so 128 calls and 46 data references name the wrong thing
  today and `verify` passes. `tools/runlink_pack.py compare -v` prints each one
  as expected vs got, by name. Run it after renaming or retyping anything an
  overlay references, and after any overlay data or ordering change.
  - **A fix also fails the gate.** A residual that has gone is a stale
    manifest entry. Run `gmake runlink-residuals` and commit the shorter
    manifest, never a longer one.
  - **Placeholder names are borrowed, not checked.** A placeholder (`D_xxxx`,
    a `*Reloc` that is not the surface's `<name>_oNNNReloc` or
    `<generated>Reloc`) takes its identity from the shipped record and is
    listed by module and symbol. Replacing it with a real name moves it from
    borrowed to checked, and a wrong real name then shows up as a `callee` or
    `data-ref` difference.
  - **Renaming an exported function** changes `config/runlink-ort.us.txt`:
    run `gmake runlink-ort`.
- **Reading aids.** `fast_score.py <sym> <cand.c> --diff --window A-B` (hex
  function offsets) prints every row of that range, `*` on the differing ones,
  so one handler reads whole instead of as scattered differing words.
  `tools/product_group.py <product.json> --group AXIS[,AXIS]` reads a
  `shape_product.py --json` file (no compile) and prints the best cell per
  setting of the named axes, with the other axes' settings that achieved it;
  a group whose best is worse than another group's best is a closed setting
  for those axes.

## Traps that have each cost a lane real time

1. **Never read target words from splat's `.s` annotation** — that is the ROM's
   *linked* word. Assemble the listing and read the object.
2. **Check size delta before word count.** A stale object reads as a plausible
   coherent residual.
3. **A forced-colour receipt is numbered against its own compilation.**
   Re-derive any web number yourself and cite what you derived it from.
4. **`wb_compare.sh --summary-json` refuses whenever a linked
   `build/mickey.us.elf` exists** and blames your candidate. It is lying. Score
   before a full build.
5. **A lower positional count is not automatically closer once the schedule
   moves.** One candidate scored 37 against 39 while emitting five loads where
   the target emits three and filling both multiply-hazard `nop` slots the
   target leaves open. Count instructions too.
6. **The fast direct-compile loop needs the TU's own per-file flags.** Three TUs
   here carry overrides; a missing `-Wab,-r4300_mul` changes multiply expansion
   so the symbol scores as a *size* mismatch against a target it matches in
   shape. Check your harness's base score equals `score_symbol.py` once per TU.
7. **A harness that re-prints the source destroys physical-line levers.** Same
   check catches it.
8. **A carrier sweep ranked by score will offer a semantically wrong candidate
   that scores better.** One offered a loop's index carried by the x cursor
   inside that same loop, five words better than the correct answer; it would
   have compiled and verified against nothing. Require the candidate name to be
   absent from the region's text, then read the winner against the whole
   enclosing scope.
9. **A same-module call can still be a `SYMBOL` relocation record.** A function
   can score 0 masked words and still fail `verify` by exactly two, and
   `reloc_surface.py` says nothing. See `CLAUDE.md`.
10. **A per-file flag override is a falsifiable claim.** If the target holds an
    instruction the compiler cannot emit at that level — a branch-likely, or a
    rounding-mode float conversion — the override is refuted whatever it scored.
    `tools/check_isa_overrides.py` enforces this.
11. **Link failure on arrival:** a clean tree links in one pass, so a lane on
    a current base should not see one. If it does, run `gmake overlay-syms`,
    then build, and report it: the committed surface was stale. Never commit
    a diff turning a `<sym>_oNNNReloc` back into a bare `<sym>`.
12. **Give yourself a private scratch subdirectory, outside the tree.** The
    session scratchpad is shared and two lanes have overwritten each other's
    files. Note that `mickey-lane-<name>` is a **symlink** to
    `mickey-lane-<name>.noindex`, so a directory you create as a "sibling" at
    `.../mickey-lane-<name>/foo` lands *inside the repository*.
13. **A debug dump's contents are evidence about the dump, not about the
    decision.** Two halves of one closure fell to this in one session. An
    `available` mask is written *after* the choice, recording what stays
    consistent with it — the colours it clears were mostly outbid, not
    forbidden, and the same build's cost list showed ten of them on offer at
    4.0 each. An empty `colorcand` bitset likewise does not mean globalcolor
    was idle; the instrumented records showed it colouring six webs. **Read the
    cost list and the decision records.** A pass is idle when its *records* are
    empty.
14. **Never pipe a gate's output.** `gmake check-docs 2>&1 | tail -3; echo
    "exit=$?"` reports *tail's* status, always 0, so a failing gate reads as a
    pass. Three times here, twice landing a commit on a red gate. Run
    `tools/gates.sh` (add `--staged` before a commit, `--promotion` after one),
    which keeps status and output apart and names every failure in a verdict.

15. **Never kill by pattern.** `pkill -f "tools/gates.sh --staged"` matches
    every lane's gate run, not yours; one lane's cleanup killed other lanes'
    verifies mid-run (exit 144). Kill the process id you started.
16. **Never chain a commit onto a gate run.** `gates.sh --staged; git commit`
    commits whatever the gates said, and one commit landed on a test that
    had timed out under load. Write
    `if tools/gates.sh --staged; then git commit ...; fi`.

### 2026-10-07 wave: three process traps

17. **A lane's own follow-up commit can revert its matched source.**
    overlay17CreateChain's 3-word body (source then destination inside the
    material arm, else arm storing the template directly, red mask
    dropped) was lost when an integration merge kept the older source and
    scored 24 masked again. `ec86246a2` restored it to 3. After any merge
    that touches a function you matched, re-score it with
    `tools/score_symbol.py` before believing the shard's number.
18. **A stale per-file override hides words that are not the function's.**
    o020 F000038C carried an inherited `-O2 -g3` override; dropping it
    moved the function from 68 to 44 masked, 24 words that no source edit
    had been able to touch. Item 11 of the shape checklist is therefore a
    first step, not an optional one: strip every per-file `CFLAGS`
    override on the TU and re-score before the first source cycle.
19. **Two lanes editing the same yaml comment count merged to a stale
    number.** Both lanes changed a count in a comment of the same yaml;
    after the merge the figure no longer matched the tree. The count is
    derived, so recompute it from the tree after the merge and let
    `gmake check-docs` confirm it, rather than resolving the hunk by eye.

## Rules, non-negotiable

- NEVER pass `--no-verify`. NEVER lower a check threshold. NEVER edit
  `config/lane-reopen-authorizations.us.json` — repinning is a coordinator
  action; if a stale pin blocks you, say so and stop.
- Nothing ROM-derived is ever committed: no assembly, no instruction text, no
  hexdumps, no machine-word arrays, no base64 of ROM bytes. `uoptlist` and
  compiler scratch are never committed.
- No absolute workstation paths in tracked files.
- **Bank with `tools/bank.py`, not by hand.** `.venv/bin/python tools/bank.py
  <symbol> [--note FILE] [--summary TEXT] [--commit] [--trailer T]` does the
  whole sequence in the order that works: it re-measures the symbol
  (`score_symbol`'s masked count, frame and relocations, and `align_symbol`'s
  four aligned buckets, the honest numbers at a nonzero size delta), writes the
  shard header and in-source marker from that measurement (never from you),
  appends your dated `--note` section (first line `#### YYYY-MM-DD, lane ...`,
  no `|`; a re-run replaces the same heading, so it is idempotent), regenerates
  the ranking with the measuring form then `--write-doc`, runs
  `check_shard_metrics.py` and `plateau_handoff_audit.py --check`, and with
  `--commit` stages exactly what it wrote, runs `tools/gates.sh --staged` and
  commits only on exit 0, ending with `--trailer` or `MICKEY_COMMIT_TRAILER`
  (use `--also PATH` to include other files in the commit). On a match, remove
  the guard first, then `bank.py <symbol> --match`: it refuses while the
  function is still queued or ranked and writes the "Matched." header form.
  A mid-file PLATEAU block is replaced in place. `bank.py` refuses before measuring or writing when `--summary` exceeds 160 characters or holds `|`, or when the summary or note holds a `|` or a hex-looking token such as `bb51` (the clean-room BARE_HEX_WORD rule); the message names the rule. `finalize_plateau.py` remains
  for the low-level case where you already hold the numbers.
- A handoff shard is a strict grammar: the metric header must be source, score,
  frame, relocations, first mismatch, then an optional summary, each on its own
  line, and `|` is forbidden anywhere in the block — write measurements as prose
  or indented lists, never a markdown table.
- Before EVERY commit: `gmake verify` (must print the expected SHA1),
  `gmake cleanroom`, `gmake check-docs`. **Read the exit status, not the last
  lines of output** — filtering a gate until it looks clean is how a red gate
  gets committed.
- On a resident match: remove that function's `#ifdef NON_MATCHING` guard,
  `gmake extract`, rebuild, `gmake verify`, `gmake scoreboard`, and commit that
  function alone with a short comment at the point of use saying which edits got
  it there. On an overlay match follow the promotion sequence in `CLAUDE.md`,
  then `check-overlay-syms` and `promotion-proof`.
- Do not refresh `docs/nm-ranking.md` unless `check-docs` fails without it; the
  coordinator regenerates it. **A promotion is exactly that case**: matching a
  function retires its ranking row, so `check-docs` fails until the file is
  regenerated, and the lane that promoted it regenerates it. Two lanes read the
  sentence above as a blanket prohibition and handed back a tree that would not
  integrate; a third was told by its dispatch to regenerate unconditionally,
  which is the opposite error. Regenerate when, and only when, `check-docs`
  fails without it.
- **Regenerating means measuring.** `tools/nm_ranking.py` with no mode flag
  compiles and re-measures; `--write-doc` is documentation mode and does not
  compile, so it rewrites the Markdown from whatever the JSON already holds.
  Run the measuring form first, then `--write-doc`. Against a stale row,
  `--write-doc` alone is a no-op that looks like a success.
- **Your shard header is a claim, and it is checked.** `- score:` and
  `- first mismatch:` must agree with what the function measures when you hand
  back; `python3 tools/check_shard_metrics.py` compares every header against
  the ranking. `plateau_handoff_audit.py` does *not* catch this -- it compares
  a shard to its in-source marker, and `finalize_plateau.py` writes both
  together, so a drifted pair agrees with itself and reports `current`. On a
  match, say so in the header: a matched function leaves the ranking entirely
  and its shard stops being compared to anything, so a stale header there
  advertises an open residual forever. Sixteen shards were in that state on
  2026-09-16, one of them matched the same day.

## When your lane is merged

The coordinator removes integrated lane worktrees with
`tools/reclaim_worktrees.py --apply`, which keeps every branch and only deletes
checkouts that are not running, have nothing uncommitted, and carry no commit
missing from the integration branch. Each lane's `build/` tree is hundreds of
megabytes and the fleet does not shrink on its own -- one sweep reclaimed 31 GB
across 106 worktrees.

So **commit everything you want kept.** A worktree that reports clean is a
worktree whose findings live only in your report, and a report is not the tree.

## Reporting

Pair every claim with its measurement. Give the aligner's four buckets before
and after anything you adopt, not just the positional count. State explicitly
whether `gmake verify` ran on each claimed match.

For anything you do not close, leave an updated handoff naming the decision
variable you reached, the record that blocks it, and the axes your lattice
actually covered. A precise negative is a real result — several have been worth
more than a match, because the next lane inherits whichever you wrote down.

Where a prior closure turns out to be wrong, say so with the measurement that
breaks it. That is the most valuable thing you can report.
