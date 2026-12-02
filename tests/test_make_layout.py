#!/usr/bin/env python3
"""Keep the host build graph separate from per-overlay object policy."""

from pathlib import Path
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
MAKEFILE = ROOT / "Makefile"
OVERLAY_POLICY = ROOT / "mk" / "overlays.mk"
NEW_LANE = ROOT / "tools" / "new_lane.sh"


class MakeLayoutTests(unittest.TestCase):
    def test_tooling_gate_uses_discovery_once_without_duplicate_suites(self) -> None:
        text = MAKEFILE.read_text(encoding="utf-8")
        recipe = text.split("check-tooling:\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(recipe.strip(),
                         "$(PYTHON) $(TOOLS_DIR)/run_tool_tests.py "
                         "$(CHECK_TOOLING_ARGS)")
        self.assertNotRegex(OVERLAY_POLICY.read_text(encoding="utf-8"),
                            r"(?m)^check-tooling:")

    def test_root_includes_overlay_policy_once(self) -> None:
        text = MAKEFILE.read_text(encoding="utf-8")
        self.assertEqual(1, text.count("include mk/overlays.mk"))
        self.assertNotRegex(
            text,
            re.compile(
                r"^\$\(BUILD_DIR\)/\$\(SRC_DIR\)/overlays/",
                re.MULTILINE,
            ),
        )

    def test_overlay_policy_contains_no_link_graph(self) -> None:
        text = OVERLAY_POLICY.read_text(encoding="utf-8")
        self.assertIn(
            "$(BUILD_DIR)/$(SRC_DIR)/overlays/%.c.o: MIPSISET :=",
            text,
        )
        self.assertNotIn("$(TARGET).elf:", text)
        self.assertNotIn("mips64-elf-ld", text)

    def test_c_recipe_applies_declared_rebinds_after_postprocess(self) -> None:
        # The resident-call renames in mk/overlay_resident_rebinds.generated.mk
        # replace an in-place objcopy that ran after the whole build, so they
        # must run after every POSTPROCESS step, in every compile of a C object.
        text = MAKEFILE.read_text(encoding="utf-8")
        recipe = text.split("\n$(BUILD_DIR)/%.c.o: %.c ", 1)[1].split("\n\n", 1)[0]
        self.assertLess(recipe.index("$(RUN_POSTPROCESS)"),
                        recipe.index("$(RUN_SURFACE_REBIND)"))
        self.assertIn("SURFACE_REBIND := @:", text)

    def test_overlay_syms_builds_every_object_before_generating(self) -> None:
        # The parent make parses before extraction creates the binary input.
        # Exercise the production recipes against that ordering.
        text = MAKEFILE.read_text(encoding="utf-8")
        targets = ("overlay-syms", "check-overlay-syms")
        rules = []
        for target in (*targets, "overlay-symbol-objects"):
            start = text.index("\n" + target + ":") + 1
            rules.append(text[start:].split("\n\n", 1)[0])
        makefile = """\
SPLAT_STAMP := split.stamp
PYTHON := sh
TOOLS_DIR := tools
O_FILES := $(patsubst %,build/%.o,$(wildcard assets/*.bin))

split.stamp:
	mkdir -p assets
	touch assets/late.bin $@

build/%.bin.o: %.bin
	mkdir -p $(@D)
	cp $< $@
"""
        for target in targets:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                (work / "Makefile").write_text(makefile + "\n\n" + "\n\n".join(rules) + "\n")
                (work / "tools").mkdir()
                (work / "tools" / "reloc_surface.py").write_text(
                    "test -f build/assets/late.bin.o\n"
                )
                result = subprocess.run(
                    ["gmake", target], cwd=work, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_root_owns_the_single_final_link(self) -> None:
        text = MAKEFILE.read_text(encoding="utf-8")
        self.assertEqual(1, len(re.findall(r"^\$\(TARGET\)\.elf:", text, re.MULTILINE)))

    def test_lane_is_marked_before_tracked_checkout(self) -> None:
        text = NEW_LANE.read_text(encoding="utf-8")
        noindex = text.index("dest=$display_dest.noindex")
        worktree = text.index("worktree add -q --no-checkout")
        marker = text.index(': > "$dest/.metadata_never_index"')
        read_tree = text.index('read-tree "$base_commit"')
        checkout = text.index("checkout-index --all")
        compatibility_link = text.index('ln -s "$(basename "$dest")"')
        self.assertLess(noindex, worktree)
        self.assertLess(worktree, marker)
        self.assertLess(marker, read_tree)
        self.assertLess(read_tree, checkout)
        self.assertLess(checkout, compatibility_link)


if __name__ == "__main__":
    unittest.main()
