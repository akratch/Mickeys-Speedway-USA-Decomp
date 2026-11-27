#!/usr/bin/env python3

from __future__ import annotations

import contextlib
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

import run_logged


class LoggedRunTests(unittest.TestCase):
    def test_success_is_compact_and_retains_full_log(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            (repo / "build").mkdir()
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                status = run_logged.run_logged(
                    repo,
                    Path("build/success.log"),
                    "demo",
                    [sys.executable, "-c", "print('detail line')"],
                )
            self.assertEqual(0, status)
            self.assertIn("demo PASS", output.getvalue())
            self.assertNotIn("detail line", output.getvalue())
            self.assertIn("detail line", (repo / "build/success.log").read_text())

    def test_failure_prints_only_bounded_tail(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            (repo / "build").mkdir()
            error = io.StringIO()
            code = "import sys; print('old'); print('recent'); sys.exit(7)"
            with contextlib.redirect_stderr(error):
                status = run_logged.run_logged(
                    repo,
                    Path("build/failure.log"),
                    "demo",
                    [sys.executable, "-c", code],
                    tail_count=1,
                )
            self.assertEqual(7, status)
            self.assertIn("demo FAIL", error.getvalue())
            self.assertIn("recent", error.getvalue())
            self.assertNotIn("\nold\n", error.getvalue())

    def test_link_layout_is_recorded_only_for_stable_script(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            layout = (Path("layout.ld"), Path("build/demo.elf"), Path("build/demo.map"))
            log = Path("build/demo.log")
            (repo / layout[0]).write_bytes(b"script")
            outputs = ("from pathlib import Path\n"
                       "Path('build/demo.elf').write_bytes(b'elf')\n"
                       "Path('build/demo.map').write_bytes(b'map')\n")
            expected = run_logged.LINK_LAYOUT_PREFIX + " ".join(
                hashlib.sha256(data).hexdigest() for data in (b"script", b"elf", b"map"))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                status = run_logged.run_logged(repo, log, "link", [sys.executable, "-c", outputs],
                                               link_layout=layout)
                self.assertEqual(status, 0)
                self.assertEqual((repo / log).read_text().splitlines()[-1], expected)
                changed = outputs + "Path('layout.ld').write_bytes(b'changed')\n"
                status = run_logged.run_logged(repo, log, "link", [sys.executable, "-c", changed],
                                               link_layout=layout)
            self.assertEqual(status, 1)
            self.assertNotIn(run_logged.LINK_LAYOUT_PREFIX, (repo / log).read_text())
            self.assertIn("linker script changed", (repo / log).read_text())

    def test_log_must_remain_under_build(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            (repo / "build").mkdir()
            with self.assertRaises(run_logged.LoggedRunError):
                run_logged.resolve_log(repo, Path("outside.log"))

    def test_empty_command_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            (repo / "build").mkdir()
            with self.assertRaises(run_logged.LoggedRunError):
                run_logged.run_logged(repo, Path("build/demo.log"), "demo", [])


if __name__ == "__main__":
    unittest.main()
