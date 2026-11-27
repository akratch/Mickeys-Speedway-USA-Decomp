"""Behavior of toolchain setup with and without a separate reference checkout."""

from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest


SETUP = Path(__file__).resolve().with_name("setup_toolchain.sh")


class InstalledToolchainTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.tools = self.root / "tools"
        self.tools.mkdir()
        script = self.tools / SETUP.name
        shutil.copyfile(SETUP, script)
        self.command = ["bash", str(script)]
        self.env = dict(os.environ, DKR_PATH=str(self.root / "absent-reference"))

    def install_executable(self, name):
        executable = self.tools / name
        executable.parent.mkdir(exist_ok=True)
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o755)

    def test_setup_accepts_existing_pair_without_reference_checkout(self):
        self.install_executable("ido/cc")
        for tool in ("as", "ld", "objcopy", "objdump", "strip"):
            self.install_executable(f"binutils/mips64-elf-{tool}")
        result = subprocess.run(self.command, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Using existing IDO and MIPS binutils", result.stdout)

    def test_setup_rejects_an_incomplete_install(self):
        self.install_executable("ido/cc")
        result = subprocess.run(self.command, env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("No complete IDO and MIPS binutils pair", result.stderr)


if __name__ == "__main__":
    unittest.main()
