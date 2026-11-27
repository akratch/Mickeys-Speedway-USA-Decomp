#!/usr/bin/env python3
"""Run one command with complete logs and a compact terminal receipt."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shlex
import subprocess
import sys
import time

from proof_artifacts import run_owned


LINK_LAYOUT_PREFIX = "link layout sha256: "


class LoggedRunError(ValueError):
    pass


def resolve_log(repo: Path, value: Path) -> Path:
    repo = repo.resolve()
    build = (repo / "build").resolve()
    path = value if value.is_absolute() else repo / value
    path = path.resolve()
    try:
        path.relative_to(build)
    except ValueError as exc:
        raise LoggedRunError("--log must remain under the repository build/") from exc
    return path


def tail_lines(path: Path, count: int) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return lines[-count:]


def run_logged(
    repo: Path,
    log_path: Path,
    label: str,
    command: list[str],
    *,
    tail_count: int = 30,
    link_layout: tuple[Path, Path, Path] | None = None,
) -> int:
    if not command:
        raise LoggedRunError("a command is required after --")
    if tail_count <= 0:
        raise LoggedRunError("--tail-lines must be positive")
    repo = repo.resolve()
    log_path = resolve_log(repo, log_path)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    layout = tuple(repo / path for path in link_layout) if link_layout else ()
    started = time.monotonic()
    with log_path.open("wb") as log:
        rendered = shlex.join(command)
        log.write(f"command: {rendered}\n".encode())
        log.flush()
        try:
            if layout:
                script_hash = hashlib.sha256(layout[0].read_bytes()).hexdigest()
            result = run_owned(
                command, cwd=repo, stdout=log, stderr=subprocess.STDOUT,
            )
        except OSError as exc:
            log.write(f"launch failed: {exc}\n".encode())
            print(f"{label} FAIL 0.0s log={log_path}", file=sys.stderr)
            return 127
        return_code = result.returncode
        if return_code == 0 and layout:
            try:
                script, elf, mapping = (hashlib.sha256(path.read_bytes()).hexdigest() for path in layout)
                if script != script_hash:
                    raise LoggedRunError("linker script changed during the link")
            except (OSError, LoggedRunError) as exc:
                log.write(f"\nlink layout evidence failed: {exc}\n".encode())
                return_code = 1
            else:
                log.write(f"\n{LINK_LAYOUT_PREFIX}{script} {elf} {mapping}\n".encode())
    elapsed = time.monotonic() - started
    status = "PASS" if return_code == 0 else "FAIL"
    stream = sys.stdout if return_code == 0 else sys.stderr
    print(f"{label} {status} {elapsed:.1f}s log={log_path}", file=stream)
    if return_code != 0:
        for line in tail_lines(log_path, tail_count):
            print(line, file=sys.stderr)
    return return_code


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--repo", type=Path, default=Path.cwd())
    result.add_argument("--log", type=Path, required=True)
    result.add_argument("--label", required=True)
    result.add_argument("--tail-lines", type=int, default=30)
    result.add_argument("--link-layout", nargs=3, type=Path, metavar=("SCRIPT", "ELF", "MAP"))
    result.add_argument("command", nargs=argparse.REMAINDER)
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    try:
        return run_logged(
            args.repo,
            args.log,
            args.label,
            command,
            tail_count=args.tail_lines,
            link_layout=args.link_layout,
        )
    except LoggedRunError as exc:
        print(f"run-logged: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    from proof_artifacts import run_cli
    raise SystemExit(run_cli(main))
