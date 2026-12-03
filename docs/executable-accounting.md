# Executable-byte accounting

The scoreboard weights functions by their executable size
([ADR 0003](adr/0003-scoreboard.md)). The overlay atlas and the linked ELF also
contain alignment bytes that no instruction executes. This document defines
which of those bytes the scoreboard excludes and how the exclusion is checked.

## The manifest

`config/nonexecutable-ranges.us.json` lists every excluded range. Each entry is
a reviewed decision about one owner and one extent in the authenticated US ROM.
Zero words, an assembly owner or a file name never make a range excludable on
their own.

| Kind | What it covers |
|---|---|
| `overlay-padding` | An overlay padding owner such as `overlay_001_padding`: the alignment words after a module's last function, which a compiled C object does not emit |
| `resident-alignment-identity` | A resident symbol that names only an alignment gap between two functions |

The manifest's schema also accepts `overlay-trailing-alignment` and
`resident-trailing-alignment` entries, for alignment inside an owner after its
last return. The current manifest has none.

The single resident entry is `func_8005800C`. `osFlashReadArray` ends at
`0x80058008` with a return and its delay slot, and the next function starts at
`0x80058010`. The splat label names the last four bytes of that eight-byte
gap. No source,
header, pointer literal, call, branch, address construction or runtime export
refers to it. That review covers every observed reference form. It does not
exclude a computed jump into the gap, and none is known.

A matched C object ends at its final return, so its alignment words belong to
a separate padding owner. Functions that end before alignment, such as
`func_8003C80C` and `func_800180B4`, therefore need no entry.

## Rules

- An exclusion changes the denominator and the counts only. It never changes
  matched credit, the ROM, instructions, linker layout or the atlas.
- Matched ranges and verified assembly cannot intersect an exclusion. A
  credited symbol cannot carry an exclusion entry.
- Nonzero bytes invalidate an entry. Delay-slot nops, executable zero words and
  unknown all-zero functions stay counted.
- A changed owner or category needs a new review. The tools refuse to move
  credited bytes on their own.

## Checks

`tools/executable_accounting.py` validates the manifest: schema, ROM identity,
non-overlap and exact atlas ownership. `tools/progress.py` applies the same
effective sizes to the denominator, the five categories, function counts and
area reports. The README scoreboard prints the physical text size and the
excluded total beside the executable score.

`gmake check-scoreboard` runs the full check against the current ELF and the
authenticated ROM. CI runs the partial check, which validates the manifest and
the arithmetic of the committed scoreboard without a ROM.
