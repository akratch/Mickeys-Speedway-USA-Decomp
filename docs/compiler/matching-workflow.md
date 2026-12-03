# Matching workflow

This document is the practical companion to the compiler reference: the order in
which to work on a function that does not yet match, how to read a residual and
pick the document that explains it, which instruments exist, and the
measurement mistakes that cost the most time. It assumes the build and proof
commands in the [contribution guide](../CONTRIBUTING.md) and the
[tools](../tools.md) list.

## Order of work

1. Prove the boundary, ABI, translation unit, configured flags and relocation
   surface, and record the untouched baseline score.
2. Settle the flags before any source change. Remove inherited per-file
   overrides and re-score the object
   ([flags](flags-and-phases.md#overrides-are-claims-about-the-target)), and
   check the target for flag signatures such as multiply `nop`s.
3. Decode the relocation table for the function. `tools/overlay_tables.py --json`
   shows which stored addends are one object and which call words are one
   callee; a draft that splits one global across several names, or calls one
   callee under two names, has webs the target lacks
   ([names and objects](literals-and-data.md#names-and-objects)).
4. Look for a sibling or donor first. A matched function of the same shape in
   this tree, or a function in a permitted reference decompilation, is usually
   faster than reconstruction. See the
   [donor-first workflow](../CONTRIBUTING.md#overlay-donor-first-workflow) and
   [reference builds](../references.md).
5. Write the function as its author plausibly did: indexed subscripts rather
   than walking pointers, plain counted loops, one packet macro per
   display-list command, no carrier locals for values the target re-reads. Then
   classify the first mismatch (below).
6. Apply one lever that matches the diagnosis, and re-measure. Edits compose:
   two edits that each regress alone can be exact together (L88). When an
   edit changes the shape of the code, every earlier statement-order result on
   that function is void and must be measured again (L146).
7. Rebuild through the project pipeline. A scratch or permuter zero is a
   hypothesis; only exact owned bytes, relocations, linked placement and the ROM
   comparison establish a match (`gmake promotion-proof SYMBOL=<symbol>`).

## Classifying a register residual

| What the comparison shows | Where it is decided | Read |
|---|---|---|
| Only stack displacements differ | declaration list and spill pool | [stack frames](stack-frames.md) |
| `t` names shifted by a constant from some point on | ugen ring phase | [temporaries](temporaries.md#the-integer-temporary-ring) |
| `f4` to `f10` differ, pool registers agree | ugen floating queue | [temporaries](temporaries.md#the-floating-point-temporary-queue) |
| One web one caller-saved colour too low | interference, not priority | [register allocation](register-allocation.md#making-a-lower-colour-unavailable) |
| The contested web's record says `split` | no colour to move | [register allocation](register-allocation.md#colour-split-or-no-colour) |
| Target has `v0`, candidate a different register, web spans a call result | span | [register allocation](register-allocation.md#forbidden-colours) |
| Two unrelated saved values appear swapped | a live-range split earlier | [register allocation](register-allocation.md#live-range-splits-that-look-like-swaps) |
| Same ring order, different sites drawing | ring temporary against pool colour at one site | [temporaries](temporaries.md#ring-phase-and-pool-colours-together) |
| Same instructions, different order | as1 | [scheduling](scheduling.md) |
| Wrong delay-slot fill | as1 | [delay slots](scheduling.md#delay-slots) |
| Correct values, wrong operand order | operand weight | [temporaries](temporaries.md#evaluation-order-and-operand-order) |

Further distinctions:

- Scalar mismatch counts can hide two independent changes. After each coherent
  edit, compare register classes and the first divergence. A compensating form
  that helped alone can become harmful once another edit changes the same
  phase.
- A swap cycle in a window's register substitutions does not prove a ring phase.
  A window can span several blocks and unrelated ranges, and a cycle can close
  without any register coming from the free list. Identify actual pool
  assignments and the first divergent draw before inferring a shared cause.
- Which registers a static profile says a procedure can colour is not which
  registers it did colour. Bind role evidence to the procedure being compared.
- A candidate one instruction short is not necessarily missing a source
  operation. It can be one web the target spills and the candidate keeps.

## Instruments

Compiler listings, all ROM-adjacent output that stays out of git:

| Command | Shows |
|---|---|
| `cc -S` | ugen's listing before scheduling, with temporaries assigned; the draw order |
| `cc -Wo,-zdbug:2` | uopt's pass listing (`uoptlist`) with the global-colouring section |
| `cc -Wa,-R` | as1's per-block dependence graph and selections |
| `cc -K` | the intermediate Ucode files, including cfe's temporaries |
| `tools/ido-phases.py` | per-phase options and a forced uopt stage |

`cc -S` ignores `-o` and writes the listing to the current directory under the
source's base name. Move it to a scratch directory at once; a stray `.s` in the
worktree is exactly what the [clean-room rules](../CLEANROOM.md) keep out of
commits.

`tools/wb_compare.sh <symbol>` compares a candidate with the target at word
level, and `--diagnose` names the likely mechanism.

### Instrumented compiler

The allocator rules in these documents were read from an instrumented build of
the static-recompiled IDO 5.3. It is not part of this repository and is not
needed to build. Its records are named here because the rules refer to them:

| Record or variable | Content |
|---|---|
| `p1dec`, `p2dec` | each web's decision in phase one or phase two: `color`, `split` or `no-color`, with `totalsave`, `nocs`, `bestcost` and `forbidden0` |
| `p1cost` | the colours offered to a web and their cost |
| `p1color` | the colour given, and whether a force applied |
| `CDX_PROC` | selects a procedure by ordinal |
| `CDX_DETAIL_WEB` | prints one web's type, front-end stack offset and interference list with each neighbour's colour |
| `CDX_FORCE` | forces a web to a colour or to split |
| `DKWB_UGEN_TRACE` | ugen's free-list events, such as `ALLOC_GP_RESULT` and `ALLOC_FP_RESULT`, stamped per source line |

A procedure's ordinal is its index in `.text` address order, counting from zero
over the compiled object's function symbols. Counting function definitions in
the source does not work: `GLOBAL_ASM` bodies are not procedures and multi-line
signatures are easy to miss.

`tools/wb_compare.sh` refuses to describe a build as stock while any `CDX_` or
`DKWB_` variable is exported. An instrumented compiler is trusted only after its
output with observation off and on matches the stock compiler's sections,
symbols and relocations for the same input. A forced or instrumented object is
never promotable.

Reading the records:

- A force must be confirmed accepted in its own `p1color` record. A record
  showing `forced=-2` never applied, and the unchanged object proves nothing
  (L101).
- A force declined with the wanted colour in `forbidden0` means the colour is
  blocked by real interference. No statement order, declaration order or
  spelling that leaves the interfering web in place can reach it; find that web
  in the `intf` rows. It can be a web that emits no instruction.
- The colours a web can be forced to are its own `p1cost` list, not its
  `available` mask, which records the state after the decision and
  under-reports (L157). Prefer a colour of the web's own kind: crossing between
  caller-saved and callee-saved rewrites the prologue and moves the size.
- An empty bitset in a dump does not mean a pass was idle; a pass is idle when
  its decision records are empty.
- A traced free request is not necessarily a queue change. ugen's free hooks
  run before the conditional mutation, a successful free can append without the
  separate add hook, and removal depends on membership. Replay only successful
  transitions.
- A diagnostic priority override names a web identifier that can recur for later
  split pieces; applying it repeatedly changes those pieces too.
- The instrumented compiler is a statically recompiled program. Restoring its
  guest memory at an internal label does not reproduce execution, because host
  variables, floating-point state and runtime globals are live as well. Forking
  at the native call site does, with inherited file descriptors and observer
  streams rebound.

### Sizing the allocator's share

Before opening an allocator search on a large function, size what colour can
reach. Sweep every web against every colour and the split path, keep the best
force, and repeat with it as a prefix until a round finds nothing. On three
large functions this greedy ceiling recovered about a sixth of the residual
each. The rest of a large residual is in source shape, not colour.

Force sets have structure:

- A positional score charges every word after an insertion or deletion to the
  window it falls in. No colour can move that shadow. Rank windows by aligned
  rows and read the candidate-only and target-only offsets first; they are
  source-shape questions (L155).
- A force's blast radius is the signed per-window change it causes. Forces with
  disjoint radii add; forces whose radii collide in several windows are rivals,
  and a radius that is a subset of another's competes for the same slot (L156).
  The window width decides the reading.
- Nominating a handful of webs and sweeping their subsets samples the space; it
  does not bound it. Probe every coloured web once and invert the result into a
  window-to-webs table (L158).
- The best force set is a packing over blast radii with at most one colour per
  web, not the top of the single-force ranking. A better single force can be a
  worse member of a set (L159).
- An exhaustive colour search that ends in a force scoring zero is the start of
  source work: ask which declaration stops the compiler from choosing that
  colour alone (L160).

## Measurement traps

- Read target words from the assembled object, not from splat's `.s`
  annotations, which show linked words.
- Check the size difference before the word count. A stale object reads as a
  plausible coherent residual.
- A forced-colour web number belongs to its own compilation. Re-derive any web
  number before reusing it.
- A lower positional count is not closer once the schedule moves. A candidate
  can score better while emitting extra loads and filling hazard slots the
  target leaves open. Count instructions too.
- A fast direct-compile loop must use the object's own per-file flags and keep
  physical source lines. A missing `-Wab,-r4300_mul` turns a shape match into a
  size mismatch, and a harness that re-prints the source destroys line levers.
  Confirm the loop's base score equals the project's once per object.
- A carrier search ranked by score will offer a semantically wrong candidate
  that scores better, such as a loop index carried by a cursor of the same loop.
  Require that a carrier is not live in the region, then read the result against
  the whole scope.
- A same-module call can still be a `SYMBOL` relocation record; see the
  [contribution guide](../CONTRIBUTING.md#promoting-an-overlay-function).
- An unpaired high/low pair in the assembled fallback is a permanent false
  residual. splat pairs a high and low half only when it sees both; when IDO
  hoists the high half above a branch, splat writes both as raw literals, the
  fallback carries no relocation there, and a correct candidate cannot agree in
  the raw fields. Suspect it when a fallback shows a bare high-half load of a
  plausible RAM address whose low half is across a branch. Score with every
  relocation resolved against the linked ELF's symbol addresses to remove it.
- When one part of a large function is a word long and the rest is being tuned,
  a deliberately wrong one-line change that restores that part's length makes
  positional counts meaningful for every other part. Record it as a diagnostic
  base and never adopt it.
- After a merge that touches a matched function, re-score it before trusting an
  earlier number.

## Inert source forms

A search result is a source-spelling probe, not a style authority. Some exact
functions keep a form that changes compiler input without changing behaviour,
such as an identity operation or an empty condition. Such a form is disclosed
in a comment at the point of use and listed in the
[source review queue](../cleanup-queue.md) until a natural spelling is found.
Never keep a change in behaviour because it scores better.

Do not call a residual unreachable until the correct ISA and flags, a faithful
scratch build, a bounded permuter run and the decision records have all been
checked. Apparent scheduler walls have repeatedly turned out to be wrong flags
or an unfaithful scratch build.

## Promotion checks

These complement the [overlay promotion sequence](../CONTRIBUTING.md#promoting-an-overlay-function).

- Preserve the physical line count of the translation unit. Removing a
  `#ifdef NON_MATCHING` guard deletes lines, and every function below then
  compiles at different source lines, which can change its schedule. Compile the
  whole translation unit before and after and compare every function's `.text`;
  exactly one should differ. Absorb the guard's lines into the comment that
  replaces it.
- A single-function overlay object usually needs its `.text` trimmed to the
  function size with `tools/trim_elf_section.py`.
- Compiler-emitted `.rodata` that already lives in the retained overlay data is
  externalized behind a digest; see
  [compiler-private data](literals-and-data.md#compiler-private-data-and-its-relocations).
- `config/overlay_storage_bindings.us.json` pins the SHA-256 of some owner
  sources, and `tools/reloc_surface.py` checks it. Update the pin in the same
  change as the source.
- Any edit to a `POSTPROCESS` rule makes `config/postprocess-audit.us.json`
  stale; refresh it with `tools/postprocess_audit.py --write`.
- Resident code calls an overlay function by its export name; see
  [the overlay format](../overlays.md).

The working records behind this workflow, including the per-function
investigations, are in `matching-complete:docs/LANE_BRIEF.md` and
`matching-complete:docs/matching-triage-handoffs/`.
