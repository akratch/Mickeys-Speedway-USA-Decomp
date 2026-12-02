"""Checks for the atlas inputs recorded by the pinned donor scan."""

import contextlib
import copy
import io
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import overlay_donor_scan as scan


class DonorAtlasTests(unittest.TestCase):
    def setUp(self):
        self.atlas = scan.load_json(scan.ATLAS)
        self.report = scan.load_json(scan.REPORT)

    def validate(self, atlas):
        with mock.patch.object(scan, "load_json", return_value=atlas):
            with contextlib.redirect_stdout(io.StringIO()):
                return scan.validate(self.report)

    def test_ownership_changes_preserve_the_donor_search(self):
        changed = copy.deepcopy(self.atlas)
        changed["modules"][0]["text_ownership"] = []
        changed["modules"][0]["data_rodata_ownership"] = []
        self.assertTrue(self.validate(changed))

    def test_search_window_and_rom_changes_require_a_rescan(self):
        changed = copy.deepcopy(self.atlas)
        text = changed["modules"][0]["sections"]["text"]
        text["start"] = hex(int(text["start"], 0) + 4)
        self.assertFalse(self.validate(changed))

        changed = copy.deepcopy(self.atlas)
        changed["source"]["sha1"] = "0" * 40
        self.assertFalse(self.validate(changed))

    def test_housekeeping_verifies_without_rewriting_the_report(self):
        path = Path(scan.REPORT)
        before = path.read_bytes()
        result = subprocess.run(
            [sys.executable, str(Path(scan.REPO) / "tools/refresh_atlas_digest.py")],
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
