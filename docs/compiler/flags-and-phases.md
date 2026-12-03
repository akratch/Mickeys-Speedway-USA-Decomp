# Compiler flags and phases

This document describes the IDO 5.3 compiler invocations this project uses, the
phases they run, and the flags whose effect on the output is known. Measure the
flags before changing source: a wrong optimization level, ISA or per-file
override produces residuals that no source edit can reach.

## The configured invocations

C files are compiled by the IDO driver `tools/ido/cc` through asm-processor,
which compiles each `#pragma GLOBAL_ASM` body separately and splices it into
the object. The base flags are in the root `Makefile`:

| Code | Flags |
|---|---|
| Resident game code, `src/main/` | `-O2 -mips2 -32 -non_shared -G 0 -Xcpluscomm` |
| Overlay game code, `src/overlays/` | the same, set in `mk/overlays.mk` |
| libultra | several measured groups: `-O1 -mips2`, `-O2 -g3 -mips2`, and per-file settings |

Per-file overrides, such as `-Wab,-r4300_mul` and `-Wo,-loopunroll,0`, are set
on single objects in the `Makefile` and `mk/overlays.mk`, each with a comment
that records the measurement behind it. A flag group shared by several objects
is changed only after checking every object in it.

## Phases

The driver runs four programs: cfe (the C front end, which writes Ucode), uopt
(the optimizer and global register allocator), ugen (the code generator, which
writes assembly) and as1 (the assembler and scheduler). The driver runs uopt
only at `-O2` and above.

`tools/ido-phases.py` replaces the driver when one phase needs its own options.
It runs `cc -v` to get the driver's exact phase commands and re-runs them with
per-phase overrides:

```sh
tools/ido-phases.py -c <cflags> -O1 -mips2 -32 \
    -Xphase,uopt,+ -Xphase,uopt,-O1 -o out.o in.c
```

`-Xphase,uopt,+` forces a uopt stage that the driver would omit. libultra's
`setglobalintmask` is built this way (`LIBULTRA_UOPT_O1_TUS` in the
`Makefile`): it matches only when uopt runs at `-O1`.

Optimization levels are parsed per phase. In uopt, `-O2` suppresses `-O3`
whatever their order, so appending `-O3` to a driver `-O2` command does not make
uopt run at `-O3`. uopt handles `-O1` through different mode flags. This is a
property of uopt's option parsing, not a precedence rule for the other phases.
Inspect the actual phase command before treating a mixed invocation as a test of
a level. The same applies to debug options: a driver `-Wf,-Xg3` can be followed
by the driver's own `-Xg0` and have no effect.

A downstream scheduling difference can come from an upstream register choice.
Replay the producing phase before reordering statements; see
[replaying the assembler](scheduling.md#replaying-the-assembler).

## The R4300 multiply scheduler

`-Wab,-r4300_mul` passes `-r4300_mul` to as1. It changes the scheduling of
floating-point multiplies as well as the integer cases its name suggests.

- A translation unit compiled without the flag never emits a scheduler `nop`
  between two adjacent single-precision multiplies. Count those `nop`s in each
  unmatched function's fallback: a nonzero count anywhere in a unit settles the
  flag for the whole object. Read the whole unit, because functions without an
  adjacent multiply pair are silent either way, and a passing `gmake verify`
  after adding the flag is consistency, not proof.
- The scheduler can also resolve an adjacent transposition at zero size
  difference without inserting a `nop`. In a controlled replay, identical ugen
  output produced different schedules solely from this option. Test the flag
  before searching source order around multiplies, even when size and opcode
  inventory agree.
- A rotated floating-point easing loop with branch-likely tails after the
  compares comes from a plain `for` loop under this flag; no spelling
  reproduces it without the flag, and hand-unrolled copies written to imitate it
  are wrong. Try the flag first on such a target.

Candidates shaped against the wrong scheduler often score slightly worse once
the flag is corrected. Keep the flag local to the object, and check every
function in it.

## Loop unrolling override

`-Wo,-loopunroll,0` disables the unroller. It is often inherited from an earlier
draft and inert by the time the source is right, because a rolled loop in the
target is usually a source shape the unroller leaves alone (see
[unrolling](optimizer.md#unrolling)). A remainder-plus-four-times loop in the
ROM is the default unroller's output; an override that only the unmatched
functions seem to need is a claim about those drafts.

To test an override, rebuild the object with and without it and compare every
function's `.text` symbol by symbol, in both the canonical and the
`NON_MATCHING` builds. Object hashes are not the test: the driver embeds
asm-processor's temporary file name, so objects from identical inputs differ
outside `.text`. Pair the test with a positive control that drops a flag known to
move that object, such as `-Wab,-r4300_mul`, so an all-identical result is a
measurement. An inert override may stay as a recorded constraint, but it does
not explain the residuals of the object's other functions.

## Overrides are claims about the target

Every per-file override is a claim about how the shipped code was built, and the
target's own instructions can refute it. IDO emits branch-likely instructions
only at `-mips2` and above, so a target containing one was not built at
`-mips1`. `tools/check_isa_overrides.py` (run by `gmake check-docs`) fails an
override its target contradicts.

Before the first source change to a function, remove every inherited override on
its object, re-score every function in the object, and restore an override only
where a function regresses. Inherited `-Olimit` values, unroll caps and a stray
`-g3` have each hidden residuals that no source edit could reach.

`-g3` changes executable output, not only debug sections; see
[debug mode](stack-frames.md#debug-mode). One libultra group needs it to match.

Two further flag facts are decidable from the target before writing C: three
integer-register float formals moved directly in a prologue indicate `-O3`
([float formals](types-and-calls.md#float-formals-in-integer-registers)), and
the multiply `nop`s above indicate `-Wab,-r4300_mul`.

The working records behind these rules, including the flag sweeps, are in
`matching-complete:docs/ido-learnings.md` and `matching-complete:docs/flag-sweep.md`.
