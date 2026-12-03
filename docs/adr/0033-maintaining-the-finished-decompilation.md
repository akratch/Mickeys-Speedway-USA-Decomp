# 0033. Maintaining the finished decompilation

Status: Accepted
Date: 2026-12-03

## Context

The US executable rebuilds byte-identically, and every promoted function has a
proof of bytes and relocation identity. The tooling that ran the matching
effort has been removed from the tree: lane worktrees, assignment queues,
search sweeps, model routing and the landing scripts. Its records are in the
`matching-complete` tag.

Several records still describe that tooling. ADRs 0007, 0010 and 0017 decide
how matching searches were run and how parallel workers committed. ADR 0004
pairs a build decision that still holds with a lane-worktree requirement. ADR
0020 states how exact source is maintained, but routes the work through ADR
0011's assignment gate, which is retired.

## Decision

- ADRs 0007, 0010 and 0017 are retired. Their tools no longer exist.
- ADR 0004 stands for build parallelism: build with the machine's core count,
  for example `gmake -j8`. Its lane-worktree requirement is withdrawn. Run one
  build at a time in a checkout. Use a separate clone or worktree for
  concurrent work.
- This record supersedes ADR 0020. Maintenance of exact source follows these
  rules:
  - Establish an exact baseline before changing a function.
  - Preserve the ABI, storage identities, observable behavior and exact linked
    bytes, using stock compiler output only (ADRs 0001 and 0002).
  - A more natural form needs a semantic explanation as well as an exact
    compilation. Do not trade a match for a cleanup.
  - Report storage recovered and scaffolding removed separately from naming or
    readability changes.
- Every commit passes `tools/gates.sh`, and changes to functions, symbols,
  data ownership or the build pass `tools/gates.sh --promotion`. Hooks stay
  enabled. The [contribution guide](../CONTRIBUTING.md) is the procedure.

## Consequences

- ADRs 0004 and 0020 carry a status note that points here.
- Open work is tracked in the [roadmap](../ROADMAP.md) and the
  [source review queue](../cleanup-queue.md), not in assignment ledgers.
- ADRs 0001, 0002, 0003, 0006, 0008, 0012, 0019 and 0021 to 0032 are
  unchanged.
