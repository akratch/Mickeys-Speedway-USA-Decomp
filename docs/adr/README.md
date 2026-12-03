# Architecture Decision Records

This directory records the decisions the project owner made on 2026-08-24,
reviewing `matching-complete:docs/acceleration-survey.md`, particularly §13's survey of what
the published N64 decomps (DKR, JFG, BK, PD, dp64) actually do. These
files are the durable record of *what was decided and why*; they are not
re-opened to relitigate a decision, only superseded by a new ADR when the
decision changes.

## Format

Each ADR is one file, `NNNN-short-title.md`, numbered sequentially and never
renumbered or reused. MADR-style, short (the target is 40-90 lines):

```
# NNNN. Title

Status: Accepted | Superseded by NNNN | Retired | Deprecated
Date: YYYY-MM-DD

## Context

What situation forced a decision, and what was actually measured (a
citation to the survey section, a repo, a number) rather than asserted.

## Decision

What was decided, stated as an instruction someone can follow without
having read the context.

## Consequences

What this changes in the tree, what it does not change, and any follow-up
work the decision creates.
```

A decision is written down once it is made; it is not deferred pending
implementation. Where a decision requires code or doc changes elsewhere in
the tree, the ADR says so under Consequences and the follow-up is tracked
the ordinary way (a commit, a roadmap item), not by leaving the ADR
"Proposed."

## Index

A retired record described how the matching effort was run. It no longer governs
anything. The tools it names are in the `matching-complete` tag, as are some
named by other records written before December 2026.

| ADR | Title |
|---|---|
| [0001](0001-matching-standard.md) | Matching standard |
| [0002](0002-no-post-compile-instruction-editing.md) | No post-compile instruction editing |
| [0003](0003-scoreboard.md) | Scoreboard |
| [0004](0004-build-parallelism.md) | Build parallelism |
| [0005](0005-work-prioritisation.md) | Work prioritisation (retired) |
| [0006](0006-overlay-source-layout.md) | Overlay source layout |
| [0007](0007-matching-tools.md) | Matching tools |
| [0008](0008-provenance.md) | Provenance |
| [0009](0009-model-routing-and-agent-operation.md) | Model routing and agent operation (retired) |
| [0010](0010-commit-discipline.md) | Commit discipline |
| [0011](0011-cross-lane-knowledge-and-task-budgets.md) | Cross-lane knowledge and task budgets (retired) |
| [0012](0012-known-sources-and-reusable-knowledge.md) | Known sources and reusable compiler knowledge |
| [0013](0013-three-session-crew-control.md) | Three-session crew control (retired) |
| [0014](0014-pipelined-handoff-work.md) | Pipelined handoff work (retired) |
| [0015](0015-verified-lane-bootstrap-cache.md) | Verified lane bootstrap cache (retired) |
| [0016](0016-raw-asm-tu-pipeline-and-standing-sweep.md) | Raw-assembly TU pipeline and standing sweep (retired) |
| [0017](0017-causal-exploration-and-risk-proportional-validation.md) | Causal exploration and risk-proportional validation |
| [0018](0018-progress-based-stopping.md) | Progress-based stopping replaces the fixed attempt cap (retired) |
| [0019](0019-preserve-retail-loop-defect.md) | Preserve the authenticated overlay 45 retail loop defect |
| [0020](0020-maintaining-exact-source.md) | Maintenance of already-exact source |
| [0021](0021-source-module-linking.md) | Source modules linked with runtime section-relative addresses |
| [0022](0022-cross-input-local-data.md) | Bounded cross-input LOCAL data references |
| [0023](0023-grouped-local-data-prefix.md) | Complete mixed data prefixes with ordered LOCAL providers |
| [0024](0024-ordinary-data-producer-inventory.md) | Authenticate complete ordinary data inputs in producer inventory |
| [0025](0025-proved-nonexecutable-compiler-end-padding.md) | Source-proved nonexecutable compiler end padding |
| [0026](0026-readonly-local-aggregate.md) | One mixed aggregate with an actual read-only LOCAL provider |
| [0027](0027-source-literal-array-bounds.md) | Source-authenticated bounds for complete literal-array inputs |
| [0028](0028-mixed-storage-local-provider-group.md) | One mixed-storage whole-provider LOCAL group |
| [0029](0029-two-object-local-data.md) | Two genuine DATA objects with a mixed LOCAL provider group |
| [0030](0030-source-backed-encoded-address-values.md) | Source-backed encoded-address linker values |
| [0031](0031-pointer-array-scalar-local-group.md) | A pointer array and three scalar DATA owners |
| [0032](0032-source-authenticated-callback-data.md) | Source-authenticated mixed callback DATA |
