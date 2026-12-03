# Instructions for coding agents

*Mickey's Speedway USA*, a clean-room matching decompilation. The US ROM rebuilds
byte-identically, and every commit must keep it that way. Matching is complete;
open work is in [the roadmap](docs/ROADMAP.md).

Read [the contribution guide](docs/CONTRIBUTING.md) before changing source, and
[the clean-room policy](docs/CLEANROOM.md) before using anything from elsewhere.
Settled policy is in [the decision records](docs/adr/README.md). Where this file
and a record disagree, the record wins.

## Repository

- `origin` is `git@github.com:akratch/Mickeys-Speedway-USA-Decomp.git`. It is
  **public** and canonical; `master` is what ships. A push publishes
  immediately. Never force-push `origin`.
- The `upstream` remote, where configured, is the repository this project was
  forked from. Never push there.
- Commit or push only when asked.

## Nothing ROM-derived is ever tracked in git

Not asm, not instruction text, not hexdumps, not extracted assets, not workbench
ledgers. Not temporarily, not to show a diff, not inside a JSON blob.

| Never track | |
|---|---|
| `asm/`, `assets/`, `expected/`, `baseroms/` | splat output and ROM images |
| `*.z64` `*.n64` `*.v64` `*.bin` | ROM images and extracted binaries |
| `.decomp-workbench/`, `.codex/` | local tool state |
| instruction text | mnemonics and operands, in any file or format |
| hexdumps, byte arrays, base64 of ROM bytes | the same content in another form |
| `tools/ido/`, `tools/binutils/` | proprietary toolchain binaries |

Quoting a couple of instructions in a comment to explain a name is fine. Pasting
a function's disassembly is not.

- No absolute workstation paths in tracked files.
- **Never pass `--no-verify`.** Never lower a clean-room threshold to make a
  file pass.
- Anything leaked is forbidden. The permitted published decompilations are named
  in [the clean-room policy](docs/CLEANROOM.md); adapted material carries a
  `PROVENANCE` note at the point of use.

## Working rules

```sh
gmake setup          # once per checkout; needs your ROM at baseroms/mickey.us.z64
gmake -j8            # build/mickey.us.z64
gmake verify         # byte comparison
tools/gates.sh       # before every commit: verify, cleanroom, docs, tool tests
tools/gates.sh --promotion   # after changing functions, symbols, data or build
```

- Use `gmake`; the `make` that ships with macOS is too old.
- Never pipe a gate's output. The pipe's exit status hides the failure.
- IDO output can depend on line numbers. Run `gmake verify` after any change to
  a source or header file, including comments.
- A change to a `Makefile` flag does not rebuild objects. Remove the affected
  objects before trusting `verify`.
- An overlay promotion regenerates before it builds. Follow
  [the sequence](docs/CONTRIBUTING.md#promoting-an-overlay-function).
- Counts in documents are derived from the tree. Recompute them.
- Identify overlay functions by overlay, section and offset. Overlays share a
  synthetic address.
- Do not run a built ROM in an emulator or device as validation.

A reference written as `matching-complete:path` names a file in the git tag
`matching-complete`, which preserves the records of the matching effort.
