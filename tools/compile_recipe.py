#!/usr/bin/env python3
"""The configured compile recipe of a translation unit, and its input identity.

Shared by the relocation surface, the promotion proofs and the runlink
toolchain: read a TU's real compiler command from Make, run bounded
subprocesses, record the literal include closure of a source file, and pin the
identity of the tools that produced an object.
"""
import hashlib
import os
import re
import shlex
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reloc_surface  # noqa: E402
import input_digests  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PYTHON = ROOT / ".venv" / "bin" / "python"

_LOADED_IMPLEMENTATIONS = input_digests.loaded_implementations(
    (("runner", __file__), ("receipts", input_digests.__file__),
     ("relocations", reloc_surface.__file__),
     ("overlay_call_context", ROOT / "tools/overlay_call_context.py"),
     *((n, ROOT / ("tools/" + n + ".py")) for n in
       ("canonical_data_owner", "canonical_bss_view", "storage_identity", "storage_view")),
     ("relocation_identity", reloc_surface.ri.__file__),
     ("overlay_table", reloc_surface.ot.__file__))
)
_TOOL_IDENTITY_LOCK = threading.Lock()
_PROCESS_TOOLS_PIN = None


def compiler_arguments(line: str, source: str, obj: str) -> tuple[str, ...]:
    """Preserve every real IDO flag, define and include in its original order."""
    words = shlex.split(line)
    if words.count("tools/ido/cc") != 1:
        raise ValueError("ambiguous configured IDO compiler")
    cc = words.index("tools/ido/cc")
    wrapped = (cc in (2, 3) and words[1] == "tools/asm-processor/build.py"
               and words[2:cc] in ([], ["--force"])
               and Path(words[0]).name.startswith("python"))
    if cc != 0 and not wrapped:
        raise ValueError("unsupported compiler wrapper; cannot reproduce the configured command")
    tail = words[cc + 1:]
    if wrapped:
        # asm-processor: cc -- assembler and its arguments -- IDO arguments.
        if not tail or tail[0] != "--":
            raise ValueError("unsupported asm-processor compiler command")
        tail = tail[tail.index("--", 1) + 1:]
    if any(token in {"&&", "||", ";", "|", ">", "2>"} or "$" in token for token in tail):
        raise ValueError("unsupported shell syntax in IDO argument tail")
    if source not in tail or "-o" not in tail:
        raise ValueError("cannot identify IDO input/output arguments")
    output_index = tail.index("-o")
    if output_index + 1 >= len(tail) or tail[output_index + 1] != obj:
        raise ValueError("unexpected IDO output path")
    del tail[output_index:output_index + 2]
    tail.remove(source)
    return tuple(tail)


def configured_arguments(source: Path, deadline: Optional[float] = None) -> tuple[str, ...]:
    """The IDO arguments Make would use for `source` now, or () if unreadable.

    `-W` treats the source as changed without touching its timestamp, so the
    dry run prints the real per-file recipe.
    """
    relative = source.relative_to(ROOT).as_posix()
    obj = f"build/{relative}.o"
    dry = bounded_capture(["gmake", "-n", "-W", relative, obj], deadline, check=True).stdout
    # gmake echoes the recipe verbatim, with the flags and object path on a
    # continuation line; join continuations before parsing.
    for line in dry.replace("\\\n", " ").splitlines():
        if obj in line and "tools/ido/cc" in line and re.search(r"-mips[0-9]", line):
            return compiler_arguments(line, relative, obj)
    return ()


def remaining_timeout(deadline: Optional[float], cap: float = 120) -> float:
    remaining = cap if deadline is None else min(cap, deadline - time.monotonic())
    if remaining <= 0:
        raise TimeoutError("whole-batch deadline reached")
    return remaining


def bounded_capture(args: list[str], deadline: Optional[float], *, check: bool = False,
                    cap: float = 120, env: Optional[dict] = None, cwd: Optional[Path] = None):
    """Capture a preparation command and terminate its entire group on timeout."""
    timeout = remaining_timeout(deadline, cap)
    end = time.monotonic() + timeout
    proc = subprocess.Popen(args, cwd=ROOT if cwd is None else cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, start_new_session=True, env=env)
    finished = False
    failure = None
    partial_output = ""
    try:
        while True:
            remaining = end - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(args, timeout)
            try:
                output, _ = proc.communicate(timeout=min(1, remaining))
                break
            except subprocess.TimeoutExpired as pending:
                partial_output = pending.output or partial_output
                continue
        finished = True
    except BaseException as error:
        failure = error
        raise
    finally:
        try:
            if not finished or proc.returncode:
                stop_process_group(proc)
                drained, _ = proc.communicate()
                partial_output = drained or partial_output
        finally:
            if failure is not None:
                # communicate() returns cumulative output: retain the final
                # drain, not duplicated timeout snapshots, on the same error.
                failure.output = partial_output
            if proc.stdout is not None:
                proc.stdout.close()
    result = subprocess.CompletedProcess(args, proc.returncode, output, output)
    if check:
        result.check_returncode()
    return result


def stop_process_group(proc: subprocess.Popen) -> None:
    """Stop only our launched session, including workers after parent failure.

    Darwin's killpg(2) fails with EPERM, not ESRCH, when any member of the
    group cannot be signalled, including one that has exited and not yet been
    reaped. The signal still reaches every live member, so EPERM means
    "signalled what could be signalled" and cleanup continues to SIGKILL.
    """
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        proc.wait()
        return
    except PermissionError:
        pass
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        pass
    finally:
        # The parent can exit before a worker that ignores TERM. Reaping the
        # parent alone is not evidence that its process group has stopped.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()


def tool_identity() -> dict:
    return {
        "ido": input_digests.tree_digest(ROOT / "tools/ido"),
        "binutils": input_digests.tree_digest(ROOT / "tools/binutils"),
        "runner": input_digests.file_digest(Path(__file__)),
        "receipts": input_digests.file_digest(Path(input_digests.__file__)),
        "python": input_digests.file_digest(PYTHON.resolve()),
        "python_version": sys.version,
        "loaded_modules": {name: value[1] for name, value in _LOADED_IMPLEMENTATIONS.items()},
    }


def checked_tool_identity() -> dict:
    """Loaded code cannot truthfully claim the identity of subsequently edited files."""
    global _PROCESS_TOOLS_PIN
    with _TOOL_IDENTITY_LOCK:
        for name, (path, imported_digest) in _LOADED_IMPLEMENTATIONS.items():
            if hashlib.sha256(path.read_bytes()).hexdigest() != imported_digest:
                raise RuntimeError(f"loaded {name} implementation changed; restart the runner")
        current = tool_identity()
        digest = input_digests.digest(current)
        if _PROCESS_TOOLS_PIN is None:
            _PROCESS_TOOLS_PIN = digest
        elif _PROCESS_TOOLS_PIN != digest:
            raise RuntimeError("tools changed in this process; restart the runner")
        return current


def source_dependencies(source: Path, arguments: tuple[str, ...], deadline=None) -> dict:
    """Conservative literal include closure, with inactive/missing paths retained."""
    directories = []
    for index, argument in enumerate(arguments):
        if argument == "-I-":
            raise RuntimeError("unsupported split include search freshness")
        elif argument == "-I" and index + 1 < len(arguments):
            directories.append(ROOT / arguments[index + 1])
        elif argument.startswith("-I") and len(argument) > 2:
            directories.append(ROOT / argument[2:])
        elif argument.startswith(("-include", "-imacros", "-isystem", "-iquote", "-idirafter", "-iprefix", "-iwithprefix")):
            raise RuntimeError("unsupported forced/system include freshness")
    records, visited = {}, set()
    total_bytes = 0
    lexical = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/|//[^\n]*', re.S)
    def walk(path, initial=False):
        nonlocal total_bytes
        remaining_timeout(deadline)
        # Do not resolve away a symlink before the owned read authenticates
        # every lookup component. The spelling can affect nested includes and
        # __FILE__ even when the ultimate file bytes are identical.
        relative = path.relative_to(ROOT).as_posix()
        if path in visited:
            return
        visited.add(path)
        data = input_digests.owned_bytes(ROOT.resolve(), relative, limit=4 * 1024 * 1024)
        total_bytes += len(data)
        if len(visited) > 4096 or total_bytes > 32 * 1024 * 1024:
            raise RuntimeError("include freshness closure exceeds bounded limits")
        if not initial:
            records[relative] = hashlib.sha256(data).hexdigest()
        text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        if re.search(r"\?\?[=/'()!<>-]", text):
            raise RuntimeError("cannot authenticate trigraph include freshness")
        if re.search(r"\\[ \t\v\f]+\n", text):
            raise RuntimeError("cannot authenticate dialect-dependent spaced include continuation")
        text = text.replace("\\\n", "")
        text = lexical.sub(lambda m: " " + "\n" * m.group().count("\n")
                           if m.group().startswith(("/*", "//")) else m.group(), text)
        if re.search(r"(?m)^\s*%:", text):
            raise RuntimeError("cannot authenticate digraph include directive freshness")
        for match in re.finditer(r'^\s*#\s*(include[A-Za-z_0-9]*|import)\b([^\n]*)', text, re.MULTILINE):
            if match.group(1) != "include":
                raise RuntimeError("unsupported include-family directive freshness")
            if "-nostdinc" not in arguments:
                raise RuntimeError("implicit system include search is not authenticated")
            spelling = match.group(2).strip()
            literal = re.fullmatch(r'"([^"\n]+)"|<([^>\n]+)>', spelling)
            if literal is None:
                raise RuntimeError("cannot authenticate macro include freshness")
            quoted, angled = literal.groups()
            name = quoted if quoted is not None else angled
            search = ([path.parent] if quoted is not None else []) + directories
            found = next((directory / name for directory in search if (directory / name).is_file()), None)
            if found is None:
                records[f"missing:{relative}:{spelling}"] = "absent"
            else:
                walk(found)
    walk(source, True)
    return records


def configured_cc_args(source: str) -> list[str]:
    """Expand the tree's NON_MATCHING recipe for `source` and return the cc arguments.

    The asm-processor wrapper line is `build.py <cc> -- <as args> -- <cc args>`;
    the cc arguments are everything after the second `--`.
    """
    proc = subprocess.run(
        ["gmake", "--no-print-directory", "-n", "NON_MATCHING=1", "-W", source,
         f"build_non_matching/{source}.o"],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    if proc.returncode:
        raise SystemExit(proc.stderr.strip() or "cannot expand the configured recipe")
    text = proc.stdout.replace("\\\n", " ")
    for line in text.splitlines():
        if "tools/asm-processor/build.py" not in line or source not in line:
            continue
        return split_recipe(line)
    raise SystemExit(f"no asm-processor recipe found for {source}")


def split_recipe(line: str) -> list[str]:
    """Return the compiler arguments of one asm-processor recipe line."""
    words = shlex.split(line)
    seps = [i for i, w in enumerate(words) if w == "--"]
    if len(seps) < 2:
        raise SystemExit("recipe lacks the two '--' separators asm-processor uses")
    # build.py takes its own options (`--force` on overlay TUs) before the
    # compiler path, so the compiler is the first word after it that is not one.
    after = words[words.index("tools/asm-processor/build.py") + 1:seps[0]]
    cc = next((w for w in after if not w.startswith("-")), None)
    if cc is None:
        raise SystemExit("recipe names no compiler before the first '--'")
    return [cc] + words[seps[1] + 1:]


def rewrite_io(args: list[str], candidate: Path, source: str, obj: Path) -> list[str]:
    out = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "-o":
            out += ["-o", str(obj)]
            i += 2
            continue
        if a == source:
            out.append(str(candidate))
        else:
            out.append(a)
        i += 1
    return out
