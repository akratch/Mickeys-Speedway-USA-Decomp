# Contributing

The US ROM rebuilds byte-identically, and every commit must keep it that way.
Matching is complete; the open work is in the [roadmap](ROADMAP.md).

## Set up once

Install the toolchain and pinned parser from the
[README prerequisites](../README.md#dependencies-macos) before running this
command.

```sh
gmake setup
```

That bootstraps the venv, installs dependencies, locates the toolchain, verifies
your baserom's SHA1, splits the ROM, and points git at `.githooks/`, which is
what activates the clean-room gates. `core.hooksPath` is per-clone
configuration, not a tracked file, so **every fresh clone needs this once**.
`gmake hooks` does that step alone.

Full build instructions are in [`README.md`](../README.md).

For documentation and tooling work, install the pinned parser using the
README instructions, then use the setup target that needs no ROM.

```sh
gmake setup-tools
gmake cleanroom check-docs
```

This installs the Python dependencies, builds Workbench from the Git commit
pinned in `requirements.txt`, and initializes the tool submodules. The
documentation and tooling checks use that environment. Install the MIPS
toolchain from the README before `gmake check-tooling` so the ELF fixtures can
assemble and link. Tests that need a split ROM report their skips before
extraction. Run the complete release checks after setup and extraction.

## Make a change

1. Branch from `master`.
2. Establish an exact baseline: `gmake -j8 && gmake verify`.
3. Make one coherent change. IDO output can depend on source line numbers, so
   verify even a comment-only edit that adds or removes lines.
4. Run `tools/gates.sh` before committing, and `tools/gates.sh --promotion`
   if functions, symbols, data ownership or the build changed.
5. Run `gmake scoreboard` and commit the README diff if matching or naming
   counts changed.
6. Open a pull request. A maintainer reproduces it before merging.

Never pipe a gate's output: `gmake check-docs | tail -3` reports the exit status
of `tail`. `tools/gates.sh` keeps each gate's status and log apart. Never pass
`--no-verify`.

## Standards

- **Matched** means unmodified IDO output for the C in the tree, linked at the
  real offset, is byte-identical to the ROM
  ([ADR 0001](adr/0001-matching-standard.md)). No instruction word is edited
  after compilation ([ADR 0002](adr/0002-no-post-compile-instruction-editing.md)).
  A function that does not match is written under `#ifdef NON_MATCHING` with its
  `#pragma GLOBAL_ASM` fallback under `#else`; `gmake NON_MATCHING=1` compiles
  those bodies into `build_non_matching/`.
- **Evidence.** Every name states how it was established, using the four tiers in
  [the module map](modules.md): byte identity, call graph, string
  correspondence or structural inference. Declare the tier per symbol, in
  `docs/modules.md` and `symbol_addrs.us.txt`.
- **Provenance.** Names or bodies adapted from another decompilation carry a
  `PROVENANCE` note at the point of use ([clean-room policy](CLEANROOM.md)).
- **Counts are recomputed**, never copied forward. `gmake check-docs`
  re-derives the mechanical ones.
- **Compiler knowledge** goes in [the compiler notes](compiler/README.md#adding-a-rule)
  once an exact result or a controlled experiment proves it.
- **Unnatural C** that is needed for a match is commented at the point of use
  and listed in the [source review queue](cleanup-queue.md).

Settled policy is recorded in the [decision records](adr/README.md). Change a
decision with a new record rather than by working around it.

## Checks

| Command | Checks | Needs a build? | Enforced by |
|---|---|---|---|
| `gmake verify` | ROM rebuilds byte-identically (SHA1 `507341c0a40ca3e9a7cee969b396ee53facfb548`) | yes | manual |
| `gmake cleanroom` | no ROM-derived content in the worktree/index/range | no | pre-commit, pre-push, CI |
| `gmake check-docs` | derived numbers in the docs (`docs/modules.md` etc.) match the tree | no† | CI ([`docs.yml`](../.github/workflows/docs.yml)) |
| `gmake check-scoreboard` | README's generated Progress block matches what the tree produces right now | yes | manual only; CI runs the `--check-partial` subset, which does not need a build (see [`scoreboard.yml`](../.github/workflows/scoreboard.yml) and the note below) |
| `gmake audit-decoders` | the clean-room content detectors aren't inventing words that aren't there (run after touching `tools/cleanroom_detectors.py`, not instead of `cleanroom`) | no | manual |
| `gmake check-fixtures` | the other direction: real ROM in every encoding at every wrap width is *still caught*, which `audit-decoders` is structurally blind to. Fixtures are synthesized from `baseroms/mickey.us.z64` at run time and never written to disk, so it can never run in CI. Run it with `audit-decoders`, not instead of it | no (needs a baserom) | manual |
| `gmake check-reference-builds` | a local reference-decomp farm still hashes to the digests `tools/reference-builds.lock` pins, i.e. is the farm the 190 tier-A names were mined from. Needs the farm, which is out of tree by design, so it can never run in CI. `gmake reference-builds` rebuilds one from the pins; see [`references.md`](references.md) | no (needs the farm and its baseroms) | manual |
| `gmake overlay-tables` | decodes the four overlay ROM blocks and re-asserts the layout [the overlay system](overlays.md#where-the-tables-are-in-rom) states: the reloc count word, 370 of 375 call sites holding a real `jal`, the 107-fold module gap arithmetic. Needs a baserom, so it can never run in CI | no (needs a baserom) | manual |
| `gmake overlay-atlas` | regenerates the canonical 107-module manifest and 106 generated yaml code segments in memory and fails on drift | no (needs a baserom) | manual |
| `gmake overlay-donors` | validates complete DKR v77/v80 and JFG results for all 107 overlays against pinned metadata; does not need the farm | no | `check-docs` |
| `gmake overlay-donors-scan-check` | reruns those object comparisons and fails if the committed donor ledger differs | no (needs the reference farm and Mickey baserom) | manual before overlay adoption |
| `gmake prune-asm` | deletes the `asm/` files splat orphaned: `asm/<tu>.s` for a subsegment that is now `c`, and any `asm/nonmatchings/` file no `#pragma GLOBAL_ASM` names. Run by every split, so it is rarely invoked by hand; without it `gmake progress` under-reports | no | every `extract`/split |
| `gmake progress` | the same matched-function/byte/symbol counts as the scoreboard, without touching README.md | yes | manual |
| `gmake scoreboard` | regenerates README's Progress block from the tree (run it, then commit, whenever matching progress changes) | yes | manual |
| `gmake clean` | removes `build/` only | no | manual |
| `gmake distclean` | `clean`, plus the *extracted* state: `asm/`, `assets/`, the linker script and the auto-generated `undefined_*.us.txt`. Recovering needs `gmake extract`, which needs a baserom | no | manual |

† `check-docs`'s jump-table count needs `asm/` and is skipped, not failed,
before `gmake extract` has run.

**Why `check-scoreboard` can't be a full CI job.** It needs a linked ELF, and
producing one needs `gmake extract` to split `asm/` out of a baserom, which
[`CLEANROOM.md`](CLEANROOM.md) forbids committing. `--check-partial` (wired
into [`scoreboard.yml`](../.github/workflows/scoreboard.yml)) is the strongest
subset that runs without one: it recomputes the block's two non-ELF-derived
figures (the adopted-symbol count from `symbol_addrs.us.txt` and the
matched-TU list from `src/`) using the real generator, and separately checks
the committed block's own arithmetic (each ratio's percentage against its own
numerator/denominator, the per-area rows summing to the total row). It cannot
catch drift in the ELF-derived figures: functions/bytes matched, the per-area
breakdown. Only `gmake check-scoreboard`, run locally by whoever matched the
function, catches that.

† `check-docs`'s jump-table count needs `asm/` and is skipped, not failed,
before `gmake extract` has run.

CI runs the clean-room sweep, `check-docs` and the part of `check-scoreboard`
that needs no build. A full scoreboard check needs a linked ELF, which needs a
ROM, so run `gmake check-scoreboard` locally.

## The clean-room rule

Nothing ROM-derived is ever tracked in git: no disassembly, no instruction
text, no hexdumps or byte arrays of ROM bytes, no extracted assets, no ROM
images, no decompilation-workbench ledgers. [`CLEANROOM.md`](CLEANROOM.md) is
the policy: what may be consulted, what may be adopted, and how adopted
material is disclosed. Read it before taking a name or a function body from
another project.

It has gone wrong once: two workbench `ledger.jsonl` files reached the remote
with the ROM's own disassembly inside their diff-site records, and the fix was
a history rewrite. The gates below exist so that cannot recur. Everything
committed here is public as soon as it is pushed, and deleting a file in a later
commit does not unpublish it.

Also keep out of tracked files: absolute workstation paths, and anything that
only makes sense on one machine.

## The gates

| Where | What it scans |
|---|---|
| `.githooks/pre-commit` | the index, exactly what the commit would record |
| `.githooks/pre-push` | every commit tree in the push, not just the tip |
| `.github/workflows/cleanroom.yml` | the same, on every push and pull request |

All three run `tools/cleanroom_check.sh`, which looks for ROM/asset paths,
tracked files under `.decomp-workbench/`,
non-text blobs, oversized files, MIPS instruction text, bare machine-word
runs, machine words written adjacently or spread across the 32-bit space in
any encoding, hexdump-shaped lines, base64 blobs by longest run and by volume,
and an aggregate word budget across each tree. Thresholds are measured against
this repository's whole history on one side and the purged ledgers plus an
evasion fixture set on the other; the numbers and their margins are in
`tools/cleanroom_detectors.py`.

The first two layers are client-side and the third is after the fact: hooks
are per-clone configuration, `--no-verify` steps over them, and by the time CI
speaks the objects are already published. They are depth against mistakes, not
a barrier against a determined bypass.

**Server-side, on `master`:** the GitHub ruleset `protect-master`
(id `20111399`, active) blocks force-push (`non_fast_forward`) and branch
deletion. That is the one layer that cannot be stepped over with `--no-verify`,
but it guards the *branch*, not the *content*: GitHub rejected a push ruleset
restricting by file path, extension or size with "only org-owned repos can have
push rules", which this personal fork is not. A required status check on
`master` remains the only way to block a bad push before it lands rather than
after, and would mean routing changes through pull requests; that workflow
change has not been made. One consequence: purging content from `master`'s
history again means disabling `protect-master` first and re-enabling it after.

Run it yourself before committing:

```sh
gmake cleanroom                                   # the worktree
gmake cleanroom CLEANROOM_ARGS=--staged           # the index
gmake cleanroom CLEANROOM_ARGS="--range A..B"     # a commit range
```

### What they catch, and what they don't

Measured against 400-word real-ROM fixtures, the content rules catch asm
listings, every hexdump format, C arrays (including `u`/`UL` suffixes and
underscore separators), machine words in prose or hex ranges or 16-bit halves
or octal or decimal, escaped byte strings, base64/base64url/base32/ascii85
(wrapped, or split across files), JSON ledgers, and leaks spread thinly across
a tree.

They do **not** catch:

| Hole | Measured limit |
|---|---|
| a padded sub-threshold trickle | the per-file word limit is 192, so one file carrying **191 machine words, about 764 bytes of ROM**, passes if it is padded enough to keep the aggregate's 12-words/KiB rate floor from counting it; eight such files carry about **6 KB** with the aggregate budget reading zero |
| digest-shaped hex strings | the first 64 per file are exempt; **87 digests, about 2.7 KiB per file** on the measured region, up to 141 / ~4.4 KiB on others, since what trips is the spread of the words they decode to |
| fewer than 64 hex halves pairs in a file | 63 pairs, about 252 bytes, is not caught *by that route* (the fixture is still caught by the layout rules) |
| deliberate steganography | undecidable in general |

Detecting arbitrarily-encoded data is undecidable, and these rules are
calibrated for mistakes rather than adversaries. [`CLEANROOM.md`](CLEANROOM.md)
lists the limits with their measurements, and names the structural guarantees: the
path rules, the ROM path and binary rules, the
tool-level ledger redaction, this policy, and `protect-master`.

**Do not use `--no-verify`**, and do not lower a threshold to get a file
through. If a file is a real false positive, restructure it or add an
allowlist entry in `tools/cleanroom_detectors.py` with a reason. If something
ROM-derived is already committed, it must be rewritten out of history; a
commit that deletes the file still ships its bytes to anyone who fetches.

## Overlay build flow

Mickey uses a runtime overlay linker from the same Rare engine lineage as JFG,
but it does **not** copy JFG's host-side overlay build. There is one build graph
and one canonical final linker invocation, preceded by a distinct analysis link:

1. `config/overlays.us.json` records each module's measured ROM ranges and
   ownership. `tools/overlay_atlas.py` checks that data against the generated
   overlay block in `mickey.us.yaml`.
2. Splat turns that block into ordinary inputs under `src/overlays/oNNN/`,
   `asm/overlays/oNNN/`, and `assets/overlays/oNNN/`, plus `mickey.us.ld`.
3. The root Makefile's normal C, assembly, and binary-wrapper rules produce
   objects. `mk/overlays.mk` contains only measured per-overlay-object compiler
   flags and reviewed ELF normalization; it is an included policy table, not
   another build graph or linker. Every non-idempotent overlay rule consisting
   only of `objcopy --redefine-sym` is declared in
   `config/normalizations/overlay-symbol-aliases.us.json`; the checked-in
   `mk/overlay_aliases.generated.mk` include is its deterministic projection.
   Rules that also trim sections or filter/rebind relocations remain explicit
   in `mk/overlays.mk` so their ordered command chains stay visible. A
   resident-call placeholder rename that no hand rule spells is generated by
   `gmake overlay-syms` into `mk/overlay_resident_rebinds.generated.mk` and
   applied after POSTPROCESS without a manual regeneration pass between links.
4. The ordinary Splat script first links `build/runlink/bootstrap.elf` and
   its map using the retained metadata inputs. The guarded packer emits exact
   main/ORT/header and per-module relocation bins, retaining its named borrowing
   ledger. `tools/runlink_metadata_link.py` maps exactly those metadata selectors
   into `build/runlink/final.ld`; compiled code/data inputs stay unchanged.
5. The ordinary final link produces `build/mickey.us.elf` from those code/data
   objects and generated metadata wrappers. Its map must contain the complete
   generated metadata set and no retained metadata consumers. Allocated sections
   and program symbols must equal the bootstrap; `objcopy` and `n64crc` produce
   the one exact ROM. This fixed-layout transition retains bootstrap/oracle
   dependencies and does not establish source-only generation or general relayout.

`src/main/runlink.c` is the reconstructed code that loads and relocates modules
on the console at runtime. JFG is disclosed evidence for parts of that engine
code, while Mickey's own tables, atlas, generated linker script, and exact ROM
comparison define this repository's build. The detailed runtime mechanism is
documented in [`overlays.md`](overlays.md); the host-build source of truth is
the generated overlay block in `mickey.us.yaml`.

For build debugging, start in the root Makefile: source discovery,
generic recipes, and the sole final link are all there. Consult
`mk/overlays.mk` only when one overlay object needs a measured flag, trim, or
symbol/relocation normalization.

After changing the pure alias manifest, refresh and verify its projection:

```sh
tools/render_overlay_aliases.py --write
tools/render_overlay_aliases.py --check
```

The renderer rejects unknown schema fields, malformed source or destination
symbols, duplicate object targets, duplicate sources or destinations within a
target, and order-dependent alias chains. Do not edit the generated include
by hand or add trim/filter/rebind commands to the manifest. `gmake check-docs`
runs the render check, and `gmake check-tooling` includes the focused renderer
tests.

## Overlay donor-first workflow

Before naming or decompiling any overlay function:

1. identify it as `(overlay, section, offset)` from
   `config/overlays.us.json`; the shared synthetic VMA is not a unique runtime
   address;
2. run `gmake overlay-donors-scan-check`, which rechecks every overlay against
   the pinned DKR v77, secondary DKR v80, and JFG object surfaces;
3. consult DKR first for game-code structure and terminology because it is the
   complete closest-lineage decomp, then use JFG where its overlay/runtime
   layout is closer;
4. cite the exact object/name when bytes match, or label the comparison
   semantic when only systems, strings, or call shape correspond. A donor's
   generated placeholder is never an adopted name.

`gmake overlay-donors` is the farm-free integrity check for the committed
107-row-per-donor ledger. The scan-check is the stronger maintainer check and
requires the out-of-tree reference builds described in `references.md`.

## Promoting an overlay function

This applies to any change that replaces an overlay's assembly with C. An
overlay promotion regenerates *before* it builds, and the errors from a skipped
step do not name it.

```sh
# 1. Write the atlas. It derives each text-ownership row from the source.
#    `gmake extract` refuses to run while config/overlays.us.json is stale.
#    A translation unit left holding both exact C and a GLOBAL_ASM fallback
#    also needs the C range in MIXED_TU_EXACT_C_RANGES (tools/overlay_atlas.py).
gmake overlay-atlas-write
.venv/bin/python tools/refresh_atlas_digest.py

# 2. Re-extract. Removing a GLOBAL_ASM pragma leaves splat's .s behind.
gmake extract

# 3. Regenerate the relocation surface. Commit both outputs:
#    overlay_undefined_syms.us.txt and mk/overlay_resident_rebinds.generated.mk.
gmake overlay-syms

# 4. Build and verify.
gmake -j8 && gmake verify

# 5. Confirm.
gmake check-overlay-syms
gmake promotion-proof SYMBOL=<symbol>
```

`check-overlay-syms` detects drift in already generated files, so it cannot
catch a promotion that never ran `overlay-syms`.

**Overlay objects do not depend on `mk/overlays.mk`.** After editing a
`POSTPROCESS` rule there, remove the object. The one generated include,
`mk/overlay_resident_rebinds.generated.mk`, is a dependency.

**A resident call's rename is a declared rule.** An overlay is linked at
`0xF0000000` and cannot `jal` a resident entry point directly, so each such call
goes through a `<name>_oNNNReloc` placeholder. The object's `POSTPROCESS` rule
spells the rename, or `gmake overlay-syms` writes it into the generated include.
A link failing with `R_MIPS_26 ... relocation truncated to fit` against resident
symbols means that surface is stale. A diff that turns a `<name>_oNNNReloc` back
into a bare name is a bug; do not commit it.

**A same-module call can still be a `SYMBOL` relocation record.** Then the C
must name a `*Reloc` placeholder rather than the in-module definition. Otherwise
the function can score zero masked words and still fail `gmake verify` by two.
Check each call site's record `op_name` with `tools/overlay_tables.py`; "same
module, therefore a direct `jal`" is false per call site. In overlay 2,
`func_overlay_002_F0001A94_185888C` has both kinds. Any `UNRESOLVED` line from
`gmake overlay-syms` is a source error, and the generator exits nonzero.

**A generically named `D_` symbol can collide across overlays.** The link does
not complain: promoting an overlay 22 function that referenced `D_EE0` once
rewrote two words of overlay 29, whose stored addend for that name differed.
Give the promoted overlay its own placeholder, and check any new `D_` reference
against the other overlays.

## Auditing post-compile steps: `tools/postprocess_audit.py`

`tools/postprocess_audit.py` is what makes ADR 0002 enforceable rather than
aspirational. It does not parse the Makefile by hand; it asks `gmake -p -q`
to expand every rule and reads the target-specific `POSTPROCESS = ...`
assignments straight out of that expansion, then classifies each one:

- **`altered`** — touches instruction words (`normalize_elf_instructions.py`,
  `normalize_o63_*.py`, `resize_elf_function.py`,
  `extend_elf_function_to_text.py`, `patch_elf_words.py`, a section-rewriting
  `objcopy` (`--update-section`, `--add-section`, `--change-section`, or
  `--set-section-flags`/`--remove-section` on `.text`).
  Forbidden by ADR 0002, and enforced: `tools/progress.py` withdraws the
  scoreboard credit of every such object the atlas would otherwise count
  (`credit_refusals`; an overlay object loses its ownership range, a resident
  object the functions its `.text` defines), classifying live from the
  Makefile so a stale JSON cannot restore it, and `--check-credit` (run by
  `gmake check-docs`) fails while one exists.
- **`metadata`** — everything ADR 0002 permits: ELF header/ABI bits, symbol
  renames, section trimming, relocation filter/rebind, and digest-guarded
  section externalization. An absolute anchor changes the ELF symbol used
  by the linker.
- **`review-required`** — a helper the classifier does not know, or arguments
  it cannot parse. Fails closed: never silently `metadata`.

`trim_elf_bss.py` is a reviewed metadata step. It accepts only writable,
allocated, non-executable `SHT_NOBITS` BSS, and removes precisely the compiler's
alignment tail after the final sized typed object. Its writes are limited to
section size/alignment and the section symbol's size; typed-object symbols and
initialized bytes remain unchanged. The caller still needs independent evidence
for the C storage ownership. The helper's synthetic byte-difference test checks
that contract and its refusal tests preserve the input object.

When one input owns the module's BSS, its text can carry BSS-relative offsets
in ordinary HI16 and LO16 records against the local section symbol.
`filter_elf_relocations.py` with `--section-relative-bss` checks the section
and offsets and removes those records from the matching-link copy. The packer
continues to consume the original compiler relocations with the actual BSS
placement. Promotion captures and replays the recipe so the filter must match
the compiled sites. O057 uses this form.

To bind compiler-private literals or jump tables to the copy a module's
retained rodata already ships, keep the compiler's addends and move the base
into a symbol instead of into the instructions: `objcopy --add-symbol
<pool>Reloc=<offset>,global`, `rebind_elf_relocations.py` every `.text`
relocation against `.rodata` to it, then `externalize_elf_section.py` by
digest with no anchor (overlay 11's `func_overlay_011_F0000150_1868998` is
the pattern). `gmake overlay-syms` also writes a `<pool>Reloc` value line,
derived from the shipped words, and a linker-script assignment overrides the
object's own definition, so the link uses the generated value; the
`--add-symbol` offset only gives the rebind a symbol to name.

Run it these ways:

```sh
tools/postprocess_audit.py            # table to stdout
tools/postprocess_audit.py --write    # refresh config/postprocess-audit.us.json
tools/postprocess_audit.py --check    # fail if that JSON is stale
tools/postprocess_audit.py --check-credit # fail if credited code is altered
tools/postprocess_audit.py --check-redefines # reject duplicate objcopy targets
```

`gmake check-docs` runs the credit and redefine checks automatically. When
multiple input symbols are present, GNU `objcopy` rejects the shared
destination; even when only one is emitted, an accidental many-to-one mapping
can erase distinct runtime relocation identities that happen to share an
encoded addend. The checker therefore requires every destination to be unique
within an `objcopy` invocation.

`config/postprocess-audit.us.json` is the committed result: one row per
object carrying a `POSTPROCESS` override, its class, tool list, and
(where known) its `(overlay, offset, size)` ownership joined from
`config/overlays.us.json`. `c_owned` means the atlas assigns the range to C;
`nonmatching` records a guarded fallback; `matched_c` is true only when the
range is C-owned and not `NON_MATCHING`. Its `summary.by_class` is the
current count per class; read it there rather than from this page. The
invariant `gmake check-docs` holds is that no credited row is `altered`,
which is the mechanical proof that the ADR 0002 conversion reached every
object in the tree, not just the functions the documents describe.

## Publishing (maintainers)

`origin` is public and canonical, and `master` is what ships. Never force-push
it. The `upstream` remote, where configured, is the repository this project was
forked from; never push there.

From a clean checkout with the tools and ROM installed:

```sh
tools/gates.sh --promotion
gmake check-runlink-tables check-runlink-kit check-editable-layout
git push origin master
```

Run the checks on the exact commit being pushed. After a merge, run them on the
merge result: a merge can combine two generated files in a way neither branch
produced. Then confirm the CI runs passed.
