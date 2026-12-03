#!/usr/bin/env bash
# Run the pre-commit gates and report each one's TRUE exit status.
#
#   tools/gates.sh                # verify, cleanroom, check-docs, check-tooling
#   tools/gates.sh --promotion    # the above plus the promotion gates
#   tools/gates.sh verify check-docs
#   tools/gates.sh --staged       # cleanroom scans the index, not the worktree
#
# Never pipe a gate's output: `gmake check-scoreboard | tail -3` reports the
# exit status of `tail`, so a failed gate reads as a pass. This script keeps
# status and output apart and names every failing gate in its final verdict.
#
# Logs go to build/gates/<gate>.log ($GATES_LOG_DIR overrides, for tests).
#
# check-runlink-tables (in --promotion) rebuilds every module's relocation
# tables, the ORT and the main table from the objects and fails on any
# difference from the shipped ones that config/runlink-residuals.us.json does
# not list, and on any listed one that has gone (tools/runlink_pack.py). A
# source edit that fixes a residual therefore fails it too, by design: run
# `gmake runlink-residuals` and commit the shorter manifest.
#
# TWO FAILURES THAT ARE NOT THE TREE'S. check-promotion-proofs refuses with
# "proof inputs changed during census" when a source changed while it ran; it is
# retried once. check-objdiff-config reads the split tree on disk, so a leftover
# extract (an old .bin or .s the linker script no longer places) reads as a
# stale objdiff.json; the orphans are named, and deleting them is the fix.
set -uo pipefail
cd "$(dirname "$0")/.."

DEFAULT_GATES=(verify cleanroom check-docs check-tooling)
PROMOTION_GATES=(check-scoreboard check-overlay-syms check-objdiff-config check-nonmatching-builds check-promotion-proofs check-runlink-tables check-overlay-graph-local)

gates=()
staged=0
for a in "$@"; do
  case "$a" in
    --promotion) gates+=("${DEFAULT_GATES[@]}" "${PROMOTION_GATES[@]}") ;;
    --staged)    staged=1 ;;
    -h|--help)   sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*)          echo "gates.sh: unknown option $a" >&2; exit 2 ;;
    *)           gates+=("$a") ;;
  esac
done
[ ${#gates[@]} -eq 0 ] && gates=("${DEFAULT_GATES[@]}")

logdir=${GATES_LOG_DIR:-build/gates}
mkdir -p "$logdir"
failed=()

extra_gates=0
# Whitespace errors in the index, checked first because it needs no build.
if [ "$staged" -eq 1 ]; then
  mkdir -p "$logdir"
  if git diff --cached --check > "$logdir/whitespace.log" 2>&1; then
    printf 'PASS  %-26s %s\n' whitespace "$logdir/whitespace.log"
    extra_gates=$((extra_gates + 1))
  else
    printf 'FAIL  %-26s %s\n' whitespace "$logdir/whitespace.log"
    sed 's/^/      | /' "$logdir/whitespace.log" | tail -6
    echo
    echo "GATES FAILED: whitespace"
    echo "Do NOT commit. Do NOT pass --no-verify. Fix the gate."
    exit 1
  fi
fi

for g in "${gates[@]}"; do
  args=()
  if [ "$g" = cleanroom ] && [ "$staged" -eq 1 ]; then
    args=(CLEANROOM_ARGS=--staged)
  fi
  if [ "$g" = check-promotion-proofs ]; then
    jobs=$(sysctl -n hw.ncpu 2>/dev/null || nproc 2>/dev/null || echo 4)
    args+=(PROMOTION_CENSUS_ARGS="-j $jobs --require-coverage")
  fi
  # No pipe. The status below is gmake's own.
  gmake "$g" "${args[@]}" > "$logdir/$g.log" 2>&1
  status=$?
  retried=""
  if [ "$status" -ne 0 ] && [ "$g" = check-promotion-proofs ] \
      && grep -q "proof inputs changed during census" "$logdir/$g.log"; then
    echo "NOTE  $g: a source changed mid-census: stop other builds in this tree and rerun (retrying once)"
    mv "$logdir/$g.log" "$logdir/$g.first.log"
    gmake "$g" "${args[@]}" > "$logdir/$g.log" 2>&1
    status=$?
    retried=" (on retry; first attempt in $logdir/$g.first.log)"
  fi
  if [ "$status" -eq 0 ]; then
    printf 'PASS  %-26s %s%s\n' "$g" "$logdir/$g.log" "$retried"
  else
    printf 'FAIL  %-26s exit=%d  %s%s\n' "$g" "$status" "$logdir/$g.log" "$retried"
    sed 's/^/      | /' "$logdir/$g.log" | tail -6
    if [ "$g" = check-promotion-proofs ] && grep -q "proof inputs changed during census" "$logdir/$g.log"; then
      echo "      a source changed mid-census: stop other builds in this tree and rerun"
    fi
    if [ "$g" = check-objdiff-config ]; then
      # Name split files the linker script never places: a leftover extract
      # makes a clean tree read stale. Status of the helper is informational.
      "${GATES_PYTHON:-.venv/bin/python}" tools/objdiff_config.py --orphans > "$logdir/$g.orphans.log" 2>&1
      sed 's/^/      > /' "$logdir/$g.orphans.log"
    fi
    failed+=("$g")
  fi
done

if [ ${#failed[@]} -ne 0 ]; then
  echo
  echo "GATES FAILED: ${failed[*]}"
  echo "Do NOT commit. Do NOT pass --no-verify. Fix the gate."
  exit 1
fi
echo
echo "all $(( ${#gates[@]} + extra_gates )) gate(s) passed"
