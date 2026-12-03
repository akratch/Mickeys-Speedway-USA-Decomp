# Mickey IDO 5.3 learnings: later results

A continuation of [ido-learnings.md](ido-learnings.md), which states what
belongs here. These entries concern temporary allocation, value ownership and
the later compiler phases.

## Retained expression uses and downstream scheduling

- An empty condition containing floating-point comparisons can retain operand
  uses through IDO's allocation accounting even when no comparison or branch
  survives in stock output. Integer-only source-shaping searches therefore do
  not exhaust the floating-point priority mechanism. Measure the actual
  expression owners, weighted savings, divisors and forbidden colors; adding
  references can also change integer allocation through the same block.
  This is an ADR 0017 diagnostic, not permission to add arbitrary comparisons:
  establish initialization, finite-value behavior and exception behavior for
  every extra evaluation. A vanished instruction is not semantic proof.
- CFE's operand emission order can depend on whether an operand is a source
  variable or a nonleaf expression. Naming the two operands separately can
  establish a different order before LOCAL forwards their definitions back
  into the same arithmetic tree. Preserve each floating-point association;
  inspect prepared Ucode and stock output instead of assuming that equivalent
  algebra preserves evaluation order or temporary-register rotation.
- A spill home's position can follow expression discovery and spill-request
  order rather than source declaration order. An early conversion only helps
  if its definition survives until the relevant block cut. Reusing a carrier
  for another value before that cut can delete the founding definition, while
  an existing carrier whose value crosses the cut can retain it. Authenticate
  the request sequence and the real live use; extra dead declarations are not
  evidence of a stack-home mechanism.
- Source-line grouping can also break an assembler ready-list tie, separately
  from the line barriers described above. With equal scheduling time and
  latency, a strict line-number comparison can keep the current ready-list
  winner when several statements share one physical line. This may reverse
  their apparent source-order preference without changing the optimizer's
  expression owners. Prove equal scheduler keys and unchanged upstream
  allocation first; do not treat line packing as a general store-order rule.
  Only ordinary source layout and untouched stock compiler output qualify for
  adoption, with disclosure and the cleanup queue for an exact inert form.

## Evaluation order, operand release and emitted storage

- **Evaluation order and operand release order are separate.** In controlled
  IDO 5.3 floating-product experiments, UGEN evaluates the heavier child first
  and breaks equal-weight ties toward the structural left child. Binary
  operand handling subsequently releases the structural left operand before
  the right, independently of evaluation order. Changing evaluation order
  alone therefore need not reproduce the later scratch-register sequence.
  Compare child orientation, reference counts and release events as well as
  emitted operations. An explicit same-type `f32` cast changed commutative
  child orientation while retaining direct loads and adding no runtime
  instruction in the measured control. This fixed orientation, not the whole
  allocation; an earlier pair of source assignments also changed the release
  sequence. Do not generalize either spelling to every expression or infer an
  original source idiom. Surviving widening-and-narrowing numeric conversion
  nodes emit runtime work and are a different experiment. See the
  [collision compiler controls](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_80054B3C.md).
- **A spill graph is not a final-frame calculator.** A faithful conflict graph
  can prove that the allocator needs a minimum number of slots for that
  graph. It does not by itself prove the emitted frame size. Distinguish
  reserved variable storage, spill-slot allocation, later temporary requests,
  and the highest home actually emitted. A controlled reconstruction reduced
  its final frame despite later temporary allocation extending beyond the
  earlier spill high-water. Measure all stages and actual stack accesses;
  neither graph renumbering nor a slot-count arithmetic estimate proves a
  frame or home-layout match. See the
  [spill and emission measurements](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_80054B3C.md).
- **A dead store can retain an expression and still change allocation.** A
  defined overwrite after an operand's last real use can make LOCAL reject
  substitution through `treekilled`, even when the overwrite itself is later
  deleted. This replaced some diagnostic retention controls without emitted
  work. It is not a general substitute for a keep override: an earlier kill
  can shorten a needed live range, and preserving the value in another scalar
  can transfer its call-crossing obligation to a different owner. Check value
  generations, owner classes and live blocks after the predicate succeeds.
  Restoring the same value from unchanged input memory does not necessarily
  restore the original allocation generation.
- **A retention predicate and its emitted cost belong to different phases.**
  A controlled source diagnostic crossed LOCAL's expression-depth limit using
  defined unsigned identities around a complete address. LOCAL retained the
  address; UGEN later folded the identities. The untouched owned output and
  relocation records equalled a separate diagnostic that forced only the same
  retention decisions, without introducing another allocation owner. This
  isolates retention from the operand-read cost of a self-redefinition; it does
  not supply acceptable source through dummy depth padding. A fixed local
  aggregate exposed another real phase window: its indirect load retained the
  address before later folding into a variable load. That variable lacked
  virtual-register eligibility and emitted extra memory work. Check both the
  early rejection reason and the later variable class, owners and output.
  Neither zero identity instructions nor successful retention establishes a
  matching reconstruction. See the controlled retention experiments in the
  [ray handoff](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_80011980.md).
- **Use-site casts act after LOCAL has read the operand.** In the measured
  Ucode sequence, LOCAL decides whether to forward a definition while reading
  the variable load, before a following same-type conversion. Such a cast can
  affect later tree handling but cannot undo that earlier forwarding. A plain
  temporary carrier can fail for the same reason: its definition is forwarded
  into the consumer before a subsequent dead overwrite is parsed, leaving no
  carrier dependency for that overwrite to kill.
- **Ordinary lexical scopes do not overlay scalar homes.** In the inspected
  IDO 5.3 CFE, compound scopes share the containing owner's monotonically
  increasing automatic-storage counter. UOPT identifies a variable location
  by offset, memory type and block number; lexical debug markers do not create
  a fresh location identity. Braces and distinct C names therefore do not
  provide an early address-taken owner and a later register owner at one home.
  This observation is limited to ordinary automatic scalars in compound
  scopes; it is not a claim about every aggregate or storage representation.

- **Late dead branches can retain conversion owners without emitting work.**
  A controlled transfer of an existing matched guard pattern created a shared
  narrow conversion in an unreachable child block. Its two arithmetic uses
  formed one allocation owner before the known-false branch disappeared; stock
  output retained the original instruction count. An independent guarded
  operand store also retained address definitions without emitting a store,
  but still increased the operand's allocation cost. Folding an unsigned
  identity during per-block constant arithmetic also left its live destination
  store's allocation cost intact. These are different effects: an absent final
  instruction or operator does not imply an absent use, definition or
  control-flow cost during allocation. A faithful replay additionally showed
  that the second allocation pass scans expression identities in founding
  order, computing profitability after selecting each identity. Raising a late
  owner's saving therefore cannot move it ahead of its already-founded child.
  A subsequent controlled source pair separated expression numbering from
  range formation: a real single-use promotion in a loop condition established
  an early identity, while later guarded fanout formed its range only in the
  tail. The earlier single-use occurrence did not need its own colored range.
  Using an already-live flag also avoided extending a short-lived input into
  the tail. Review the whole register assignment and floating-point costs
  before combining these mechanisms. These defined inert diagnostics remain
  subject to ADR 0017 semantic review, disclosure, cleanup tracking and all
  exact-match proofs.
  See the [ray guard controls](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_80011980.md).
- **Allocation cost changes at discrete incidence boundaries.** An empty
  branch can emit nothing while its blocks still affect allocation priority.
  Record both expression occurrences and auxiliary block incidences before
  predicting a profitability change; removing one block need not cross the
  divisor boundary. An equivalent conditional spelling reduced incidences
  without changing the emitted operation sequence, but did not change the
  divisor. Moving a loop test crossed the boundary but changed conversion
  formation and PRE placement, losing the desired live range. Cost, expression
  identity and value generation must therefore be checked together. See the
  [ray control-flow measurements](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_80011980.md).

## Replacing diagnostic storage with consumed source roles

- A frame held by unused integer declarations need not require padding in the
  accepted source. Two exact reconstructions replaced such declarations with
  initialized values consumed by real operations: color and triangle-index
  stores in one case, and existing comparison results in another. Preserve the
  original value, width and store order. Placing a definition directly inside
  its consuming expression can preserve compiler statement boundaries that a
  separate assignment changes. This is not permission to invent output fields
  or reserve unused storage: prove each declaration's actual use, then repeat
  the configured byte, relocation and linked-ROM checks. See the
  [rotated renderer](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_overlay_045_F0001158_188D5B0.md)
  and [collision reconstruction](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_8001B798.md).
- A dead floating-point result is not automatically an inert computation:
  overflow or exceptional operands can still matter. In the collision closure,
  an existing integer parameter assigned zero before the loop guarded such an
  expression, making its evaluation unreachable while retaining useful source
  structure through earlier compiler phases. The proof requires a dominating
  assignment, no intervening writes or escapes, and no evaluated side effects
  in the condition. Moving or changing the guard can change allocation; repeat
  semantic review and stock-output proof rather than treating any known-false
  condition as an interchangeable mechanism. Exact inert spellings remain
  disclosed in source and the cleanup queue under ADR 0017.

## Repair coupled priorities using both saving and block incidence

- **Symptom:** several integer and floating colours disagree even though the
  expected expression owners exist. **Mechanism:** normalized priority divides a net
  saving numerator by a compressed count of occurrence and auxiliary blocks.
  Weighted uses and definitions affect the numerator; a source change can
  change both quantities. One removed block
  need not change the divisor, and raising a saving can overshoot the desired
  neighbour rather than repair the ordering.
- **Lever:** in an authorized causal packet, price a fixed source change from
  its actual loop weight and before/after live ranges. Check both bounds of each
  required priority interval, including competitors that seemed unrelated.
  Existing shared expressions can carry the intended cost without another
  owner, but authenticate their complete identity and allocation phase.
- **Placement:** a guard before upcoming loads can create PRE owners and home
  traffic even when the guard is provably false. Moving it after those
  definitions can avoid that interference. A known-false copy into a live local
  can retain use/definition cost without an emitted copy. Assigning a formal
  parameter instead can retain an exit writeback. Inspect new owners, split
  pieces and emitted stores/reloads; matching colours for the original owners
  alone is insufficient.
- **Preserve split history as well as numeric priorities.** Later ranges enter
  the candidate set only after their parents split. In a controlled IDO 5.3
  experiment, changed initial priorities altered range creation order; a later
  equal-priority tie then selected a different range. Restoring selected
  priority values did not reconstruct the earlier split history. Compare
  actual eligible candidates at each decision, including creation and decision
  ordinals, total split cost and the priorities of every resulting piece. A
  sorted list combining candidates from different decisions cannot prove an
  allocation sequence.
- **Deleted guards can leave a materialization boundary.** A known-false guard
  between an arithmetic definition and its first consumer disappeared from
  final output, but the new block boundary retained a store/reload pair and
  changed temporary spill-request order. Restoring allocation priorities did
  not remove that traffic. Check forwarding, load CSE and temporary request
  order alongside the allocation graph. Moving the guard across definitions
  needs a fresh lifetime prediction; it may fix forwarding while changing
  range formation. These are bounded causal observations, not stock matching
  results. See the [paired-cost collision investigation](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_80054B3C.md).
- **Limits:** qualify observers against the same configured full-TU stock input,
  with observation disabled and enabled, including sections, symbols and
  relocations. These are causal diagnostics, not a reference-padding recipe.
  Any exact inert source still needs independent domain/evaluation review,
  disclosure, cleanup coverage and ordinary untouched-compiler, relocation,
  linked-range and ROM proof.

## A conditional assignment can use its existing destination

- **Symptom:** a value-producing conditional reserves a result temporary, while
  assigning that conditional directly to a scalar does not. **Mechanism:** a
  discarded outer assignment can preassign the conditional result destination;
  both arm stores then use the existing home and bypass the result-pool request.
  Distinct arm expressions still have distinct defining stores. Each store can
  be unavailable individually at the join even though both paths assign the
  same location, preventing substitution at a later read.
- **Lever:** authenticate the actual destination, reserve, arm stores and first
  read's substitution refusal. Separately compare live-range occurrences,
  auxiliary blocks, split admission and entry/exit charges. Late simplification
  or emission-time branch deletion does not imply general reconstruction of the
  earlier control-flow graph; allocation costs can retain those boundaries.
- **Limits:** direct destination reuse does not prove equal allocation, no
  additional accesses or matching output. Compare effective control contexts,
  including runner-injected defaults, before accepting observer fidelity.
  Defined inert conditions still require semantic review and disclosure before
  any exact source promotion.

## Expression sharing does not prove shared allocation ownership

- **Symptom:** moving the first read across a source branch retains an intended
  expression, but changes stores, copies or temporary registers despite the
  same arithmetic instruction count. **Mechanism:** LOCAL forwarding and GLOBAL
  substitution run at different boundaries. A branch condition known only in a
  later pass can preserve that boundary without an emitted branch. However,
  arithmetic CSE can share one operation while introducing a short anonymous
  owner alongside the named destination; sharing an expression does not prove
  that those live ranges coalesce. A later named definition can also lose an
  earlier use from its savings and partition calculation.
- **Lever:** trace the actual first named read and its refusal predicate, the
  defining store's block and availability flags, both owners' occurrences and
  interference, and the final producer/store timing. Separately authenticate
  branch and label events: an emitted label can reset load-cache state even if
  a conditional branch itself emits nothing. A same-type cast may restore
  operand orientation without supplying a retention barrier.
- **Additional mechanism:** GLOBAL multiplication substitution tests whether the
  opposite child is an operator before recursing into an operand. A field load
  can satisfy that test, but may remain as an additional input access. LOCAL
  forwarding does not use this sibling context. A guarded producer can instead
  make its definition unavailable at the later read, retaining the value before
  the multiplication-context test. Trace the actual refusal and cached reuse,
  rather than inferring retention from source arithmetic.
- **Allocation limit:** preserving a value with a source boundary can change
  split admission, transit blocks and entry/exit charges even after the total
  component count and callee preservation cost are restored. Compare actual
  generation-specific pieces and interference inequalities; equal total costs
  or expression inventories do not establish equal allocation or accesses.
- **Limits:** a known-condition wrapper is a labelled inert diagnostic requiring
  semantic review and disclosure if promoted. A successful controlled output
  does not establish untouched-toolchain matching. Require exact bytes,
  relocations, linked placement and ROM proof; do not infer storage origin or
  frame size from an allocator's slot count.

## Replay temporary storage in native phase order

- **Symptom:** a proposed home overlay is rejected because its slot appears to
  belong to a later operation, or appears available after a source value's last
  read. **Mechanism:** graph spill slots can all be allocated before instruction
  emission. Later anonymous expression caches then reuse those slots according
  to block reservations, size and mutable free flags. A graph-backed reservation
  can remain busy throughout a block even after a particular emitted use;
  anonymous caches can instead release at their native last-reference event.
- **Lever:** identify the executable and phase, then replay graph conflicts,
  candidate order, descriptor claims, block resets and releases in actual order.
  Assert old-state continuity and test deliberately corrupted records. Keep
  declared homes, canonical expressions, mutable CODE caches and physical slots
  distinct. A choice-only fit can hide missing releases.
- **Limits:** eligibility and the predicted slot do not preserve producer timing
  or allocation. Removing a retained definition can move its anonymous
  arithmetic into its consumers, introduce overlapping caches and alter
  interference. Final frame size also includes later emission decisions; an
  allocator frontier alone does not prove it. A call-context rewrite that leaves
  both temporary requests and compiled output unchanged supplies no new storage
  origin. Source feasibility and exact output remain separate proof obligations.

## A real self-update can retain arithmetic while changing its owner cost

- **Symptom:** a thin double forwards from an ordinary assignment, but survives
  when its incoming field capture is copied to the required coordinate home
  before the double's actual self-update. **Mechanism:** an indirect-load RHS
  can resist LOCAL substitution at the old-generation reads. The self-update
  then kills that old variable generation, retaining the new arithmetic. This
  differs from a neutral update erased before store identity checking.
- **Lever:** authenticate the incoming capture, snapshot and updated result
  separately. Record their actual refusal predicates and store liveness, then
  compare the joined owners' total savings, selection divisors and preservation
  costs. A later snapshot read may cross a block and refuse GLOBAL substitution
  rather than supply a LOCAL event.
- **Limits:** the old capture and snapshot can both survive. Their extra uses
  and definitions can make a joined owner profitable in a callee register even
  when its divisor is unchanged, removing required memory accesses. Absence of
  an extra physical copy does not establish equal allocation or cadence; do not
  repair that difference with an unproved price override.

## Load identity changes need phase and emission proof

- **Symptom:** later repeated field loads acquire expression owners in an order
  established by earlier reads, despite being emitted in a different region.
  **Mechanism:** indirect-load opcode and address-expression identity participate
  in interning. A qualified early load can leave later ordinary loads to found
  their own owners, changing both spill order and machine load order.
- **Lever:** join actual field roles to optimized expressions, graph requests and
  emitted loads. Compare the complete optimized procedure before inferring that
  a cast preserved a new identity: a runtime-address witness can survive while
  a constant member-address round trip disappears entirely.
- **Limits:** volatile qualification adds access and ordering obligations, and can
  change scheduling without improving storage. Reusing scalar homes as active
  pointer/float unions can preserve declared extent yet change memory class,
  virtual-register eligibility and arithmetic sharing. Neither unchanged extent
  nor desired founder order proves equal allocation or exact output.

## Physical registers do not uniquely identify allocation owners

- **Symptom:** retaining an expression removes a temporary-register draw and
  shifts later names, while a private queue adjustment repairs that suffix.
  **Mechanism:** some floating registers can serve either colored owners or
  temporary expressions. The target's physical destination does not identify
  which lifetime produced it.
- **Lever:** authenticate each candidate's source location, owner, requested
  destination and actual draw events before comparing models. A queue repair
  establishes causality for that candidate; it does not prove the target had
  the same event count or an anonymous owner. Keep a named-owner explanation
  open when the allocator permits it.
- **Limits:** an early frontend result temporary is not proof of a retained
  early producer either. A value-required comma can create that temporary,
  then later optimization can forward the arithmetic into its final argument.
  Check the optimized stream and untouched output. See the
  [interpreter investigation](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_800517E0.md).

## Native allocator continuation needs more than a guest-memory snapshot

- **Symptom:** an allocator checkpoint has complete guest tables, yet restoring
  those bytes at an internal label cannot reproduce execution.
  **Mechanism:** translated compiler functions also carry live host automatic
  variables, floating-point state and runtime globals. Forking at the actual
  caller preserves that execution context, but inherited file descriptors
  still share offsets and cached observer streams can still write to them.
- **Lever:** place a private continuation hook before the native call. Compare
  independent child continuations with the uninterrupted parent, including
  mapped guest memory, exported runtime state, floating-point state and ordered
  allocation decisions. Check that children leave parent state and inherited
  descriptor identities and offsets unchanged. Rebind observer streams and
  test rejection of guest writes and seeks before their side effects. Repeat
  the proof for independently captured known source variants, and compare
  stock, disabled-hook and enabled-hook object sections, symbols and relocations.
- **Limits:** a fork continuation is not a portable disk checkpoint. Equality
  for each already-formed source state does not predict how a source change
  forms its graph, or validate arbitrary graph edits. Explicit runtime-entry
  guards are not a universal sandbox. Diagnostic output never substitutes for
  untouched compiler output in matching acceptance.

## The retained arithmetic stage determines which results need temporaries

- **Symptom:** an unchanged conversion/division/multiplication tree has the
  right operations but the wrong floating-point destinations.
  **Mechanism:** retaining its input, intermediate quotient or final result
  gives different operations a named destination. Moving the final conversion
  into an integer assignment can instead leave the floating-point subtree
  anonymous while creating a general-register owner.
- **Lever:** move the assignment boundary along the same arithmetic tree,
  preserving types, rounding, reads and call order. Authenticate the surviving
  stores and each operation's requested destination. Compare actual temporary
  requests and global owner costs; a named intermediate can reproduce a local
  sequence that an entirely anonymous expression cannot.
- **Limits:** local register equality does not identify the original source or
  establish a function match. Removing a role from a shared local changes its
  priority elsewhere. Even an empty-condition cost diagnostic can extend other
  live ranges across new blocks and change their allocation divisors. Measure
  those neighboring lifetimes before treating the condition as a cost-only
  adjustment.

## Required bit width and instantaneous liveness are separate peephole inputs

- **Symptom:** identical local assembler input retains an extension in one
  full-function context and contracts it in another.
- **Mechanism:** the assembler's second peephole pass checks a per-register
  required-width table as well as deadness and the surrounding instruction
  pattern. A controlled observation found different width requirements even
  though the destination was live and source dead at the decision in both
  runs. The block's live-out mask and the evolving per-instruction mask must not
  be treated as the same state.
- **Lever:** record the exact width threshold, table value, deadness result,
  matched producer and relocation checks at the actual decision. Then trace
  the differing demand backward to a real use or dataflow seed before changing
  source. Decode register masks using the producer's authenticated bit order.
- **Limits:** proving the rejecting predicate does not prove its downstream
  origin, an original source spelling or a source-realizable repair. Require
  unchanged-input stock and observer-disabled/enabled fidelity separately.

## Expression order can preserve temporary allocation while changing late copies

- **Symptom:** moving signed narrowing before a byte mask preserves every
  temporary claim and release, but changes the final instructions.
- **Mechanism:** a controlled integer expression retained the narrowing in
  optimized Ucode and moved its two shift operations ahead of the mask. The
  complete allocation transition stream remained equal. The assembler then
  removed the final argument copy before contracting the narrowing pair;
  backward producer replacement also changed the original shift destination.
- **Lever:** compare operation ownership as well as queue transitions, then
  inspect the assembler's successive passes. A downstream mask can permit
  contraction without preserving the copies needed by the target.
- **Replacement detail:** the backward scan checks reads of the copy's
  destination before recognizing its producer. A read in that producer
  itself can therefore block replacement, even when an in-place operation
  would be valid. Inspect the operands after the first peephole pass;
  forwarding may remove precisely this dependency.
- **Shared-expression detail:** sharing a narrowed halfword between two byte
  extractions retained the converted owner in optimized Ucode, but code
  generation folded its load and conversion into a signed load. The desired
  producer read and copy survived while the conversion temporaries vanished.
  Check both load selection and temporary allocation after establishing
  sharing; an optimized conversion node alone does not prove emitted shifts.
- **Limits:** equal queues and successful contraction do not imply identical
  instructions, scheduling or copy retention. Establish the source value
  domain and the actual replacement predicate separately. The controlled
  [pre-mask experiment](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_800517E0.md#pre-mask-narrowing-preserves-lifecycle-but-loses-the-argument-copy)
  and [shared-conversion follow-up](https://github.com/akratch/Mickeys-Speedway-USA-Decomp/blob/matching-complete/docs/matching-triage-handoffs/func_800517E0.md#pre-shift-narrowing-lifecycle-restored-copy-protection-falsified)
  are nonexact. Copy retention and the required temporary lifecycle have
  been demonstrated separately, not together in a matching repair.

## Narrowing can fold into a load during tree translation

- **Symptom:** optimized Ucode retains signed narrowing, but code generation
  emits a signed load and loses the expected conversion temporaries.
- **Mechanism:** the native narrowing translator can replace a suitable load
  with one having the requested width and signedness before evaluation. A
  register child takes a different path. For eligible memory loads, a child
  flag or multiple tree references prevents this replacement; the signed
  fallback constructs a pair of shifts. Width and dtype checks also apply.
- **Lever:** observe the translated child kind and register classification
  first, then the load flags and reference count at the actual decision.
  The count is maintained by tree duplication and release, and is checked
  after local ownership changes; source-use counts do not predict it. Log the
  existing register-classification result: invoking its helper again from an
  observer can mutate compiler state.
- **Measured distinction:** a follow-up observer found a register child
  rejected before the reference-count gate, while a shared conversion had
  a memory-load child with one tree reference and accepted load replacement.
  Both loads were two bytes; signedness changed. The originally suspected
  sharing-count distinction was not the deciding predicate in these controls.
- **Limits:** bind the actual tree and selected branch before prescribing
  source changes. An observer whose procedure counter advances during
  evaluation cannot be assumed to identify an earlier translation phase
  correctly. Join the real procedure entry/name and source locations instead,
  and require fresh output-fidelity checks for instrumentation. Neither
  selector success nor an optimized conversion node proves the final operation
  stream: later contraction may expose an identity operation without deleting
  it. Copy retention and temporary counts must be checked together with actual
  executable extent and all collateral changes.

## A literal's type splits a constant web; one loop-spanning web more or less flips break pieces

Measured on `func_800517E0`, 2026-10-21. uopt treats a repeated large constant
as one web. With two uses its piece can be worth colouring (gross 20 against a
materialization charge of 10), so the constant lands in a register and every
use reads that register. Spelling the same bit pattern with a different type at
one of the sites, for example `~0xE00000` beside `0xFF1FFFFF`, makes two one-use
webs. Neither is worth colouring, so both uses keep the immediate operand and
the assembler builds it once in `$at`. Writing `U` on both sites, or on neither,
leaves one web.

Every loop-hoisted constant web interferes in every loop block. A piece's
growth is refused when the neighbours not yet sent to memory (numintf) exceed
twice the colours left, so one extra loop-spanning web moves that count at
every margin at once. Here the split mask pushed two unrelated pieces over
their margins, and every loop-break tail from one handler onward lost a
rematerialized constant (-748 B). Merging another constant pair back into one
web (dropping a `U` from one `0x800000` site) removed one loop-spanning web,
and both pieces returned. Treat constant-literal spellings as a whole-function
web-count budget, not as a local spelling.

## Masking in the assignment versus at the call moves an argument copy

When a byte is passed through a `u8` parameter, the narrowing can be written
in the assignment (`x = v & 0xFF`) or left to the call. The two give the same
value but different trees. With the mask in the assignment, read after the
other stream value, the carrier's copy into the argument register was
scheduled behind a floating-point divide, as shipped. With the mask left to
the call, or the byte read first, the copy was either folded or scheduled
early. In the same way, a shift made in its carrier (`w = (v & 0xFF) << 8`)
is emitted at that statement, while a shift written at the call is emitted in
right-to-left argument order. Statement order and carrier renames alone were
flat on both handlers.

## A size-0 diagnostic base for whole-function measurement

When one handler of a large function is a word long and the rest is being
tuned, the positional masked count is dominated by the shift. A deliberately
non-adoptable one-line change that restores that handler's length can serve as
the measurement base for every other handler: here, declaring a byte carrier
`s8`, which is wrong because the callee clamps negatives. Positional counts
are then meaningful again, and every edit measured on that base transferred
unchanged to the adoptable source. Record such a base as a diagnostic and
never land it.

## ugen's FP temporary queue, and a folded zero-weight term that still steers it

Measured on `func_8002B040`, 2026-10-21; the model is
`tools/fp_queue_model.py`.

- **The queue.** In optimized code ugen hands single-precision temporaries
  out of a first-in, first-out queue: `$f4 $f6 $f8 $f10 $f16 $f18` in that
  order, less the registers mtc1 formals hold. A result takes the head before
  its operands go back; an operand goes back to the tail at its last use; a
  store is a use. uopt colours locals into `$f0`/`$f2` before it takes any
  queue register. `--validate` reproduces every compile of 1,152 generated
  three-row transform forms under IDO 5.3 and 7.1 at -O2, -O3 and -O3 -mips1.
  -O1 is outside it: without uopt, ugen reuses cached memory contents past a
  value's last use. **Use:** when a residual is register numbers only, ask
  whether any evaluation order of the target's own values fits the queue
  before searching source. If none does, from any start order, the
  instructions differ from what was compiled. Here they fit once two values
  per row are put back, and those two values are a deleted load and add.
- **A folded zero-weight term keeps its orientation effect.** A trailing
  `+ t*0.0f` (or `+ 0.0f*t`, or `+ (t - t)`) on a memory operand `t` folds
  away and emits nothing. It still changes which of `$f12/$f14/$f16` each
  formal is coloured into, and the operand order of the outermost add, as if
  the term were there. On the natural order of a 3x3 transform under 5.3 -O3
  it took the residual from 24 differing words to 16: row 0 became exact and
  the formals came out in argument order. It acts as an orientation flip, so
  across the other 23 term orders and groupings it moved the count both ways,
  and it was worse on right-grouped sums. A pure constant (`+ 0.0f`,
  `* 1.0f`) or a leading term (`t*0.0f + s`) changed nothing. **Limits:**
  `t*0.0f` is not an identity for an infinite or NaN `t`, or for the sign of a
  zero sum. It is a diagnostic until it passes ADR 0017 semantic review.
- **Running IDO 7.1 at -O3.** -O3 also runs `ujoin`, `uld`, `usplit` and
  `umerge`. The decompals macOS release, and the reference farm's
  `perfect_dark/build/recomp/7.1` seeded from it, carry only
  `cc cfe uopt ugen as1`, so -O3 there fails with "can't find or exec ...
  ujoin". A complete recomp set runs it, for example dinosaur-planet's
  `<dp64>/tools/ido_static_recomp/7.1`. Point `IDO71_DIR` (or
  `fp_queue_model.py --ido71`) at it. On all 4,032 forms of the first sweep,
  7.1 -O3 produced objects byte-identical to 5.3 -O3. At -O2 the two differ
  on three forms in four.

## Pointer representation can preserve a physical-address operand shape

See the [complete representation entry](ido-buffer-contracts.md#pointer-representation-can-preserve-a-physical-address-operand-shape).

## Storage width does not establish callable return width

- **Symptom:** an inferred byte-returning provider conflicts with callers
  that consume a word, although every produced value fits in a byte.
- **Mechanism:** in a controlled stock IDO compile, the same unconditional
  unsigned-byte field expression emitted identical allocated bytes, function
  geometry and relocation identities with byte and signed-word return types.
  The stored byte already supplies the complete zero-extended result.
- **Lever:** authenticate every return value and all consumers, including
  function-pointer uses. If the complete domain and actual consumers support
  a word-valued API, test that natural provider signature before narrowing
  callers. Prove the provider first, then every caller and linked range.
- **Limits:** storage width alone does not recover the original declaration.
  This measured case is not a general widening rule and does not cover signed
  values or values outside the proved range. Preserve semantics, ABI, preconditions,
  flags and full raw/configured/ROM proof; add no carriers or guards.

## Compiler debug records can retain missing static data identities

- **Symptom:** an initialized static object occupies real compiler output,
  but its local ELF definition disappears when assembly processing is removed.
- **Mechanism:** ordinary IDO output can retain the file-scoped
  `stStatic/scData` record and section offset in `.mdebug` while omitting the
  ELF object symbol. This differs from an eliminated or unallocated object.
- **Lever:** authenticate scope, unique name and real zero-based writable
  allocated PROGBITS section before restoring a local object anchor. Prove
  unchanged allocated bytes, old semantic symbols and ordered relocation
  identities across every affected input; use the same pass in fresh proofs.
- **Limits:** the debug offset does not establish allocation extent or the
  original declaration. New anchors remain size zero; preserve independently
  valid sizes already present. Do not infer size from names or neighbors,
  restore nested/ambiguous names, or change compiler flags to obtain metadata.

## Truthful stack byte parameters can preserve caller code

- **Symptom:** correcting fullword parameter declarations to the provider's
  actual unsigned-byte types can leave the caller byte-identical.
- **Mechanism:** in the observed big-endian o32 call family, arguments five
  through eight occupy stack words. The provider consumes each word's
  right-justified unsigned byte; the compiler retained the same caller stores
  after correcting the prototype.
- **Lever:** authenticate the provider signature and actual incoming-byte
  loads, use that signature, then prove allocated bytes, function boundaries,
  symbols, ordered relocation identities and the linked ROM.
- **Limits:** this establishes no caller value bounds and promises no unchanged
  code for register arguments, variadic calls, other ABIs or other consumers.
  Do not narrow a prototype merely to improve a match. Other storage and
  pointer contracts require their own evidence.

## Source-backed linker words

- **Symptom:** address bias adds code.
- **Mechanism:** an address-only carrier emits a zero-addend HI/LO.
- **Lever:** derive from the real owner and origin; see
  [ADR0030](../adr/0030-source-backed-encoded-address-values.md).
- **Limits:** a numeric match is insufficient. Closed proofs remain required;
  no storage, native or production-admission claim.
