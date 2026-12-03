# IDO 5.3 compiler reference

These documents describe how IDO 5.3, as this project invokes it, turns C into
the code that shipped in *Mickey's Speedway USA*, and how a source shape decides
register allocation, instruction order, stack layout, data layout and literal
placement. They are for anyone matching or maintaining C in this repository, and
for other N64 projects that build with IDO. Each rule was established by an exact
result in this ROM or by a controlled compile with the project's pinned
toolchain.

## The pipeline

| Stage | Program | Decides |
|---|---|---|
| Front end | cfe | Ucode, operand order, declared-local frame layout, its own temporaries |
| Optimizer | uopt | forwarding, copy propagation, common subexpressions, loop transforms and unrolling, global register colouring, spill-temporary slots |
| Code generator | ugen | instruction selection, expression temporaries, load reuse, emission order, source-line records |
| Assembler | as1 | macro expansion, peephole deletion, list scheduling, delay slots |

asm-processor compiles each `#pragma GLOBAL_ASM` body separately and splices it
into the object, so a fallback body does not affect the C around it.

## Documents

| Document | Covers |
|---|---|
| [Matching workflow](matching-workflow.md) | Order of work, classifying a residual, instruments, measurement traps, promotion checks |
| [Flags and phases](flags-and-phases.md) | Configured invocations, per-phase control, `-Wab,-r4300_mul`, unroll overrides |
| [Optimizer transformations](optimizer.md) | Forwarding, dead-code timing, regions, block budget, code placement, loops and unrolling |
| [Register allocation](register-allocation.md) | Webs, numbering, colour tables, the save formula, colouring decisions, source levers |
| [Expression temporaries](temporaries.md) | The integer ring, draws, evaluation and operand order, the floating queue, narrowing |
| [Instruction order](scheduling.md) | Emission order, the list scheduler, line ties and barriers, memory disambiguation, delay slots, peephole passes |
| [Stack frames](stack-frames.md) | Frame layout, declared locals, the spill-temporary pool, frame equations |
| [Literals, addresses and data](literals-and-data.md) | Constant webs, float literals, global address materialization, data sections |
| [Types, prototypes and calls](types-and-calls.md) | Return types, argument passing, widths and signedness, bitfields, unions |
| [Initialized storage and compiler pools](ido-data-layout.md) | Section placement of const scalars, aggregates and strings; BSS order |
| [Buffer contracts and float diagnostics](ido-buffer-contracts.md) | Pointer and integer argument contracts, variadic tails, address representation |
| [Symbol metadata](ido-symbol-metadata.md) | Symbol sizes, assembler-created literals, text-replay symbol types |
| [Linker spans](ido-linker-spans.md) | Linker-boundary arithmetic and address reuse |
| [Optimized-debug control](stack-source-provenance.md) | Why `-g3` names cannot annotate a stock object |

## What every rule assumes

A rule here names a condition in the source and its effect on the output. It
does not license a change on its own. A change adopted in the tree must keep
behaviour, the ABI and storage identities, and must pass the exact proofs:
owned bytes, relocation identities, linked placement and the full ROM
([ADR 0001](../adr/0001-matching-standard.md), [ADR 0033](../adr/0033-maintaining-the-finished-decompilation.md)).
Output from a forced or instrumented compiler, or from replaying a phase, is
diagnostic evidence only. A spelling that changes compiler input without
changing behaviour, such as an identity operation or an empty condition, is
disclosed at the point of use and listed in the
[source review queue](../cleanup-queue.md).

Many rules were measured in one or a few functions. Where a rule's reach is
known to be limited, the rule says so; otherwise treat it as the first thing to
try, and confirm it on the function in hand.

## Rule identifiers

The matching effort numbered its compiler rules `L1` upward, and source
comments cite them. The identifiers below are used in this tree; the complete
numbered set, with the original measurements, is the
[workbench law book](https://github.com/akratch/n64-decomp-workbench/blob/main/docs/compiler-laws/ido-5.3.md).

| ID | Rule | Section |
|---|---|---|
| L1 | ugen releases a binary operation's operands in cfe's operand order | [temporaries](temporaries.md#which-operand-is-evaluated-first) |
| L37 | a tested discarded expression adds a reference at no cost | [register allocation](register-allocation.md#making-a-lower-colour-unavailable) |
| L44 | which carrier local is used can change a construct's effect | [temporaries](temporaries.md#ring-phase-and-pool-colours-together) |
| L52 | integer add operand order follows node complexity; an unsigned cast is a node | [temporaries](temporaries.md#which-side-an-operand-lands-on) |
| L56 | the first callee-saved register costs `clamp(nBB / 4, 4, 60)` | [register allocation](register-allocation.md#costs) |
| L59 | as1 breaks scheduling ties by physical source line | [scheduling](scheduling.md#source-lines-decide-ties) |
| L65 | a mask that folds into its field still costs one ring draw | [temporaries](temporaries.md#draws-that-emit-nothing) |
| L67 | a comparison prints its copy-propagated variable first | [temporaries](temporaries.md#which-side-an-operand-lands-on) |
| L80 | a hoisted loop invariant carries the loop header's line | [scheduling](scheduling.md#source-lines-decide-ties) |
| L87 | pool webs are coloured and emitted in first-surviving-definition order | [register allocation](register-allocation.md#web-numbering) |
| L88 | edits compose; a ring-order match with a site difference is a naming question | [temporaries](temporaries.md#ring-phase-and-pool-colours-together) |
| L90 | uopt rewrites a basic induction variable's `<` exit test to `!=` | [optimizer](optimizer.md#exit-test-normalization) |
| L92 | the heavier commutative operand goes left; an indexed reference is heavy | [temporaries](temporaries.md#which-side-an-operand-lands-on) |
| L93 | a top-tested loop numbers its exit copy below the counter | [optimizer](optimizer.md#induction-variables-and-strength-reduction) |
| L97 | `if (1) { }` and `do { } while (0)` open a region; `{ }` does not | [optimizer](optimizer.md#regions-and-blocks) |
| L99 | stack homes descend from the frame top in declaration order | [stack frames](stack-frames.md#declared-locals) |
| L100 | `save = totalsave / nocs`, and declaration scope moves both terms | [register allocation](register-allocation.md#save-and-its-divisor) |
| L101 | a web that spans a call result is not offered `v0` | [register allocation](register-allocation.md#forbidden-colours) |
| L102 | uopt recomputes a cheap value at each use rather than naming it | [optimizer](optimizer.md#what-a-single-use-local-becomes) |
| L103 | the float constant pool is keyed on spelling | [literals](literals-and-data.md#constants-as-webs) |
| L105 | a call's result is forwarded into every use in the call's block | [register allocation](register-allocation.md#call-arguments-and-results) |
| L107 | a region boundary blocks address reassociation | [optimizer](optimizer.md#regions-and-blocks) |
| L109 | only OR-zero, AND-minus-one and XOR-zero probes count as references | [register allocation](register-allocation.md#making-a-lower-colour-unavailable) |
| L110 | address constants are not merged across blocks (contested by L138) | [optimizer](optimizer.md#regions-and-blocks) |
| L111 | as1 fills a delay slot only when the block holds a third node | [scheduling](scheduling.md#call-delay-slots) |
| L112 | an unobservable array length is solved from the frame | [stack frames](stack-frames.md#measured-cases) |
| L113 | give a loop its own index when the target has no preheader copy | [optimizer](optimizer.md#induction-variables-and-strength-reduction) |
| L114 | the colour table is per procedure; decode it from the records | [register allocation](register-allocation.md#colour-tables) |
| L115 | live ranges are per symbol and interference is per block | [register allocation](register-allocation.md#webs-and-their-identity) |
| L121 | every declared local reserves a home; a gap is a scalar count | [stack frames](stack-frames.md#declared-locals) |
| L127 | a deleted no-op still consumes a ring draw | [temporaries](temporaries.md#draws-that-emit-nothing) |
| L129 | a deleted read-back into a ring temporary is a free draw | [temporaries](temporaries.md#draws-that-emit-nothing) |
| L130 | a declared local is never a ring temporary | [register allocation](register-allocation.md#webs-and-their-identity) |
| L131 | a repeated expression is one IR name and one range | [register allocation](register-allocation.md#webs-and-their-identity) |
| L132 | a macro expansion is one source line | [scheduling](scheduling.md#macros-are-one-line) |
| L138 | an address constant was observed copied across a block | [optimizer](optimizer.md#regions-and-blocks) |
| L139 | a web is coloured only when `totalsave` exceeds the best cost | [register allocation](register-allocation.md#colour-split-or-no-colour) |
| L144 | `volatile` adds scheduling edges; taking the address does not | [scheduling](scheduling.md#memory-disambiguation) |
| L145 | to put a value in a ring temporary, delete its local | [register allocation](register-allocation.md#deleting-a-carrier) |
| L146 | an order optimum belongs to the code shape, not the function | [matching workflow](matching-workflow.md#order-of-work) |
| L147 | `nocs` counts blocks, not references | [register allocation](register-allocation.md#save-and-its-divisor) |
| L149 | count ring draws, not registers | [temporaries](temporaries.md#draws-that-emit-nothing) |
| L150 | as1 deletes a no-op by renaming its producer's destination | [temporaries](temporaries.md#deleting-a-no-op-moves-its-producer) |
| L151 | a literal's type is part of its identity | [literals](literals-and-data.md#constants-as-webs) |
| L154 | web numbers follow type, then first use | [register allocation](register-allocation.md#web-numbering) |
| L155 | a positional score counts an insertion's shadow | [matching workflow](matching-workflow.md#sizing-the-allocators-share) |
| L156 | forces with disjoint blast radii add | [matching workflow](matching-workflow.md#sizing-the-allocators-share) |
| L157 | a web's forcible colours are its cost list | [matching workflow](matching-workflow.md#instrumented-compiler) |
| L158 | a hand-picked force set is a sample, not a floor | [matching workflow](matching-workflow.md#sizing-the-allocators-share) |
| L159 | the best force set is a packing over blast radii | [matching workflow](matching-workflow.md#sizing-the-allocators-share) |
| L160 | a declared carrier can hide the web the target needs | [register allocation](register-allocation.md#deleting-a-carrier) |
| L177 | value numbers are assigned in four passes | [register allocation](register-allocation.md#web-numbering) |

## Adding a rule

Add a rule only when an exact result or a controlled compile reproduces it.
State the condition and its effect, a minimal C illustration where it helps, and
where the rule is known not to apply. Put it in the document for the stage that
decides it, keep any existing identifier with it, and update this table. Never
include instruction listings ([clean-room policy](../CLEANROOM.md)). A
one-function curiosity belongs in a comment at the function. Behaviour that
applies to IDO generally is also worth proposing to the workbench field guide
([ADR 0012](../adr/0012-known-sources-and-reusable-knowledge.md)).

The working records of the matching effort, including the original learnings
log and lane brief, are in the `matching-complete` tag.
